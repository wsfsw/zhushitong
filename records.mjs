export async function initialize(tx) {
  await tx.exec(`
    CREATE TABLE IF NOT EXISTS records (
      kind text, owner text, id text, body jsonb NOT NULL,
      created timestamptz DEFAULT now(), PRIMARY KEY(kind,owner,id)
    );
    CREATE INDEX IF NOT EXISTS records_time ON records(kind,owner,created DESC);
    CREATE TABLE IF NOT EXISTS originals(id text PRIMARY KEY, content text);
    CREATE TABLE IF NOT EXISTS passages(
      doc text REFERENCES originals ON DELETE CASCADE, seq int, passage text,
      embedding vector(256), PRIMARY KEY(doc,seq)
    );
    CREATE TABLE IF NOT EXISTS audit(seq bigserial PRIMARY KEY, at timestamptz DEFAULT now(), operation text, target text);
  `)
}

export async function records(tx, req) {
  const {op,kind,owner='',id='',body={}}=req
  const keys=[kind,owner,id]
  const fields='body, id, created'
  if (op==='agenda') {
    for(const {id,...seed} of req.seeds) {
      await tx.query("INSERT INTO records(kind,owner,id,body) VALUES('todo',$1,$2,$3) ON CONFLICT DO NOTHING",
        [owner,id,JSON.stringify(seed)])
    }
    const totals=(await tx.query(`SELECT count(*)::int AS total,
      count(*) FILTER (WHERE body->>'done'='false')::int AS pending
      FROM records WHERE kind='todo' AND owner=$1`,[owner])).rows[0]
    const items=(await tx.query(`SELECT ${fields} FROM records WHERE kind='todo' AND owner=$1
      ORDER BY body->>'deadline',created DESC,id LIMIT $2 OFFSET $3`,[owner,req.limit,req.offset])).rows
    return {...totals,items}
  }
  if (op==='logs') return (await tx.query('SELECT * FROM audit ORDER BY seq DESC LIMIT 200')).rows
  if (op==='stats') {
    return (await tx.query(`SELECT body->>'status' AS status,count(*)::int AS total FROM records
      WHERE kind='metrics' AND (created AT TIME ZONE 'Asia/Shanghai')::date BETWEEN $1 AND $2 GROUP BY 1`,[req.start,req.end])).rows
  }
  if (op==='list') return (await tx.query(`SELECT ${fields} FROM records WHERE kind=$1 AND owner=$2
    ORDER BY CASE WHEN kind='todo' THEN body->>'deadline' END,created DESC,id LIMIT $3 OFFSET $4`,[kind,owner,req.limit,req.offset])).rows
  if (op==='read') return (await tx.query(`SELECT ${fields} FROM records WHERE kind=$1 AND owner=$2 AND id=$3`,keys)).rows[0]??null
  if (op==='raw') return (await tx.query('SELECT content FROM originals WHERE id=$1',[id])).rows[0]?.content
  if (op==='clear') return (await tx.query('DELETE FROM records WHERE kind=$1 AND owner=$2',[kind,owner])).affectedRows
  if (op==='remove') {
    if(kind==='document' && (await tx.query("SELECT 1 FROM guides WHERE NOT revoked AND body->'source'->>'document_id'=$1 LIMIT 1",[id])).rows.length)
      return -1
    const removed=await tx.query('DELETE FROM records WHERE kind=$1 AND owner=$2 AND id=$3',keys)
    if(kind==='document') await tx.query('DELETE FROM originals WHERE id=$1',[id])
    if(kind==='document') await tx.query('DELETE FROM rag_vectors v WHERE NOT EXISTS(SELECT 1 FROM rag_chunks c WHERE c.hash=v.hash)')
    return removed.affectedRows
  }
  if (op==='add') {
    if(req.content) await tx.query('INSERT INTO originals VALUES ($1,$2) ON CONFLICT DO NOTHING',[id,req.content])
    return (await tx.query(`INSERT INTO records(kind,owner,id,body) VALUES ($1,$2,$3,$4)
      ON CONFLICT(kind,owner,id) DO UPDATE SET body=records.body RETURNING ${fields}`,
      [...keys,JSON.stringify(body)])).rows[0]
  }
  if (op==='patch') {
    const row=(await tx.query(`UPDATE records SET body=body || $4::jsonb
      WHERE kind=$1 AND owner=$2 AND id=$3 RETURNING ${fields}`,[...keys,JSON.stringify(body)])).rows[0]
    if(!row) return null
    if(req.chunks) {
      await tx.query('DELETE FROM passages WHERE doc=$1',[id])
      for(const [i,c] of req.chunks.entries())
        await tx.query('INSERT INTO passages VALUES($1,$2,$3,$4)',[id,i,c.text,JSON.stringify(c.vec)])
    }
    return row
  }
  throw Error('Unknown record operation')
}

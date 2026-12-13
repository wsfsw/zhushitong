export async function initGuides(db) {
  await db.exec(`
    CREATE TABLE IF NOT EXISTS guides (
      scope text, revision int, body jsonb NOT NULL, fingerprint text NOT NULL,
      recorded timestamptz DEFAULT now(), revoked boolean DEFAULT false,
      PRIMARY KEY(scope, revision)
    );
    CREATE TABLE IF NOT EXISTS clauses (
      scope text, revision int, field text, words text[], embedding vector(256),
      PRIMARY KEY(scope,revision,field),
      FOREIGN KEY(scope,revision) REFERENCES guides
    );`)
}

export async function guideQuery(tx, req) {
  const {scope, action} = req
  if (action === 'scopes') {
    return (await tx.query('SELECT DISTINCT scope FROM guides ORDER BY scope')).rows.map(r=>r.scope)
  }
  if (action === 'rank') {
    return (await tx.query(`
      WITH scores AS (
        SELECT field, cardinality(ARRAY(SELECT unnest(words) INTERSECT SELECT unnest($3::text[]))) AS hits,
               1-(embedding <=> $4::vector) AS similarity
        FROM clauses WHERE scope=$1 AND revision=$2
      ), ranked AS (
        SELECT *, row_number() OVER (ORDER BY hits DESC, field) AS kw,
                  row_number() OVER (ORDER BY similarity DESC, field) AS vec FROM scores
      )
      SELECT field FROM ranked WHERE (hits>0 AND kw<=20) OR (similarity>0 AND vec<=20)
      ORDER BY (CASE WHEN hits>0 AND kw<=20 THEN 1.0/(60+kw) ELSE 0 END +
                CASE WHEN similarity>0 AND vec<=20 THEN 1.0/(60+vec) ELSE 0 END) DESC, field LIMIT 5
    `,[scope,req.revision,req.words,JSON.stringify(req.vector)])).rows.map(r=>r.field)
  }
  const latest = (await tx.query('SELECT * FROM guides WHERE scope=$1 ORDER BY revision DESC LIMIT 1',[scope])).rows[0]
  if (action === 'get') {
    if (!req.revision) return latest ?? null
    return (await tx.query('SELECT * FROM guides WHERE scope=$1 AND revision=$2',[scope,req.revision])).rows[0] ?? null
  }
  if (action === 'history') {
    return (await tx.query('SELECT revision,recorded,revoked,fingerprint FROM guides WHERE scope=$1 ORDER BY revision DESC',[scope])).rows
  }
  if (action !== 'publish') throw Error('Unknown action')
  if ((latest?.revision ?? 0) !== req.base) return {conflict:true}
  const source=req.body.source
  if(source?.document_id) {
    const quotes=[source.quote,...Object.values(source.evidence)]
    const missing=await tx.query(`SELECT 1 FROM unnest($2::text[]) AS e(quote)
      WHERE NOT EXISTS(SELECT 1 FROM rag_chunks WHERE doc=$1 AND strpos(passage,e.quote)>0) LIMIT 1`,
      [source.document_id,quotes])
    if(missing.rows.length) return {conflict:true}
  }
  if (latest?.fingerprint === req.hash) return latest
  const revision = req.base + 1
  if (req.revoke) {
    await tx.query('UPDATE guides SET revoked=true WHERE scope=$1 AND revision <= $2',[scope,req.base])
  } else if ((await tx.query('SELECT 1 FROM guides WHERE scope=$1 AND fingerprint=$2 AND revoked',[scope,req.hash])).rows.length) {
    return {conflict:true}
  }
  const saved = await tx.query('INSERT INTO guides(scope,revision,body,fingerprint,revoked) VALUES($1,$2,$3,$4,$5) RETURNING *',
    [scope,revision,JSON.stringify(req.body),req.hash,req.revoke])
  for (const entry of req.index) {
    await tx.query('INSERT INTO clauses VALUES($1,$2,$3,$4,$5)',[scope,revision,entry.field,entry.words,JSON.stringify(entry.vector)])
  }
  return saved.rows[0]
}

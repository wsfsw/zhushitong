export async function initSearch(db) {
  await db.exec(`
    CREATE TABLE IF NOT EXISTS rag_vectors(
      hash text PRIMARY KEY, embedding vector NOT NULL, tokens tsvector NOT NULL);
    CREATE INDEX IF NOT EXISTS rag_terms ON rag_vectors USING gin(tokens);
    CREATE TABLE IF NOT EXISTS rag_chunks(
      doc text REFERENCES originals ON DELETE CASCADE, seq int, page int,
      passage text, hash text REFERENCES rag_vectors, PRIMARY KEY(doc,seq));
    CREATE INDEX IF NOT EXISTS rag_hash ON rag_chunks(hash);
  `)
}

export async function searchOp(tx,req) {
  const {op,id}=req
  if(op==='known')
    return (await tx.query('SELECT hash FROM rag_vectors WHERE hash=ANY($1::text[])',[req.hashes])).rows.map(r=>r.hash)
  if(op==='index') {
    const record=(await tx.query("SELECT body FROM records WHERE kind='document' AND id=$1",[id])).rows[0]
    if(!record) return null
    if(record.body.status==='已建索引' && record.body.text!==req.body.text)
      return {conflict:true}
    for (const c of req.fresh) {
      await tx.query("INSERT INTO rag_vectors VALUES($1,$2,to_tsvector('simple',$3)) ON CONFLICT DO NOTHING",
        [c.hash,JSON.stringify(c.vec),c.words])
    }
    await tx.query('DELETE FROM rag_chunks WHERE doc=$1 AND seq >= $2',[id,req.chunks.length])
    for(const [i,c] of req.chunks.entries()) {
      await tx.query(`INSERT INTO rag_chunks VALUES($1,$2,$3,$4,$5)
        ON CONFLICT(doc,seq) DO UPDATE SET hash=excluded.hash,passage=excluded.passage,page=excluded.page
        WHERE rag_chunks.hash<>excluded.hash OR rag_chunks.page<>excluded.page`,
        [id,i,c.page,c.text,c.hash])
    }
    await tx.query('DELETE FROM passages WHERE doc=$1',[id])
    await tx.query('DELETE FROM rag_vectors v WHERE NOT EXISTS(SELECT 1 FROM rag_chunks c WHERE c.hash=v.hash)')
    return (await tx.query("UPDATE records SET body=body || $2::jsonb WHERE kind='document' AND id=$1 RETURNING body,id,created",
      [id,JSON.stringify(req.body)])).rows[0]
  }
  if(op==='retrieve') {
    return (await tx.query(`
      WITH relevant AS MATERIALIZED (
        SELECT c.*,v.tokens,v.embedding FROM rag_chunks c JOIN rag_vectors v USING(hash)
        JOIN records r ON r.id=c.doc AND r.kind='document'
        WHERE c.doc=$1 AND r.body->>'encoder'=$2
      ), lex AS (
        SELECT seq,row_number() OVER(ORDER BY ts_rank_cd(tokens,q) DESC,seq) AS k
        FROM relevant,to_tsquery('simple',$3) q WHERE tokens @@ q ORDER BY k LIMIT 20
      ), sem AS (
        SELECT seq,row_number() OVER(ORDER BY embedding <=> $4::vector,seq) AS n
        FROM relevant ORDER BY n LIMIT 20
      )
      SELECT r.seq,r.page,r.passage,r.hash,k AS keyword_rank,n AS vector_rank,
        coalesce(1.0/(60+k),0)+coalesce(1.0/(60+n),0) AS score
      FROM relevant r LEFT JOIN lex USING(seq) LEFT JOIN sem USING(seq)
      WHERE k IS NOT NULL OR n IS NOT NULL ORDER BY score DESC,seq LIMIT 5`,
      [id,req.encoder,req.words,JSON.stringify(req.vec)])).rows
  }
}

import { initGuides, guideQuery } from './guides.mjs'
import { initialize, records } from './records.mjs'
import { initSearch, searchOp } from './retrieval.mjs'
import { PGlite } from '@electric-sql/pglite'
import { vector } from '@electric-sql/pglite/vector'
import { createInterface } from 'node:readline'

const db = new PGlite(process.argv[2], {extensions:{vector}})
await db.exec(`
  CREATE EXTENSION IF NOT EXISTS vector;
  CREATE TABLE IF NOT EXISTS rules (
    item text, version int, school text, body jsonb, embedding vector(256),
    PRIMARY KEY(item,version,school)
  )`)
await initGuides(db)
await initialize(db)
await initSearch(db)
for await (const line of createInterface({input:process.stdin})) {
  try {
    const req = JSON.parse(line)
    const result = await db.transaction(async tx => {
      if (req.op || req.action) {
        const value = ['known','index','retrieve'].includes(req.op) ? await searchOp(tx,req)
          : req.op ? await records(tx,req) : await guideQuery(tx,req)
        if (req.audit && value && !value.conflict)
          await tx.query('INSERT INTO audit(operation,target) VALUES($1,$2)',[req.audit,req.id??req.scope])
        return value
      }
      if (req.rows) {
        for (const row of req.rows) {
          await tx.query('INSERT INTO rules VALUES ($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING',
            [row.item,row.version,row.school,JSON.stringify(row.body),JSON.stringify(row.vec)])
          const saved = await tx.query('SELECT body=$4::jsonb AS same FROM rules WHERE item=$1 AND version=$2 AND school=$3',
            [row.item,row.version,row.school,JSON.stringify(row.body)])
          if (!saved.rows[0].same) throw Error('修改已发布记录需要新版本号')
        }
        return {count:req.rows.length,engine:(await tx.query("SELECT version(),extversion FROM pg_extension WHERE extname='vector'")).rows[0]}
      }
      if (req.vec) {
        const matches = await tx.query(`SELECT item, 1-(embedding <=> $1::vector) AS score
          FROM rules r WHERE version=(SELECT max(version) FROM rules WHERE item=r.item) AND NOT starts_with(item,'测试')
          ORDER BY embedding <=> $1::vector LIMIT 10`,[JSON.stringify(req.vec)])
        return matches.rows
      }
      return (await tx.query(`SELECT school,version,body FROM rules WHERE item=$1 AND
        version=coalesce($2::int,(SELECT max(version) FROM rules WHERE item=$1)) ORDER BY school`,[req.item,req.version??null])).rows
    })
    console.log(JSON.stringify({result}))
  } catch(e) {console.log(JSON.stringify({error:e.message}))}
}
await db.close()


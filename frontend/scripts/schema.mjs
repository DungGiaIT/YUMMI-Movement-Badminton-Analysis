import { PGlite } from "@electric-sql/pglite";
import { vector } from "@electric-sql/pglite-pgvector";
import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";
const db = new PGlite({ extensions: { vector } });
try {
  for (const path of ["../../backend/init.sql", "../../docs/schema.sql"])
    await db.exec(await readFile(new URL(path, import.meta.url), "utf8"));
  const { rows } = await db.query(
    "SELECT '[1,0]'::vector <=> '[0,1]'::vector AS distance",
  );
  assert.equal(rows[0].distance, 1);
  console.log("Schema and cosine distance OK");
} finally {
  await db.close();
}

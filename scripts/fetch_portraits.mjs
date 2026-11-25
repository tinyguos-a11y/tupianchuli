// Fetch the 3:5 portrait artwork for every resolved game.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const root = process.argv[2];
const res = JSON.parse(await readFile(join(root, "raw", "resolve.json"), "utf8"));
const outDir = join(root, "raw", "portrait");
await mkdir(outDir, { recursive: true });

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";
const hits = res.filter((r) => r.status === "hit");
console.log(`fetching portraits for ${hits.length} games`);

const queue = [...hits];
let ok = 0, miss = 0;
const workers = Array.from({ length: 6 }, async () => {
  while (queue.length) {
    const e = queue.shift();
    const url = `https://media.royalpanda.com/images/games/${e.slug}/${e.slug}-portrait.jpg`;
    try {
      const r = await fetch(url, { headers: { "user-agent": UA, accept: "image/*,*/*" } });
      if (!r.ok) { e.portrait = null; miss++; console.log(`MISS ${r.status} ${e.slug}`); continue; }
      const buf = Buffer.from(await r.arrayBuffer());
      if (buf.length < 5000) { e.portrait = null; miss++; continue; }
      const file = join(outDir, `${e.slug}.img`);
      await writeFile(file, buf);
      e.portrait = file;
      ok++;
    } catch (err) {
      e.portrait = null; miss++;
      console.log(`ERR ${e.slug} ${err.message}`);
    }
  }
});
await Promise.all(workers);
await writeFile(join(root, "raw", "resolve.json"), JSON.stringify(res, null, 2));
console.log(`portrait OK ${ok}, missing ${miss}`);

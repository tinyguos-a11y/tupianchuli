// Resolve artwork URLs for a list of game names against the Royal Panda media CDN.
// Usage: node resolve.mjs <games.json> <outdir>
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const gamesFile = process.argv[2];
const outDir = process.argv[3];
await mkdir(outDir, { recursive: true });

const games = JSON.parse(await readFile(gamesFile, "utf8"));

const slugify = (t) =>
  t.toLowerCase()
    .replace(/[’']/g, "")
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");

function variants(name) {
  const out = [];
  const push = (s) => { if (s && !out.includes(s)) out.push(s); };
  push(slugify(name));
  if (name.includes(":")) push(slugify(name.split(":")[0]));
  if (/^play /i.test(name)) push(slugify(name.replace(/^play /i, "")));
  if (name.includes(":")) push(slugify(name.replace(/^play /i, "").split(":")[0]));
  return out;
}

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";

async function trySlug(slug) {
  const url = `https://media.royalpanda.com/images/games/${slug}/${slug}-icon.jpg?tr=w-1080`;
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "image/*,*/*" } });
  if (!r.ok) return null;
  const buf = Buffer.from(await r.arrayBuffer());
  const ct = r.headers.get("content-type") || "";
  if (buf.length < 5000 || !ct.startsWith("image/")) return null;
  return { url, buf, ct };
}

const results = [];
const queue = [...games];
const workers = Array.from({ length: 6 }, async () => {
  while (queue.length) {
    const name = queue.shift();
    const entry = { game: name, status: "miss", slug: null, url: null, bytes: 0, file: null };
    for (const s of variants(name)) {
      try {
        const hit = await trySlug(s);
        if (hit) {
          const file = join(outDir, `${s}.img`);
          await writeFile(file, hit.buf);
          Object.assign(entry, { status: "hit", slug: s, url: hit.url, bytes: hit.buf.length, file, type: hit.ct });
          break;
        }
      } catch (e) {
        entry.error = e.message;
      }
    }
    results.push(entry);
    console.log(`${entry.status === "hit" ? "OK  " : "MISS"} ${String(entry.bytes).padStart(7)}  ${name}${entry.slug ? "  <" + entry.slug + ">" : ""}`);
  }
});
await Promise.all(workers);

results.sort((a, b) => games.indexOf(a.game) - games.indexOf(b.game));
await writeFile(join(outDir, "resolve.json"), JSON.stringify(results, null, 2));
const hit = results.filter((r) => r.status === "hit").length;
console.log(`\nHIT ${hit} / ${results.length}   MISS ${results.length - hit}`);

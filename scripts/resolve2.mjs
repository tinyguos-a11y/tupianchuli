// Second pass: better slugs for the games the first pass missed.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const root = process.argv[2];
const outDir = join(root, "raw");
await mkdir(outDir, { recursive: true });
const res = JSON.parse(await readFile(join(outDir, "resolve.json"), "utf8"));
const misses = res.filter((r) => r.status !== "hit");

const base = (t) =>
  t.normalize("NFD").replace(/[\u0300-\u036f]/g, "")   // bufón -> bufon
    .toLowerCase()
    .replace(/[’']/g, "")
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");

function variants(name) {
  const out = [];
  const push = (s) => { if (s && !out.includes(s)) out.push(s); };
  const n = name.replace(/^play /i, "");
  push(base(n));
  if (n.includes(":")) push(base(n.split(":")[0]));
  // roman numerals <-> digits
  push(base(n).replace(/\bii\b/g, "2").replace(/\biii\b/g, "3"));
  push(base(n).replace(/\b2\b/g, "ii"));
  // drop "the"
  push(base(n).replace(/\bthe\b/g, "").replace(/-+/g, "-").replace(/^-|-$/g, ""));
  // drop trailing descriptor after "cash collect" / "mega cash collect"
  const cut = n.replace(/\s*(&\s*link|cash collect.*|mega cash collect.*)$/i, "");
  if (cut !== n) push(base(cut));
  // first two words only (e.g. "mad hit" / "gold hit")
  const words = base(n).split("-");
  if (words.length > 3) push(words.slice(0, 3).join("-"));
  return out;
}

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";

async function trySlug(slug) {
  const url = `https://media.royalpanda.com/images/games/${slug}/${slug}-icon.jpg?tr=w-1080`;
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "image/*,*/*" } });
  if (!r.ok) return null;
  const buf = Buffer.from(await r.arrayBuffer());
  if (buf.length < 5000 || !(r.headers.get("content-type") || "").startsWith("image/")) return null;
  return { url, buf };
}

let fixed = 0;
for (const e of misses) {
  for (const s of variants(e.game)) {
    try {
      const hit = await trySlug(s);
      if (hit) {
        const file = join(outDir, `${s}.img`);
        await writeFile(file, hit.buf);
        Object.assign(e, { status: "hit", slug: s, url: hit.url, bytes: hit.buf.length, file });
        console.log(`OK   ${e.game}  <${s}>`);
        fixed++;
        break;
      }
    } catch { /* keep trying */ }
  }
  if (e.status !== "hit") console.log(`MISS ${e.game}`);
}

await writeFile(join(outDir, "resolve.json"), JSON.stringify(res, null, 2));
const hit = res.filter((r) => r.status === "hit").length;
console.log(`\nsecond pass recovered ${fixed}; total HIT ${hit} / ${res.length}`);

// Fallback artwork hunt for the titles the CDN does not carry.
// For each game: Bing Images (two queries) -> rank candidates -> download up to 3.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const root = process.argv[2];
const outDir = join(root, "raw_fallback");
await mkdir(outDir, { recursive: true });

const games = JSON.parse(await readFile(join(root, "games.json"), "utf8"));
const res = JSON.parse(await readFile(join(root, "raw", "resolve.json"), "utf8"));
const done = new Set(res.filter((r) => r.portrait).map((r) => r.game));
const missing = games.filter((g) => !done.has(g));
console.log(`fallback for ${missing.length} games`);

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";
const slug = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/[’']/g, "").replace(/&/g, " and ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

const GOOD_HOSTS = ["slotslaunch", "rivallessgames", "royalpanda", "eurobet", "hub88",
  "playngo.com", "playtech.com", "slotcatalog", "bigwinboard", "vegasslotsonline", "casino.guru"];
const BAD = /(screenshot|gameplay|review|thumb|avatar|icon-|favicon|logo-?\d)/i;

function score(url, s) {
  const u = url.toLowerCase();
  let v = 0;
  const tokens = s.split("-").filter((t) => t.length > 2);
  v += tokens.filter((t) => u.includes(t)).length * 2;
  if (GOOD_HOSTS.some((h) => u.includes(h))) v += 4;
  if (/wp-content\/uploads/.test(u)) v += 2;
  if (/(cover|portrait|tile|poster|featured|hero|art)/.test(u)) v += 3;
  if (/(logo|keyart|key-art)/.test(u)) v += 1;
  if (BAD.test(u)) v -= 4;
  if (/\.(png|jpe?g|webp)$/i.test(u.split("?")[0])) v += 1;
  return v;
}

async function bing(q) {
  const url = `https://cn.bing.com/images/search?q=${encodeURIComponent(q)}&form=HDRSC2&first=1&count=35`;
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*", "accept-language": "en-US,en;q=0.9" } });
  if (!r.ok) return [];
  const html = await r.text();
  const out = [];
  for (const m of html.matchAll(/\bm="(\{[^"]*?\})"/g)) {
    try {
      const j = JSON.parse(m[1].replace(/&quot;/g, '"'));
      if (j.murl) out.push(j.murl);
    } catch { /* skip */ }
  }
  return out;
}

async function download(url, file) {
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "image/*,*/*" }, redirect: "follow" });
  if (!r.ok) return 0;
  if (!(r.headers.get("content-type") || "").startsWith("image/")) return 0;
  const buf = Buffer.from(await r.arrayBuffer());
  if (buf.length < 12000) return 0;
  await writeFile(file, buf);
  return buf.length;
}

const report = [];
const queue = [...missing];
const workers = Array.from({ length: 2 }, async () => {
  while (queue.length) {
    const game = queue.shift();
    const s = slug(game);
    const clean = game.replace(/^play\s+/i, "");
    const queries = [`"${clean}" slot`, `"${clean}" playtech`];
    const found = new Set();
    for (const q of queries) {
      try {
        for (const u of await bing(q)) found.add(u);
      } catch (e) { /* ignore */ }
      await new Promise((r) => setTimeout(r, 400));
    }
    const ranked = [...found].map((u) => ({ u, v: score(u, s) })).sort((a, b) => b.v - a.v);
    const saved = [];
    for (const { u } of ranked) {
      if (saved.length >= 3) break;
      try {
        const n = await download(u, join(outDir, `${s}__${saved.length + 1}.img`));
        if (n) saved.push({ url: u, bytes: n });
      } catch { /* ignore */ }
    }
    report.push({ game, slug: s, candidates: saved });
    console.log(`${saved.length ? "OK  " : "NONE"} ${game}  (${found.size} urls, ${saved.length} saved)`);
  }
});
await Promise.all(workers);

await writeFile(join(outDir, "fallback.json"), JSON.stringify(report, null, 2));
const ok = report.filter((r) => r.candidates.length).length;
console.log(`\ncandidates for ${ok}/${missing.length}`);

// Fallback: for games the CDN doesn't have, search Bing Images and grab candidates.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const root = process.argv[2];
const outDir = join(root, "raw_miss");
await mkdir(outDir, { recursive: true });
const res = JSON.parse(await readFile(join(root, "raw", "resolve.json"), "utf8"));
const misses = res.filter((r) => r.status !== "hit");
console.log(`fallback for ${misses.length} games`);

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";
const slug = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/[’']/g, "").replace(/&/g, " and ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

const GOOD_HOSTS = ["slotslaunch.com", "rivallessgames.com", "royalpanda.com", "eurobet.it", "hub88.io",
  "playngo.com", "playtech.com", "slotcatalog", "bigwinboard", "casino.guru", "vegasslotsonline"];

function score(url, s) {
  let v = 0;
  const u = url.toLowerCase();
  if (u.includes(s.split("-")[0])) v += 2;
  if (s.length > 6 && u.includes(s.slice(0, 10))) v += 2;
  if (GOOD_HOSTS.some((h) => u.includes(h))) v += 3;
  if (/wp-content\/uploads/.test(u)) v += 2;
  if (/(logo|cover|art|tile|icon|poster|featured|hero)/.test(u)) v += 2;
  if (/(screenshot|gameplay|review|thumb)/.test(u)) v -= 3;
  if (/\.(png|jpe?g|webp)$/i.test(u.split("?")[0])) v += 1;
  return v;
}

async function bingImages(q) {
  const url = `https://cn.bing.com/images/search?q=${encodeURIComponent(q)}&form=HDRSC2&first=1&count=35`;
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*", "accept-language": "en-US,en;q=0.9" } });
  if (!r.ok) return [];
  const html = await r.text();
  const out = [];
  for (const m of html.matchAll(/\bm="(\{[^"]*?\})"/g)) {
    try {
      const j = JSON.parse(m[1].replace(/&quot;/g, '"'));
      if (j.murl) out.push(j.murl);
    } catch { /* ignore */ }
  }
  return out;
}

async function download(url, file) {
  const r = await fetch(url, { headers: { "user-agent": UA, accept: "image/*,*/*" }, redirect: "follow" });
  if (!r.ok) return 0;
  const ct = r.headers.get("content-type") || "";
  if (!ct.startsWith("image/")) return 0;
  const buf = Buffer.from(await r.arrayBuffer());
  if (buf.length < 5000) return 0;
  await writeFile(file, buf);
  return buf.length;
}

const queue = [...misses];
const workers = Array.from({ length: 3 }, async () => {
  while (queue.length) {
    const e = queue.shift();
    const s = slug(e.game);
    try {
      const urls = await bingImages(`"${e.game}" slot`);
      const ranked = [...new Set(urls)].map((u) => ({ u, v: score(u, s) })).sort((a, b) => b.v - a.v);
      let saved = 0;
      for (const { u } of ranked) {
        if (saved >= 2) break;
        const file = join(outDir, `${s}__${saved + 1}.img`);
        const n = await download(u, file).catch(() => 0);
        if (n) { saved++; console.log(`  saved ${n}  ${e.game}  <- ${u.slice(0, 90)}`); }
      }
      e.fallback = saved;
      if (!saved) console.log(`  NONE ${e.game}`);
    } catch (err) {
      e.fallback = 0;
      console.log(`  ERR  ${e.game} :: ${err.message}`);
    }
  }
});
await Promise.all(workers);

await writeFile(join(root, "raw", "resolve.json"), JSON.stringify(res, null, 2));
const saved = res.filter((r) => (r.fallback || 0) > 0).length;
console.log(`\nfallback candidates for ${saved} of ${misses.length} games`);

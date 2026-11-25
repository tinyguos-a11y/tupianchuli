// Baidu image fallback: for each missing title, pull image results and save candidates.
import { readFile, writeFile, mkdir, readdir } from "node:fs/promises";
import { join } from "node:path";

const root = process.argv[2];
const outDir = join(root, "raw_fallback");
await mkdir(outDir, { recursive: true });

const games = JSON.parse(await readFile(join(root, "games.json"), "utf8"));
const res = JSON.parse(await readFile(join(root, "raw", "resolve.json"), "utf8"));
const done = new Set(res.filter((r) => r.portrait).map((r) => r.game));
const missing = games.filter((g) => !done.has(g));

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";
const H = {
  "user-agent": UA,
  accept: "application/json, text/plain, */*",
  "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
  "sec-fetch-site": "same-site",
};
const slug = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/[鈥?]/g, "").replace(/&/g, " and ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

let cookie = "";
{
  const r = await fetch("https://image.baidu.com/", { headers: { ...H, accept: "text/html,*/*", "sec-fetch-site": "none" } });
  const set = r.headers.getSetCookie ? r.headers.getSetCookie() : [];
  cookie = set.map((c) => c.split(";")[0]).join("; ");
}

async function baiduImages(word) {
  const enc = encodeURIComponent(word);
  const url = `https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&word=${enc}&pn=0&rn=30&ie=utf-8`;
  const r = await fetch(url, {
    headers: { ...H, cookie, referer: `https://image.baidu.com/search/index?tn=baiduimage&word=${enc}` },
  });
  if (!r.ok) return [];
  const txt = await r.text();
  const raw = [...txt.matchAll(/"(?:middleURL|thumbURL|hoverURL)":"(https?:[^"]+)"/g)]
    .map((m) => m[1].replace(/\\\//g, "/").replace(/\\u002F/gi, "/"));
  const seen = new Set();
  return raw.filter((u) => !seen.has(u) && seen.add(u)).map((u) => ({ url: u }));
}

async function download(url, file) {
  const r = await fetch(url, { headers: { "user-agent": UA, referer: "https://image.baidu.com/" }, redirect: "follow" });
  if (!r.ok) return 0;
  if (!(r.headers.get("content-type") || "").startsWith("image/")) return 0;
  const buf = Buffer.from(await r.arrayBuffer());
  if (buf.length < 8000) return 0;
  await writeFile(file, buf);
  return buf.length;
}

const report = [];
for (const game of missing) {
  const s = slug(game);
  const clean = game.replace(/^play\s+/i, "");
  const queries = [`${clean} slot`, `${clean} playtech`];
  const pool = [];
  for (const q of queries) {
    try {
      pool.push(...(await baiduImages(q)));
    } catch { /* ignore */ }
    await new Promise((r) => setTimeout(r, 600));
  }
  // prefer big images, then unique
  const ranked = pool.slice(0, 12);
  const saved = [];
  for (const item of ranked) {
    if (saved.length >= 4) break;
    try {
      const n = await download(item.url, join(outDir, `${s}__${saved.length + 1}.img`));
      if (n) saved.push({ url: item.url, bytes: n });
    } catch { /* ignore */ }
  }
  report.push({ game, slug: s, candidates: saved });
  console.log(`${saved.length ? "OK  " : "NONE"} ${game}  ${saved.length} saved`);
}

await writeFile(join(outDir, "fallback.json"), JSON.stringify(report, null, 2));
const ok = report.filter((r) => r.candidates.length).length;
console.log(`\ncandidates for ${ok}/${missing.length}`);


// fetch_assets.mjs — 从素材 CDN 批量下载游戏主视觉。
//
//   node scripts/fetch_assets.mjs --out input --games config/games.json
//   node scripts/fetch_assets.mjs --out input "15 Diamonds" "Cougar Blitz"
//
// CDN 路径规则: https://media.royalpanda.com/images/games/<slug>/<slug>-<type>.jpg
// type = portrait | bg | tile，默认只取 portrait。
import { mkdir, writeFile, readFile } from "node:fs/promises";
import { basename, join } from "node:path";

const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const CDN = "https://media.royalpanda.com/images/games";

function slugify(name) {
  return name
    .toLowerCase()
    .replace(/[\u2019']/g, "")
    .replace(/&/g, "and")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

async function head(url) {
  try {
    const r = await fetch(url, { method: "HEAD", headers: { "user-agent": UA } });
    return r.ok;
  } catch {
    return false;
  }
}

// 依次尝试几种常见写法
function* slugVariants(name) {
  const base = slugify(name);
  yield base;
  yield base.replace(/-and-/g, "-");
  yield base.replace(/-10000$/, "");
  const words = base.split("-");
  if (words.length > 3) yield words.slice(0, 3).join("-");
}

async function main() {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const outDir = outIdx >= 0 ? args[outIdx + 1] : "input";
  const gamesIdx = args.indexOf("--games");
  await mkdir(outDir, { recursive: true });

  let names = [];
  if (gamesIdx >= 0) {
    const raw = JSON.parse(await readFile(args[gamesIdx + 1], "utf8"));
    names = Array.isArray(raw) ? raw.map((g) => (typeof g === "string" ? g : g.name || g.game)) : [];
  } else {
    const skip = new Set(["--out", outDir, "--games"]);
    names = args.filter((a) => !skip.has(a) && !a.startsWith("--"));
  }
  if (!names.length) {
    console.log("用法: node scripts/fetch_assets.mjs --out input \"游戏名\" [...]");
    return;
  }

  for (const name of names) {
    let ok = false;
    for (const s of slugVariants(name)) {
      const url = `${CDN}/${s}/${s}-portrait.jpg`;
      if (!(await head(url))) continue;
      const r = await fetch(url, { headers: { "user-agent": UA } });
      if (!r.ok) continue;
      const buf = Buffer.from(await r.arrayBuffer());
      const file = join(outDir, `${name}.jpg`);
      await writeFile(file, buf);
      console.log(`OK   ${name}  ${(buf.length / 1024).toFixed(0)} KB  (${basename(url)})`);
      ok = true;
      break;
    }
    if (!ok) console.log(`MISS ${name}  —— 该 CDN 上没有，需要手动准备素材`);
  }
}

main();

// Baidu web search -> follow result pages -> look for og:image / hero art.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const H = { "user-agent": UA, accept: "text/html,*/*", "accept-language": "zh-CN,zh;q=0.9,en;q=0.8" };

const games = process.argv.slice(2);

async function baiduLinks(q) {
  const url = `https://www.baidu.com/s?wd=${encodeURIComponent(q)}&rn=20`;
  const r = await fetch(url, { headers: H, redirect: "follow" });
  const html = await r.text();
  const links = [...html.matchAll(/href="(https?:\/\/www\.baidu\.com\/link\?url=[^"]+)"/g)].map((m) => m[1]);
  return [...new Set(links)].slice(0, 6);
}

async function pageImages(url) {
  try {
    const r = await fetch(url, { headers: H, redirect: "follow" });
    if (!r.ok) return [];
    const ct = r.headers.get("content-type") || "";
    if (!ct.includes("html")) return [];
    const html = await r.text();
    const og = [...html.matchAll(/<meta[^>]+(?:property|name)=["'](?:og:image|twitter:image)["'][^>]+content=["']([^"']+)["']/gi)].map((m) => m[1]);
    const big = [...html.matchAll(/https?:\/\/[^"'\s]+\.(?:jpg|jpeg|png|webp)/gi)].map((m) => m[0])
      .filter((u) => /(game|slot|cover|logo|art|thumb)/i.test(u));
    return [...new Set([...og, ...big])].slice(0, 6);
  } catch {
    return [];
  }
}

for (const g of games) {
  const links = await baiduLinks(`${g} slot playtech`);
  console.log(`\n### ${g}  (${links.length} links)`);
  let found = 0;
  for (const l of links) {
    const imgs = await pageImages(l);
    if (imgs.length) {
      console.log("  page ok:", l.slice(0, 80));
      for (const i of imgs.slice(0, 3)) console.log("    ", i.slice(0, 120));
      if (++found >= 2) break;
    }
  }
  if (!found) console.log("  no usable pages");
}

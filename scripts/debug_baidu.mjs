// Debug Baidu image results for one title: how many hits, and why downloads fail.
const q = process.argv[2] || "Mad Hit Diamonds slot";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36";
const H = { "user-agent": UA, accept: "application/json, text/plain, */*", "accept-language": "zh-CN,zh;q=0.9" };

const warm = await fetch("https://image.baidu.com/", { headers: { ...H, accept: "text/html,*/*" } });
const cookie = (warm.headers.getSetCookie ? warm.headers.getSetCookie() : []).map((c) => c.split(";")[0]).join("; ");

const enc = encodeURIComponent(q);
const url = `https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&word=${enc}&pn=0&rn=30&ie=utf-8`;
const r = await fetch(url, { headers: { ...H, cookie, referer: `https://image.baidu.com/search/index?tn=baiduimage&word=${enc}` } });
const txt = await r.text();
console.log("status", r.status, "len", txt.length);

const items = [];
for (const m of txt.matchAll(/\{[^{}]*"thumbURL":"[^"]*"[^{}]*\}/g)) {
  try {
    const j = JSON.parse(m[0].replace(/\\'/g, "'"));
    items.push(j);
  } catch { /* skip */ }
}
console.log("items", items.length);
for (const it of items.slice(0, 5)) {
  const src = it.middleURL || it.thumbURL;
  console.log(" -", (it.fromPageTitle || "").slice(0, 40), "|", (it.width || 0) + "x" + (it.height || 0), "|", String(src).slice(0, 90));
}
if (items.length) {
  const src = items[0].middleURL || items[0].thumbURL;
  try {
    const d = await fetch(src, { headers: { "user-agent": UA, referer: "https://image.baidu.com/" } });
    const b = await d.arrayBuffer();
    console.log("download", d.status, d.headers.get("content-type"), b.byteLength);
  } catch (e) {
    console.log("download ERR", e.message);
  }
}

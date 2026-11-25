// Check which Chinese search engines are reachable and whether results contain useful links.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const q = encodeURIComponent(process.argv[2] || "Mad Hit Diamonds slot");
const targets = [
  ["baidu", `https://www.baidu.com/s?wd=${q}`],
  ["sogou", `https://www.sogou.com/web?query=${q}`],
  ["so360", `https://www.so.com/s?q=${q}`],
  ["sm", `https://m.sm.cn/s?q=${q}`],
];
for (const [name, url] of targets) {
  try {
    const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*", "accept-language": "zh-CN,zh;q=0.9" }, redirect: "follow" });
    const html = await r.text();
    const links = [...new Set([...html.matchAll(/https?:\/\/([a-z0-9.-]+)\//gi)].map((m) => m[1]))].slice(0, 8);
    console.log(`${name}: ${r.status} len=${html.length} hosts=${links.join(",")}`);
  } catch (e) {
    console.log(`${name}: ERR ${e.message}`);
  }
}

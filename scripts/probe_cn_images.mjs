// Try Baidu / Sogou / 360 image-search HTML pages and extract image URLs.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const q = process.argv[2] || "Mad Hit Diamonds slot";
const enc = encodeURIComponent(q);
const targets = [
  ["baidu-img", `https://image.baidu.com/search/index?tn=baiduimage&word=${enc}`],
  ["sogou-pic", `https://pic.sogou.com/pics?query=${enc}&mode=1`],
  ["so360-img", `https://image.so.com/i?q=${enc}`],
];
for (const [name, url] of targets) {
  try {
    const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*", "accept-language": "zh-CN,zh;q=0.9" }, redirect: "follow" });
    const html = await r.text();
    const murls = [...new Set([...html.matchAll(/"(?:objURL|thumbURL|midURL|pic_url|picUrl|imgurl|imgUrl|qhimg_url)"\s*:\s*"([^"]+)"/g)].map((m) => m[1]))];
    const http = [...new Set([...html.matchAll(/https?:\\?\/\\?\/[^"'\s\\]+\.(?:jpg|jpeg|png|webp)/gi)].map((m) => m[0].replace(/\\\//g, "/")))];
    console.log(`${name}: ${r.status} len=${html.length} json_imgs=${murls.length} url_imgs=${http.length}`);
    console.log("   sample:", (murls[0] || http[0] || "-").slice(0, 140));
  } catch (e) {
    console.log(`${name}: ERR ${e.message}`);
  }
}

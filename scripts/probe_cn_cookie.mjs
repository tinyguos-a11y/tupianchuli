// Warm up cookies on Baidu/Sogou, then call their image JSON APIs with full browser headers.
const q = process.argv[2] || "Mad Hit Diamonds slot";
const enc = encodeURIComponent(q);
const H = {
  "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  "accept": "application/json, text/plain, */*",
  "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
  "sec-ch-ua": '"Chromium";v="126", "Google Chrome";v="126"',
  "sec-fetch-dest": "empty",
  "sec-fetch-mode": "cors",
  "sec-fetch-site": "same-site",
};

async function cookiesFrom(url) {
  const r = await fetch(url, { headers: { ...H, accept: "text/html,*/*", "sec-fetch-site": "none" }, redirect: "follow" });
  const set = r.headers.getSetCookie ? r.headers.getSetCookie() : [];
  return { cookie: set.map((c) => c.split(";")[0]).join("; "), status: r.status };
}

// Baidu
try {
  const { cookie, status } = await cookiesFrom("https://image.baidu.com/");
  const r = await fetch(`https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&word=${enc}&pn=0&rn=30&ie=utf-8`, {
    headers: { ...H, cookie, referer: `https://image.baidu.com/search/index?tn=baiduimage&word=${enc}` },
  });
  const t = await r.text();
  console.log("baidu", status, r.status, "len", t.length, t.slice(0, 120).replace(/\s+/g, " "));
  const urls = [...t.matchAll(/"(?:thumbURL|middleURL|hoverURL|objURL)"\s*:\s*"([^"]+)"/g)].map((m) => m[1]);
  console.log("baidu urls", urls.length, urls.slice(0, 3).join("\n"));
} catch (e) {
  console.log("baidu ERR", e.message);
}

// Sogou
try {
  const { cookie, status } = await cookiesFrom("https://pic.sogou.com/");
  const r = await fetch(`https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=30&query=${enc}`, {
    headers: { ...H, cookie, referer: `https://pic.sogou.com/pics?query=${enc}` },
  });
  const t = await r.text();
  console.log("sogou", status, r.status, "len", t.length, t.slice(0, 120).replace(/\s+/g, " "));
  const urls = [...t.matchAll(/"(?:picUrl|oriPicUrl|thumbUrl|locImageLink)"\s*:\s*"([^"]+)"/g)].map((m) => m[1]);
  console.log("sogou urls", urls.length, urls.slice(0, 3).join("\n"));
} catch (e) {
  console.log("sogou ERR", e.message);
}

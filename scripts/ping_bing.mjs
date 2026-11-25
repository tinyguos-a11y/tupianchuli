const t = Date.now();
try {
  const r = await fetch("https://cn.bing.com/images/search?q=malta&form=HDRSC2&count=5", {
    headers: { "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0" },
  });
  const body = await r.text();
  console.log("status", r.status, "ms", Date.now() - t, "len", body.length, "has_m", /\bm="/.test(body));
} catch (e) {
  console.log("ERR", e.message, "ms", Date.now() - t);
}

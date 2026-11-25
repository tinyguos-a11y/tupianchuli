// Look for a Playtech-hosted game catalogue and check whether our missing titles appear.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const pages = [
  "https://www.playtech.com/products/casino/",
  "https://www.playtech.com/category/press-releases/",
  "https://www.playtech.com/news/",
];
const names = ["Mad Hit", "J Mania", "Jackpot Bells", "Giga Match", "Gold Trio", "Gold Hit", "Catrina", "Koi Harmony", "Dragon Bond", "Lion Mania"];
for (const p of pages) {
  try {
    const r = await fetch(p, { headers: { "user-agent": UA, accept: "text/html,*/*" } });
    const html = await r.text();
    const hits = names.filter((n) => new RegExp(n, "i").test(html));
    console.log(`${p} -> ${r.status} len=${html.length} hits=${hits.join("|") || "-"}`);
    if (hits.length) {
      const imgs = [...html.matchAll(/https:\/\/www\.playtech\.com\/app\/uploads\/[^"'\s)]+\.(?:jpg|jpeg|png|webp)/gi)].map((m) => m[0]);
      const near = imgs.filter((u) => hits.some((h) => u.toLowerCase().includes(h.toLowerCase().replace(/\s+/g, "-"))));
      console.log("   near-miss imgs:", near.slice(0, 5));
    }
  } catch (e) {
    console.log(`${p} ERR ${e.message}`);
  }
}

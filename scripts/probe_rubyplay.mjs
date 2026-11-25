// Grep the RubyPlay public-API docs for image fields / CDN hosts.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0";
const url = "https://docs.rubyplay.com/content/integration/public-api/games/get-games";
const r = await fetch(url, { headers: { "user-agent": UA } });
const html = await r.text();
console.log("status", r.status, "len", html.length);

const patterns = [/imageUrl/gi, /"image"/gi, /thumbnail/gi, /cdn[a-z0-9.-]*\./gi, /https?:\/\/[^"'\s<>]{10,120}\.(?:png|jpg|jpeg|webp)/gi];
for (const p of patterns) {
  const m = [...html.matchAll(p)];
  console.log(`${p} -> ${m.length}`);
}

// print short snippets around 'image'
let idx = html.toLowerCase().indexOf("image");
let printed = 0;
while (idx >= 0 && printed < 6) {
  console.log("…", html.slice(Math.max(0, idx - 120), idx + 160).replace(/\s+/g, " "));
  idx = html.toLowerCase().indexOf("image", idx + 500);
  printed++;
}

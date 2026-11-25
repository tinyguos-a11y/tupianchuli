// Probe candidate sources for a missing title and print any usable image URLs.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const targets = process.argv.slice(2);
for (const t of targets) {
  try {
    const r = await fetch(t, { headers: { "user-agent": UA, accept: "*/*" }, redirect: "follow" });
    const ct = r.headers.get("content-type") || "";
    console.log(`\n=== ${t}\n  status ${r.status} ${ct}`);
    if (ct.startsWith("image/")) {
      const b = Buffer.from(await r.arrayBuffer());
      console.log(`  IMAGE ${b.length} bytes`);
      continue;
    }
    const html = await r.text();
    const imgs = [...new Set([...html.matchAll(/https?:\/\/[^"'\s)]+\.(?:jpg|jpeg|png|webp)(?:\?[^"'\s)]*)?/gi)].map((m) => m[0]))];
    const og = [...html.matchAll(/<meta[^>]+(?:property|name)=["'](og:image)["'][^>]+content=["']([^"']+)["']/gi)].map((m) => m[2]);
    console.log(`  html ${html.length}, imgs ${imgs.length}, og ${og.length}`);
    console.log("  OG:", og.slice(0, 3).join(" | "));
    console.log("  IMG:", imgs.slice(0, 6).join("\n       "));
  } catch (e) {
    console.log(`\n=== ${t}\n  ERR ${e.message}`);
  }
}

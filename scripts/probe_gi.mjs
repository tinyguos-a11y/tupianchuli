// Inspect the Gaming Intelligence studio showcase for Playtech game artwork.
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const url = "https://www.gamingintelligence.com/studio-showcase/studios/playtech/";
const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*" } });
console.log("status", r.status);
const html = await r.text();
console.log("len", html.length);

const games = [...html.matchAll(/https:\/\/www\.gamingintelligence\.com\/studio-showcase\/games\/([a-z0-9-]+)\//gi)].map((m) => m[1]);
const uniqGames = [...new Set(games)];
console.log("game links:", uniqGames.length);
console.log(uniqGames.slice(0, 60).join("\n"));

const imgs = [...new Set([...html.matchAll(/https:\/\/www\.gamingintelligence\.com\/[^"'\s)]+\.(?:jpg|jpeg|png|webp)/gi)].map((m) => m[0]))];
console.log("images:", imgs.length);
console.log(imgs.slice(0, 15).join("\n"));

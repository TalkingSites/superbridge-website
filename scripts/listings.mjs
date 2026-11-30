// Superbridged chat listings: checks listings/*.json against the rules, and
// builds the site into dist/ with a page per listed chat at /c/<name>/.
//
//   node scripts/listings.mjs --check   rules only (run on every pull request)
//   node scripts/listings.mjs           check, then build dist/ (Netlify)
//
// A listing is listed publicly, so the rules are strict: at least two chats
// that are superbridged together, joined openly or by approval (never private
// invites), with a real invite link for each platform.
import { readFileSync, readdirSync, mkdirSync, writeFileSync, cpSync, rmSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import QRCode from "qrcode";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const LISTINGS = join(ROOT, "listings");
const DIST = join(ROOT, "dist");
const SITE = "https://superbridge.chat";
const LIST_README = "https://github.com/TalkingSites/superbridge-website/blob/main/listings/README.md";

export const PLATFORMS = {
  matrix: { name: "Matrix", colour: "#0DBD8B", icon: "matrix", hosts: ["matrix.to"] },
  telegram: { name: "Telegram", colour: "#26A5E4", icon: "telegram", hosts: ["t.me", "telegram.me"] },
  discord: { name: "Discord", colour: "#5865F2", icon: "discord", hosts: ["discord.gg", "discord.com"] },
  signal: { name: "Signal", colour: "#3A76F0", icon: "signal", hosts: ["signal.group"] },
  whatsapp: { name: "WhatsApp", colour: "#25D366", icon: "whatsapp", hosts: ["chat.whatsapp.com"] },
};
const JOIN = { public: "Open to join", approval: "Join on request" };

// ---------------------------------------------------------------- rules
function check(slug, data) {
  const errors = [];
  const err = (m) => errors.push(`${slug}.json: ${m}`);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(slug)) err("the file name becomes the page address, so use lowercase letters, numbers and dashes (e.g. local-ai.json)");
  if (typeof data.name !== "string" || !data.name.trim()) err('needs a "name"');
  if (typeof data.description !== "string" || data.description.trim().length < 20) err('needs a "description" of at least 20 characters');
  else if (data.description.length > 400) err('"description" is over 400 characters');
  for (const k of ["website", "icon"]) {
    if (data[k] !== undefined && !/^https:\/\/\S+$/.test(data[k])) err(`"${k}" must be an https:// link`);
  }
  if (typeof data.listed !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(data.listed) || isNaN(Date.parse(data.listed))) err('needs a "listed" date, the day you open the pull request (e.g. "2026-11-29")');
  const allowed = new Set(["name", "description", "website", "icon", "provider", "listed", "chats"]);
  for (const k of Object.keys(data)) if (!allowed.has(k)) err(`unknown field "${k}"`);
  if (!Array.isArray(data.chats)) {
    err('needs a "chats" list');
    return errors;
  }
  if (data.chats.length < 2) err("needs at least 2 chats that are superbridged together");
  const seen = new Set();
  data.chats.forEach((c, i) => {
    const at = `chats[${i}]`;
    const p = PLATFORMS[c?.platform];
    if (!p) return err(`${at}: "platform" must be one of ${Object.keys(PLATFORMS).join(", ")}`);
    if (seen.has(c.platform)) err(`${at}: ${p.name} is listed twice; one chat per platform`);
    seen.add(c.platform);
    if (!JOIN[c.join]) err(`${at}: "join" must be "public" or "approval" (private chats can't be listed)`);
    let url;
    try {
      url = new URL(c.url);
    } catch {
      return err(`${at}: "url" isn't a valid link`);
    }
    if (url.protocol !== "https:") err(`${at}: "url" must start with https://`);
    if (!p.hosts.includes(url.hostname)) err(`${at}: a ${p.name} invite link starts with ${p.hosts.map((h) => `https://${h}/`).join(" or ")}`);
    if (c.platform === "discord" && url.hostname === "discord.com" && !url.pathname.startsWith("/invite/")) err(`${at}: use a Discord invite link (discord.gg/… or discord.com/invite/…)`);
    if (c.platform === "matrix" && !/^#\/[#!]/.test(url.hash)) err(`${at}: a Matrix link looks like https://matrix.to/#/#room:server`);
    if (c.platform === "signal" && !url.hash) err(`${at}: a Signal group link looks like https://signal.group/#…`);
    const extra = Object.keys(c).filter((k) => !["platform", "url", "join"].includes(k));
    if (extra.length) err(`${at}: unknown field "${extra[0]}"`);
  });
  return errors;
}

function load() {
  if (!existsSync(LISTINGS)) return { listings: [], errors: [] };
  const listings = [];
  const errors = [];
  for (const file of readdirSync(LISTINGS).filter((f) => f.endsWith(".json")).sort()) {
    const slug = file.replace(/\.json$/, "");
    let data;
    try {
      data = JSON.parse(readFileSync(join(LISTINGS, file), "utf8"));
    } catch (e) {
      errors.push(`${file}: isn't valid JSON (${e.message})`);
      continue;
    }
    const problems = check(slug, data);
    errors.push(...problems);
    if (!problems.length) listings.push({ slug, ...data });
  }
  // Oldest first, so listed chats keep their place as new ones arrive.
  listings.sort((a, b) => a.listed.localeCompare(b.listed) || a.slug.localeCompare(b.slug));
  return { listings, errors };
}

// ---------------------------------------------------------------- pages
// External-link arrow (Lucide "arrow-up-right"), drawn rather than typed.
// "Bridged by Electron Network", or just "Self-hosted" for chats that run their own bridges.
const providerText = (p) => (/^self[- ]?hosted$/i.test(p.trim()) ? "Self-hosted" : `Bridged by ${p}`);
const ARROW = `<svg class="arrow" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>`;
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const icon = (p, colour) => `<span class="icon" style="--icon-url:url('https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/${p.icon}.svg');--icon-color:${colour ?? p.colour};"></span>`;

const STYLE = `
:root{--paper:#FAFAF8;--ink:#101114;--accent:#D8481F;--accent-deep:#B23A15;--line:#E2E4E8;--muted:#62666E;--surface:#fff;--display:'Space Grotesk',sans-serif;--body:'Source Sans 3',sans-serif;--mono:'IBM Plex Mono',monospace}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--body);font-size:17px;line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:inherit}a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.wrap{max-width:1080px;margin:0 auto;padding:0 32px}
.nav{display:flex;align-items:center;justify-content:space-between;padding:28px 0}
.wordmark{font-family:var(--mono);font-weight:600;font-size:16px;letter-spacing:.02em;display:flex;align-items:center;gap:8px;text-decoration:none}
.wordmark::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--accent)}
.navlink{font-family:var(--mono);font-size:13px;color:var(--muted);text-decoration:none}.navlink:hover{color:var(--ink)}
.icon{display:inline-block;-webkit-mask:var(--icon-url) center/contain no-repeat;mask:var(--icon-url) center/contain no-repeat;background-color:var(--icon-color,currentColor);flex-shrink:0}
.hero{display:flex;gap:18px;align-items:center;padding:8px 0 0}
.hero img{width:56px;height:56px;border-radius:14px;border:1px solid var(--line);background:#fff}
h1{font-family:var(--display);font-weight:700;font-size:clamp(34px,5vw,52px);line-height:1.08;letter-spacing:-.01em;margin:0}
.lede{font-size:18px;color:var(--muted);max-width:70ch;margin:14px 0 0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.meta{font-family:var(--mono);font-size:13px;color:var(--muted);margin-top:6px;display:flex;gap:18px;flex-wrap:wrap}
.meta a{display:inline-flex;align-items:center;gap:4px}
.arrow{flex-shrink:0}
.meta a{color:var(--accent-deep)}
.map-panel{margin:32px 0 8px;background:var(--surface);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.map{display:block;width:100%;height:auto}
.map-label{font-family:var(--mono);font-size:11px;font-weight:600;fill:var(--ink)}
h2{font-family:var(--display);font-size:24px;margin:48px 0 6px}
.sub{color:var(--muted);margin:18px 0 18px;font-size:15px}
.chats{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}
.chat{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:12px;min-width:0}
.chat h3{font-family:var(--display);font-size:18px;margin:0}
.qr{position:relative;width:100%;max-width:190px;aspect-ratio:1;padding:10px;border:1px solid var(--line);border-radius:10px;background:#fff}.qr svg{display:block;width:100%;height:100%}
.qr-logo{position:absolute;left:50%;top:50%;width:24%;aspect-ratio:1;transform:translate(-50%,-50%);background:#fff;border-radius:22%;display:grid;place-items:center;box-shadow:0 0 0 3px #fff}
.qr-logo .icon{width:78%;height:78%}
.join{margin-top:auto;width:100%;display:inline-flex;justify-content:center;align-items:center;gap:6px;background:var(--accent);color:#fff;text-decoration:none;font-weight:600;border-radius:8px;padding:9px 14px}
.join:hover{background:var(--accent-deep)}
.how{margin:48px 0 0;padding:24px;border:1px solid var(--line);border-radius:14px;background:var(--surface);color:var(--muted)}
.how strong{color:var(--ink)}
footer a{display:inline-flex;align-items:center;gap:4px}
.foot-links{display:flex;gap:24px;flex-wrap:wrap}footer a.login{color:var(--accent);font-weight:600;text-decoration:none}footer a.login:hover{text-decoration:underline}
.notfound{flex:1;display:flex;flex-direction:column;justify-content:center;padding:48px 0}
.notfound .actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}
.btn{display:inline-flex;align-items:center;gap:6px;border-radius:8px;padding:10px 16px;font-weight:600;text-decoration:none;border:1px solid var(--line);background:var(--surface)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}.btn.primary:hover{background:var(--accent-deep)}
footer{margin:64px 0 0;padding:28px 0 48px;border-top:1px solid var(--line);font-family:var(--mono);font-size:13px;color:var(--muted);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
footer a{color:var(--muted)}footer a:hover{color:var(--ink)}
.dir{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px;margin-top:24px}
.dir a.card{display:block;text-decoration:none;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:20px;transition:transform .15s,box-shadow .15s}
.dir a.card:hover{transform:translateY(-2px);box-shadow:0 10px 24px -14px rgba(16,17,20,.3)}
.dir .card-head{display:flex;gap:12px;align-items:center;margin-bottom:10px}
.dir .card-head img{width:40px;height:40px;border-radius:10px;border:1px solid var(--line);background:#fff;flex-shrink:0}
.dir .provider{font-family:var(--mono);font-size:12px;color:var(--muted)}
.dir h3{font-family:var(--display);font-size:20px;margin:0}.dir p{margin:0 0 12px;color:var(--muted);font-size:15px}
.dots{display:flex;gap:8px}.dots .icon{width:18px;height:18px}
@media (min-width:760px) and (min-height:560px){
  body.fit .wrap{height:100dvh;display:flex;flex-direction:column}
  body.fit .nav{padding:20px 0}
  body.fit .notfound{min-height:0}
  body.fit .listing{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;padding-bottom:12px}
  body.fit .chats{grid-template-columns:repeat(var(--n),minmax(0,1fr));margin-top:4px}
  body.fit .qr{width:min(100%,30dvh)}
  body.fit footer{margin:0;padding:16px 0 20px}
}
@media (max-width:600px){.wrap{padding:0 20px}.hero{flex-direction:column;align-items:flex-start}}

`;

function page({ title, description, url, body, fit = false }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${url}">
<meta property="og:type" content="website"><meta property="og:url" content="${url}"><meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}"><meta property="og:image" content="${SITE}/og-image.png">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600&family=Source+Sans+3:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<style>${STYLE}</style>
</head>
<body${fit ? ' class="fit"' : ""}>
<div class="wrap">
<nav class="nav"><a class="wordmark" href="/">superbridge</a><a class="navlink" href="/c/">All superbridged chats</a></nav>
${body}
<footer><span>superbridge.chat · one room, every app.</span><span class="foot-links"><a href="https://github.com/TalkingSites/superbridge-website/blob/main/listings/README.md" target="_blank" rel="noopener">List your chat ${ARROW}</a><a class="login" href="https://app.superbridge.chat">Log in →</a></span></footer>
</div>
</body>
</html>
`;
}

async function listingPage(l) {
  const cards = await Promise.all(l.chats.map(async (c) => {
    const p = PLATFORMS[c.platform];
    // High error correction, so the logo over the middle doesn't stop it scanning.
    const qr = await QRCode.toString(c.url, { type: "svg", margin: 0, errorCorrectionLevel: "H", color: { dark: "#101114", light: "#ffffff" } });
    return `<div class="chat"><h3>${p.name}</h3><div class="qr">${qr}<span class="qr-logo">${icon(p)}</span></div><a class="join" href="${esc(c.url)}" target="_blank" rel="noopener" aria-label="Join on ${p.name}">Join ${ARROW}</a></div>`;
  }));
  const meta = [l.website && `<a href="${esc(l.website)}" target="_blank" rel="noopener">${esc(new URL(l.website).hostname)} ${ARROW}</a>`, l.provider && `<span>${esc(providerText(l.provider))}</span>`].filter(Boolean).join("");
  const body = `<main class="listing">
<section class="hero">${l.icon ? `<img src="${esc(l.icon)}" alt="">` : ""}<div><h1>${esc(l.name)}</h1>${meta ? `<div class="meta">${meta}</div>` : ""}</div></section>
<p class="lede">${esc(l.description)}</p>
<p class="sub">One chat across every app below: a message sent in any of them reaches everyone. Join on whichever you use.</p>
<div class="chats" style="--n:${l.chats.length}">${cards.join("")}</div>
</main>`;
  return page({ title: `${l.name} · superbridge`, description: `${l.name} is one chat across ${l.chats.map((c) => PLATFORMS[c.platform].name).join(", ")}. Join on whichever app you use.`, url: `${SITE}/c/${l.slug}/`, body, fit: true });
}

function directoryCard(l) {
  return `<a class="card" href="/c/${l.slug}/"><div class="card-head">${l.icon ? `<img src="${esc(l.icon)}" alt="">` : ""}<div><h3>${esc(l.name)}</h3>${l.provider ? `<span class="provider">${esc(providerText(l.provider))}</span>` : ""}</div></div><p>${esc(l.description)}</p><span class="dots">${l.chats.map((c) => icon(PLATFORMS[c.platform])).join("")}</span></a>`;
}

// The cards in the home page's "superbridged chats" section, in its own markup.
function homeCard(l) {
  const items = l.chats.map((c) => {
    const p = PLATFORMS[c.platform];
    return `<a class="platform-item" href="${esc(c.url)}" target="_blank" rel="noopener">${icon(p)}${p.name}<span class="p-arrow">↗</span></a>`;
  }).join("\n          ");
  return `
      <div class="card">
        <div class="card-head">
          ${l.icon ? `<img class="favicon" src="${esc(l.icon)}" alt="">` : ""}
          <h3>${esc(l.name)}</h3>
        </div>
        <p class="desc">${esc(l.description)}</p>
        <div class="platform-list">
          ${items}${l.provider ? `\n          <span class="ew-badge">${esc(providerText(l.provider))}</span>` : ""}
        </div>
        <div class="card-links">
          <a class="card-link" href="/c/${l.slug}/">View chat →</a>
        </div>
      </div>
`;
}

// ---------------------------------------------------------------- main
const { listings, errors } = load();
if (errors.length) {
  console.error(`Listing problems:\n  ${errors.join("\n  ")}`);
  process.exit(1);
}
console.log(`${listings.length} listing${listings.length === 1 ? "" : "s"} OK: ${listings.map((l) => l.slug).join(", ") || "none"}`);
if (process.argv.includes("--check")) process.exit(0);

rmSync(DIST, { recursive: true, force: true });
mkdirSync(DIST);
for (const f of ["favicon.svg", "og-image.png", "assets"]) cpSync(join(ROOT, f), join(DIST, f), { recursive: true });

const home = readFileSync(join(ROOT, "index.html"), "utf8");
const START = "<!-- listings:start -->", END = "<!-- listings:end -->";
if (!home.includes(START) || !home.includes(END)) throw new Error(`index.html needs ${START} and ${END} around the listed cards`);
// The home page shows the first few; past that, a link through to all of them.
const HOME_MAX = 4;
const LIST_YOUR_CHAT = "https://github.com/TalkingSites/superbridge-website/blob/main/listings/README.md";
const more = `
      <div class="directory-links">
        <a class="card-link" href="/c/">View all superbridged chats →</a>
        <a class="card-link" href="${LIST_YOUR_CHAT}" target="_blank" rel="noopener">List your chat ↗</a>
      </div>
`;
writeFileSync(join(DIST, "index.html"), home.slice(0, home.indexOf(START) + START.length) + listings.slice(0, HOME_MAX).map(homeCard).join("") + "      " + home.slice(home.indexOf(END)).replace("    </div>\n  </section>", `    </div>${more}\n  </section>`));

for (const l of listings) {
  mkdirSync(join(DIST, "c", l.slug), { recursive: true });
  writeFileSync(join(DIST, "c", l.slug, "index.html"), await listingPage(l));
}
mkdirSync(join(DIST, "c"), { recursive: true });
writeFileSync(join(DIST, "c", "index.html"), page({
  title: "Superbridged chats · superbridge",
  description: "Chats that are one room across every app. Join on whichever app you use.",
  url: `${SITE}/c/`,
  body: `<h1>Superbridged chats</h1><p class="lede">Each of these is one chat across several apps. Open one to join on whichever app you already use.</p><div class="dir">${listings.map(directoryCard).join("")}</div>`,
}));
// Netlify serves this for any address that doesn't exist. Under /c/ it names
// the chat that was asked for, so a mistyped or unlisted link explains itself.
writeFileSync(join(DIST, "404.html"), page({
  title: "Not found · superbridge",
  description: "This page doesn't exist.",
  url: `${SITE}/404`,
  fit: true,
  body: `<main class="notfound">
<h1 id="nf-title">Page not found</h1>
<p class="lede" id="nf-text">There's nothing at this address. It may have moved, or the link has a typo.</p>
<div class="actions"><a class="btn primary" href="/c/">See all superbridged chats</a><a class="btn" href="/">superbridge.chat home</a></div>
</main>
<script>
  const m = location.pathname.match(/^\/c\/([^/]+)/);
  if (m) {
    const name = decodeURIComponent(m[1]);
    document.getElementById("nf-title").textContent = "There's no superbridged chat called " + name;
    document.getElementById("nf-text").innerHTML = 'It may not be listed yet, or the link has a typo. If it\'s yours, <a href="${LIST_README}" target="_blank" rel="noopener">list your chat</a>.';
  }
</script>`,
}));
console.log(`Built dist/ with ${listings.length} chat page${listings.length === 1 ? "" : "s"}`);

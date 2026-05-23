const express = require("express");
const cookieParser = require("cookie-parser");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const app = express();

const PORT = Number(process.env.PORT || "3000");
const FLAG_PATH = process.env.FLAG_PATH || "/flag.txt";
const BOT_URL = process.env.BOT_URL || "http://tabtab_bot:3001/visit";
const BOT_SHARED_SECRET = process.env.BOT_SHARED_SECRET || "bot-shared-secret";
const BOT_LOGIN_SECRET = process.env.BOT_LOGIN_SECRET || "bot-login-secret";
const DATA_DIR = path.join(__dirname, "data");
const STORE_PATH = path.join(DATA_DIR, "store.json");

fs.mkdirSync(DATA_DIR, { recursive: true });

function loadStore() {
  if (fs.existsSync(STORE_PATH)) {
    return JSON.parse(fs.readFileSync(STORE_PATH, "utf8"));
  }
  return {
    pages: {},
    sessions: {},
    bootstrapTokens: {},
  };
}

let store = loadStore();

function saveStore() {
  fs.writeFileSync(STORE_PATH, JSON.stringify(store, null, 2));
}

function now() {
  return new Date().toISOString();
}

function randId(bytes = 12) {
  return crypto.randomBytes(bytes).toString("hex");
}

function readFlag() {
  return fs.readFileSync(FLAG_PATH, "utf8").trim();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function ensureSession(req, res) {
  let sid = req.cookies.sid;
  if (!sid || !store.sessions[sid]) {
    sid = randId(16);
    store.sessions[sid] = {
      role: "guest",
      createdAt: now(),
    };
    saveStore();
    res.cookie("sid", sid, {
      httpOnly: true,
      sameSite: "Lax",
    });
  }
  return sid;
}

function createAdminSession(res) {
  const sid = randId(16);
  store.sessions[sid] = {
    role: "admin",
    createdAt: now(),
  };
  saveStore();
  res.cookie("sid", sid, {
    httpOnly: true,
    sameSite: "Lax",
  });
}

function pageChrome({ title, body, pageClass = "", extraScripts = "" }) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body class="${pageClass}">
  <div class="noise-layer"></div>
  <div class="grid-burn"></div>
  <div class="float float-a">WOW</div>
  <div class="float float-b">TRUST ME BRO</div>
  <div class="float float-c">RGB SECURE</div>
  <div class="float float-d">100% SAFE</div>
  <div class="status-rail">
    <span class="lamp lamp-green"></span>
    <span class="lamp lamp-pink"></span>
    <span class="lamp lamp-cyan"></span>
    <span class="lamp lamp-yellow"></span>
  </div>
  <marquee class="marquee top" scrollamount="22">TAB TAB REVOLUTION • TRUSTED POPUP SYNC • MAXIMUM RGB SECURITY • ADMIN VIBES ONLY • TOTALLY LEGIT WINDOWS • DO NOT PANIC •</marquee>
  <marquee class="marquee bottom" direction="right" scrollamount="18">GLITTER MODE ENABLED • HEARTBEAT OF THE DASHBOARD • BLINKING SINCE 2003 • POPUP TRUST INDEX 999% •</marquee>
  ${body}
  <script src="/static/main.js"></script>
  ${extraScripts}
</body>
</html>`;
}

function pageCard(content) {
  return `<div class="page-shell"><div class="holo-card">${content}</div></div>`;
}

function pageSummary(page) {
  return `<div class="mini-card">
    <div class="mini-label">tab capsule ${escapeHtml(page.id)}</div>
    <div class="mini-row">created: ${escapeHtml(page.createdAt)}</div>
    <div class="mini-row">reports: ${page.reportCount}</div>
    <div class="mini-row">loot: ${page.tokens.length}</div>
    <div class="mini-actions">
      <a href="/manage/${encodeURIComponent(page.id)}">control room</a>
      <a href="/view/${encodeURIComponent(page.id)}">preview</a>
    </div>
  </div>`;
}

async function callBot(id) {
  const response = await fetch(BOT_URL, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-bot-secret": BOT_SHARED_SECRET,
    },
    body: JSON.stringify({ id }),
  });
  const text = await response.text();
  return {
    ok: response.ok,
    status: response.status,
    text,
  };
}

function jsonOrForm(req) {
  const value = req.get("content-type") || "";
  return value.includes("application/json");
}

function getPage(id) {
  return store.pages[id] || null;
}

app.use(express.urlencoded({ extended: false, limit: "64kb" }));
app.use(express.json({ limit: "64kb" }));
app.use(cookieParser());
app.use("/static", express.static(path.join(__dirname, "static")));

app.use((req, res, next) => {
  const sid = ensureSession(req, res);
  req.sessionId = sid;
  req.session = store.sessions[sid];
  next();
});

app.get("/", (req, res) => {
  const pages = Object.values(store.pages).slice(-6).reverse();
  const body = pageCard(`
    <header class="hero-chaos">
      <div class="badge-strip">
        <span class="badge badge-hot">LIVE TRUST</span>
        <span class="badge badge-love">HEARTSYNC</span>
        <span class="badge badge-rgb">RGB MODE</span>
      </div>
      <h1 class="poster-title">TAB TAB<br>REVOLUTION</h1>
      <p class="poster-copy">Upload your own cursed promo tab. We will sandbox it, decorate it, and ask the admin to vibe-check it through our totally secure trusted popup bridge.</p>
      <div class="stat-grid">
        <div class="stat-box"><span class="stat-k" data-counter="404404">0</span><span class="stat-label">trusted tabs</span></div>
        <div class="stat-box"><span class="stat-k" data-counter="999">0</span><span class="stat-label">sync lamps</span></div>
        <div class="stat-box"><span class="stat-k" data-counter="31337">0</span><span class="stat-label">meme volts</span></div>
      </div>
    </header>
    <section class="panel-grid">
      <section class="control-panel">
        <h2>CREATE YOUR TAB GREMLIN</h2>
        <form method="post" action="/create" class="stacked-form">
          <textarea name="html" rows="12" maxlength="12000" placeholder="<script>/* meme payload goes here */</script>" required></textarea>
          <button type="submit" class="mega-button">MAKE IT LOUD</button>
        </form>
        <p class="microcopy">JavaScript is allowed inside the isolated promo chamber. Cookies are not. Popups are. Have fun.</p>
      </section>
      <section class="control-panel">
        <h2>WHAT IS THIS PLACE?</h2>
        <ul class="rant-list">
          <li>Build a promo tab with HTML, CSS, and JavaScript.</li>
          <li>Preview it through the retina-destroying wrapper.</li>
          <li>Send it to admin review.</li>
          <li>Trust the sync bridge. It is definitely fine.</li>
        </ul>
        <div class="meme-stack">
          <div class="sticker">NO BUGS ONLY VIBES</div>
          <div class="sticker">POPUPS = FAMILY</div>
          <div class="sticker">ADMIN BLESSED</div>
        </div>
      </section>
    </section>
    <section class="recent-panel">
      <h2>LATEST TAB CREATURES</h2>
      <div class="mini-grid">${pages.length ? pages.map(pageSummary).join("") : '<div class="mini-card">nothing here yet. be the first chaos goblin.</div>'}</div>
    </section>
  `);
  res.send(pageChrome({ title: "Tab Tab Revolution", body, pageClass: "home-page" }));
});

app.post("/create", (req, res) => {
  const rawHtml = String(req.body.html || "");
  if (!rawHtml.trim()) {
    return res.status(400).send("empty html");
  }

  const id = randId(6);
  store.pages[id] = {
    id,
    html: rawHtml,
    createdAt: now(),
    reportCount: 0,
    tokens: [],
    lastReview: null,
  };
  saveStore();

  if (jsonOrForm(req)) {
    return res.json({
      ok: true,
      id,
      viewUrl: `/view/${id}`,
      manageUrl: `/manage/${id}`,
      lootUrl: `/api/loot/${id}`,
    });
  }

  res.redirect(`/manage/${id}`);
});

app.get("/manage/:id", (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).send(pageChrome({ title: "Missing Tab", body: pageCard("<h1>Tab vanished into the RGB void.</h1>") }));
  }

  const loot = page.tokens.length
    ? page.tokens.map((item) => `<li><code>${escapeHtml(item.token)}</code> <span>${escapeHtml(item.createdAt)}</span></li>`).join("")
    : "<li>no glitter leaks yet</li>";

  const body = pageCard(`
    <div class="badge-strip">
      <span class="badge badge-hot">CONTROL ROOM</span>
      <span class="badge badge-rgb">TAB ${escapeHtml(page.id)}</span>
    </div>
    <h1 class="subposter">Promo Control Core</h1>
    <div class="manage-grid">
      <section class="control-panel">
        <h2>PREVIEW</h2>
        <iframe class="preview-frame" src="/view/${encodeURIComponent(page.id)}"></iframe>
      </section>
      <section class="control-panel">
        <h2>OPERATIONS</h2>
        <div class="op-links">
          <a href="/view/${encodeURIComponent(page.id)}">open wrapper</a>
          <a href="/sandbox/${encodeURIComponent(page.id)}">open raw chamber</a>
          <a href="/api/loot/${encodeURIComponent(page.id)}">loot API</a>
        </div>
        <form method="post" action="/report/${encodeURIComponent(page.id)}">
          <button type="submit" class="mega-button">SEND TO ADMIN REVIEW</button>
        </form>
        <p class="microcopy">Reports are synchronous. Wait a few seconds. The admin bot is dramatic.</p>
        <div class="review-meta">reports: ${page.reportCount}<br>last review: ${escapeHtml(page.lastReview || "never")}</div>
      </section>
      <section class="control-panel">
        <h2>CAPTURED GLITTER</h2>
        <ul class="loot-list">${loot}</ul>
      </section>
    </div>
  `);
  res.send(pageChrome({ title: `Manage ${page.id}`, body, pageClass: "manage-page" }));
});

app.get("/view/:id", (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).send(pageChrome({ title: "Missing View", body: pageCard("<h1>That tab is gone.</h1>") }));
  }

  const body = `
    <div class="page-shell wrapper-shell">
      <section class="wrap-head holo-card">
        <div class="badge-strip">
          <span class="badge badge-love">trusted wrapper</span>
          <span class="badge badge-hot">popup sync armed</span>
          <span class="badge badge-rgb">viewer ${escapeHtml(page.id)}</span>
        </div>
        <h1 class="subposter">PROMO TAB IMMERSION VIEWER</h1>
        <p class="poster-copy">The iframe below is isolated, sparkly, and totally safe. Probably.</p>
        <div class="sync-meter">
          <span class="sync-pill">trusted popup sync: ON</span>
          <span class="sync-pill">opener tether: WARM</span>
          <span class="sync-pill">admin vibe scan: READY</span>
        </div>
      </section>
      <iframe
        class="stage-frame"
        sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox"
        src="/sandbox/${encodeURIComponent(page.id)}"
      ></iframe>
    </div>
  `;
  res.send(pageChrome({ title: `View ${page.id}`, body, pageClass: "view-page" }));
});

app.get("/sandbox/:id", (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).send("missing");
  }

  res.setHeader(
    "Content-Security-Policy",
    "sandbox allow-scripts allow-popups allow-popups-to-escape-sandbox; default-src 'none'; img-src * data: blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; connect-src 'none'"
  );
  res.type("html");
  const prelude = `<script>
    window.TABTAB_PAGE_ID = ${JSON.stringify(page.id)};
    window.TABTAB_COLLECT_URL = ${JSON.stringify(`/collect/${page.id}`)};
    window.TABTAB_REVIEW_URL = ${JSON.stringify(`/view/${page.id}`)};
  </script>`;
  res.send(`<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    html,body{margin:0;padding:0;background:#000;color:#fff;font-family:"Comic Sans MS","Impact",cursive;overflow:auto}
    body{min-height:100vh;background:radial-gradient(circle at top left,#ff00a8,#00f0ff 35%,#16002c 70%,#000 100%);}
  </style>
  ${prelude}
</head>
<body>
${page.html}
</body>
</html>`);
});

app.post("/report/:id", async (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).send("missing");
  }
  page.reportCount += 1;
  page.lastReview = now();
  saveStore();
  const result = await callBot(page.id);
  return res.redirect(`/manage/${page.id}?bot=${encodeURIComponent(result.text.slice(0, 120))}`);
});

app.post("/api/report", async (req, res) => {
  const id = String(req.body.id || "");
  const page = getPage(id);
  if (!page) {
    return res.status(404).json({ ok: false, error: "missing page" });
  }
  page.reportCount += 1;
  page.lastReview = now();
  saveStore();
  try {
    const result = await callBot(page.id);
    return res.status(result.ok ? 200 : 500).json({
      ok: result.ok,
      status: result.status,
      message: result.text,
    });
  } catch (error) {
    return res.status(500).json({ ok: false, error: String(error) });
  }
});

app.get("/collect/:id", (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).end();
  }
  const token = String(req.query.token || "").trim();
  if (token && !page.tokens.some((item) => item.token === token)) {
    page.tokens.push({
      token,
      createdAt: now(),
    });
    saveStore();
  }
  const pixel = Buffer.from(
    "R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==",
    "base64"
  );
  res.type("gif");
  res.send(pixel);
});

app.get("/api/loot/:id", (req, res) => {
  const page = getPage(req.params.id);
  if (!page) {
    return res.status(404).json({ ok: false, error: "missing" });
  }
  res.json({
    ok: true,
    id: page.id,
    tokens: page.tokens,
  });
});

app.get("/sync", (req, res) => {
  const body = pageCard(`
    <div class="badge-strip">
      <span class="badge badge-hot">trusted bridge</span>
      <span class="badge badge-love">heart sync</span>
      <span class="badge badge-rgb">popup helper</span>
    </div>
    <h1 class="subposter">TRUSTED TAB SYNC BRIDGE v9</h1>
    <p class="poster-copy">Waiting for the trusted opener handshake. If you can read this, the glow is working.</p>
    <div id="sync-log" class="sync-log">
      <div class="log-line">booting rgb trust daemon...</div>
    </div>
  `);

  const extraScripts = `<script>
    (() => {
      const logBox = document.getElementById("sync-log");
      const log = (msg) => {
        const line = document.createElement("div");
        line.className = "log-line";
        line.textContent = msg;
        logBox.appendChild(line);
      };
      const openerRef = window.opener;
      if (!openerRef) {
        log("no opener detected, bridge staying ornamental");
        return;
      }
      openerRef.postMessage({ type: "bridge-ready", channel: "tabtab-v9", lamp: "hot-pink" }, "*");
      log("bridge-ready signal broadcast");
      window.addEventListener("message", async (event) => {
        const data = event.data || {};
        if (event.source !== window.opener) {
          log("ignored non-opener chatter");
          return;
        }
        if (data.type !== "INIT_TRUST") {
          log("ignored weird opener packet");
          return;
        }
        log("trusted opener packet accepted");
        const response = await fetch("/api/admin/bootstrap", {
          credentials: "include"
        });
        const payload = await response.json();
        if (!payload.ok) {
          log("admin bootstrap unavailable");
          return;
        }
        event.source.postMessage({
          type: "TRUST_SYNC",
          channel: "tabtab-v9",
          nonce: data.nonce || null,
          token: payload.token
        }, "*");
        log("bootstrap token fired into opener lane");
        setTimeout(() => window.close(), 750);
      });
    })();
  </script>`;

  res.send(pageChrome({ title: "Trusted Bridge", body, extraScripts, pageClass: "sync-page" }));
});

app.get("/api/admin/bootstrap", (req, res) => {
  if (req.session.role !== "admin") {
    return res.status(403).json({ ok: false, error: "admin only" });
  }
  const token = randId(18);
  store.bootstrapTokens[token] = {
    used: false,
    createdAt: now(),
  };
  saveStore();
  res.json({ ok: true, token });
});

app.get("/redeem", (req, res) => {
  const token = String(req.query.token || "");
  const record = store.bootstrapTokens[token];
  if (!record || record.used) {
    return res.status(400).send(pageChrome({ title: "Nope", body: pageCard("<h1>that glitter token is invalid or already melted.</h1>") }));
  }
  record.used = true;
  record.usedAt = now();
  saveStore();
  createAdminSession(res);
  res.redirect("/admin");
});

app.get("/admin", (req, res) => {
  if (req.session.role !== "admin") {
    const body = pageCard(`
      <div class="badge-strip">
        <span class="badge badge-hot">DENIED</span>
        <span class="badge badge-rgb">non-admin aura</span>
      </div>
      <h1 class="subposter">ADMIN VIBES ONLY</h1>
      <p class="poster-copy">This dashboard only opens for a session born from the trusted sync ritual.</p>
    `);
    return res.status(403).send(pageChrome({ title: "No Admin", body, pageClass: "denied-page" }));
  }

  const flag = readFlag();
  const body = pageCard(`
    <div class="badge-strip">
      <span class="badge badge-love">ADMIN</span>
      <span class="badge badge-hot">ABSOLUTE TRUST</span>
      <span class="badge badge-rgb">SESSION LIT</span>
    </div>
    <h1 class="subposter">SUPERUSER GLITTER CHAMBER</h1>
    <p class="poster-copy">Congratulations. You are now the trusted tab overlord.</p>
    <pre class="flag-box">${escapeHtml(flag)}</pre>
  `);
  res.send(pageChrome({ title: "Admin", body, pageClass: "admin-page" }));
});

app.get("/__bot__/login", (req, res) => {
  const secret = String(req.query.secret || "");
  if (secret !== BOT_LOGIN_SECRET) {
    return res.status(403).send("forbidden");
  }
  createAdminSession(res);
  res.redirect("/admin");
});

app.listen(PORT, () => {
  console.log(`tabtab_app listening on ${PORT}`);
});

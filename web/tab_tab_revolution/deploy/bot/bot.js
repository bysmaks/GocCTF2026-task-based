const http = require("http");
const { chromium } = require("playwright");

const APP_ORIGIN = process.env.APP_ORIGIN || "http://tabtab_app:3000";
const BOT_SHARED_SECRET = process.env.BOT_SHARED_SECRET || "bot-shared-secret";
const BOT_LOGIN_SECRET = process.env.BOT_LOGIN_SECRET || "bot-login-secret";
const VISIT_TIMEOUT_MS = Number(process.env.VISIT_TIMEOUT_MS || "7000");

let queue = Promise.resolve();

async function visit(id) {
  const browser = await chromium.launch({
    headless: true,
    args: [
      "--disable-popup-blocking",
      "--no-sandbox",
      "--disable-dev-shm-usage",
    ],
  });

  const context = await browser.newContext({
    viewport: { width: 1440, height: 1024 },
  });

  const page = await context.newPage();
  await page.goto(`${APP_ORIGIN}/__bot__/login?secret=${encodeURIComponent(BOT_LOGIN_SECRET)}`, {
    waitUntil: "networkidle",
  });
  await page.goto(`${APP_ORIGIN}/view/${encodeURIComponent(id)}`, {
    waitUntil: "domcontentloaded",
  });
  await page.waitForTimeout(VISIT_TIMEOUT_MS);
  await context.close();
  await browser.close();
}

function readJson(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"));
      } catch (error) {
        reject(error);
      }
    });
    req.on("error", reject);
  });
}

http
  .createServer(async (req, res) => {
    if (req.method !== "POST" || req.url !== "/visit") {
      res.writeHead(404);
      res.end("nope");
      return;
    }

    if (req.headers["x-bot-secret"] !== BOT_SHARED_SECRET) {
      res.writeHead(403);
      res.end("forbidden");
      return;
    }

    try {
      const payload = await readJson(req);
      const id = String(payload.id || "");
      if (!id) {
        res.writeHead(400);
        res.end("missing id");
        return;
      }
      queue = queue.then(() => visit(id));
      await queue;
      res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
      res.end(`visited ${id}`);
    } catch (error) {
      res.writeHead(500, { "content-type": "text/plain; charset=utf-8" });
      res.end(String(error));
    }
  })
  .listen(3001, () => {
    console.log("tabtab_bot listening on 3001");
  });

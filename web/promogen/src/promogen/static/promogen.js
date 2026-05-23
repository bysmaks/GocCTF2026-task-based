function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

async function loadCampaigns() {
  const resp = await fetch("/brandhub/api/public/campaigns");
  const data = await resp.json();
  const root = document.getElementById("campaigns");
  root.innerHTML = "";
  const list = document.createElement("div");
  list.className = "campaigns";
  for (const item of data.campaigns) {
    const card = document.createElement("div");
    card.className = "campaign";
    const assets = Object.entries(item.published_assets)
      .map(
        ([slot, url]) =>
          '<div class="asset-card">' +
          '<img class="asset-preview" src="' +
          escapeHtml(url) +
          '" alt="' +
          escapeHtml(slot) +
          '">' +
          '<div class="asset-body">' +
          "<strong>" +
          escapeHtml(slot === "hero" ? "Hero-баннер" : "Логотип") +
          "</strong>" +
          '<div class="meta">Публичный SVG</div>' +
          '<div class="asset-actions">' +
          '<a class="button button-light" href="' +
          escapeHtml(url) +
          '" target="_blank">Открыть</a>' +
          "</div></div></div>",
      )
      .join("");
    card.innerHTML =
      '<div class="campaign-top"><div><h3>' +
      escapeHtml(item.title) +
      "</h3>" +
      '<div class="meta">бренд: ' +
      escapeHtml(item.brand_slug) +
      " · slug: " +
      escapeHtml(item.slug) +
      '</div></div><div class="status">' +
      escapeHtml(item.status) +
      "</div></div>" +
      '<div><span class="tag">слоты: ' +
      escapeHtml(item.slots.join(", ")) +
      "</span>" +
      (item.has_review
        ? '<span class="tag">есть review-стейдж</span>'
        : '<span class="tag">только published</span>') +
      "</div>" +
      '<div class="asset-grid">' +
      assets +
      "</div>" +
      "";
    list.appendChild(card);
  }
  root.appendChild(list);
}

function toAbsoluteUrl(path) {
  return new URL(path, window.location.origin).toString();
}

document
  .getElementById("render-form")
  .addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const form = new FormData(ev.target);
    const payload = Object.fromEntries(form.entries());
    const resp = await fetch("api/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    const result = document.getElementById("result");
    if (!resp.ok) {
      result.className = "result-card";
      result.innerHTML =
        '<strong>Результат рендера</strong><p class="sub">' +
        escapeHtml(data.error || "не удалось собрать баннер") +
        "</p>";
      return;
    }
    const resultUrl = toAbsoluteUrl(data.result_path);
    const viewUrl = toAbsoluteUrl(data.view_path);
    result.className = "result-card";
    result.innerHTML =
      "<strong>Результат рендера</strong>" +
      '<p class="sub">Баннер успешно собран. Можно открыть готовый SVG или страницу предпросмотра.</p>' +
      '<div class="result-actions">' +
      '<a class="button button-dark" href="' +
      resultUrl +
      '" target="_blank">Открыть SVG</a>' +
      '<a class="button button-light" href="' +
      viewUrl +
      '" target="_blank">Страница просмотра</a>' +
      "</div>";
  });

document
  .getElementById("preview-form")
  .addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const form = new FormData(ev.target);
    const payload = Object.fromEntries(form.entries());
    const resp = await fetch("api/preview-asset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    const result = document.getElementById("preview-result");
    if (!resp.ok) {
      result.className = "result-card";
      result.innerHTML =
        '<strong>Результат preview</strong><p class="sub">' +
        escapeHtml(data.error || "не удалось проверить ресурс") +
        "</p>";
      return;
    }
    result.className = "result-card";
    result.innerHTML =
      "<strong>Результат preview</strong>" +
      '<p class="sub">Тип ответа: ' +
      escapeHtml(data.content_type) +
      "<br>Размер: " +
      escapeHtml(String(data.size)) +
      " байт<br>Похоже на SVG: " +
      (data.previewable ? "да" : "нет") +
      "</p>";
  });

loadCampaigns().catch(() => {
  document.getElementById("campaigns").textContent =
    "Не удалось загрузить кампании";
});

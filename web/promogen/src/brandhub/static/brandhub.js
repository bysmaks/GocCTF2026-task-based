function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

let selectedBrandSlug = "";

async function loadBrands() {
  const [brandsResp, campaignsResp] = await Promise.all([
    fetch("/brandhub/api/public/brands"),
    fetch("/brandhub/api/public/campaigns"),
  ]);
  const data = await brandsResp.json();
  const campaignsData = await campaignsResp.json();
  document.getElementById("brands-count").textContent = String(data.brands.length);
  document.getElementById("campaigns-count").textContent = String(campaignsData.campaigns.length);
  const root = document.getElementById("brands");
  root.innerHTML = "";
  const list = document.createElement("div");
  list.className = "brands";
  for (const brand of data.brands) {
    const item = document.createElement("div");
    item.className = "brand";
    item.innerHTML =
      '<button class="brand-button" type="button" data-slug="' +
      escapeHtml(brand.slug) +
      '">' +
      "<strong>" +
      escapeHtml(brand.title) +
      "</strong>" +
      '<div class="meta">' +
      escapeHtml(brand.slug) +
      "</div>" +
      '<div class="sub">' +
      escapeHtml(brand.description) +
      "</div>" +
      "</button>";
    list.appendChild(item);
  }
  root.appendChild(list);
  root.querySelectorAll("button[data-slug]").forEach((node) => {
    node.addEventListener("click", async (ev) => {
      ev.preventDefault();
      await loadBrandDetails(node.dataset.slug);
    });
  });
  if (data.brands.length) {
    await loadBrandDetails(data.brands[0].slug);
  }
}

async function loadBrandDetails(slug) {
  selectedBrandSlug = slug;
  const resp = await fetch("/brandhub/api/public/brands/" + slug);
  const brand = await resp.json();
  document.querySelectorAll(".brand-button").forEach((node) => {
    node.classList.toggle("is-active", node.dataset.slug === slug);
  });
  document.getElementById("details-title").textContent = brand.title;
  document.getElementById("details-subtitle").textContent = brand.description;
  const root = document.getElementById("details");
  root.innerHTML = "";
  const campaigns = document.createElement("div");
  campaigns.className = "campaigns";
  for (const item of brand.campaigns_detail) {
    const assetCards = Object.entries(item.published_assets)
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
          '<div class="meta">Публичный SVG-ассет</div>' +
          '<a href="' +
          escapeHtml(url) +
          '" target="_blank">Открыть SVG</a>' +
          "</div></div>",
      )
      .join("");
    const card = document.createElement("div");
    card.className = "campaign";
    card.innerHTML =
      '<div class="campaign-top"><div><h3>' +
      escapeHtml(item.title) +
      "</h3>" +
      '<div class="meta">slug: ' +
      escapeHtml(item.slug) +
      " · слоты: " +
      escapeHtml(item.slots.join(", ")) +
      '</div></div><div class="status">' +
      escapeHtml(item.status) +
      "</div></div>" +
      '<div><span class="tag">бренд: ' +
      escapeHtml(item.brand_slug) +
      "</span>" +
      (item.has_review ? '<span class="tag">есть review-стейдж</span>' : '<span class="tag">только published</span>') +
      "</div>" +
      '<div class="asset-grid">' +
      assetCards +
      "</div>" +
      '<div class="meta">Эти ассеты можно использовать как основу для витринного баннера в <a class="inline-link" href="/promogen/">ПромоГене</a>.</div>';
    campaigns.appendChild(card);
  }
  root.appendChild(campaigns);
}

loadBrands().catch(() => {
  document.getElementById("brands").textContent = "Не удалось загрузить бренды";
});

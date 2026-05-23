const state = {
  cart: JSON.parse(localStorage.getItem("overshop_cart") || "{}"),
  catalog: {},
  balance: null,
};

const itemsEl = document.getElementById("items");
const cartEl = document.getElementById("cart");
const statusEl = document.getElementById("status");
const buyResultEl = document.getElementById("buy-result");
const authResultEl = document.getElementById("auth-result");

function setStatus(text) {
  if (statusEl) statusEl.textContent = text;
}

function setResult(text) {
  if (buyResultEl) buyResultEl.textContent = text;
}

async function get(path) {
  const resp = await fetch(path);
  const data = await resp.json();
  return { ok: resp.ok, data };
}

async function post(path, payload) {
  const resp = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await resp.json();
  return { ok: resp.ok, data };
}

function addToCart(itemId) {
  state.cart[itemId] = (state.cart[itemId] || 0) + 1;
  localStorage.setItem("overshop_cart", JSON.stringify(state.cart));
  renderCart();
}

function saveCart() {
  localStorage.setItem("overshop_cart", JSON.stringify(state.cart));
}

function renderProducts(items) {
  if (!itemsEl) return;
  itemsEl.innerHTML = "";
  items.sort((a, b) => String(a.id).localeCompare(String(b.id)));
  state.catalog = Object.fromEntries(items.map((it) => [it.id, it]));

  items.forEach((item) => {
    const node = document.createElement("article");
    node.className = "product";
    node.innerHTML = `
      <img src="${item.image}" alt="${item.title}">
      <strong>${item.title}</strong>
      <div class="meta">${item.description}</div>
      <div class="meta">${item.id}</div>
      <div class="price-row">
        <span class="price">${item.price}</span>
        <button class="btn btn-ghost" data-add="${item.id}" type="button">Add</button>
      </div>
    `;
    itemsEl.appendChild(node);
  });

  itemsEl.querySelectorAll("button[data-add]").forEach((btn) => {
    btn.addEventListener("click", () => addToCart(btn.dataset.add));
  });
}

function renderCart() {
  if (!cartEl) return;
  const entries = Object.entries(state.cart).filter(([, qty]) => qty > 0);
  if (!entries.length) {
    cartEl.textContent = "Cart is empty";
    return;
  }

  cartEl.innerHTML = "";
  for (const [id, qty] of entries) {
    const item = state.catalog[id];
    const row = document.createElement("div");
    row.className = "cart-row";
    row.innerHTML = `
      <div>
        <strong>${item ? item.title : id}</strong>
        <div class="meta">qty ${qty}</div>
      </div>
      <div class="qty-controls">
        <button class="qty-btn" data-dec="${id}" type="button">-</button>
        <button class="qty-btn" data-inc="${id}" type="button">+</button>
      </div>
    `;
    cartEl.appendChild(row);
  }

  cartEl.querySelectorAll("button[data-inc]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.inc;
      state.cart[id] = (state.cart[id] || 0) + 1;
      saveCart();
      renderCart();
    });
  });

  cartEl.querySelectorAll("button[data-dec]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.dec;
      state.cart[id] = Math.max(0, (state.cart[id] || 0) - 1);
      if (state.cart[id] === 0) delete state.cart[id];
      saveCart();
      renderCart();
    });
  });
}

async function checkout() {
  const entries = Object.entries(state.cart).filter(([, qty]) => qty > 0);
  if (!entries.length) {
    setResult("Cart is empty");
    return;
  }

  let last = null;
  for (const [itemId, qty] of entries) {
    const { ok, data } = await post("/buy", { item_id: itemId, qty });
    if (!ok) {
      setResult(`${itemId}: ${data.error || "purchase failed"}`);
      if (data.error === "login required") setStatus("Login required");
      return;
    }
    last = data;
  }

  state.cart = {};
  saveCart();
  renderCart();
  state.balance = last.new_balance;
  setStatus(`Session active · balance ${state.balance}`);
  if (last.flag) {
    setResult(`Checkout complete. FLAG: ${last.flag}`);
  } else {
    setResult(`Checkout complete. Balance ${last.new_balance}`);
  }
}

async function loadProducts() {
  const { ok, data } = await get("/items");
  if (!ok) {
    if (itemsEl) itemsEl.textContent = data.error || "failed to load items";
    return;
  }
  renderProducts(data.items || []);
}

const refreshBtn = document.getElementById("refresh-btn");
if (refreshBtn) {
  refreshBtn.addEventListener("click", loadProducts);
}

const cartClearBtn = document.getElementById("cart-clear");
if (cartClearBtn) {
  cartClearBtn.addEventListener("click", () => {
    state.cart = {};
    saveCart();
    renderCart();
  });
}

const cartCheckoutBtn = document.getElementById("cart-checkout");
if (cartCheckoutBtn) {
  cartCheckoutBtn.addEventListener("click", checkout);
}

const loginBtn = document.getElementById("login-btn");
if (loginBtn) {
  loginBtn.addEventListener("click", async () => {
    const form = document.getElementById("auth-form");
    const fd = new FormData(form);
    const { ok, data } = await post("/login", {
      username: fd.get("username"),
      password: fd.get("password"),
    });
    if (!ok) {
      authResultEl.textContent = data.error || "login failed";
      return;
    }
    authResultEl.textContent = "Logged in";
    window.location.href = "/shop";
  });
}

const registerBtn = document.getElementById("register-btn");
if (registerBtn) {
  registerBtn.addEventListener("click", async () => {
    const form = document.getElementById("auth-form");
    const fd = new FormData(form);
    const { ok, data } = await post("/register", {
      username: fd.get("username"),
      password: fd.get("password"),
    });
    if (!ok) {
      authResultEl.textContent = data.error || "register failed";
      return;
    }
    authResultEl.textContent = "Registered";
    window.location.href = "/shop";
  });
}

if (itemsEl) {
  loadProducts();
}

if (cartEl) {
  renderCart();
  if (!Object.keys(state.catalog).length) {
    loadProducts();
  }
}

async function loadProfile() {
  const userEl = document.getElementById("profile-user");
  const balEl = document.getElementById("profile-balance");
  if (!userEl || !balEl) return;
  const { ok, data } = await get("/me");
  if (!ok) {
    userEl.textContent = data.error || "not logged in";
    balEl.textContent = "-";
    return;
  }
  userEl.textContent = data.user;
  balEl.textContent = String(data.balance);
}

loadProfile();

/**
 * cart.js — Ultra Premium Cart for NCIT Canteen
 * Features: quantity controls, running total, toast notifications,
 *           sticky bar reveal, scroll-spy category tabs, section reveal
 */
(function () {
  "use strict";

  const cart = {};

  // DOM refs
  const bar        = document.getElementById("sticky-bar");
  const totalEl    = document.getElementById("total-display");   // .total-amount span
  const countEl    = document.getElementById("items-count");
  const cartInput  = document.getElementById("cart-data");
  const placeBtn   = document.getElementById("btn-place-order");
  const toast      = document.getElementById("toast");

  // ----- TOAST -----
  let toastTimer;
  function showToast(msg) {
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 1900);
  }

  // ----- PRICE -----
  function getPrice(id) {
    const el = document.querySelector('.item-card[data-item-id="' + id + '"]');
    return el ? parseInt(el.dataset.price, 10) : 0;
  }

  // ----- UPDATE TOTALS -----
  function updateUI() {
    let total = 0, count = 0;
    for (const [id, qty] of Object.entries(cart)) {
      if (qty > 0) { total += getPrice(id) * qty; count += qty; }
    }

    // total-amount span (new markup) or legacy id
    if (totalEl)  totalEl.textContent  = total.toLocaleString();
    if (countEl)  countEl.textContent  = count + " item" + (count !== 1 ? "s" : "");
    if (placeBtn) placeBtn.disabled    = total === 0;
    if (bar)      bar.classList.toggle("hidden", total === 0);

    // Update hidden cart JSON
    const filtered = {};
    for (const [id, qty] of Object.entries(cart)) {
      if (qty > 0) filtered[id] = qty;
    }
    if (cartInput) cartInput.value = JSON.stringify(filtered);
  }

  // ----- SET QTY -----
  function setQty(id, qty) {
    if (qty < 0) qty = 0;
    const prev = cart[id] || 0;
    cart[id] = qty;

    const qtyEl  = document.getElementById("qty-" + id);
    if (qtyEl)   qtyEl.textContent = qty;

    const bubble = document.getElementById("bubble-" + id);
    if (bubble)  bubble.textContent = qty;

    const card = document.querySelector('.item-card[data-item-id="' + id + '"]');
    if (card)    card.classList.toggle("in-cart", qty > 0);

    if (qty > prev) {
      const name = card ? card.querySelector(".item-name").textContent.trim() : "";
      showToast("✅ Added: " + name);
    } else if (qty < prev && qty === 0) {
      const name = card ? card.querySelector(".item-name").textContent.trim() : "";
      showToast("🗑️ Removed: " + name);
    }

    updateUI();
  }

  // ----- CLICK HANDLER -----
  function onClick(e) {
    const btn = e.target.closest(".btn-qty");
    if (!btn) return;
    const id  = btn.dataset.id;
    const cur = cart[id] || 0;
    if (btn.classList.contains("btn-plus"))  setQty(id, cur + 1);
    if (btn.classList.contains("btn-minus")) setQty(id, Math.max(0, cur - 1));
  }

  // ----- CATEGORY TABS -----
  window.scrollToCategory = function (id, btn) {
    const target = document.getElementById(id);
    if (!target) return;
    const headerH = parseInt(getComputedStyle(document.documentElement)
                      .getPropertyValue('--header-h')) || 64;
    const tabsH   = parseInt(getComputedStyle(document.documentElement)
                      .getPropertyValue('--tabs-h')) || 52;
    const offset  = headerH + tabsH + 8;
    const top     = target.getBoundingClientRect().top + window.scrollY - offset;
    window.scrollTo({ top, behavior: "smooth" });
    document.querySelectorAll(".cat-tab").forEach(t => t.classList.remove("active"));
    btn.classList.add("active");
  };

  // Scroll-spy
  function setupScrollSpy() {
    const sections = document.querySelectorAll(".category-section");
    const tabs     = document.querySelectorAll(".cat-tab");
    if (!sections.length) return;

    const obs = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        const id = entry.target.id;
        tabs.forEach(t => t.classList.toggle("active", t.dataset.target === id));
        const activeTab = document.querySelector('.cat-tab[data-target="' + id + '"]');
        if (activeTab) activeTab.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
      });
    }, { rootMargin: "-56px 0px -60% 0px", threshold: 0 });

    sections.forEach(s => obs.observe(s));
  }

  // Section reveal on scroll
  function setupReveal() {
    const sections = document.querySelectorAll(".category-section");
    const obs = new IntersectionObserver(entries => {
      entries.forEach(e => { if (e.isIntersecting) e.target.classList.add("visible"); });
    }, { threshold: 0.06 });
    sections.forEach(s => obs.observe(s));
    if (sections[0]) sections[0].classList.add("visible");
  }

  // ----- INIT -----
  document.addEventListener("DOMContentLoaded", function () {
    document.addEventListener("click", onClick);
    setupScrollSpy();
    setupReveal();
    updateUI();
  });

})();

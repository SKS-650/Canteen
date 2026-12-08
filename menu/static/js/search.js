/**
 * search.js — NCIT Canteen Ultra-Premium Search
 *
 * Features:
 *  • Live fuzzy search across all menu items
 *  • Animated dropdown with thumbnail, category, price, add-to-cart
 *  • Highlighted match in item name
 *  • Inline menu filtering (hides non-matching cards + empty sections)
 *  • Keyboard navigation (↑ ↓ Enter Escape)
 *  • Click-outside to close
 *  • No dependencies — pure vanilla JS
 */
(function () {
  "use strict";

  /* ─────────────────────────────────────────────
     1.  Gather all item data from the DOM
  ───────────────────────────────────────────── */
  const STATIC_ROOT = (function () {
    // Pull the static root from any existing image src, or fall back
    const img = document.querySelector(".item-img");
    if (img) {
      const src = img.getAttribute("src");
      const idx = src.indexOf("/images/menu/");
      if (idx !== -1) return src.slice(0, idx);
    }
    return "/static";
  })();

  function buildIndex() {
    const items = [];
    document.querySelectorAll(".item-card").forEach(function (card) {
      if (card.classList.contains("unavailable")) return; // skip sold-out
      const id       = card.dataset.itemId;
      const nameEn   = card.dataset.nameEn   || card.querySelector(".item-name").textContent.trim();
      const nameNp   = card.dataset.nameNp   || "";
      const price    = card.dataset.price    || "";
      const image    = card.dataset.image    || "";
      const category = card.dataset.category || "";
      const section  = card.closest(".category-section");
      items.push({ id, nameEn, nameNp, price, image, category, card, section });
    });
    return items;
  }

  /* ─────────────────────────────────────────────
     2.  Scoring / matching
  ───────────────────────────────────────────── */
  function score(item, q) {
    const hay = (item.nameEn + " " + item.nameNp + " " + item.category).toLowerCase();
    const needle = q.toLowerCase().trim();
    if (!needle) return 0;
    if (hay.startsWith(needle))          return 100;
    if (item.nameEn.toLowerCase().startsWith(needle)) return 90;
    if (hay.includes(needle))            return 70;
    // partial token match
    const tokens = needle.split(/\s+/);
    const matched = tokens.filter(function (t) { return hay.includes(t); });
    if (matched.length === tokens.length) return 55;
    if (matched.length > 0)              return 30 * (matched.length / tokens.length);
    return 0;
  }

  /* ─────────────────────────────────────────────
     3.  Highlight matched text
  ───────────────────────────────────────────── */
  function highlight(text, q) {
    if (!q) return escHtml(text);
    const re = new RegExp("(" + escRe(q) + ")", "gi");
    return escHtml(text).replace(re, "<mark>$1</mark>");
  }
  function escHtml(s) {
    return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }
  function escRe(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  /* ─────────────────────────────────────────────
     4.  Category emoji map
  ───────────────────────────────────────────── */
  function catEmoji(cat) {
    const c = (cat || "").toLowerCase();
    if (c.includes("momo"))                      return "🥟";
    if (c.includes("rice"))                      return "🍚";
    if (c.includes("noodle")||c.includes("chow"))return "🍜";
    if (c.includes("burger"))                    return "🍔";
    if (c.includes("sandwich"))                  return "🥪";
    if (c.includes("pasta"))                     return "🍝";
    if (c.includes("biryani"))                   return "🍲";
    if (c.includes("tea")||c.includes("coffee")||c.includes("drink"))return "☕";
    if (c.includes("snack")||c.includes("samosa")||c.includes("chat"))return "🥨";
    if (c.includes("khana")||c.includes("meal")||c.includes("thali"))return "🍱";
    return "✨";
  }

  /* ─────────────────────────────────────────────
     5.  Item emoji for placeholder
  ───────────────────────────────────────────── */
  function itemEmoji(name) {
    const n = (name || "").toLowerCase();
    if (n.includes("momo"))    return "🥟";
    if (n.includes("rice"))    return "🍚";
    if (n.includes("noodle")||n.includes("chow"))return "🍜";
    if (n.includes("burger"))  return "🍔";
    if (n.includes("sandwich"))return "🥪";
    if (n.includes("pasta"))   return "🍝";
    if (n.includes("biryani")) return "🍲";
    if (n.includes("tea"))     return "🍵";
    if (n.includes("coffee"))  return "☕";
    if (n.includes("samosa"))  return "🥟";
    if (n.includes("pakoda"))  return "🍘";
    if (n.includes("egg"))     return "🥚";
    if (n.includes("chicken")) return "🍗";
    if (n.includes("mutton"))  return "🥩";
    if (n.includes("fish"))    return "🐟";
    if (n.includes("veg"))     return "🥗";
    return "🍽️";
  }

  /* ─────────────────────────────────────────────
     6.  Build dropdown HTML
  ───────────────────────────────────────────── */
  function buildDropdown(results, q) {
    if (results.length === 0) {
      return '<div class="sr-empty">'
        + '<div class="sr-empty-icon">🤷</div>'
        + '<div class="sr-empty-title">No results for &ldquo;' + escHtml(q) + '&rdquo;</div>'
        + '<div class="sr-empty-sub">Try: momo, biryani, coffee, burger, sandwich&hellip;</div>'
        + '</div>';
    }

    // Group by category
    const groups = {};
    results.forEach(function (item) {
      const cat = item.category || "Other";
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(item);
    });

    let html = '<div class="search-results-header">'
      + '<span class="sr-count"><strong>' + results.length + '</strong> result' + (results.length !== 1 ? 's' : '') + '</span>'
      + '<button class="sr-close" id="sr-close" aria-label="Close search results">✕</button>'
      + '</div>';

    Object.keys(groups).forEach(function (cat) {
      html += '<div class="sr-group-label">' + catEmoji(cat) + ' ' + escHtml(cat) + '</div>';
      groups[cat].forEach(function (item, idx) {
        const thumbHtml = item.image
          ? '<div class="sr-thumb"><img src="' + STATIC_ROOT + '/images/menu/' + escHtml(item.image) + '" alt="" loading="lazy"></div>'
          : '<div class="sr-thumb">' + itemEmoji(item.nameEn) + '</div>';

        html += '<button class="sr-item" role="option" data-item-id="' + item.id + '"'
          + ' style="animation-delay:' + (idx * 0.04) + 's">'
          + thumbHtml
          + '<div class="sr-text">'
          +   '<div class="sr-name">' + highlight(item.nameEn, q) + '</div>'
          +   '<div class="sr-cat">' + catEmoji(item.category) + ' ' + escHtml(item.category) + '</div>'
          + '</div>'
          + '<div class="sr-price">'
          +   '<span class="sr-label">NPR</span>'
          +   '<span>' + escHtml(item.price) + '</span>'
          + '</div>'
          + '<button class="sr-add-btn" data-add-id="' + item.id + '" aria-label="Add ' + escHtml(item.nameEn) + ' to cart">+</button>'
          + '</button>';
      });
    });

    return html;
  }

  /* ─────────────────────────────────────────────
     7.  Inline filter — hide/show cards + sections
  ───────────────────────────────────────────── */
  function filterInline(q) {
    const noResults = document.getElementById("search-no-results");
    let anyVisible = false;

    document.querySelectorAll(".category-section").forEach(function (section) {
      let sectionVisible = false;
      section.querySelectorAll(".item-card").forEach(function (card) {
        const nameEn = (card.dataset.nameEn || "").toLowerCase();
        const nameNp = (card.dataset.nameNp || "").toLowerCase();
        const cat    = (card.dataset.category || "").toLowerCase();
        const hay    = nameEn + " " + nameNp + " " + cat;
        const match  = !q || hay.includes(q.toLowerCase().trim());
        card.classList.toggle("search-hidden", !match);
        if (match) { sectionVisible = true; anyVisible = true; }
      });
      section.classList.toggle("search-collapsed", !sectionVisible);
    });

    if (noResults) noResults.classList.toggle("visible", q.length > 0 && !anyVisible);
  }

  /* ─────────────────────────────────────────────
     8.  Scroll to item in menu
  ───────────────────────────────────────────── */
  function scrollToItem(id) {
    const card = document.querySelector('.item-card[data-item-id="' + id + '"]');
    if (!card) return;
    const headerH = parseInt(getComputedStyle(document.documentElement).getPropertyValue("--header-h")) || 64;
    const tabsH   = parseInt(getComputedStyle(document.documentElement).getPropertyValue("--tabs-h"))   || 52;
    const searchH = 68; // approx search bar height
    const offset  = headerH + tabsH + searchH + 8;
    const top     = card.getBoundingClientRect().top + window.scrollY - offset;
    window.scrollTo({ top: top, behavior: "smooth" });
    // Flash the card
    card.style.transition = "box-shadow 0.1s";
    card.style.boxShadow  = "0 0 0 4px var(--coral), 0 12px 40px rgba(255,107,53,0.35)";
    setTimeout(function () { card.style.boxShadow = ""; }, 1500);
  }

  /* ─────────────────────────────────────────────
     9.  Wire it all up
  ───────────────────────────────────────────── */
  document.addEventListener("DOMContentLoaded", function () {
    const input    = document.getElementById("food-search");
    const dropdown = document.getElementById("search-dropdown");
    const clearBtn = document.getElementById("search-clear");
    const searchBox= document.getElementById("search-box");

    if (!input || !dropdown) return;

    const INDEX = buildIndex();
    let currentQ   = "";
    let activeIdx  = -1;
    let debounceTimer;

    /* Show / hide dropdown */
    function openDropdown() { dropdown.style.display = "block"; }
    function closeDropdown() {
      dropdown.style.display = "none";
      dropdown.innerHTML = "";
      activeIdx = -1;
    }

    /* Reset full menu (clear search) */
    function resetMenu() {
      currentQ = "";
      clearBtn.classList.remove("visible");
      closeDropdown();
      filterInline("");
    }

    /* Main search handler */
    function onInput() {
      const q = input.value.trim();
      currentQ = q;
      clearBtn.classList.toggle("visible", q.length > 0);

      if (q.length === 0) { resetMenu(); return; }
      if (q.length < 1)   { closeDropdown(); return; }

      // Score + sort
      const results = INDEX
        .map(function (item) { return { item: item, s: score(item, q) }; })
        .filter(function (r)  { return r.s > 0; })
        .sort(function (a, b) { return b.s - a.s; })
        .slice(0, 20)
        .map(function (r) { return r.item; });

      dropdown.innerHTML = buildDropdown(results, q);
      openDropdown();

      // Inline filter
      filterInline(q);

      // Bind close button
      const srClose = document.getElementById("sr-close");
      if (srClose) srClose.addEventListener("click", function (e) {
        e.stopPropagation();
        resetMenu();
        input.value = "";
        input.focus();
      });

      // Bind sr-item clicks (scroll) and add-btn clicks
      dropdown.querySelectorAll(".sr-item").forEach(function (row) {
        row.addEventListener("click", function (e) {
          // Don't double-fire if add button was the target
          if (e.target.closest(".sr-add-btn")) return;
          const id = row.dataset.itemId;
          closeDropdown();
          scrollToItem(id);
        });
      });
      dropdown.querySelectorAll(".sr-add-btn").forEach(function (btn) {
        btn.addEventListener("click", function (e) {
          e.stopPropagation();
          const id = btn.dataset.addId;
          // Trigger the in-card "+" button
          const plusBtn = document.querySelector('.btn-plus[data-id="' + id + '"]');
          if (plusBtn) plusBtn.click();
          // Visual feedback on add button
          btn.textContent = "✓";
          btn.style.background = "var(--green)";
          btn.style.color = "#fff";
          btn.style.borderColor = "var(--green)";
          setTimeout(function () {
            btn.textContent = "+";
            btn.style.background = "";
            btn.style.color = "";
            btn.style.borderColor = "";
          }, 900);
        });
      });
    }

    /* Keyboard navigation */
    function getRows() { return Array.from(dropdown.querySelectorAll(".sr-item")); }

    function moveFocus(dir) {
      const rows = getRows();
      if (!rows.length) return;
      activeIdx = Math.max(0, Math.min(rows.length - 1, activeIdx + dir));
      rows[activeIdx].focus();
    }

    input.addEventListener("keydown", function (e) {
      if (!dropdown.style.display || dropdown.style.display === "none") return;
      if (e.key === "ArrowDown")  { e.preventDefault(); activeIdx = -1; moveFocus(1); }
      if (e.key === "ArrowUp")    { e.preventDefault(); moveFocus(-1); }
      if (e.key === "Escape")     { resetMenu(); input.value = ""; }
      if (e.key === "Enter") {
        const rows = getRows();
        if (activeIdx >= 0 && rows[activeIdx]) rows[activeIdx].click();
      }
    });

    dropdown.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); moveFocus(1); }
      if (e.key === "ArrowUp")   {
        e.preventDefault();
        if (activeIdx <= 0) { input.focus(); activeIdx = -1; }
        else moveFocus(-1);
      }
      if (e.key === "Escape") { resetMenu(); input.value = ""; input.focus(); }
    });

    /* Debounced input */
    input.addEventListener("input", function () {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(onInput, 180);
    });

    /* Clear button */
    clearBtn.addEventListener("click", function () {
      input.value = "";
      resetMenu();
      input.focus();
    });

    /* Click outside → close dropdown (keep inline filter) */
    document.addEventListener("click", function (e) {
      if (!searchBox.contains(e.target)) {
        closeDropdown();
      }
    });

    /* Focus input → reopen if has query */
    input.addEventListener("focus", function () {
      if (currentQ.length > 0 && !dropdown.innerHTML) {
        onInput();
      }
    });
  });

})();

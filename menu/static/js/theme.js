/**
 * theme.js — NCIT Canteen
 * Three-way theme: system | light | dark
 * Applies data-theme on <html>, persists in localStorage.
 * Runs BEFORE paint (no flash) when loaded in <head>.
 */
(function () {
  "use strict";

  const KEY    = "ncit-theme";   // localStorage key
  const MODES  = ["system", "light", "dark"];

  /* ── Resolve the actual visual theme ── */
  function resolveTheme(pref) {
    if (pref === "dark")  return "dark";
    if (pref === "light") return "light";
    // "system" or anything else → follow OS
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark" : "light";
  }

  /* ── Apply to <html> ── */
  function applyTheme(pref) {
    const actual = resolveTheme(pref);
    document.documentElement.setAttribute("data-theme", actual);
    document.documentElement.setAttribute("data-theme-pref", pref || "system");
  }

  /* ── Read saved preference ── */
  function getSaved() {
    try { return localStorage.getItem(KEY) || "system"; } catch (_) { return "system"; }
  }

  /* ── Save preference ── */
  function save(pref) {
    try { localStorage.setItem(KEY, pref); } catch (_) {}
  }

  /* ── Set preference (called by UI) ── */
  window.__setTheme = function (pref) {
    if (!MODES.includes(pref)) pref = "system";
    save(pref);
    applyTheme(pref);
    syncButtons(pref);
  };

  /* ── Sync button active state ── */
  function syncButtons(pref) {
    document.querySelectorAll("[data-theme-btn]").forEach(function (btn) {
      const active = btn.dataset.themeBtn === pref;
      btn.classList.toggle("theme-btn--active", active);
      btn.setAttribute("aria-pressed", active);
    });
  }

  /* ── Init on DOMContentLoaded (sync button UI) ── */
  document.addEventListener("DOMContentLoaded", function () {
    const pref = getSaved();
    syncButtons(pref);

    // Also respond to OS changes when user chose "system"
    window.matchMedia("(prefers-color-scheme: dark)")
      .addEventListener("change", function () {
        if (getSaved() === "system") applyTheme("system");
      });
  });

  /* ── Run immediately (before paint) ── */
  applyTheme(getSaved());
})();

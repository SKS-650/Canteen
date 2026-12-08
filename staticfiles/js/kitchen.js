/**
 * kitchen.js — Premium SSE kitchen display
 * Real-time new orders, animated cards, auto-reconnect
 */
(function () {
  "use strict";

  const board    = document.getElementById("kitchen-board");
  const dot      = document.getElementById("live-dot");
  const liveText = document.getElementById("live-text");

  function setLive(on) {
    if (dot)      dot.className      = "live-dot" + (on ? " on" : "");
    if (liveText) liveText.textContent = on ? "Live" : "Reconnecting\u2026";
  }

  function csrf() {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function statusLabel(status) {
    if (status === "PENDING")     return '<span class="status-badge pending">Pending</span>';
    if (status === "IN_PROGRESS") return '<span class="status-badge in_progress">In Progress</span>';
    return "";
  }

  function actionBtn(orderId, status) {
    const tok = csrf();
    const url = "/order/" + orderId + "/status/";
    if (status === "PENDING") {
      return '<form method="post" action="' + url + '">'
        + '<input type="hidden" name="csrfmiddlewaretoken" value="' + tok + '">'
        + '<input type="hidden" name="action" value="start">'
        + '<button type="submit" class="btn-status btn-start">&#9654; Start</button>'
        + '</form>';
    }
    if (status === "IN_PROGRESS") {
      return '<form method="post" action="' + url + '">'
        + '<input type="hidden" name="csrfmiddlewaretoken" value="' + tok + '">'
        + '<input type="hidden" name="action" value="complete">'
        + '<button type="submit" class="btn-status btn-complete">&#10003; Complete</button>'
        + '</form>';
    }
    return "";
  }

  function buildCard(order) {
    const cls = order.status.toLowerCase();
    const rows = order.items.map(function (it) {
      return '<div class="card-item-row">'
        + '<span><span class="item-qty">' + it.quantity + '</span>' + it.name + '</span>'
        + '<span class="item-price">NPR ' + (it.quantity * it.unit_price) + '</span>'
        + '</div>';
    }).join("");

    return '<div class="order-card ' + cls + '" id="order-' + order.order_id + '">'
      + '<div class="card-header">'
      +   '<div>'
      +     '<div class="table-num">Table ' + order.table_number + '</div>'
      +     '<div class="order-id">#' + order.order_id + '</div>'
      +     statusLabel(order.status)
      +   '</div>'
      +   '<div class="order-time">' + order.created_at + '</div>'
      + '</div>'
      + '<div class="card-items">' + rows + '</div>'
      + '<div class="card-footer">' + actionBtn(order.order_id, order.status) + '</div>'
      + '</div>';
  }

  function onMessage(e) {
    let data;
    try { data = JSON.parse(e.data); } catch (_) { return; }

    if (data.type === "connected") { setLive(true); return; }

    if (data.type === "new_order") {
      const empty = document.getElementById("empty-msg");
      if (empty) empty.remove();

      if (document.getElementById("order-" + data.order_id)) return;

      const wrap = document.createElement("div");
      wrap.innerHTML = buildCard(data);
      const card = wrap.firstElementChild;
      board.prepend(card);

      // Flash highlight
      card.style.boxShadow = "0 0 0 3px #f9a825";
      setTimeout(function () { card.style.boxShadow = ""; }, 2500);
    }
  }

  function connect() {
    setLive(false);
    const es = new EventSource("/kitchen/stream/");
    es.addEventListener("message", onMessage);
    es.addEventListener("open",    function () { setLive(true); });
    es.addEventListener("error",   function () {
      setLive(false);
      es.close();
      setTimeout(connect, 3000);
    });
  }

  document.addEventListener("DOMContentLoaded", connect);
})();

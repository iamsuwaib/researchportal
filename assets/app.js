(function () {
  "use strict";
  var DAY = 86400000;
  function today() { var d = new Date(); return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()); }

  // Keep every deadline clock correct even if the site was built days ago.
  document.querySelectorAll(".clock[data-deadline]").forEach(function (c) {
    var iso = c.getAttribute("data-deadline");
    if (!iso) return;
    var p = iso.split("-"), dl = Date.UTC(+p[0], +p[1] - 1, +p[2]);
    var d = Math.round((dl - today()) / DAY);
    var days = c.querySelector(".days"), bar = c.querySelector(".bar i");
    c.classList.remove("soon", "near", "closed");
    if (d < 0) { days.innerHTML = "<strong>Closed</strong>"; c.classList.add("closed"); }
    else if (d === 0) { days.innerHTML = "<strong>Today</strong> last day"; c.classList.add("soon"); }
    else { days.innerHTML = "<strong>" + d + "</strong> " + (d === 1 ? "day" : "days") + " left"; if (d <= 7) c.classList.add("soon"); else if (d <= 14) c.classList.add("near"); }
    if (bar) bar.style.width = Math.max(0, Math.min(100, Math.round(d / 60 * 100))) + "%";
  });

  window.rpHeroSearch = function (form) {
    var q = form.q.value.trim(), box = document.getElementById("q");
    if (box) { box.value = q; box.dispatchEvent(new Event("input")); document.getElementById("board").scrollIntoView(); return false; }
    return true;
  };

  var form = document.getElementById("filter-form");
  if (form) {
    var list = document.getElementById("jobs");
    var jobs = Array.prototype.slice.call(list.querySelectorAll(".job"));
    var count = document.getElementById("count");
    var empty = document.querySelector(".empty");
    var board = document.querySelector(".board");
    var STEP = 20, limit = STEP, more = document.getElementById("more");
    more.addEventListener("click", function () { limit += STEP; apply(false); });
    var lockType = board.getAttribute("data-lock-type"), lockRegion = board.getAttribute("data-lock-region");

    function checked(name) {
      return Array.prototype.map.call(form.querySelectorAll('input[name="' + name + '"]:checked'), function (i) { return i.value; });
    }
    function apply(push) {
      var q = form.q.value.trim().toLowerCase(), words = q ? q.split(/\s+/) : [];
      var types = checked("type"), regions = checked("region"), fields = checked("field");
      var soon = form.soon.checked, sort = form.sort.value, t = today(), shown = 0;
      if (push) limit = STEP;
      jobs.forEach(function (j) {
        var dl = j.dataset.deadline, days = null;
        if (dl) { var p = dl.split("-"); days = Math.round((Date.UTC(+p[0], +p[1] - 1, +p[2]) - t) / DAY); }
        var ok = (days === null || days >= 0) &&
          (!lockType || j.dataset.type === lockType) && (!lockRegion || j.dataset.region === lockRegion) &&
          (!types.length || types.indexOf(j.dataset.type) > -1) &&
          (!regions.length || regions.indexOf(j.dataset.region) > -1) &&
          (!fields.length || fields.indexOf(j.dataset.field) > -1) &&
          (!soon || (days !== null && days <= 14)) &&
          words.every(function (w) { return j.dataset.text.indexOf(w) > -1; });
        j._ok = ok; if (ok) shown++;
      });
      jobs.sort(function (a, b) {
        if (a.dataset.featured !== b.dataset.featured) return b.dataset.featured.localeCompare(a.dataset.featured);
        if (sort === "new") return (b.dataset.posted || "").localeCompare(a.dataset.posted || "");
        return (a.dataset.deadline || "9999").localeCompare(b.dataset.deadline || "9999");
      }).forEach(function (j) { list.appendChild(j); });
      var n = 0;
      jobs.forEach(function (j) { j.hidden = !(j._ok && ++n <= limit); });
      var left = shown - Math.min(shown, limit);
      more.hidden = left <= 0;
      more.textContent = "Show " + Math.min(STEP, left) + " more (" + left + " left)";
      count.textContent = shown;
      empty.hidden = shown > 0;
      if (push) {
        var params = new URLSearchParams();
        if (q) params.set("q", q);
        if (soon) params.set("soon", "1");
        ["type", "region", "field"].forEach(function (n) { checked(n).forEach(function (v) { params.append(n, v); }); });
        if (sort !== "deadline") params.set("sort", sort);
        var s = params.toString();
        history.replaceState(null, "", location.pathname + (s ? "?" + s : "") + location.hash);
      }
    }
    // restore state from the address bar
    var params = new URLSearchParams(location.search);
    if (params.get("q")) form.q.value = params.get("q");
    if (params.get("soon")) form.soon.checked = true;
    if (params.get("sort")) form.sort.value = params.get("sort");
    ["type", "region", "field"].forEach(function (n) {
      params.getAll(n).forEach(function (v) {
        var box = form.querySelector('input[name="' + n + '"][value="' + CSS.escape(v) + '"]');
        if (box) box.checked = true;
      });
    });
    form.addEventListener("input", function () { apply(true); });
    form.addEventListener("change", function () { apply(true); });
    form.addEventListener("reset", function () { setTimeout(function () { apply(true); }, 0); });
    apply(false);
  }

  // Cookie consent: Reject all / Essential only / Accept all. Ads load only after "Accept all".
  var ck = document.getElementById("cookie"), KEY = "rs-consent";
  function getConsent() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function loadAds() {
    var m = document.querySelector('meta[name="rs-ads"]');
    if (!m || document.getElementById("rs-ads-js")) return;
    var sc = document.createElement("script");
    sc.id = "rs-ads-js"; sc.async = true; sc.crossOrigin = "anonymous";
    sc.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + encodeURIComponent(m.content);
    document.head.appendChild(sc);
  }
  if (ck) {
    var c = getConsent();
    if (!c) ck.hidden = false; else if (c === "all") loadAds();
    ck.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-consent]"); if (!b) return;
      var v = b.getAttribute("data-consent");
      try { localStorage.setItem(KEY, v); } catch (e) {}
      ck.hidden = true;
      if (v === "all") loadAds(); else if (document.getElementById("rs-ads-js")) location.reload();
    });
    ["cookie-settings", "cookie-settings-2"].forEach(function (id) {
      var cs = document.getElementById(id);
      if (cs) cs.addEventListener("click", function (ev) { ev.preventDefault(); ck.hidden = false; });
    });
  }

  // Services page: preselect a service / position
  var sel = document.getElementById("svc-select");
  if (sel) {
    var pos = new URLSearchParams(location.search).get("position");
    if (pos) document.getElementById("pos-input").value = location.origin + location.pathname.replace(/services(\.html)?$/, "") + "positions/" + pos;
    document.querySelectorAll("[data-service]").forEach(function (a) {
      a.addEventListener("click", function () {
        var name = a.closest(".svc").querySelector("h2").textContent;
        Array.prototype.forEach.call(sel.options, function (o) { if (o.value === name) sel.value = name; });
      });
    });
  }
})();

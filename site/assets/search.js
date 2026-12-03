/* Offline search over docs/search-index.json.
   No network calls, no dependencies, ~2 KB. */
(function () {
  "use strict";

  var input = document.getElementById("q");
  var list = document.getElementById("results");
  var status = document.getElementById("search-status");
  if (!input || !list) return;

  var index = null;
  var loading = fetch("search-index.json")
    .then(function (r) { return r.json(); })
    .then(function (data) { index = data; return data; })
    .catch(function () {
      if (status) status.textContent = "Search index could not be loaded. Serve the site over HTTP.";
      return [];
    });

  var params = new URLSearchParams(window.location.search);
  var initial = params.get("q") || "";
  if (initial) input.value = initial;

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function snippet(text, terms) {
    var lower = text.toLowerCase();
    var pos = -1;
    for (var i = 0; i < terms.length; i++) {
      var p = lower.indexOf(terms[i]);
      if (p >= 0 && (pos < 0 || p < pos)) pos = p;
    }
    if (pos < 0) return escapeHtml(text.slice(0, 160)) + "…";
    var start = Math.max(0, pos - 60);
    var end = Math.min(text.length, pos + 140);
    var out = (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
    return escapeHtml(out);
  }

  function run() {
    var query = input.value.trim().toLowerCase();
    if (!index) return;
    list.textContent = "";
    if (query.length < 2) {
      if (status) status.textContent = "Type at least two characters.";
      return;
    }
    var terms = query.split(/\s+/).filter(Boolean);
    var hits = [];
    index.forEach(function (entry) {
      var hay = (entry.t + " " + entry.s + " " + entry.x).toLowerCase();
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var count = hay.split(terms[i]).length - 1;
        if (count === 0) return;
        score += count + (entry.t.toLowerCase().indexOf(terms[i]) >= 0 ? 25 : 0);
      }
      hits.push({ entry: entry, score: score });
    });
    hits.sort(function (a, b) { return b.score - a.score; });
    var top = hits.slice(0, 20);
    top.forEach(function (hit) {
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = hit.entry.u;
      a.textContent = hit.entry.t;
      var p = document.createElement("p");
      p.innerHTML = snippet(hit.entry.x, terms);
      var meta = document.createElement("p");
      meta.className = "muted small";
      meta.textContent = hit.entry.s;
      li.appendChild(a);
      li.appendChild(p);
      li.appendChild(meta);
      list.appendChild(li);
    });
    if (status) {
      status.textContent = top.length
        ? top.length + " result" + (top.length === 1 ? "" : "s") + " for “" + query + "”"
        : "No result. Try a shorter or different term.";
    }
  }

  var timer = null;
  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(run, 120);
  });
  input.form.addEventListener("submit", function (e) {
    e.preventDefault();
    run();
  });

  loading.then(run);
})();

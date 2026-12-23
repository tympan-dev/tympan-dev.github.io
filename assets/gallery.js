// The gallery works without this. It adds tabs for a figure's files, copy buttons, Esc, and
// focus that stays in the opened figure and returns to its card.
(function () {
  var all = function (sel, at) { return Array.prototype.slice.call((at || document).querySelectorAll(sel)); };
  var behind = all(".top, .index, footer.end");
  var open = null, fromGrid = false;

  function sync() {
    var at = document.getElementById(location.hash.slice(1));
    var view = at && at.classList.contains("view") ? at : null;
    if (view === open) return;
    var was = open;
    open = view;
    behind.forEach(function (el) { el.inert = !!view; });
    if (view) {
      view.scrollTop = 0;
      view.querySelector("h2").focus({ preventScroll: true });
    } else {
      fromGrid = false;
      var card = was && document.querySelector("#c-" + was.id + " a");
      if (card) card.focus({ preventScroll: true });
    }
  }

  function close() {
    if (fromGrid) history.back();
    else location.replace("#c-" + open.id);
  }

  all(".card a").forEach(function (a) {
    a.addEventListener("click", function () { fromGrid = true; });
  });
  all(".view .close").forEach(function (a) {
    a.addEventListener("click", function (e) { e.preventDefault(); close(); });
  });
  addEventListener("keydown", function (e) {
    if (e.key === "Escape" && open) close();
  });

  all(".view .files").forEach(function (files) {
    var panels = all(".code", files);
    if (panels.length < 2) return;
    var list = document.createElement("div");
    list.className = "tabs";
    list.setAttribute("role", "tablist");
    list.setAttribute("aria-label", "Files");
    var tabs = panels.map(function (panel, i) {
      var name = panel.querySelector("header span").textContent;
      var tab = document.createElement("button");
      tab.type = "button";
      tab.id = files.closest(".view").id + "-tab-" + i;
      tab.textContent = name;
      tab.setAttribute("role", "tab");
      panel.id = tab.id + "-panel";
      tab.setAttribute("aria-controls", panel.id);
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", tab.id);
      tab.addEventListener("click", function () { pick(i); });
      list.appendChild(tab);
      return tab;
    });
    function pick(n) {
      tabs.forEach(function (tab, i) {
        tab.setAttribute("aria-selected", i === n);
        tab.tabIndex = i === n ? 0 : -1;
        panels[i].hidden = i !== n;
      });
    }
    list.addEventListener("keydown", function (e) {
      var i = tabs.indexOf(document.activeElement), n = tabs.length;
      var to = { ArrowRight: (i + 1) % n, ArrowLeft: (i + n - 1) % n, Home: 0, End: n - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      pick(to);
      tabs[to].focus();
    });
    files.classList.add("tabbed");
    files.insertBefore(list, files.firstChild);
    pick(0);
  });

  if (navigator.clipboard) all(".view .code").forEach(function (code) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "copy";
    button.textContent = "Copy";
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", function () {
      var pre = code.querySelector("pre");
      function say(word) {
        button.textContent = word;
        setTimeout(function () { button.textContent = "Copy"; }, 1600);
      }
      navigator.clipboard.writeText(pre.textContent + "\n").then(
        function () { say("Copied"); },
        function () { getSelection().selectAllChildren(pre); say("Selected"); });
    });
    code.querySelector("header").appendChild(button);
  });

  addEventListener("hashchange", sync);
  sync();
})();

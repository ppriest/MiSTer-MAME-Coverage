/* The Pinedra tab: the Pinedra Collection's titles and cores (data/pinedra.json, built by tools/pinedra.py from the
 * collection's own catalogue), plus every Atomiswave, NAOMI and System SP title from MAME that Pinedra does not support yet. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const base = (($('meta[name="image-base"]') || {}).content || "").replace(/\/+$/, "");
  let D = null, IMG = {}, rows = [], loading = false, sort = { k: "name", d: 1 }, view = "gallery", kind = "ingame";

  // arcade titles: MAME's snap (hash in the title's img.mame, same files as the Titles tab); the others: data/pinedra_images.json, by title id,
  // whose paths ("pinedra/<hash>.png") are below the same image base
  const imgUrl = (t, k) => {
    const m = t.img && t.img.mame, o = IMG[t.id], p = o && (o[k] || o.ingame || o.title);
    return !base ? "" : m ? (m[k] || m.ingame || m.title ? base + "/" + (m[k] || m.ingame || m.title) : "") : p ? base + "/" + p : "";
  };

  function build() {
    const cores = Object.fromEntries(D.cores.map(c => [c.id, c]));
    rows = D.titles.map(t => ({ name: t.name, types: t.types, type: t.types.join(" + "), platform: t.platform, year: t.year, core: t.core,
      coreName: cores[t.core].name, sup: true, img: imgUrl(t, "ingame"), title: imgUrl(t, "title"), link: t.readme, working: true }))
      .concat(D.unsupported.map(u => ({ name: u.desc, types: ["Arcade"], type: "Arcade", platform: u.platform, year: +u.year || null, core: "",
        coreName: "", sup: false, img: imgUrl({ img: { mame: u.img } }, "ingame"), title: imgUrl({ img: { mame: u.img } }, "title"), link: "", working: u.working, maker: u.manufacturer })));
    const sel = $("#pn-core");
    D.cores.forEach(c => sel.insertAdjacentHTML("beforeend", `<option value="${c.id}">${esc(c.name)}</option>`));
    const sup = rows.filter(r => r.sup), y = sup.map(r => r.year).filter(Boolean);
    $("#pn-intro").innerHTML = `The <a href="https://github.com/pinedra-collection/collection">Pinedra Collection</a> for the MiSTer: games, apps and demos drawn by the Pinedra GPU core. Titles, engines and cores are from the collection's own catalogue (release ${esc(D.release)}), not from MAME; MAME only lists the arcade machines Pinedra does not support yet.`;
    const types = t => sup.filter(r => r.types.includes(t)).length;
    const plats = (t, not) => [...new Set(sup.filter(r => r.types.includes(t)).flatMap(r => r.platform.split(", ")))].filter(p => !not.test(p)).sort().join(", ");
    $("#pn-tiles").innerHTML = [
      [sup.length, "titles in the collection", `release ${D.release}`],
      [D.cores.length, "cores", D.cores.filter(c => sup.some(r => r.core === c.id)).length + " in use"],
      [types("PC"), "PC titles", ""], [types("Console"), "Console titles", plats("Console", /NAOMI|Atomiswave/)], [types("Arcade"), "Arcade titles", plats("Arcade", /Dreamcast/)],
      [D.unsupported.length, "arcade titles not supported yet", "Atomiswave, NAOMI, System SP"],
    ].map(([v, l, s]) => `<div class="tile"><div class="v">${v}</div><div class="l">${l}</div><div class="s">${s}</div></div>`).join("");
    $("#pn-note").innerHTML = `Screenshots: arcade titles from MAME's snap packs (the same images as the Titles tab), the rest from our own copies (originally from <a href="https://github.com/libretro-thumbnails">libretro-thumbnails</a> and other sources) in the image bucket; a title without one shows “no screenshot”. Release years are of the original game. “Not supported yet” lists every Atomiswave, NAOMI and System SP title in MAME ${esc(D.mame_version)} apart from the ones Pinedra has.`;
    $("#pn-cores tbody").innerHTML = D.cores.map(c => {
      const n = sup.filter(r => r.core === c.id).length;
      return `<tr><td>${esc(c.name)}</td><td><code>${c.tag}</code></td><td><code>${esc(c.file)}</code></td><td>${esc(c.what)}</td><td class="num">${n}</td><td><a href="${esc(c.link)}">${c.id === "es2" ? "notes" : "releases"}</a> · <a href="${esc(c.repo)}">repository</a></td></tr>`;
    }).join("");
    render();
  }

  const KEYS = { name: r => r.name.toLowerCase(), type: r => r.type, platform: r => r.platform, year: r => r.year ?? 9999, core: r => r.coreName, sup: r => r.sup ? 0 : 1 };
  function filtered() {
    const q = $("#pn-q").value.trim().toLowerCase(), s = $("#pn-sup").value, ty = $("#pn-type").value, c = $("#pn-core").value;
    const y0 = +$("#pn-y0").value || 0, y1 = +$("#pn-y1").value || 9999;
    return rows.filter(r => (s === "all" || (s === "yes") === r.sup) && (!ty || r.types.includes(ty)) && (!c || r.core === c)
      && (!(y0 || y1 < 9999) || (r.year && r.year >= y0 && r.year <= y1))
      && (!q || (r.name + " " + r.platform + " " + r.type + " " + (r.maker || "")).toLowerCase().includes(q)));
  }

  // two simple SVG charts in the page's colours
  const W = 560, H = 230, L = 34, B = 26, T = 10, R = 8;
  function barChart(el, data, color) {      // data: [[label, n]]
    if (!data.length) { el.innerHTML = '<p class="muted">Nothing to show.</p>'; return; }
    const max = Math.max(...data.map(d => d[1])), bw = (W - L - R) / data.length, h = H - T - B;
    const step = Math.max(1, Math.ceil(data.length / 14));
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">` + [0, .5, 1].map(f => { const y = T + h * (1 - f); return `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="var(--grid)"/><text x="${L - 4}" y="${y + 4}" text-anchor="end" font-size="10" fill="var(--muted)">${Math.round(max * f)}</text>`; }).join("")
      + data.map(([l, n], i) => { const bh = h * n / max, x = L + i * bw; return `<rect x="${x + 1}" y="${T + h - bh}" width="${Math.max(1, bw - 2)}" height="${bh}" fill="${color}"><title>${esc(l)}: ${n}</title></rect>${i % step === 0 ? `<text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle" font-size="10" fill="var(--muted)">${esc(l)}</text>` : ""}`; }).join("") + "</svg>";
  }
  function timeChart(el, pts) {             // pts: [[date, total]] (a step line to today)
    const t = d => Date.parse(d), today = new Date().toISOString().slice(0, 10), p = pts.concat([[today, pts[pts.length - 1][1]]]);
    const x0 = t(p[0][0]) - 864e5 * 2, x1 = t(today), max = Math.max(...p.map(d => d[1])) + 2, min = Math.max(0, Math.min(...p.map(d => d[1])) - 4), h = H - T - B;
    const X = d => L + (t(d) - x0) / (x1 - x0) * (W - L - R), Y = n => T + h * (1 - (n - min) / (max - min));
    let path = `M${X(p[0][0])},${Y(p[0][1])}`;
    for (let i = 1; i < p.length; i++) path += `H${X(p[i][0])}V${Y(p[i][1])}`;
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">` + [min, Math.round((min + max) / 2), max].map(n => `<line x1="${L}" x2="${W - R}" y1="${Y(n)}" y2="${Y(n)}" stroke="var(--grid)"/><text x="${L - 4}" y="${Y(n) + 4}" text-anchor="end" font-size="10" fill="var(--muted)">${n}</text>`).join("")
      + `<path d="${path}" fill="none" stroke="var(--accent)" stroke-width="2"/>`
      + pts.map(d => `<circle cx="${X(d[0])}" cy="${Y(d[1])}" r="3.5" fill="var(--accent)"><title>${d[0]}: ${d[1]} titles</title></circle>`).join("")
      + [p[0][0], today].map((d, i) => `<text x="${X(d)}" y="${H - 8}" text-anchor="${i ? "end" : "start"}" font-size="10" fill="var(--muted)">${d}</text>`).join("") + "</svg>";
  }

  // the attributes app.js's click-to-zoom reads from a ".gallery figure": the shot, its kind, the other kind (T flips to it), a caption
  const zoomAttrs = (r, k) => { const a = k === "title" ? r.title : r.img, o = k === "title" ? r.img : r.title, u = a || o; return u ? `data-src="${esc(u)}" data-kind="${a ? k : (k === "title" ? "ingame" : "title")}" data-desc="${esc(r.name)}" data-n="1"${a && o && a !== o ? ` data-alt="${esc(o)}"` : ""}` : ""; };

  // stands in for a shot that is missing or does not load: the title stays in the list either way
  const NOSHOT = '<div class="noshot" role="img" aria-label="no screenshot">no screenshot</div>';
  document.addEventListener("error", e => {      // error events do not bubble: caught on the way down
    const f = e.target.tagName === "IMG" && e.target.closest("#pn-gallery figure, #pn-table figure"); if (!f) return;
    ["src", "alt", "n"].forEach(k => delete f.dataset[k]);      // nothing to zoom
    e.target.outerHTML = NOSHOT;
  }, true);

  function render() {
    const f = filtered(), k = KEYS[sort.k];
    f.sort((a, b) => (k(a) < k(b) ? -1 : k(a) > k(b) ? 1 : a.name.localeCompare(b.name)) * sort.d);
    $("#pn-count").textContent = `${f.length} titles`;
    const g = view === "gallery";
    document.querySelectorAll("#pn-view button").forEach(b => { const on = b.dataset.view === view; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
    document.querySelectorAll("#pn-kind button").forEach(b => { const on = b.dataset.kind === kind; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); b.disabled = !g; });
    $("#pn-table").closest(".tablewrap").hidden = g; $("#pn-gallery").hidden = !g;
    $("#pn-gallery").innerHTML = g ? `<div class="gallery tiles">${f.map(r => { const u = (kind === "title" ? r.title : r.img) || r.img || r.title; return `<figure class="tile ${r.sup ? "covered" : "uncovered"}" title="${esc(r.name)}" ${zoomAttrs(r, kind)}>
      ${u ? `<img loading="lazy" src="${esc(u)}" alt="${esc(r.name)}">` : NOSHOT}
      <figcaption class="tt">${r.link ? `<a href="${esc(r.link)}">${esc(r.name)}</a>` : esc(r.name)}</figcaption>
      <div class="pub">${esc(r.type)} · ${esc(r.platform)}${r.year ? ` · ${r.year}` : ""}</div>
      <div class="sys set">${r.sup ? esc(r.coreName) : "not supported yet"}</div></figure>`; }).join("")}</div>` : "";
    $("#pn-table tbody").innerHTML = g ? "" : f.map(r => `<tr><td><div class="gallery pn-thumb"><figure ${zoomAttrs(r, "ingame")}>${r.img || r.title ? `<img src="${esc(r.img || r.title)}" alt="${esc(r.name)}" loading="lazy" width="96">` : NOSHOT}</figure></div></td>`
      + `<td>${r.link ? `<a href="${esc(r.link)}">${esc(r.name)}</a>` : esc(r.name)}${r.maker ? `<div class="muted">${esc(r.maker)}${r.working ? "" : " · not working in MAME"}</div>` : ""}</td>`
      + `<td>${esc(r.type)}</td><td>${esc(r.platform)}</td><td class="num">${r.year ?? "?"}</td><td>${esc(r.coreName) || "–"}</td>`
      + `<td>${r.sup ? "supported" : '<span class="muted">not yet</span>'}</td></tr>`).join("");
    const sup = f.filter(r => r.sup), by = {};
    sup.forEach(r => { if (r.year) by[r.year] = (by[r.year] || 0) + 1; });
    const ys = Object.keys(by).map(Number), data = [];
    if (ys.length) for (let y = Math.min(...ys); y <= Math.max(...ys); y++) data.push([String(y), by[y] || 0]);
    barChart($("#pn-years"), data, "var(--accent-3)");
    timeChart($("#pn-time"), D.over_time);
    document.querySelectorAll("#pn-table th[data-sort]").forEach(th => th.classList.toggle("sort-asc", th.dataset.sort === sort.k && sort.d > 0) || th.classList.toggle("sort-desc", th.dataset.sort === sort.k && sort.d < 0));
  }

  function load() {
    if (D || loading) return; loading = true;
    Promise.all([fetch("data/pinedra.json").then(r => r.json()), fetch("data/pinedra_images.json").then(r => r.ok ? r.json() : {}).catch(() => ({}))]).then(([d, im]) => { D = d; IMG = im; build(); }).catch(e => { $("#pn-intro").textContent = "Could not load the Pinedra data: " + e; });
  }
  ["#pn-q", "#pn-sup", "#pn-type", "#pn-core", "#pn-y0", "#pn-y1"].forEach(s => $(s).addEventListener("input", () => D && render()));
  $("#pn-reset").addEventListener("click", () => { $("#pn-q").value = ""; $("#pn-sup").value = "yes"; $("#pn-type").value = ""; $("#pn-core").value = ""; $("#pn-y0").value = $("#pn-y1").value = ""; D && render(); });
  $("#pn-view").addEventListener("click", ev => { const b = ev.target.closest("button[data-view]"); if (b) { view = b.dataset.view; D && render(); } });
  $("#pn-kind").addEventListener("click", ev => { const b = ev.target.closest("button[data-kind]"); if (b && !b.disabled) { kind = b.dataset.kind; D && render(); } });
  $("#pn-table thead").addEventListener("click", ev => { const th = ev.target.closest("th[data-sort]"); if (!th) return; sort = { k: th.dataset.sort, d: sort.k === th.dataset.sort ? -sort.d : 1 }; D && render(); });
  document.querySelector('.tabs [data-tab="pinedra"]').addEventListener("click", load);
  const check = () => { if ($("#tab-pinedra") && !$("#tab-pinedra").hidden) load(); };
  addEventListener("hashchange", check); setTimeout(check, 0); addEventListener("load", check);
})();

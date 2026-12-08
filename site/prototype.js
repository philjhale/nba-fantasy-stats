// PROTOTYPE, throwaway. Three layouts for the new stats: ?variant=A|B|C (localhost only).
(() => {
  const key = new URLSearchParams(location.search).get("variant");
  if (!key || !["localhost", "127.0.0.1"].includes(location.hostname)) return;
  const names = { A: "Long scroll", B: "Tabs", C: "Next games first" };
  const v = names[key] ? key : "A";
  const el = h => { const d = document.createElement("div"); d.innerHTML = h; return d; };
  const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
  const all = t => [...t.lineup.starters, ...t.lineup.bench];

  const records = t => `<div class="tiles">
    <div class="tile">Best Gameday<b>${t.best.points}</b><small>${t.best.name}</small></div>
    <div class="tile">Worst Gameday<b>${t.worst.points}</b><small>${t.worst.name}</small></div></div>`;
  const line = (t, h = 120) => {
    const vs = t.values.map(x => x.value), lo = Math.min(...vs), span = Math.max(...vs) - lo || 1;
    const pts = vs.map((x, i) => `${i / (vs.length - 1 || 1) * 300},${h - 8 - (x - lo) / span * (h - 16)}`).join(" ");
    return `<div class="tile"><strong>Team value</strong> ${vs.at(-1).toFixed(1)}
      <small>(start ${vs[0].toFixed(1)}, low ${lo.toFixed(1)}, high ${Math.max(...vs).toFixed(1)})</small>
      <svg viewBox="0 0 300 ${h}" width="100%" role="img" aria-label="Team value per Gameweek"><polyline points="${pts}" fill="none" stroke="#3b6ea5" stroke-width="2"/></svg></div>`;
  };
  const grid = t => `<div class="tile" style="overflow-x:auto"><strong>Games coming up</strong>
    <table class="lineup"><tr><th>Player</th>${t.days.map(d => `<th>${d}</th>`).join("")}<th>Games</th></tr>
    ${all(t).map(p => `<tr><td>${esc(p.name)}</td>${p.next.map(o => `<td style="${o ? "background:#dce8f5" : ""}">${o || "–"}</td>`).join("")}<td>${p.next.filter(Boolean).length}</td></tr>`).join("")}
    <tr><th>Players</th>${t.days.map((_, i) => `<th>${all(t).filter(p => p.next[i]).length}</th>`).join("")}<th></th></tr></table></div>`;
  const bars = t => {
    const ps = all(t).sort((a, b) => b.vfm - a.vfm), max = ps[0].vfm || 1;
    return `<div class="tile"><strong>Value for money</strong> <small>average ÷ price</small>${ps.map(p =>
      `<div style="display:flex;gap:8px;margin-top:4px"><span style="width:9em">${esc(p.name)}</span><span style="flex:1"><span style="display:block;height:1em;width:${p.vfm / max * 100}%;background:#3b6ea5"></span></span><span>${p.vfm.toFixed(2)}</span></div>`).join("")}</div>`;
  };
  const vfmColumn = t => {
    const rows = [...document.querySelectorAll("#lineup tr")];
    const ps = all(t); let i = 0;
    rows.forEach((tr, n) => {
      if (n === 0) tr.insertAdjacentHTML("beforeend", "<th>Value</th>");
      else if (tr.cells.length === 1) tr.cells[0].colSpan = 5;
      else tr.insertAdjacentHTML("beforeend", `<td>${ps[i++].vfm.toFixed(2)}</td>`);
    });
  };

  fetch("prototype-data.json").then(r => r.json()).then(data => {
    const $ = id => document.getElementById(id);
    const picker = $("picker");
    let base;
    const wait = () => { if (!picker.options.length) return setTimeout(wait, 50); base = picker.onchange; picker.onchange = render; render(); };
    const added = [];
    const add = (where, ref, html) => { const d = el(html); added.push(d); ref[where](d); return d; };
    let tab = 0;
    const render = () => {
      base();
      added.splice(0).forEach(d => d.remove());
      const t = { ...data.teams[picker.value], days: data.days };
      const tiles = document.querySelector("body > .tiles"), chart = $("points-tile"), table = $("lineup"), trades = $("trades-section");
      [tiles, chart, table, trades].forEach(n => n.hidden = false);
      if (v === "A") {
        add("after", tiles, records(t));
        add("after", chart, line(t) + grid(t));
        vfmColumn(t);
      } else if (v === "B") {
        vfmColumn(t);
        const bar = add("after", $("name"), ["Overview", "Squad", "Next games"].map((n, i) =>
          `<button style="padding:8px 14px;font-weight:${i === tab ? 700 : 400}" data-i="${i}">${n}</button>`).join(" "));
        bar.onclick = e => { if (e.target.dataset.i) { tab = +e.target.dataset.i; render(); } };
        const rec = add("after", chart, records(t) + line(t));
        const g = add("before", trades, grid(t));
        tiles.hidden = chart.hidden = rec.hidden = tab !== 0;
        table.hidden = trades.hidden = tab !== 1;
        g.hidden = tab !== 2;
      } else {
        add("after", $("name"), grid(t));
        add("before", table, bars(t));
        add("before", trades, line(t, 50) + `<p>Best Gameday: <b>${t.best.points}</b> (${t.best.name}). Worst: <b>${t.worst.points}</b> (${t.worst.name}).</p>`);
      }
    };
    wait();

    const go = d => { const k = Object.keys(names); location.search = "?variant=" + k[(k.indexOf(v) + d + k.length) % k.length]; };
    const sw = el(`<button aria-label="Previous variant">←</button> ${v} (${names[v]}) <button aria-label="Next variant">→</button>`);
    sw.style.cssText = "position:fixed;bottom:12px;left:50%;transform:translateX(-50%);background:#111;color:#fff;padding:8px 12px;border-radius:99px;white-space:nowrap;box-shadow:0 4px 12px #0006";
    const [prev, next] = sw.querySelectorAll("button");
    prev.onclick = () => go(-1); next.onclick = () => go(1);
    addEventListener("keydown", e => { if (!e.target.matches("input,textarea,select,[contenteditable]")) { if (e.key === "ArrowLeft") go(-1); if (e.key === "ArrowRight") go(1); } });
    document.body.append(sw);
    document.body.style.paddingBottom = "70px";
    document.head.insertAdjacentHTML("beforeend", "<style>[hidden]{display:none!important}</style>");
  });
})();

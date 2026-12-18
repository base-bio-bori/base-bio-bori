// =============================================================================
// vacios.js — the «Vacíos y metas» / «Gaps and goals» page of base-bio-bori
// Purpose : read the gap numbers and draw them (where, what, when). Nothing here is typed in by hand.
// Inputs  : ../data/vacios.json (scripts/11_build_site_data.py, from steps 06–08), ../data/grid.json and
//           the municipio layers (step 01). Map drawing: map.js.
// Language: runs site/vacios/ (Spanish) and site/en/gaps/ (English); t(es, en) picks the text.
// =============================================================================
const $ = id => document.getElementById(id), { fmt, t } = BBB;
const pct = (a, b) => b ? (100 * a / b).toLocaleString(t('es-PR', 'en-US'), { maximumFractionDigits: a / b < 0.1 ? 1 : 0 }) + t(' %', '%') : '—';
const CAP = s => s.charAt(0).toUpperCase() + s.slice(1);

Promise.all(['data/pr_municipios.geojson', 'data/pr_costa.geojson', 'data/grid.json', 'data/vacios.json'].map(BBB.getJSON))
.then(([munisFC, coast, grid, V]) => {
  const d = grid.grid_deg;
  const rect = (layer, w, s, cls, tip) => {
    const [x1, y1] = BBB.px(w, s + d), [x2, y2] = BBB.px(w + d, s);
    const r = BBB.el('rect', { x: x1.toFixed(1), y: y1.toFixed(1), width: (x2 - x1).toFixed(2), height: (y2 - y1).toFixed(2), class: 'cell ' + cls }, layer);
    if (tip) BBB.el('title', {}, r).textContent = tip;
    return r;
  };

  // ── Dónde ────────────────────────────────────────────────────────────────
  // Land only. The sea part of the zone is a search rectangle; its empty cells sit at its edge, far
  // offshore, and say nothing about biology. Land cells get classes by record count: darker = fewer.
  // Its own blue ramp (g3–g5, darker = fewer), not the homepage's orange (darker = more), so the two maps can't be
  // read the wrong way round (decision 2026-12-17 22:58).
  const FEW = [{ below: 25, cls: 'g5' }, { below: 50, cls: 'g4' }, { below: 100, cls: 'g3' }];   // cells with ≥ 100 records are not drawn
  const A = BBB.drawBase($('map-donde'), JSON.parse(JSON.stringify(munisFC)), coast);
  // Municipios: each cell goes to the municipio holding its centre.
  const muniOf = (w, s) => { const x = w + d / 2, y = s + d / 2;
    return A.munis.find(m => x >= m.bbox.w && x <= m.bbox.e && y >= m.bbox.s && y <= m.bbox.n && BBB.inRings(x, y, m.polys.flat())); };
  // Per municipio, the record count of every cell (0 for an empty one), for the median.
  const stats = new Map(A.munis.map(m => [m.name, { counts: [], empty: 0, records: 0, few: 0 }]));
  const nFew = FEW.map(() => 0), landCounts = [];
  const drawLand = (w, s, n, m) => {
    landCounts.push(n);
    const k = FEW.findIndex(f => n < f.below); if (k < 0) return;
    nFew[k]++; stats.get(m.name).few++;
    const r = rect(A.g.grid, w, s, FEW[k].cls); r.dataset.m = m.name; r.dataset.n = n;
  };
  for (const c of grid.cells) { const m = muniOf(c[0], c[1]); if (m) { const s = stats.get(m.name); s.counts.push(c[2]); s.records += c[2]; drawLand(c[0], c[1], c[2], m); } }
  for (const [w, s] of V.empty) { const m = muniOf(w, s); if (m) { const st = stats.get(m.name); st.counts.push(0); st.empty++; drawLand(w, s, 0, m); } }
  const median = a => { const b = [...a].sort((x, y) => x - y), k = b.length >> 1; return b.length % 2 ? b[k] : (b[k - 1] + b[k]) / 2; };
  const ranked = [...stats].filter(([, s]) => s.counts.length).map(([name, s]) => [name, s, median(s.counts)])
    .sort((a, b) => a[2] - b[2] || a[1].records - b[1].records);
  for (const [name, s, med] of ranked.slice(0, 10)) {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td></td><td class="num">${fmt(med)}</td><td class="num">${fmt(s.counts.length)}</td><td class="num">${fmt(s.records)}</td>`;
    tr.firstChild.textContent = name; $('munis').tBodies[0].appendChild(tr);
  }
  const few = nFew.reduce((a, b) => a + b, 0), lastFew = FEW[FEW.length - 1].below;

  // Hover: outline the municipio under the pointer and say how it compares, so anyone can find their own
  // municipio. Over a coloured cell, also that cell's count. Rank 1 = fewest records per cell.
  const rankOf = new Map(ranked.map(([name, s, med], i) => [name, { s, med, rank: i + 1 }]));
  const pathOf = new Map(A.munis.map(m => [m.name, m.d]));
  const mapD = $('map-donde'), tipD = $('tip-donde');
  const outline = BBB.el('path', { class: 'selline', d: '' }, A.g.hit);
  mapD.addEventListener('pointermove', e => {
    const cellN = e.target.dataset?.n, name = e.target.dataset?.m || e.target.getAttribute('aria-label');
    const info = name && rankOf.get(name);
    if (!info) { tipD.style.opacity = 0; outline.setAttribute('d', ''); return; }
    outline.setAttribute('d', pathOf.get(name));
    tipD.innerHTML = '<b></b><br>' + t(
      `Registros por celda (mediana): ${fmt(info.med)}, puesto ${info.rank} de ${ranked.length} (1 = menos)`
      + `<br>${fmt(info.s.few)} de sus ${fmt(info.s.counts.length)} celdas con menos de ${lastFew} registros`
      + (cellN != null ? `<br>Esta celda: ${fmt(+cellN)} registros` : ''),
      `Records per cell (median): ${fmt(info.med)}, rank ${info.rank} of ${ranked.length} (1 = fewest)`
      + `<br>${fmt(info.s.few)} of its ${fmt(info.s.counts.length)} cells with fewer than ${lastFew} records`
      + (cellN != null ? `<br>This cell: ${fmt(+cellN)} records` : ''));
    tipD.firstChild.textContent = name;
    const r = mapD.parentNode.getBoundingClientRect(), x = e.clientX - r.left;
    tipD.style.left = Math.min(x + 14, r.width - tipD.offsetWidth - 4) + 'px';
    tipD.style.top = (e.clientY - r.top + 16) + 'px'; tipD.style.opacity = 1;
  });
  mapD.addEventListener('pointerleave', () => { tipD.style.opacity = 0; outline.setAttribute('d', ''); });
  $('donde-head').innerHTML = t(
    `<b>${fmt(few)}</b> de las ${fmt(landCounts.length)} celdas de tierra de ≈ 2 km (${pct(few, landCounts.length)}) tienen menos de ${lastFew} registros con coordenadas en GBIF. Una celda típica (la mediana) tiene ${fmt(median(landCounts))}.`,
    `<b>${fmt(few)}</b> of the ${fmt(landCounts.length)} ≈ 2 km land cells (${pct(few, landCounts.length)}) have fewer than ${lastFew} GBIF records with coordinates. A typical cell (the median) has ${fmt(median(landCounts))}.`);
  $('donde-legend').innerHTML = `<b>${t('Registros por celda', 'Records per cell')}</b> `
    + FEW.map((f, k) => `<span class="li"><i class="cell ${f.cls}"></i>${k ? `${FEW[k - 1].below}–${f.below - 1}` : `${t('menos de', 'fewer than')} ${f.below}`} (${fmt(nFew[k])})</span>`).join(' ')
    + ` <span class="li"><i class="cell blank"></i>${lastFew} ${t('o más', 'or more')}</span> <span class="li maphint">${t('Pasa el cursor (o toca) un municipio para ver sus números.', 'Hover over (or tap) a municipio to see its numbers.')}</span>`;

  // ── Qué ──────────────────────────────────────────────────────────────────
  const G = V.groups, totR = G.reduce((a, g) => a + g.records, 0), totS = G.reduce((a, g) => a + g.species, 0);
  const maxShare = Math.max(...G.map(g => Math.max(g.records / totR, g.species / totS)));
  const bar = (share, cls, tip) => `<span class="hbar"><i class="${cls}" style="width:${(100 * share / maxShare).toFixed(1)}%" title="${tip}"></i><em>${pct(share, 1)}</em></span>`;
  for (const g of [...G].sort((a, b) => b.species - a.species)) {
    const name = CAP(BBB.tag(g.group)), tr = document.createElement('tr');
    tr.innerHTML = `<td>${name}</td>`
      + `<td>${bar(g.records / totR, 'rec', `${name}: ${fmt(g.records)} ${t('de', 'of')} ${fmt(totR)} ${t('registros', 'records')}`)}</td>`
      + `<td>${bar(g.species / totS, 'spp', `${name}: ${fmt(g.species)} ${t('de', 'of')} ${fmt(totS)} ${t('especies', 'species')}`)}</td>`
      + `<td class="num">${fmt(g.species)}</td><td class="num">${pct(g.species_es, g.species)}</td><td class="num">${pct(g.species_iucn, g.species)}</td><td class="num">${fmt(g.threatened)}</td>`;
    $('groups').tBodies[0].appendChild(tr);
  }
  const top = [...G].sort((a, b) => b.records / totR - a.records / totR)[0];
  const esAll = G.reduce((a, g) => a + g.species_es, 0), iucnAll = G.reduce((a, g) => a + g.species_iucn, 0);
  $('que-head').innerHTML = t(
    `Las ${top.group} son el <b>${pct(top.records, totR)}</b> de los registros, pero solo el ${pct(top.species, totS)} de las especies. Solo el ${pct(iucnAll, totS)} de las ${fmt(totS)} especies con grupo tiene una evaluación de la UICN, y el ${pct(esAll, totS)} un nombre en español.`,
    `${CAP(BBB.tag(top.group))} make up <b>${pct(top.records, totR)}</b> of the records but only ${pct(top.species, totS)} of the species. Only ${pct(iucnAll, totS)} of the ${fmt(totS)} species with a group have an IUCN assessment, and ${pct(esAll, totS)} have a Spanish name.`);
  $('es-share').textContent = pct(esAll, totS);

  // ── Cuándo ───────────────────────────────────────────────────────────────
  // Cells whose newest dated record is older than the cutoff (vacios.json last_year, same order as grid.json).
  const R = V.recent_from_year;
  const dated = V.last_year.filter(y => y != null), old = dated.filter(y => y < R).length;

  // Records per year: one column per year, linear scale, María marked. Hover shows the exact count.
  const FROM = 1950, years = Object.entries(V.by_year).map(([y, n]) => [+y, n]);
  const before = years.filter(([y]) => y < FROM).reduce((a, [, n]) => a + n, 0);
  const shown = years.filter(([y]) => y >= FROM), last = Math.max(...shown.map(([y]) => y));
  // Drawn at the figure's own width, so the axis text stays readable on phones (a 1000-wide drawing shrunk to a
  // phone made it ≈ 6 px); narrow screens get a shorter chart, a narrower margin and a label every 20 years.
  const narrow = $('years').clientWidth < 600, W = narrow ? Math.max(300, $('years').clientWidth) : 1000;
  const maxN = Math.max(...shown.map(([, n]) => n)), H = narrow ? 240 : 340, pad = { l: narrow ? 58 : 90, r: 8, t: 10, b: 26 };
  const cw = (W - pad.l - pad.r) / (last - FROM + 1);
  const yv = n => pad.t + (H - pad.t - pad.b) * (1 - n / maxN);
  const recs = t('registros', 'records');
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${t('Registros de GBIF con coordenadas por año', 'GBIF records with coordinates per year')}, ${FROM}–${last}">`;
  const step = 10 ** Math.floor(Math.log10(maxN)), tick = Math.ceil(maxN / 3 / step) * step;
  for (let v = 0; v <= maxN; v += tick) svg += `<line class="grid" x1="${pad.l}" x2="${W - pad.r}" y1="${yv(v)}" y2="${yv(v)}"/><text class="ax" x="${pad.l - 8}" y="${yv(v) + 4}" text-anchor="end">${fmt(v)}</text>`;
  for (const [y, n] of shown) {
    const x = pad.l + (y - FROM) * cw;
    // a full-height hover strip first (bigger target than a short column), then the column it highlights
    svg += `<rect class="ystrip" x="${x.toFixed(1)}" y="${pad.t}" width="${cw.toFixed(1)}" height="${H - pad.t - pad.b}"><title>${y}: ${fmt(n)} ${recs}</title></rect>`;
    svg += `<rect class="col${y >= R ? ' recent' : ''}" x="${(x + 0.5).toFixed(1)}" y="${yv(n).toFixed(1)}" width="${Math.max(1, cw - 1).toFixed(1)}" height="${(H - pad.b - yv(n)).toFixed(1)}"><title>${y}: ${fmt(n)} ${recs}</title></rect>`;
  }
  const xm = pad.l + (2017 - FROM + 0.5) * cw;
  svg += `<line class="maria" x1="${xm}" x2="${xm}" y1="${pad.t}" y2="${H - pad.b}"/><text class="ax" x="${xm - 6}" y="${pad.t + 12}" text-anchor="end">María (2017)</text>`;
  for (let y = FROM; y <= last; y += narrow ? 20 : 10) svg += `<text class="ax" x="${pad.l + (y - FROM + 0.5) * cw}" y="${H - 8}" text-anchor="middle">${y}</text>`;
  // The same numbers as a table, folded under the chart: screen readers cannot read the columns of an image,
  // and the hover counts need a mouse (WCAG 1.1.1).
  const rows = shown.map(([y, n]) => `<tr><td>${y}</td><td class="num">${fmt(n)}</td></tr>`).join('');
  const table = `<details class="ytable"><summary>${t('Ver los datos como tabla', 'See the data as a table')}</summary>`
    + `<table class="vtable"><thead><tr><th scope="col">${t('Año', 'Year')}</th><th scope="col" class="num">${t('Registros', 'Records')}</th></tr></thead><tbody>${rows}</tbody></table></details>`;
  $('years').innerHTML = svg + '</svg>' + table;
  const sinceR = years.filter(([y]) => y >= R).reduce((a, [, n]) => a + n, 0), allDated = years.reduce((a, [, n]) => a + n, 0);
  // The second sentence is only said when the data say it.
  const more = sinceR > allDated - sinceR;
  $('cuando-head').innerHTML = t(
    `<b>${pct(sinceR, allDated)}</b> de los registros con año son de ${R} o después, el primer año completo tras el huracán María.`
      + (more ? ` Los ${last - R + 1} años desde entonces suman más registros que todos los anteriores juntos.` : ''),
    `<b>${pct(sinceR, allDated)}</b> of the records with a year are from ${R} or later, the first full year after Hurricane María.`
      + (more ? ` The ${last - R + 1} years since then add up to more records than all earlier years combined.` : ''));
  $('years-legend').innerHTML = `<b>${t('Registros por año', 'Records per year')}</b> <span class="li"><i class="k old"></i>${t('hasta', 'up to')} ${R - 1}</span> <span class="li"><i class="k new"></i>${t('desde', 'from')} ${R}</span>`;
  const asked = V.years_from.replace('years_', '').replace('.json', '');
  $('years-note').textContent = t(
    `Antes de ${FROM}: ${fmt(before)} registros (no se muestran). Sin año: ${fmt(V.no_year_records)}. `
    + `${fmt(old)} de las ${fmt(dated.length)} celdas con registros fechados (${pct(old, dated.length)}) tienen su último registro antes de ${R}. `
    + `${last} está incompleto: muchos registros llegan a GBIF meses o años después de hechos. `
    + `Conteos de GBIF por celda (${asked}); un registro reciente puede ser de una sola especie común, así que «reciente» no quiere decir bien estudiado.`,
    `Before ${FROM}: ${fmt(before)} records (not shown). No year: ${fmt(V.no_year_records)}. `
    + `${fmt(old)} of the ${fmt(dated.length)} cells with dated records (${pct(old, dated.length)}) have their latest record before ${R}. `
    + `${last} is incomplete: many records reach GBIF months or years after they are made. `
    + `GBIF counts per cell (${asked}); a recent record may be of a single common species, so “recent” does not mean well studied.`);
}).catch(err => { document.querySelector('.doc').insertAdjacentHTML('afterbegin', `<p class="honest">${t('No se pudieron cargar los datos', 'Could not load the data')}: ${err.message}</p>`); console.error(err); });

// =============================================================================
// app.js — Explorar page of base-bio-bori
// Purpose : Load the catalog (data/catalog.json, written by scripts/06_build_site_data.py),
//           draw the archipelago map, filter entries by place, text, taxon group, theme and
//           data type, list the matches and export them with links and suggested citations.
// Inputs  : data/catalog.json, data/pr_municipios.geojson, data/pr_costa.geojson
// Outputs : a CSV download built in the browser (nothing is sent anywhere)
// Rule    : entries whose place can't be tested (extent unknown or wider than 60°, place_ok =
//           false) are hidden from the list when a place is picked, but INCLUDED in the download
//           when they match the other filters (decision 2026-12-05; logs/revisit.md).
// =============================================================================

// ⚙️ Settings -----------------------------------------------------------------
const PAGE = 25;                // results shown per «y más…» click
const KM_PER_MI = 1.609344;
const CATALOG_URL = 'data/catalog.json';
const MUNI_URL = 'data/pr_municipios.geojson';
const COAST_URL = 'data/pr_costa.geojson';
// Order and labels of the filter chips. Values are the tags step 03 writes (stage 5c).
const TAXA = ['aves', 'plantas', 'corales', 'peces', 'anfibios y reptiles', 'mamíferos', 'invertebrados', 'hongos', 'microorganismos'];
const FLAGS = ['invasoras', 'amenazadas', 'endémicas'];
const TYPES = ['registros', 'listas de especies', 'muestreos y monitoreo', 'rasgos', 'genética', 'movimiento'];
const FLAG_LABEL = { invasoras: 'especies invasoras', amenazadas: 'especies amenazadas', endémicas: 'especies endémicas' };
const REPO_LABEL = { gbif: 'GBIF', obis: 'OBIS', zenodo: 'Zenodo', dryad: 'Dryad', pangaea: 'PANGAEA', dataverse: 'Harvard Dataverse', dataone: 'DataONE' };

const $ = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');      // 4,281,650: the same separators as the rest of the project
const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const repoName = r => { const [k, ...rest] = r.split(' '); return (REPO_LABEL[k] || k) + (rest.length ? ' ' + rest.join(' ') : ''); };

// ── 1. Map (from the «Carta» design) ──────────────────────────────────────────
// Projection: lon/lat → SVG units. Equirectangular, x scaled by cos(18.2°) so the island keeps its shape.
const K = Math.cos(18.2 * Math.PI / 180);
const EXT = { w: -68.02, e: -65.15, s: 17.84, n: 18.56 };   // padded archipelago extent (Mona → Culebra)
const W = 1000, H = Math.round(W * (EXT.n - EXT.s) / ((EXT.e - EXT.w) * K));
const px = (lon, lat) => [(lon - EXT.w) / (EXT.e - EXT.w) * W, (EXT.n - lat) / (EXT.n - EXT.s) * H];
const ringPath = r => 'M' + r.map(([x, y]) => px(x, y).map(v => v.toFixed(1)).join(',')).join('L') + 'Z';
const geomPath = g => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map(p => p.map(ringPath).join('')).join('');
const svgNS = 'http://www.w3.org/2000/svg';
const el = (tag, attrs, parent) => { const e = document.createElementNS(svgNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); parent && parent.appendChild(e); return e; };

const svg = $('map');
svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
el('rect', { x: 0, y: 0, width: W, height: H, class: 'sea' }, svg);
const gMuni = el('g', {}, svg), gSel = el('g', {}, svg), gCoast = el('g', {}, svg), gHit = el('g', {}, svg), gLbl = el('g', {}, svg), gDrag = el('g', {}, svg);
const selected = new Map();   // geoid → {name, path, line, bbox}
const munis = [];             // every municipio: projected vertices and its lon/lat bbox
let mode = 'all';             // 'all' | 'muni' | 'area' | 'point'
let area = null;              // drawn lat/long box {w, s, e, n}
let point = null;             // point search {lat, lon, r, unit, notes}
let dragged = false;          // true right after a drag, so the click that ends it doesn't also toggle
let unit = 'mi';              // miles for most people; scientists switch to km
const tip = $('tip');

// ── 2. Catalog state ──────────────────────────────────────────────────────────
let CAT = null;               // {built, rules_version, entries: [{…}]}
const filt = { q: [], taxa: new Set(), flags: new Set(), types: new Set() };
let shown = PAGE;

Promise.all([
  fetch(MUNI_URL).then(r => { if (!r.ok) throw new Error(MUNI_URL + ': HTTP ' + r.status); return r.json(); }),
  fetch(COAST_URL).then(r => { if (!r.ok) throw new Error(COAST_URL + ': HTTP ' + r.status); return r.json(); }),
  fetch(CATALOG_URL).then(r => { if (!r.ok) throw new Error(CATALOG_URL + ': HTTP ' + r.status); return r.json(); }),
]).then(([munisFC, coast, cat]) => {
  drawMap(munisFC, coast);
  loadCatalog(cat);
  readHash();
  render();
}).catch(err => {
  // Say why instead of showing an empty sea. Usual cause: the page was opened from disk
  // (file://), where browsers block fetch(); serve the site/ folder instead.
  const msg = location.protocol === 'file:'
    ? 'No se pudo cargar: abre esta página desde un servidor (por ejemplo http://127.0.0.1:8765/), no como archivo.'
    : 'No se pudo cargar el catálogo o el mapa: ' + err.message;
  const t = el('text', { x: W / 2, y: H / 2, class: 'lbl', 'text-anchor': 'middle' }, svg); t.textContent = msg;
  $('count').textContent = 'No se pudo cargar el catálogo';
  $('results').innerHTML = ''; const li = document.createElement('li'); li.className = 'empty'; li.textContent = msg; $('results').appendChild(li);
  console.error(err);
});

function drawMap(munisFC, coast) {
  munisFC.features.sort((a, b) => a.properties.municipio.localeCompare(b.properties.municipio, 'es'));
  for (const f of munisFC.features) {
    const d = geomPath(f.geometry), { geoid, municipio } = f.properties;
    const p = el('path', { d, class: 'muni', 'data-geoid': geoid, tabindex: 0, 'aria-label': municipio }, gMuni);
    p.addEventListener('mousemove', e => { const r = svg.parentElement.getBoundingClientRect();
      tip.textContent = municipio; tip.style.left = (e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 14) + 'px'; tip.style.opacity = 1; });
    p.addEventListener('mouseleave', () => tip.style.opacity = 0);
    const coords = (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).flat(2);
    const xs = coords.map(c => c[0]), ys = coords.map(c => c[1]);
    // The municipio's bbox is the place test for «Municipios»: catalog extents are boxes, so box vs box.
    // Mayagüez's bbox spans Mona and Desecheo, so it catches data from those islands too (they belong to it).
    const bbox = { w: Math.min(...xs), e: Math.max(...xs), s: Math.min(...ys), n: Math.max(...ys) };
    munis.push({ geoid, name: municipio, d, path: p, bbox, pts: coords.map(([x, y]) => px(x, y)) });
    p.addEventListener('click', e => { if (dragged || mode === 'point') return; toggle(geoid, e.shiftKey); });
    p.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(geoid, e.shiftKey); } });
  }
  for (const f of coast.features) el('path', { d: geomPath(f.geometry), class: 'coast' }, gCoast);

  // Island labels, placed from the real geometry: the archipelago is the point.
  const parts = [];
  for (const f of munisFC.features) {
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const poly of polys) { const xs = poly[0].map(c => c[0]), ys = poly[0].map(c => c[1]);
      parts.push({ m: f.properties.municipio, cx: (Math.min(...xs) + Math.max(...xs)) / 2, cy: (Math.min(...ys) + Math.max(...ys)) / 2, s: Math.max(...ys) });
    }
  }
  const pick = test => parts.filter(test).sort((a, b) => (b.s - b.cy) - (a.s - a.cy))[0];
  const islands = [
    ['Mona', pick(p => p.m === 'Mayagüez' && p.cx < -67.7), 0, -14],
    ['Desecheo', pick(p => p.m === 'Mayagüez' && p.cx > -67.6 && p.cx < -67.4), 0, -10],
    ['Vieques', pick(p => p.m === 'Vieques'), 0, 26],
    ['Culebra', pick(p => p.m === 'Culebra'), 0, -16],
    ['Caja de Muertos', pick(p => p.m === 'Ponce' && p.cy < 17.93), 0, 20],
  ];
  for (const [name, p, dx, dy] of islands) if (p) { const [x, y] = px(p.cx, p.cy);
    const t = el('text', { x: x + dx, y: y + dy, class: 'lbl', 'text-anchor': 'middle' }, gLbl); t.textContent = name; }
  const sea = (txt, lon, lat) => { const [x, y] = px(lon, lat); const t = el('text', { x, y, class: 'lbl sea', 'text-anchor': 'middle' }, gLbl); t.textContent = txt; };
  sea('OCÉANO ATLÁNTICO', -66.45, 18.54);
  sea('MAR CARIBE', -67.25, 17.90);   // west of Caja de Muertos so the labels never collide

  // Scale bar: 20 km at the map's current rendered width.
  const drawScale = () => { const unitsPerKm = W / ((EXT.e - EXT.w) * 111.32 * K);
    const w = 20 * unitsPerKm * svg.getBoundingClientRect().width / W;
    $('scale').innerHTML = `<span style="display:inline-block;vertical-align:middle;width:${w.toFixed(0)}px;height:5px;border:1px solid var(--ink);border-top:0;margin-right:8px"></span>20 km`; };
  drawScale(); addEventListener('resize', drawScale);
}

// ── 3. Catalog: rows → objects with a search text ─────────────────────────────
function loadCatalog(cat) {
  const F = cat.fields;
  const entries = cat.entries.map(row => {
    const e = Object.fromEntries(F.map((f, i) => [f, row[i]]));
    if (e.box) { const [w, s, ea, n] = e.box; e.bbox = { w, s, e: ea, n }; }
    // Accent-insensitive haystack: title, keywords, authors, series, repository and the tags themselves.
    e.hay = norm([e.title, e.keywords, e.authors, e.series, repoName(e.repo), ...e.taxa, ...e.types, ...e.flags].join(' '));
    return e;
  });
  CAT = { built: cat.built, rules: cat.rules_version, entries };
  $('nsets').textContent = fmt(entries.length);
  $('built').textContent = 'versión del ' + cat.built.slice(0, 10) + ' (reglas ' + cat.rules_version + ')';
  makeChips('chips-taxa', TAXA, 'taxa', cap);
  makeChips('chips-flags', FLAGS, 'flags', v => cap(FLAG_LABEL[v]));
  makeChips('chips-types', TYPES, 'types', cap);
}

function makeChips(id, values, key, label) {
  const box = $(id);
  for (const v of values) {
    const b = document.createElement('button');
    b.className = 'chip'; b.type = 'button'; b.dataset.key = key; b.dataset.v = v; b.setAttribute('aria-pressed', 'false');
    b.innerHTML = `<span></span><small></small>`; b.firstChild.textContent = label(v);
    b.onclick = () => { filt[key].has(v) ? filt[key].delete(v) : filt[key].add(v); shown = PAGE; render(); };
    box.appendChild(b);
  }
}

// ── 4. Filters ────────────────────────────────────────────────────────────────
// Within a chip group a match on ANY chosen value counts (aves OR peces); across groups ALL must
// hold (aves AND registros). Text: every word must appear somewhere in the haystack.
const placeActive = () => (mode === 'muni' && selected.size > 0) || (mode === 'area' && !!area) || (mode === 'point' && !!point);
const boxesMeet = (a, b) => a.w <= b.e && a.e >= b.w && a.s <= b.n && a.n >= b.s;

function inPlace(e) {
  if (!placeActive()) return true;
  if (!e.place_ok) return false;                 // can't tell where: hidden from the list (kept in the download)
  if (mode === 'muni') { for (const s of selected.values()) if (boxesMeet(e.bbox, s.bbox)) return true; return false; }
  if (mode === 'area') return boxesMeet(e.bbox, area);
  // point: the nearest spot of the entry's box to the point, within the radius (km, local flat-earth approximation)
  const km = point.unit === 'km' ? point.r : point.r * KM_PER_MI;
  const lon = Math.min(Math.max(point.lon, e.bbox.w), e.bbox.e), lat = Math.min(Math.max(point.lat, e.bbox.s), e.bbox.n);
  const dx = (lon - point.lon) * 111.32 * Math.cos(point.lat * Math.PI / 180), dy = (lat - point.lat) * 110.57;
  return Math.hypot(dx, dy) <= km;
}

const anyOf = (set, tags) => set.size === 0 || tags.some(t => set.has(t));
function matchesExcept(e, skip) {
  return (skip === 'q' || filt.q.every(w => e.hay.includes(w)))
      && (skip === 'taxa' || anyOf(filt.taxa, e.taxa))
      && (skip === 'flags' || anyOf(filt.flags, e.flags))
      && (skip === 'types' || anyOf(filt.types, e.types));
}

// Sort: most Puerto Rico records first (GBIF counts); entries with no count (not in GBIF) after, by title.
const byRecords = (a, b) => (b.pr_records ?? -1) - (a.pr_records ?? -1) || a.title.localeCompare(b.title, 'es');

function compute() {
  const listed = [], unplaced = [];
  for (const e of CAT.entries) {
    if (!matchesExcept(e, null)) continue;
    if (inPlace(e)) listed.push(e);
    else if (!e.place_ok) unplaced.push(e);      // matches everything but its place is unknown
  }
  listed.sort(byRecords); unplaced.sort(byRecords);
  return { listed, unplaced };
}

// ── 5. Render ─────────────────────────────────────────────────────────────────
const hemi = (v, pos, neg, d = 4) => `${Math.abs(v).toFixed(d)}° ${v >= 0 ? pos : neg}`;

function render() {
  renderPlace();
  if (!CAT) return;
  const { listed, unplaced } = compute();
  window.__last = { listed, unplaced };          // for the download button

  // Chip counts: how many listed results each chip would give, with the other filters as they are.
  for (const b of document.querySelectorAll('.chip')) {
    const { key, v } = b.dataset, on = filt[key].has(v);
    let n = 0;
    for (const e of CAT.entries) if (e[key].includes(v) && matchesExcept(e, key) && inPlace(e)) n++;
    b.setAttribute('aria-pressed', on); b.lastChild.textContent = fmt(n); b.disabled = !on && n === 0;
  }

  const n = listed.length;
  $('count').innerHTML = '';
  $('count').append(n === 0 ? 'Ningún conjunto de datos' : `${fmt(n)} ${n === 1 ? 'conjunto' : 'conjuntos'} de datos `);
  if (n) { const s = document.createElement('span'); s.textContent = placeActive() ? 'en el lugar elegido' : 'del archipiélago'; $('count').append(s); }
  const small = document.createElement('small');
  small.textContent = placeActive() && unplaced.length
    ? `Otros ${fmt(unplaced.length)} coinciden con tu búsqueda pero no sabemos dónde tienen sus datos (sin extensión, o una extensión mundial). No los listamos aquí, pero sí van en la descarga.`
    : 'Ordenados por número de registros de Puerto Rico en GBIF.';
  $('count').appendChild(small);

  renderActive();

  const ol = $('results'); ol.innerHTML = ''; gHit.replaceChildren();
  if (!n) { const li = document.createElement('li'); li.className = 'empty';
    li.textContent = 'Nada coincide con todo a la vez. Quita un filtro o amplía el lugar.'; ol.appendChild(li); }
  for (const e of listed.slice(0, shown)) ol.appendChild(row(e));
  $('more').hidden = n <= shown;
  $('more').textContent = `y ${fmt(n - shown)} más…`;

  const total = n + (placeActive() ? unplaced.length : 0);
  $('download').disabled = total === 0;
  $('download').textContent = total ? `Descargar y citar (${fmt(total)})` : 'Descargar y citar';
  writeHash();
}

function row(e) {
  const li = document.createElement('li');
  const a = document.createElement('a'); a.href = e.url; a.target = '_blank'; a.rel = 'noopener';
  const t = document.createElement('strong'); t.textContent = e.title; a.appendChild(t); li.appendChild(a);
  const n = document.createElement('span'); n.className = 'n';
  // Missing count stays missing: «—» with a reason, never 0.
  n.innerHTML = e.pr_records == null ? '—<small>no está en GBIF</small>' : `${fmt(e.pr_records)}<small>${e.pr_records === 1 ? 'registro' : 'registros'}</small>`;
  li.appendChild(n);
  const p = document.createElement('p');
  const yrs = e.years[0] == null ? '' : e.years[0] === e.years[1] ? String(e.years[0]) : `${e.years[0]}–${e.years[1]}`;
  const bits = [repoName(e.repo), yrs, e.licence === 'no indicada' ? 'licencia no indicada' : e.licence,
                [...e.taxa, ...e.types].join(', ')].filter(Boolean);
  p.textContent = bits.join(' · ');
  if (e.series) p.append(` · Parte de: ${e.series}`);
  if (e.link === 'sin acceso') { const d = document.createElement('span'); d.className = 'dead'; d.textContent = ' · enlace sin acceso en la última comprobación'; p.appendChild(d); }
  li.appendChild(p);
  // Hover: outline the entry's extent on the map (only when it is a box we can draw meaningfully).
  if (e.place_ok) {
    li.addEventListener('mouseenter', () => { gHit.replaceChildren();
      const [x1, y1] = px(e.bbox.w, e.bbox.n), [x2, y2] = px(e.bbox.e, e.bbox.s);
      el('rect', { x: x1, y: y1, width: Math.max(x2 - x1, 2), height: Math.max(y2 - y1, 2), class: 'hit' }, gHit); });
    li.addEventListener('mouseleave', () => gHit.replaceChildren());
  }
  return li;
}

function renderActive() {
  const box = $('active'); box.innerHTML = '';
  const add = (text, fn) => { const b = document.createElement('button'); b.textContent = text + ' ×'; b.setAttribute('aria-label', 'Quitar ' + text); b.onclick = fn; box.appendChild(b); };
  if (filt.q.length) add(`«${$('q').value.trim()}»`, () => { $('q').value = ''; filt.q = []; shown = PAGE; render(); });
  for (const key of ['taxa', 'flags', 'types']) for (const v of filt[key]) add(key === 'flags' ? FLAG_LABEL[v] : v, () => { filt[key].delete(v); shown = PAGE; render(); });
}

function renderPlace() {
  const n = selected.size, names = [...selected.values()].map(s => s.name);
  svg.classList.toggle('all', mode === 'all');
  for (const [id, m] of [['tab-all', 'all'], ['tab-muni', 'muni'], ['tab-area', 'area'], ['tab-point', 'point']]) {
    $(id).classList.toggle('on', mode === m); $(id).setAttribute('aria-selected', mode === m); }
  $('pointform').hidden = mode !== 'point';
  $('act-all').hidden = mode === 'all';
  $('act-clear').hidden = !placeActive();

  let title, desc, box = '';
  if (mode === 'all') {
    title = 'Todo el archipiélago';
    desc = 'Los 78 municipios: Isla Grande, Vieques, Culebra, Mona, Desecheo, Caja de Muertos y los cayos, y sus aguas. Para acotar, selecciona municipios, dibuja un área o busca por coordenadas.';
  } else if (mode === 'muni') {
    title = n === 0 ? 'Selecciona un municipio' : n === 1 ? names[0] : `${n} municipios`;
    desc = n === 0 ? 'Haz clic en uno; suma varios con Mayús.'
      : (n > 1 ? names.join(', ') + '. ' : '') + 'Se listan los conjuntos cuya extensión toca el rectángulo del municipio, así que los conjuntos de toda la isla aparecen también.';
  } else if (mode === 'area') {
    if (!area) {
      title = 'Dibuja un área';
      desc = 'Arrastra un rectángulo sobre el mapa, en tierra o en el mar. Sirve para una isla sola, como Mona, o un tramo de costa.';
    } else {
      const mid = (area.s + area.n) / 2 * Math.PI / 180;   // approximate size, for orientation only
      const kmx = (area.e - area.w) * 111.32 * Math.cos(mid), kmy = (area.n - area.s) * 110.57;
      title = 'Área dibujada';
      desc = `≈ ${kmx.toFixed(1)} × ${kmy.toFixed(1)} km. Se listan los conjuntos cuya extensión toca el área.`;
      box = `Oeste ${hemi(area.w, 'E', 'O', 3)} · Este ${hemi(area.e, 'E', 'O', 3)}<br>Sur ${hemi(area.s, 'N', 'S', 3)} · Norte ${hemi(area.n, 'N', 'S', 3)}`;
    }
  } else {
    if (!point) {
      title = 'Busca por coordenadas';
      desc = 'Pega un punto en el formato que tengas, o haz clic en el mapa, y elige un radio.';
    } else {
      const km = point.unit === 'km' ? point.r : point.r * KM_PER_MI;
      const other = point.unit === 'km' ? `${(point.r / KM_PER_MI).toFixed(2)} millas` : `${km.toFixed(2)} km`;
      title = 'Punto y radio';
      desc = `Conjuntos cuya extensión queda a menos de ${point.r} ${point.unit === 'km' ? 'km' : (point.r === 1 ? 'milla' : 'millas')} (${other}) del punto.`;
      box = `${hemi(point.lat, 'N', 'S')} · ${hemi(point.lon, 'E', 'O')}` + (point.notes.length ? `<br><span class="note">${point.notes.join(' ')}</span>` : '');
    }
  }
  $('ptitle').textContent = title;
  $('pdesc').textContent = desc;
  $('bbox').hidden = !box; $('bbox').innerHTML = box;
}

// ── 6. Selection on the map ───────────────────────────────────────────────────
function clearSel() { for (const s of selected.values()) { s.path.classList.remove('sel'); s.line.remove(); } selected.clear(); }
function add(m) { if (!selected.has(m.geoid)) { m.path.classList.add('sel'); selected.set(m.geoid, { name: m.name, path: m.path, bbox: m.bbox, line: el('path', { d: m.d, class: 'selline' }, gSel) }); } }
function clearShapes() { gDrag.replaceChildren(); area = null; point = null; }
function setMode(m) { if (m !== mode) { clearSel(); clearShapes(); $('coorderr').textContent = ''; } mode = m; shown = PAGE; render(); }

function toggle(geoid, multi) {
  if (mode !== 'muni') { clearShapes(); mode = 'muni'; }
  if (!multi) for (const [g, s] of selected) if (g !== geoid) { s.path.classList.remove('sel'); s.line.remove(); selected.delete(g); }
  if (selected.has(geoid)) { const s = selected.get(geoid); s.path.classList.remove('sel'); s.line.remove(); selected.delete(geoid); }
  else add(munis.find(m => m.geoid === geoid));
  shown = PAGE; render();
}

$('tab-all').onclick = () => setMode('all');
$('act-all').onclick = () => setMode('all');
$('tab-muni').onclick = () => setMode('muni');
$('tab-area').onclick = () => setMode('area');
$('tab-point').onclick = () => { setMode('point'); $('coords').focus(); };
$('act-clear').onclick = () => { const m = mode; mode = ''; setMode(m); };

// Draw a lat/long box
const toSvg = e => { const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse()); return [pt.x, pt.y]; };
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const toLonLat = (x, y) => [EXT.w + clamp(x, 0, W) / W * (EXT.e - EXT.w), EXT.n - clamp(y, 0, H) / H * (EXT.n - EXT.s)];   // inverse of px()
const r3 = v => Math.round(v * 1000) / 1000;   // 3 decimals ≈ 100 m: finer than anyone can drag
let start = null, dbox = null;
svg.addEventListener('pointerdown', e => { start = toSvg(e); dragged = false; });
svg.addEventListener('pointermove', e => {
  if (!start) return; const [x, y] = toSvg(e);
  if (!dbox && Math.hypot(x - start[0], y - start[1]) < 6) return;   // small movements are clicks, not drags
  if (!dbox) { svg.setPointerCapture(e.pointerId); gDrag.replaceChildren(); dbox = el('rect', { class: 'dragbox' }, gDrag); }
  const r = { x: Math.min(x, start[0]), y: Math.min(y, start[1]), width: Math.abs(x - start[0]), height: Math.abs(y - start[1]) };
  for (const k in r) dbox.setAttribute(k, r[k]);
});
svg.addEventListener('pointerup', e => {
  if (dbox) {
    const [x, y] = toSvg(e);
    const [w, nn] = toLonLat(Math.min(x, start[0]), Math.min(y, start[1]));
    const [ea, s] = toLonLat(Math.max(x, start[0]), Math.max(y, start[1]));
    clearSel(); point = null; mode = 'area';
    area = { w: r3(w), s: r3(s), e: r3(ea), n: r3(nn) };
    drawArea(); dbox = null; shown = PAGE; render();
    dragged = true; setTimeout(() => dragged = false, 0);
  }
  start = null;
});
function drawArea() {   // drawn on the rounded coordinates so what you see is exactly the filter
  gDrag.replaceChildren();
  const [ax, ay] = px(area.w, area.n), [bx, by] = px(area.e, area.s);
  el('rect', { x: ax, y: ay, width: bx - ax, height: by - ay, class: 'dragbox' }, gDrag);
}

// Point and radius. Reads the formats people paste: decimal degrees in either order, with or without
// N/S/E/W (or O for oeste), degrees-minutes-seconds, degrees-decimal-minutes, decimal commas with «;»,
// and Google/Apple Maps links. Anything it had to guess is reported back, never silently assumed.
function parseCoords(raw) {
  const notes = [];
  let s = raw.trim();
  if (!s) return { error: 'Escribe o pega unas coordenadas.' };
  const link = s.match(/(?:@|[?&](?:q|ll|query)=)(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)/);
  if (/^https?:|maps\./i.test(s) && link) s = `${link[1]}, ${link[2]}`;
  s = s.toUpperCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
       .replace(/[º˚]/g, '°').replace(/[′’‘´`]/g, "'").replace(/[″“”]/g, '"');
  if (s.includes(';')) s = s.split(';').map(p => p.replace(/,/g, '.')).join(' ');
  else if (/^\s*-?\d+,\d+\s+-?\d+,\d+\s*$/.test(s)) s = s.replace(/,/g, '.');
  s = s.replace(/\b(NORTE|NORTH)\b/g, ' N ').replace(/\b(SUR|SOUTH)\b/g, ' S ')
       .replace(/\b(ESTE|EAST)\b/g, ' E ').replace(/\b(OESTE|WEST)\b/g, ' W ')
       .replace(/[A-Z]{2,}/g, ' ')
       .replace(/O/g, 'W');
  const tokens = s.match(/-?\d+(?:\.\d+)?|[NSEW]/g) || [];
  const groups = []; let cur = { nums: [], hem: null };
  for (const t of tokens) {
    if (/[NSEW]/.test(t)) {
      if (!cur.nums.length) cur.hem = t;
      else if (!cur.hem) { cur.hem = t; groups.push(cur); cur = { nums: [], hem: null }; }
      else { groups.push(cur); cur = { nums: [], hem: t }; }
    } else cur.nums.push(Number(t));
  }
  if (cur.nums.length) groups.push(cur);
  if (groups.length === 1 && !groups[0].hem && [2, 4, 6].includes(groups[0].nums.length)) {
    const g = groups[0].nums, h = g.length / 2; groups.splice(0, 1, { nums: g.slice(0, h), hem: null }, { nums: g.slice(h), hem: null });
  }
  if (groups.length !== 2) return { error: 'No reconocimos dos coordenadas (latitud y longitud).' };
  const toDeg = g => { const [d, m = 0, sec = 0] = g.nums;
    if (g.nums.length > 3 || m < 0 || m >= 60 || sec < 0 || sec >= 60 || (g.nums.length > 1 && !Number.isInteger(d))) return NaN;
    const neg = d < 0 || g.hem === 'S' || g.hem === 'W';
    return (neg ? -1 : 1) * (Math.abs(d) + m / 60 + sec / 3600); };
  let [a, b] = groups;
  const isLat = g => g.hem === 'N' || g.hem === 'S', isLon = g => g.hem === 'E' || g.hem === 'W';
  if (isLon(a) || isLat(b)) [a, b] = [b, a];
  let lat = toDeg(a), lon = toDeg(b);
  if (Number.isNaN(lat) || Number.isNaN(lon)) return { error: 'Los minutos y segundos deben ser menores de 60.' };
  if (!a.hem && !b.hem && Math.abs(lat) > Math.abs(lon)) {
    // In Puerto Rico latitude is about 18 and longitude about 65–68, so the larger number is the longitude.
    [lat, lon] = [lon, lat]; [a, b] = [b, a];
    notes.push('Venía la longitud primero; la reconocimos por su valor.');
  }
  if (lon > 0 && b.hem !== 'E') { lon = -lon; notes.push(`Leímos ${Math.abs(lon)} como longitud oeste.`); }
  // Puerto Rico and its waters (roughly the EEZ): 16.5–20.5° N, 64–69° W.
  if (lat < 16.5 || lat > 20.5 || lon < -69 || lon > -64) return { error: `${hemi(lat, 'N', 'S')}, ${hemi(lon, 'E', 'O')} queda fuera de Puerto Rico y sus aguas.` };
  return { lat: Math.round(lat * 1e5) / 1e5, lon: Math.round(lon * 1e5) / 1e5, notes };
}

function searchPoint() {
  const p = parseCoords($('coords').value), r = Number($('radius').value);
  if (p.error) { $('coorderr').textContent = p.error; return; }
  if (!(r > 0 && r <= 100)) { $('coorderr').textContent = 'El radio debe estar entre 0.1 y 100.'; return; }
  $('coorderr').textContent = '';
  clearSel(); area = null; mode = 'point';
  point = { ...p, r, unit };
  drawPoint(); shown = PAGE; render();
}
function drawPoint() {
  // Circle: radius in km → degrees (latitude 110.57 km/°; longitude shrinks with cos(lat)).
  const km = point.unit === 'km' ? point.r : point.r * KM_PER_MI;
  const [cx, cy] = px(point.lon, point.lat);
  const rx = km / (111.32 * Math.cos(point.lat * Math.PI / 180)) / (EXT.e - EXT.w) * W, ry = km / 110.57 / (EXT.n - EXT.s) * H;
  gDrag.replaceChildren();
  el('ellipse', { cx, cy, rx, ry, class: 'dragbox' }, gDrag);
  el('circle', { cx, cy, r: 3.5, class: 'pin' }, gDrag);
}

$('pointform').addEventListener('submit', e => { e.preventDefault(); searchPoint(); });
$('radius').addEventListener('change', () => { if (point) searchPoint(); });
for (const btn of document.querySelectorAll('.units button')) btn.onclick = () => {
  unit = btn.dataset.u;
  for (const b of document.querySelectorAll('.units button')) b.classList.toggle('on', b === btn);
  if (point) searchPoint();
};
svg.addEventListener('click', e => {   // in «Coordenadas» mode a click on the map sets the point
  if (mode !== 'point' || dragged) return;
  const [lon, lat] = toLonLat(...toSvg(e));
  $('coords').value = `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
  searchPoint();
});

// ── 7. Text search ────────────────────────────────────────────────────────────
function setQuery(text) { $('q').value = text; filt.q = norm(text).split(/\s+/).filter(Boolean); shown = PAGE; render(); }
$('search').addEventListener('submit', e => { e.preventDefault(); setQuery($('q').value); $('explorar').scrollIntoView({ behavior: 'smooth' }); });
let qTimer = null;
$('q').addEventListener('input', () => { clearTimeout(qTimer); qTimer = setTimeout(() => setQuery($('q').value), 200); });
for (const a of document.querySelectorAll('.try a')) a.onclick = () => {
  if (a.dataset.q) setQuery(a.dataset.q);
  if (a.dataset.flag) { filt.flags.add(a.dataset.flag); shown = PAGE; render(); }
  $('explorar').scrollIntoView({ behavior: 'smooth' });
};
$('more').onclick = () => { shown += PAGE; render(); };

// ── 8. Shareable state in the address (#q=…&taxa=…&types=…&flags=…) ───────────
// Only the text and chip filters: a drawn area or point is not kept (yet).
function writeHash() {
  const p = new URLSearchParams();
  if ($('q').value.trim()) p.set('q', $('q').value.trim());
  for (const k of ['taxa', 'flags', 'types']) if (filt[k].size) p.set(k, [...filt[k]].join(','));
  const h = p.toString();
  history.replaceState(null, '', h ? '#' + h : location.pathname + location.search);
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (p.get('q')) { $('q').value = p.get('q'); filt.q = norm(p.get('q')).split(/\s+/).filter(Boolean); }
  for (const k of ['taxa', 'flags', 'types']) for (const v of (p.get(k) || '').split(',').filter(Boolean)) filt[k].add(v);
}

// ── 9. Download: links, licences and suggested citations (CSV, built in the browser) ──
// One row per catalog entry. Nothing is fetched: the user follows each link to the original data.
// Each row keeps its DOI or URL so the dataset is cited by its own identifier (AGENTS.md rule 1).
const csvCell = v => { const s = v == null ? '' : String(v); return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
function citation(e) {
  const who = e.authors ? e.authors.replace(/;\s*$/, '') : repoName(e.repo);
  const yr = e.published ?? 's. f.';             // «sin fecha»: the home repository gave no year
  return `${who} (${yr}). ${e.title}. ${repoName(e.repo)}. ${e.url}`;
}
$('download').onclick = () => {
  const { listed, unplaced } = window.__last;
  const rows = [...listed.map(e => [e, placeActive() ? 'en el lugar elegido' : 'todo el archipiélago']),
                ...(placeActive() ? unplaced.map(e => [e, 'ubicación desconocida o muy amplia']) : [])];
  const head = ['entry_id', 'titulo', 'enlace', 'repositorio', 'licencia', 'estado_del_enlace', 'autores', 'anio_publicacion',
                'anios_cubiertos', 'registros_pr_gbif', 'grupos', 'tipos', 'temas', 'serie', 'lugar', 'cita_sugerida'];
  const lines = [head.join(',')];
  for (const [e, where] of rows) lines.push([
    e.id, e.title, e.url, repoName(e.repo), e.licence, e.link, e.authors, e.published,
    e.years[0] == null ? '' : `${e.years[0]}-${e.years[1]}`, e.pr_records,   // empty = not in GBIF, never 0
    e.taxa.join('; '), e.types.join('; '), e.flags.join('; '), e.series, where, citation(e),
  ].map(csvCell).join(','));
  // How to cite the catalog itself (AGENTS.md rule 1), and what the search was, as trailing comment lines.
  const q = $('q').value.trim(), chosen = ['taxa', 'flags', 'types'].flatMap(k => [...filt[k]]);
  lines.push('', `# base-bio-bori, catálogo versión ${CAT.built} (reglas ${CAT.rules}). https://github.com/base-bio-bori/base-bio-bori`,
             `# Búsqueda: ${[q && '«' + q + '»', ...chosen, $('ptitle').textContent].filter(Boolean).join(' · ')}`,
             '# Cita cada conjunto por su propio DOI o enlace y respeta su licencia. «no indicada» no significa libre de uso.',
             '# registros_pr_gbif vacío = el conjunto no está en GBIF (no es cero).');
  const blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });   // BOM so Excel reads the accents
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
  a.download = `base-bio-bori_${CAT.built.slice(0, 10)}_${rows.length}-conjuntos.csv`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

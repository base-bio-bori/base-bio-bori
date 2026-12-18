// =============================================================================
// explorar.js — the Explorar page of base-bio-bori
// Purpose : Filter the catalog by place, text, taxon group, theme and data type; show the GBIF
//           record grid; list the matching datasets in four groups; export them as a CSV.
// Inputs  : ../data/catalog.json, ../data/grid.json (scripts/11_build_site_data.py),
//           ../data/pr_municipios.geojson, ../data/pr_costa.geojson (step 01). Map drawing: map.js.
// Outputs : a CSV built in the browser (nothing is sent anywhere)
// Language: the same script runs site/explorar/ (Spanish) and site/en/explore/ (English); t(es, en) picks
//           the text, tag() labels the Spanish data values. URL filters (#taxa=corales) keep the Spanish values,
//           so a shared link works in both languages.
// Groups  : where each matching dataset goes once a place is picked (decision 2026-12-05):
//   reg  «Registros en este lugar»  in GBIF, with records in the selected grid cells (count = those records)
//   est  «Estudios en este lugar»   not in GBIF; its extent is a site (< 1° wide) touching the place
//   isla «Cubren toda la isla»      not in GBIF; its extent is the island/archipelago (1–5° wide) touching the place
//   sin  «Sin ubicación precisa»    can't be placed: not in GBIF and the extent is wider, unknown or
//                                    crossing the antimeridian; or in GBIF with no records with
//                                    coordinates in the grid. Collapsed, but INCLUDED in the CSV.
//   A GBIF dataset whose grid records all lie outside the place is left out: we know it has none there.
// =============================================================================

// ⚙️ Settings -----------------------------------------------------------------
const PAGE = 20;                // rows shown per group before «y más…»
const KM_PER_MI = 1.609344;
const TAXA = ['aves', 'plantas', 'corales', 'peces', 'anfibios y reptiles', 'mamíferos', 'invertebrados', 'hongos', 'microorganismos'];
const FLAGS = ['invasoras', 'amenazadas', 'endémicas'];
const TYPES = ['registros', 'listas de especies', 'muestreos y monitoreo', 'rasgos', 'genética', 'movimiento'];
const { t, tag } = BBB;
const FLAG_LABEL = t({ invasoras: 'especies invasoras', amenazadas: 'especies amenazadas', endémicas: 'especies endémicas' },
                     { invasoras: 'invasive species', amenazadas: 'threatened species', endémicas: 'endemic species' });
const REPO_LABEL = { gbif: 'GBIF', obis: 'OBIS', zenodo: 'Zenodo', dryad: 'Dryad', pangaea: 'PANGAEA', dataverse: 'Harvard Dataverse', dataone: 'DataONE' };
const GROUPS = t({ reg: 'Registros en este lugar', est: 'Estudios en este lugar', isla: 'Cubren toda la isla', sin: 'Sin ubicación precisa' },
                 { reg: 'Records in this place', est: 'Studies in this place', isla: 'Cover the whole island', sin: 'No precise location' });

const $ = id => document.getElementById(id);
const { px, el, fmt, EXT, W, H, K } = BBB;
const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const repoName = r => { const [k, ...rest] = r.split(' '); return (REPO_LABEL[k] || k) + (rest.length ? ' ' + rest.join(' ') : ''); };
const hemi = (v, pos, neg, d = 4) => `${Math.abs(v).toFixed(d)}° ${v >= 0 ? pos : neg}`;

// ── State ─────────────────────────────────────────────────────────────────────
const svg = $('map'), tip = $('tip');
let CAT = null, GRID = null, G = null, munis = [], SYN = [], STOP = new Set();
let inGrid = new Set();        // catalog rows with any record in the grid
let mode = 'all';              // 'all' | 'muni' | 'area' | 'point'
const selected = new Map();    // geoid → {name, path, line, muni}
let area = null, point = null, unit = 'mi', dragged = false;
let corner = null;             // first corner of an area set by clicks, in SVG units
const filt = { q: [], taxa: new Set(), flags: new Set(), types: new Set(), sp: null };   // sp: the species chosen (see «Species search»)
const shown = { reg: PAGE, est: PAGE, isla: PAGE, sin: PAGE };
const muniCells = new Map();   // geoid → Set of grid cell indexes (computed when first selected)
let placeN = null;             // Map row → records in the selected cells (null = no place picked)
let last = null;               // the groups as last rendered, for the CSV

const LEGEND_SETS = t('<b>Lo que encontraste</b><i class="found"></i>registros en GBIF de esos conjuntos (celdas de ≈ 2 km; bloques de ≈ 10 km si son sobre todo de especies sensibles) <i class="site"></i>estudios en un sitio',
                      '<b>What you found</b><i class="found"></i>GBIF records from those datasets (≈ 2 km cells; ≈ 10 km blocks if mostly sensitive species) <i class="site"></i>studies at a site');
const LEGEND_SP = t('<b>Lo que encontraste</b><i class="found"></i>registros en GBIF de la especie (celdas de ≈ 2 km) <i class="site"></i>estudios en un sitio',
                    '<b>What you found</b><i class="found"></i>GBIF records of the species (≈ 2 km cells) <i class="site"></i>studies at a site');
const LEGEND_SP_BLOCK = t('<b>Lo que encontraste</b><i class="found"></i>registros en GBIF de la especie, en bloques de ≈ 10 km (especie sensible) <i class="site"></i>estudios en un sitio',
                          '<b>What you found</b><i class="found"></i>GBIF records of the species, in ≈ 10 km blocks (sensitive species) <i class="site"></i>studies at a site');
Promise.all([BBB.load(), BBB.getJSON('data/sinonimos.json')]).then(([[munisFC, coast, cat, grid], syn]) => {
  SYN = syn.groups; STOP = new Set(syn.stop);
  ({ g: G, munis } = BBB.drawBase(svg, munisFC, coast));
  // Here the map is a control, not a picture: a group of municipio buttons that screen readers can reach
  // (children of role="img" are hidden from them). WCAG 4.1.2.
  svg.setAttribute('role', 'group');
  svg.setAttribute('aria-label', t('Mapa de Puerto Rico: elige uno o más municipios', 'Map of Puerto Rico: choose one or more municipios'));
  for (const m of munis) {
    m.path.setAttribute('tabindex', 0);
    m.path.setAttribute('role', 'button'); m.path.setAttribute('aria-pressed', 'false');
    m.path.addEventListener('mousemove', e => { const r = svg.parentElement.getBoundingClientRect();
      tip.textContent = m.name; tip.style.left = (e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 14) + 'px'; tip.style.opacity = 1; });
    m.path.addEventListener('mouseleave', () => tip.style.opacity = 0);
    m.path.addEventListener('click', e => { if (dragged || mode === 'point' || mode === 'area') return; toggle(m.geoid, e.shiftKey); });   // area: clicks set corners
    m.path.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(m.geoid, e.shiftKey); } });
  }
  drawScale(); addEventListener('resize', drawScale);
  GRID = grid;
  for (const c of grid.cells) for (const [row] of c[4]) inGrid.add(row);
  for (const b of grid.blocks || []) for (const [row] of b[2]) inGrid.add(row);   // datasets mostly of sensitive species: 0.1° blocks only
  loadCatalog(cat);
  readState();
  render();
}).catch(err => {
  const msg = location.protocol === 'file:'
    ? t('No se pudo cargar: abre esta página desde un servidor (por ejemplo http://127.0.0.1:8765/site/explorar/), no como archivo.',
        'Could not load: open this page from a server (for example http://127.0.0.1:8765/site/en/explore/), not as a file.')
    : t('No se pudo cargar el catálogo o el mapa: ', 'Could not load the catalog or the map: ') + err.message;
  el('text', { x: W / 2, y: H / 2, class: 'lbl', 'text-anchor': 'middle' }, svg).textContent = msg;
  $('count').textContent = msg;
  console.error(err);
});

function drawScale() {   // 20 km at the map's current rendered width
  const w = 20 * W / ((EXT.e - EXT.w) * 111.32 * K) * svg.getBoundingClientRect().width / W;
  $('scale').innerHTML = `<span style="display:inline-block;vertical-align:middle;width:${w.toFixed(0)}px;height:5px;border:1px solid var(--ink);border-top:0;margin-right:8px"></span>20 km`;
}

// ── Catalog: rows → objects with a search text ────────────────────────────────
function loadCatalog(cat) {
  const F = cat.fields;
  const entries = cat.entries.map((row, i) => {
    const e = Object.fromEntries(F.map((f, j) => [f, row[j]]));
    e.row = i;
    if (e.box) { const [w, s, ea, n] = e.box; e.bbox = { w, s, e: ea, n }; }
    // Accent-insensitive haystack: title, keywords, authors, series, repository and the tags themselves.
    // Words only, padded with spaces, so a term can be matched at the start of a word (« ave» never hits «wave»).
    e.hay = ' ' + norm([e.title, e.keywords, e.authors, e.series, repoName(e.repo), ...e.taxa, ...e.types, ...e.flags,
                        ...[...e.taxa, ...e.types, ...e.flags].map(tag)].join(' '))   // the tags' English labels too (same words again on the Spanish page).replace(/[^a-z0-9]+/g, ' ') + ' ';
    return e;
  });
  CAT = { built: cat.built, rules: cat.rules_version, entries };
  makeChips('chips-taxa', TAXA, 'taxa', v => cap(tag(v)));
  makeChips('chips-flags', FLAGS, 'flags', v => cap(tag(v)));   // under the heading «Especies»: «Invasoras», not «Especies invasoras»
  makeChips('chips-types', TYPES, 'types', v => cap(tag(v)));
}

function makeChips(id, values, key, label) {
  for (const v of values) {
    const b = document.createElement('button');
    b.className = 'chip'; b.type = 'button'; b.dataset.key = key; b.dataset.v = v; b.setAttribute('aria-pressed', 'false');
    b.innerHTML = '<span></span><small></small>'; b.firstChild.textContent = label(v);
    b.onclick = () => { filt[key].has(v) ? filt[key].delete(v) : filt[key].add(v); resetPages(); render(); };
    $(id).appendChild(b);
  }
}
const resetPages = () => { for (const k in shown) shown[k] = PAGE; };

// ── Place: which grid cells, and where each entry goes ────────────────────────
const placeActive = () => (mode === 'muni' && selected.size > 0) || (mode === 'area' && !!area) || (mode === 'point' && !!point);
const boxesMeet = (a, b) => a.w <= b.e && a.e >= b.w && a.s <= b.n && a.n >= b.s;
const cellBox = c => ({ w: c[0], s: c[1], e: c[0] + GRID.grid_deg, n: c[1] + GRID.grid_deg });

function cellsOfMuni(m) {
  // A cell belongs to a municipio when its centre or a corner falls inside it (coastal cells count).
  if (!muniCells.has(m.geoid)) {
    const set = new Set(), d = GRID.grid_deg, rings = m.polys.flat(), b = m.bbox;
    GRID.cells.forEach((c, i) => {
      const cb = cellBox(c);
      if (!boxesMeet(cb, b)) return;
      const pts = [[c[0] + d / 2, c[1] + d / 2], [cb.w, cb.s], [cb.e, cb.s], [cb.w, cb.n], [cb.e, cb.n]];
      if (pts.some(([x, y]) => BBB.inRings(x, y, rings))) set.add(i);
    });
    muniCells.set(m.geoid, set);
  }
  return muniCells.get(m.geoid);
}

function pointKm(lon, lat) {   // distance from the search point, km (local flat-earth approximation)
  const dx = (lon - point.lon) * 111.32 * Math.cos(point.lat * Math.PI / 180), dy = (lat - point.lat) * 110.57;
  return Math.hypot(dx, dy);
}
function boxNearPoint(b) {     // nearest spot of a box to the point, within the radius
  const km = point.unit === 'km' ? point.r : point.r * KM_PER_MI;
  return pointKm(Math.min(Math.max(point.lon, b.w), b.e), Math.min(Math.max(point.lat, b.s), b.n)) <= km;
}

function selectedCells() {
  if (!placeActive()) return null;
  if (mode === 'muni') { const s = new Set(); for (const v of selected.values()) for (const i of cellsOfMuni(v.muni)) s.add(i); return s; }
  const s = new Set();
  GRID.cells.forEach((c, i) => { const b = cellBox(c); if (mode === 'area' ? boxesMeet(b, area) : boxNearPoint(b)) s.add(i); });
  return s;
}

function boxInPlace(b) {
  if (mode === 'muni') { for (const v of selected.values()) if (boxesMeet(b, v.muni.bbox)) return true; return false; }
  return mode === 'area' ? boxesMeet(b, area) : boxNearPoint(b);
}

// Where an entry goes, ignoring the text and chip filters. null = not in this place.
function groupOf(e) {
  if (e.gbif) {
    if (!placeActive()) return inGrid.has(e.row) || e.pr_records != null ? 'reg' : 'sin';
    if (placeN.has(e.row)) return 'reg';
    return inGrid.has(e.row) ? null : 'sin';     // its records are all elsewhere / it has none with coordinates
  }
  if (e.coverage === 'amplio') return 'sin';
  if (!placeActive()) return e.coverage === 'sitio' ? 'est' : 'isla';
  return boxInPlace(e.bbox) ? (e.coverage === 'sitio' ? 'est' : 'isla') : null;
}

// ── Filters (text and chips) ──────────────────────────────────────────────────
// Within a chip group ANY chosen value counts (aves OR peces); across groups ALL must hold
// (aves AND registros). Text: every word typed must be found, through its term group (see parseQuery).
const anyOf = (set, tags) => set.size === 0 || tags.some(t => set.has(t));
function matchesExcept(e, skip) {
  return (skip === 'q' || filt.q.every(alts => alts.some(t => hit(e.hay, t))))
      && (!filt.sp || spMatch(e))
      && (skip === 'taxa' || anyOf(filt.taxa, e.taxa))
      && (skip === 'flags' || anyOf(filt.flags, e.flags))
      && (skip === 'types' || anyOf(filt.types, e.types));
}

// ── Render ────────────────────────────────────────────────────────────────────
function render() {
  renderPlace();
  if (!CAT) return;

  // Records per entry inside the place (from the grid), once per render.
  const cells = selectedCells();
  if (cells) {
    placeN = new Map(); for (const i of cells) for (const [row, n] of GRID.cells[i][4]) placeN.set(row, (placeN.get(row) || 0) + n);
    // Block datasets count when one of the place's cells lies in their block (their records are for the ≈ 10 km block).
    const bl = new Set(); for (const i of cells) if ((GRID.cell_block || [])[i] >= 0) bl.add(GRID.cell_block[i]);
    for (const j of bl) for (const [row, n] of GRID.blocks[j][2]) placeN.set(row, (placeN.get(row) || 0) + n);
  }
  else placeN = null;
  const where = CAT.entries.map(groupOf);

  const groups = { reg: [], est: [], isla: [], sin: [] };
  for (const e of CAT.entries) { const w = where[e.row]; if (w && matchesExcept(e, null)) groups[w].push(e); }
  drawResults(groups);
  const recs = e => filt.sp ? spCount(e) : placeN ? placeN.get(e.row) : e.pr_records;
  const L = t('es', 'en');
  groups.reg.sort((a, b) => (recs(b) ?? -1) - (recs(a) ?? -1) || a.title.localeCompare(b.title, L));
  const newest = (a, b) => (b.years[1] ?? -1) - (a.years[1] ?? -1) || a.title.localeCompare(b.title, L);
  groups.est.sort(newest); groups.isla.sort(newest);
  groups.sin.sort((a, b) => (b.pr_records ?? -1) - (a.pr_records ?? -1) || a.title.localeCompare(b.title, L));
  last = groups;

  // Chip counts: how many datasets (all four groups) each chip would give, the other filters as they are.
  for (const b of document.querySelectorAll('.chip')) {
    const { key, v } = b.dataset, on = filt[key].has(v);
    let n = 0;
    for (const e of CAT.entries) if (where[e.row] && e[key].includes(v) && matchesExcept(e, key)) n++;
    b.setAttribute('aria-pressed', on); b.lastChild.textContent = fmt(n); b.disabled = !on && n === 0;
  }

  const total = Object.values(groups).reduce((s, g) => s + g.length, 0);
  $('count').innerHTML = '';
  $('count').append(total === 0 ? t('Ningún conjunto de datos ', 'No datasets ')
    : t(`${fmt(total)} ${total === 1 ? 'conjunto' : 'conjuntos'} de datos `, `${fmt(total)} ${total === 1 ? 'dataset' : 'datasets'} `));
  const sp = document.createElement('span');
  sp.textContent = placeActive() ? t('para el lugar elegido', 'for the chosen place') : t('del archipiélago', 'for the archipelago'); $('count').append(sp);
  const small = document.createElement('small');
  const PARTS = t({ reg: 'con registros en GBIF', est: 'estudios', isla: 'de toda la isla', sin: 'sin ubicación precisa' },
                  { reg: 'with GBIF records', est: 'studies', isla: 'island-wide', sin: 'with no precise location' });
  small.textContent = total === 0 ? t('Nada coincide con todo a la vez. Quita un filtro o amplía el lugar.', 'Nothing matches everything at once. Remove a filter or widen the place.')
    : Object.entries(groups).map(([k, g]) => `${fmt(g.length)} ${PARTS[k]}`).join(' · ');
  $('count').appendChild(small);
  if (filt.sp && cells && placeActive() && (filt.sp.cells || filt.sp.blocks)) {
    const here = document.createElement('small');
    if (filt.sp.cells) {
      let nc = 0; for (const i of cells) if (filt.sp.cells.has(i)) nc++;
      here.textContent = nc ? t(`${filt.sp.short}: con registros en GBIF en ${fmt(nc)} de las ${fmt(cells.size)} celdas de ≈ 2 km del lugar.`,
                                `${filt.sp.short}: GBIF records in ${fmt(nc)} of the place's ${fmt(cells.size)} ≈ 2 km cells.`)
        : t(`${filt.sp.short}: sin registros con coordenadas en GBIF en este lugar (lo que no quiere decir que no esté).`,
            `${filt.sp.short}: no GBIF records with coordinates in this place (which does not mean it is absent).`);
    } else here.textContent = t(`${filt.sp.short} es una especie sensible (amenazada o en una lista de conservación): su mapa se generaliza a bloques de ≈ 10 km y no se cruza con el lugar. Para datos precisos, contacta a quien tiene los datos.`,
                                `${filt.sp.short} is a sensitive species (threatened or on a conservation list): its map is generalised to ≈ 10 km blocks and is not matched against the place. For precise data, contact the data holder.`);
    $('count').appendChild(here);
  }
  $('download').disabled = total === 0;

  renderActive();
  gHitClear();
  for (const k of Object.keys(groups)) renderGroup(k, groups[k]);
  writeState();
}

// The map shows what was searched for, not record counts (decision 2026-12-05 19:10): with no text or
// chip filter it is the plain municipio map; with one, it marks where the matching datasets are:
//   · GBIF datasets: the ≈ 2 km cells where any of them has records (presence only, one colour)
//   · site studies: a dot at the centre of each study's extent
// Island-wide and unplaced datasets have no spot to mark; the list says so.
const filtering = () => !!filt.sp || filt.q.length > 0 || filt.taxa.size > 0 || filt.flags.size > 0 || filt.types.size > 0;
function drawResults(groups) {
  G.grid.replaceChildren();
  const on = filtering();
  $('legend').hidden = !on;
  if (!on) return;
  const sp = filt.sp;
  $('legend').innerHTML = sp && sp.blocks ? LEGEND_SP_BLOCK : sp && sp.cells ? LEGEND_SP : LEGEND_SETS;
  if (sp && sp.cells) BBB.drawGrid(G.grid, GRID, (c, i) => sp.cells.has(i) ? 1 : 0, 'cell found');
  else if (sp && sp.blocks) for (const [w, s] of sp.blocks) {        // never finer than 0.1° (AGENTS.md rule 3)
    const [x1, y1] = px(w, s + SP_BLOCK), [x2, y2] = px(w + SP_BLOCK, s);
    el('rect', { x: x1, y: y1, width: x2 - x1, height: y2 - y1, class: 'cell found' }, G.grid);
  }
  else {
    const rows = new Set(groups.reg.map(e => e.row));
    if (rows.size) BBB.drawGrid(G.grid, GRID, c => c[4].some(([r]) => rows.has(r)) ? 1 : 0, 'cell found');
    for (const [w, s, ent] of GRID.blocks || []) if (ent.some(([r]) => rows.has(r))) {   // never finer than 0.1° (AGENTS.md rule 3)
      const [x1, y1] = px(w, s + GRID.block_deg), [x2, y2] = px(w + GRID.block_deg, s);
      el('rect', { x: x1, y: y1, width: x2 - x1, height: y2 - y1, class: 'cell found' }, G.grid);
    }
  }
  for (const e of groups.est) {
    const [x, y] = px((e.bbox.w + e.bbox.e) / 2, (e.bbox.s + e.bbox.n) / 2);
    el('circle', { cx: x, cy: y, r: 3.2, class: 'site' }, G.grid);
  }
}

function renderGroup(k, list) {
  const box = $('g-' + k), ol = box.querySelector('ol'), more = box.querySelector('.more');
  box.querySelector('summary h3').textContent = k === 'reg' && !placeActive() ? t('Registros en GBIF', 'GBIF records') : k === 'est' && !placeActive() ? t('Estudios en sitios', 'Site studies') : GROUPS[k];
  box.querySelector('summary span').textContent = fmt(list.length);
  ol.innerHTML = '';
  if (!list.length) { const li = document.createElement('li'); li.className = 'empty'; li.textContent = t('Ninguno con estos filtros.', 'None with these filters.'); ol.appendChild(li); }
  for (const e of list.slice(0, shown[k])) ol.appendChild(row(e, k));
  more.hidden = list.length <= shown[k];
  more.textContent = t(`y ${fmt(list.length - shown[k])} más…`, `and ${fmt(list.length - shown[k])} more…`);
  more.onclick = () => { shown[k] += PAGE * 2; renderGroup(k, list); };
}

function row(e, k) {
  const li = document.createElement('li');
  const a = document.createElement('a'); a.href = e.url; a.target = '_blank'; a.rel = 'noopener';
  const ttl = document.createElement('strong'); ttl.textContent = e.title; a.appendChild(ttl); li.appendChild(a);
  const n = document.createElement('span'); n.className = 'n';
  const yrs = e.years[0] == null ? '' : e.years[0] === e.years[1] ? String(e.years[0]) : `${e.years[0]}–${e.years[1]}`;
  if (k === 'reg' && filt.sp && spCount(e) != null) n.innerHTML = `${fmt(spCount(e))}<small>${t('de', 'of')} ${filt.sp.short} ${t('en PR', 'in PR')}</small>`;
  else if (k === 'reg' && placeN) n.innerHTML = `${fmt(placeN.get(e.row))}<small>${t('registros aquí', 'records here')}</small>`;
  else if (e.gbif && e.pr_records != null) n.innerHTML = `${fmt(e.pr_records)}<small>${t('registros en PR', 'records in PR')}</small>`;
  else n.innerHTML = yrs ? `${yrs}<small>${t('años', 'years')}</small>` : `—<small>${t('sin años', 'no years')}</small>`;   // missing stays missing, never 0
  li.appendChild(n);
  const p = document.createElement('p');
  const bits = [repoName(e.repo), (e.gbif && yrs) ? yrs : '', e.licence === 'no indicada' ? t('licencia no indicada', 'licence not stated') : tag(e.licence),
                [...e.taxa, ...e.types].map(tag).join(', ')].filter(Boolean);
  p.textContent = bits.join(' · ');
  if (e.series) p.append(t(` · Parte de: ${e.series}`, ` · Part of: ${e.series}`));
  if (e.link === 'sin acceso') { const d = document.createElement('span'); d.className = 'dead'; d.textContent = t(' · enlace sin acceso en la última comprobación', ' · link unreachable at the last check'); p.appendChild(d); }
  li.appendChild(p);
  // Hover: outline the entry's extent on the map, when it is a box worth drawing.
  if (e.bbox && e.coverage !== 'amplio') {
    li.addEventListener('mouseenter', () => { gHitClear();
      const [x1, y1] = px(e.bbox.w, e.bbox.n), [x2, y2] = px(e.bbox.e, e.bbox.s);
      el('rect', { x: x1, y: y1, width: Math.max(x2 - x1, 3), height: Math.max(y2 - y1, 3), class: 'hit' }, G.hit); });
    li.addEventListener('mouseleave', gHitClear);
  }
  return li;
}
const gHitClear = () => G && G.hit.replaceChildren();

function renderActive() {
  const box = $('active'); box.innerHTML = '';
  const add = (text, fn) => { const b = document.createElement('button'); b.textContent = text + ' ×'; b.setAttribute('aria-label', t('Quitar ', 'Remove ') + text); b.onclick = fn; box.appendChild(b); };
  if (filt.sp) add(`${t('Especie', 'Species')}: ${filt.sp.label}`, () => { filt.sp = null; resetPages(); render(); });
  if (filt.q.length) add(t(`«${$('q').value.trim()}»`, `“${$('q').value.trim()}”`), () => { $('q').value = ''; filt.q = []; resetPages(); render(); });
  for (const key of ['taxa', 'flags', 'types']) for (const v of filt[key]) add(key === 'flags' ? FLAG_LABEL[v] : tag(v), () => { filt[key].delete(v); resetPages(); render(); });
}

function renderPlace() {
  const n = selected.size, names = [...selected.values()].map(s => s.name);
  svg.classList.toggle('all', mode === 'all');
  for (const [id, m] of [['tab-all', 'all'], ['tab-muni', 'muni'], ['tab-area', 'area'], ['tab-point', 'point']]) {
    $(id).classList.toggle('on', mode === m); $(id).setAttribute('aria-pressed', mode === m); }
  for (const m of munis) m.path.setAttribute('aria-pressed', selected.has(m.geoid));
  $('pointform').hidden = mode !== 'point';
  $('shifthint').hidden = mode !== 'muni';
  $('act-all').hidden = mode === 'all';
  $('act-clear').hidden = !placeActive();
  let title, desc, box = '';
  const WEST = t('O', 'W');   // oeste / west
  if (mode === 'all') {
    title = t('Todo el archipiélago', 'The whole archipelago');
    desc = t('Los 78 municipios y sus aguas: Isla Grande, Vieques, Culebra, Mona, Desecheo, Caja de Muertos y los cayos. Para acotar, haz clic en un municipio, dibuja un área o busca por coordenadas.',
             'All 78 municipios and their waters: the main island, Vieques, Culebra, Mona, Desecheo, Caja de Muertos and the cays. To narrow it down, click a municipio, draw an area or search by coordinates.');
  } else if (mode === 'muni') {
    title = n === 0 ? t('Selecciona un municipio', 'Select a municipio') : n === 1 ? names[0] : `${n} municipios`;
    desc = n === 0 ? t('Haz clic en un municipio del mapa.', 'Click a municipio on the map.') : n > 1 ? names.join(', ') + '.' : '';
  } else if (mode === 'area') {
    if (!area) { title = t('Dibuja un área', 'Draw an area');
      desc = corner ? t('Ahora haz clic en la esquina opuesta.', 'Now click the opposite corner.')
        : t('Arrastra un rectángulo sobre el mapa, en tierra o en el mar, o haz clic en dos esquinas opuestas. Sirve para una isla sola, como Mona, o un tramo de costa.',
            'Drag a rectangle on the map, on land or at sea, or click two opposite corners. Useful for a single island, such as Mona, or a stretch of coast.'); }
    else {
      const mid = (area.s + area.n) / 2 * Math.PI / 180;   // approximate size, for orientation only
      title = t('Área dibujada', 'Drawn area');
      desc = `≈ ${((area.e - area.w) * 111.32 * Math.cos(mid)).toFixed(1)} × ${((area.n - area.s) * 110.57).toFixed(1)} km.`;
      box = t(`Oeste ${hemi(area.w, 'E', 'O', 3)} · Este ${hemi(area.e, 'E', 'O', 3)}<br>Sur ${hemi(area.s, 'N', 'S', 3)} · Norte ${hemi(area.n, 'N', 'S', 3)}`,
              `West ${hemi(area.w, 'E', 'W', 3)} · East ${hemi(area.e, 'E', 'W', 3)}<br>South ${hemi(area.s, 'N', 'S', 3)} · North ${hemi(area.n, 'N', 'S', 3)}`);
    }
  } else {
    if (!point) { title = t('Busca por coordenadas', 'Search by coordinates');
      desc = t('Pega un punto en el formato que tengas, o haz clic en el mapa, y elige un radio.', 'Paste a point in whatever format you have, or click the map, and choose a radius.'); }
    else {
      const km = point.unit === 'km' ? point.r : point.r * KM_PER_MI;
      const other = point.unit === 'km' ? `${(point.r / KM_PER_MI).toFixed(2)} ${t('millas', 'miles')}` : `${km.toFixed(2)} km`;
      const unitName = point.unit === 'km' ? 'km' : point.r === 1 ? t('milla', 'mile') : t('millas', 'miles');
      title = t('Punto y radio', 'Point and radius');
      desc = t(`A menos de ${point.r} ${unitName} (${other}) del punto. Los registros se cuentan por celdas de ≈ 2 km que tocan el círculo.`,
               `Within ${point.r} ${unitName} (${other}) of the point. Records are counted by the ≈ 2 km cells that touch the circle.`);
      box = `${hemi(point.lat, 'N', 'S')} · ${hemi(point.lon, 'E', WEST)}` + (point.notes.length ? `<br><span class="note">${point.notes.join(' ')}</span>` : '');
    }
  }
  if (placeFromText && placeActive() && (mode === 'muni' || mode === 'area'))
    desc = t(`Elegido por tu búsqueda («${placeFromText}»). `, `Chosen from your search (“${placeFromText}”). `) + desc;
  $('ptitle').textContent = title; $('pdesc').textContent = desc;
  $('bbox').hidden = !box; $('bbox').innerHTML = box;
}

// ── Selection on the map ──────────────────────────────────────────────────────
function clearSel() { for (const s of selected.values()) { s.path.classList.remove('sel'); s.line.remove(); } selected.clear(); }
function addMuni(m) { if (!selected.has(m.geoid)) { m.path.classList.add('sel'); selected.set(m.geoid, { name: m.name, path: m.path, muni: m, line: el('path', { d: m.d, class: 'selline' }, G.sel) }); } }
function clearShapes() { G.drag.replaceChildren(); area = null; point = null; corner = null; }
function setMode(m) { placeFromText = ''; if (m !== mode) { clearSel(); clearShapes(); $('coorderr').textContent = ''; } mode = m; resetPages(); render(); }
function toggle(geoid, multi) {
  placeFromText = '';
  if (mode !== 'muni') { clearShapes(); mode = 'muni'; }
  if (!multi) for (const [g, s] of selected) if (g !== geoid) { s.path.classList.remove('sel'); s.line.remove(); selected.delete(g); }
  if (selected.has(geoid)) { const s = selected.get(geoid); s.path.classList.remove('sel'); s.line.remove(); selected.delete(geoid); }
  else addMuni(munis.find(m => m.geoid === geoid));
  resetPages(); render();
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
  if (!start || !G) return; const [x, y] = toSvg(e);
  if (!dbox && Math.hypot(x - start[0], y - start[1]) < 6) return;   // small movements are clicks, not drags
  if (!dbox) { svg.setPointerCapture(e.pointerId); G.drag.replaceChildren(); dbox = el('rect', { class: 'dragbox' }, G.drag); }
  const r = { x: Math.min(x, start[0]), y: Math.min(y, start[1]), width: Math.abs(x - start[0]), height: Math.abs(y - start[1]) };
  for (const k in r) dbox.setAttribute(k, r[k]);
});
function setArea([x1, y1], [x2, y2]) {   // two opposite corners, in SVG units → the area filter
  const [w, nn] = toLonLat(Math.min(x1, x2), Math.min(y1, y2));
  const [ea, s] = toLonLat(Math.max(x1, x2), Math.max(y1, y2));
  clearSel(); point = null; corner = null; mode = 'area';
  area = { w: r3(w), s: r3(s), e: r3(ea), n: r3(nn) };
  G.drag.replaceChildren();   // redrawn on the rounded coordinates so what you see is exactly the filter
  const [ax, ay] = px(area.w, area.n), [bx, by] = px(area.e, area.s);
  el('rect', { x: ax, y: ay, width: bx - ax, height: by - ay, class: 'dragbox' }, G.drag);
  resetPages(); render();
}
svg.addEventListener('pointerup', e => {
  if (dbox) {
    setArea(start, toSvg(e)); dbox = null;
    dragged = true; setTimeout(() => dragged = false, 0);
  }
  start = null;
});
// Without dragging: in «Dibujar un área» two clicks set opposite corners. Dragging must never be the only way
// (WCAG 2.5.7), and some people cannot hold a button down while moving.
svg.addEventListener('click', e => {
  if (mode !== 'area' || dragged || !G) return;
  const p = toSvg(e);
  if (!corner || area) { area = null; corner = p; G.drag.replaceChildren(); el('circle', { cx: p[0], cy: p[1], r: 4, class: 'pin' }, G.drag); render(); }
  else setArea(corner, p);
});

// Point and radius. Reads the formats people paste: decimal degrees in either order, with or without
// N/S/E/W (or O for oeste), degrees-minutes-seconds, degrees-decimal-minutes, decimal commas with «;»,
// and Google/Apple Maps links. Anything it had to guess is reported back, never silently assumed.
function parseCoords(raw) {
  const notes = [];
  let s = raw.trim();
  if (!s) return { error: t('Escribe o pega unas coordenadas.', 'Type or paste some coordinates.') };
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
  if (groups.length !== 2) return { error: t('No reconocimos dos coordenadas (latitud y longitud).', 'We could not find two coordinates (latitude and longitude).') };
  const toDeg = g => { const [d, m = 0, sec = 0] = g.nums;
    if (g.nums.length > 3 || m < 0 || m >= 60 || sec < 0 || sec >= 60 || (g.nums.length > 1 && !Number.isInteger(d))) return NaN;
    const neg = d < 0 || g.hem === 'S' || g.hem === 'W';
    return (neg ? -1 : 1) * (Math.abs(d) + m / 60 + sec / 3600); };
  let [a, b] = groups;
  const isLat = g => g.hem === 'N' || g.hem === 'S', isLon = g => g.hem === 'E' || g.hem === 'W';
  if (isLon(a) || isLat(b)) [a, b] = [b, a];
  let lat = toDeg(a), lon = toDeg(b);
  if (Number.isNaN(lat) || Number.isNaN(lon)) return { error: t('Los minutos y segundos deben ser menores de 60.', 'Minutes and seconds must be less than 60.') };
  if (!a.hem && !b.hem && Math.abs(lat) > Math.abs(lon)) {
    // In Puerto Rico latitude is about 18 and longitude about 65–68, so the larger number is the longitude.
    [lat, lon] = [lon, lat]; [a, b] = [b, a];
    notes.push(t('Venía la longitud primero; la reconocimos por su valor.', 'The longitude came first; we recognised it by its value.'));
  }
  if (lon > 0 && b.hem !== 'E') { lon = -lon; notes.push(t(`Leímos ${Math.abs(lon)} como longitud oeste.`, `We read ${Math.abs(lon)} as west longitude.`)); }
  // Puerto Rico and its waters (roughly the EEZ): 16.5–20.5° N, 64–69° W.
  if (lat < 16.5 || lat > 20.5 || lon < -69 || lon > -64) return { error: t(`${hemi(lat, 'N', 'S')}, ${hemi(lon, 'E', 'O')} queda fuera de Puerto Rico y sus aguas.`, `${hemi(lat, 'N', 'S')}, ${hemi(lon, 'E', 'W')} is outside Puerto Rico and its waters.`) };
  return { lat: Math.round(lat * 1e5) / 1e5, lon: Math.round(lon * 1e5) / 1e5, notes };
}

function searchPoint() {
  const p = parseCoords($('coords').value), r = Number($('radius').value);
  if (p.error) { $('coorderr').textContent = p.error; return; }
  if (!(r > 0 && r <= 100)) { $('coorderr').textContent = t('El radio debe estar entre 0.1 y 100.', 'The radius must be between 0.1 and 100.'); return; }
  $('coorderr').textContent = '';
  clearSel(); area = null; mode = 'point';
  point = { ...p, r, unit };
  // Circle: radius in km → degrees (latitude 110.57 km/°; longitude shrinks with cos(lat)).
  const km = unit === 'km' ? r : r * KM_PER_MI;
  const [cx, cy] = px(point.lon, point.lat);
  const rx = km / (111.32 * Math.cos(point.lat * Math.PI / 180)) / (EXT.e - EXT.w) * W, ry = km / 110.57 / (EXT.n - EXT.s) * H;
  G.drag.replaceChildren();
  el('ellipse', { cx, cy, rx, ry, class: 'dragbox' }, G.drag);
  el('circle', { cx, cy, r: 3.5, class: 'pin' }, G.drag);
  resetPages(); render();
}
$('pointform').addEventListener('submit', e => { e.preventDefault(); searchPoint(); });
$('radius').addEventListener('change', () => { if (point) searchPoint(); });
for (const btn of document.querySelectorAll('.units button')) btn.onclick = () => {
  unit = btn.dataset.u;
  for (const b of document.querySelectorAll('.units button')) { b.classList.toggle('on', b === btn); b.setAttribute('aria-pressed', b === btn); }
  if (point) searchPoint();
};
svg.addEventListener('click', e => {   // in «Coordenadas» mode a click on the map sets the point
  if (mode !== 'point' || dragged) return;
  const [lon, lat] = toLonLat(...toSvg(e));
  $('coords').value = `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
  searchPoint();
});

// ── Text search ───────────────────────────────────────────────────────────────
// Bilingual search. Catalog metadata is mostly English, so each word typed is expanded through the term
// groups in data/sinonimos.json: «pájaro» also looks for bird*, ave, aves, avian…; «bird» also for pájaro*.
// A word in no group is matched as a word start (coqui → Coqui, coquis). Plurals: «pájaros» → «pajaro».
// Each word becomes a list of alternatives; every word must find one of its alternatives.
const hit = (hay, t) => t.endsWith('*') ? hay.includes(' ' + t.slice(0, -1)) : hay.includes(' ' + t + ' ');
function parseQuery(text) {
  let s = ' ' + norm(text).replace(/[^a-z0-9*\s]+/g, ' ').replace(/\s+/g, ' ') + ' ';
  const out = [];
  for (const g of SYN) for (const t of g) if (t.includes(' ')) {            // phrases first: «agua dulce», «en peligro»
    const ph = t.replace(/\*$/, '');
    if (s.includes(' ' + ph)) { out.push(g); s = s.replace(ph, ' '); }
  }
  for (const w of s.split(' ').filter(w => w && !STOP.has(w))) {
    const forms = [w, w.replace(/es$/, ''), w.replace(/s$/, '')];
    const g = SYN.find(g => g.some(t => t.endsWith('*') ? forms.some(f => f.startsWith(t.slice(0, -1))) : forms.includes(t)));
    out.push(g || [w + '*']);
  }
  return out;
}
function setQuery(text) {
  $('q').value = text;
  const { rest, places } = findPlaces(text);
  applyPlaces(places);
  filt.q = parseQuery(rest);
  resetPages(); render();
  // As typed when possible (GBIF ranks «coquí» and «coqui» differently). A query that is only a place name is
  // still offered as a species too: «manatí» is a municipio and the manatee.
  suggestSpecies(places.length && rest ? rest : text);
}

// ── Place names in the search box ─────────────────────────────────────────────
// A municipio name typed in the box («isabela», «cabo rojo») selects it on the map instead of being
// searched as text, and the place panel says so. Mona, Desecheo and Caja de Muertos (islands inside
// Mayagüez and Ponce) select a box around the island. Applied once per new set of names, so editing the
// rest of the query never undoes a selection made on the map.
const ISLANDS = { 'isla de mona': 'Mona', 'mona island': 'Mona', 'mona': 'Mona', 'desecheo': 'Desecheo', 'isla desecheo': 'Desecheo', 'desecheo island': 'Desecheo',
                  'caja de muertos': 'Caja de Muertos' };   // English names too, for site/en/explore/
let lastPlaces = '', placeFromText = '';
function findPlaces(text) {
  let s = ' ' + norm(text).replace(/[^a-z0-9\s]+/g, ' ').replace(/\s+/g, ' ') + ' ';
  const places = [];
  const names = [...munis.map(m => [norm(m.name), m]), ...Object.entries(ISLANDS)].sort((a, b) => b[0].length - a[0].length);
  for (const [nm, target] of names) if (s.includes(' ' + nm + ' ')) { if (!places.includes(target)) places.push(target); s = s.replace(' ' + nm + ' ', ' '); }
  return { rest: s.trim(), places };
}
function islandBox(name) {   // the island's own polygon part, from the municipio geometry (as for the map labels)
  const test = { 'Mona': ['Mayagüez', p => p.cx < -67.7], 'Desecheo': ['Mayagüez', p => p.cx > -67.6 && p.cx < -67.4], 'Caja de Muertos': ['Ponce', p => p.cy < 17.93] }[name];
  const m = munis.find(m => m.name === test[0]);
  for (const poly of m.polys) {
    const xs = poly[0].map(c => c[0]), ys = poly[0].map(c => c[1]);
    const b = { w: Math.min(...xs), e: Math.max(...xs), s: Math.min(...ys), n: Math.max(...ys) };
    if (test[1]({ cx: (b.w + b.e) / 2, cy: (b.s + b.n) / 2 })) { const pad = 0.01; return { w: b.w - pad, e: b.e + pad, s: b.s - pad, n: b.n + pad }; }
  }
}
function applyPlaces(places) {
  const key = places.map(p => typeof p === 'string' ? p : p.geoid).join('|');
  if (key === lastPlaces) return;
  lastPlaces = key;
  if (!places.length) return;
  clearSel(); clearShapes();
  const islands = places.filter(p => typeof p === 'string'), ms = places.filter(p => typeof p !== 'string');
  if (ms.length) { mode = 'muni'; ms.forEach(addMuni); }
  else {
    const bs = islands.map(islandBox);
    area = { w: Math.min(...bs.map(b => b.w)), e: Math.max(...bs.map(b => b.e)), s: Math.min(...bs.map(b => b.s)), n: Math.max(...bs.map(b => b.n)) };
    mode = 'area';
    const [ax, ay] = px(area.w, area.n), [bx, by] = px(area.e, area.s);
    el('rect', { x: ax, y: ay, width: bx - ax, height: by - ay, class: 'dragbox' }, G.drag);
  }
  placeFromText = places.map(p => typeof p === 'string' ? p : p.name).join(', ');
}

// ── Species search: our species index first, GBIF live as the fallback ───────
// Dataset metadata rarely names the species inside, so a name typed is also looked up as a species.
// A. The species index (scripts/07, 08 and 10, written by 11 → data/species/): every species with GBIF records in Puerto
//    Rico, with its Spanish and English common names (GBIF's, plus Puerto Rican sources and iNaturalist), its datasets and its ≈ 2 km cells. A search loads
//    one slice, names/n_<first 3 letters of the first word>.json; choosing a species loads one detail file,
//    sp/<id % buckets>.json. Nothing is sent anywhere. Sensitive species (IUCN CR/EN/VU, or on a list of step 08) come as 0.1° blocks.
// B. If the index is missing or has no match (genera, families, names it lacks), GBIF is asked live:
//   1. GBIF backbone: scientific names (species/suggest) and common names (species/search, vernacular)
//   2. kept only if GBIF has records of it in Puerto Rico (country = PR), most records first
//   3. choosing one asks which GBIF datasets hold it in Puerto Rico (facet datasetKey) and filters the
//      list to those catalog entries, plus any entry whose own text names it.
// Common names are shown in Spanish, then English. Sent to GBIF: the words typed (not the place).
// Nothing is stored. If GBIF can't be reached, the text search still works and the page says so.
const API = 'https://api.gbif.org/v1', BACKBONE = 'd7dddbf4-2cf0-4f39-9b2a-bb099caae36c';
const RANKS = ['SPECIES', 'SUBSPECIES', 'GENUS', 'FAMILY', 'ORDER', 'CLASS'];
const RANK_LABEL = t({ SPECIES: 'especie', SUBSPECIES: 'subespecie', GENUS: 'género', FAMILY: 'familia', ORDER: 'orden', CLASS: 'clase' },
                     { SPECIES: 'species', SUBSPECIES: 'subspecies', GENUS: 'genus', FAMILY: 'family', ORDER: 'order', CLASS: 'class' });
const SP_BLOCK = 0.1;                                               // must match SENSITIVE_BLOCK_DEG in step 11
const cache = new Map();
let SPMETA;                                                         // undefined: not asked yet; null: no index
const spMeta = () => SPMETA !== undefined ? Promise.resolve(SPMETA)
  : BBB.getJSON('data/species/meta.json').then(m => (SPMETA = m)).catch(() => (SPMETA = null));
const spFile = path => {                                            // a missing slice is an empty slice
  if (!cache.has(path)) cache.set(path, BBB.getJSON(path).catch(() => null));
  return cache.get(path);
};
const words = t => norm(t).replace(/[^a-z0-9]+/g, ' ').trim();
// Index rows: [id, scientific name, [Spanish], [English], PR records, group, rank, IUCN, [lists]]. Every word typed must
// start a word of one name. Exact names first, then names that start with what was typed, then by records.
const LIST_LABEL = { 'ESA': 'ESA', 'FWS-SOC': t('FWS especie de interés', 'FWS species of concern'), 'DRNA-6766': t('DRNA Reglamento 6766', 'DRNA Regulation 6766'),
                     'PRSWAP-2025': t('DRNA prioridad de conservación (borrador 2025)', 'DRNA conservation priority (2025 draft)') };
const statusText = c => [c.iucn ? `${t('UICN', 'IUCN')} ${c.iucn}` : '', ...(c.lists || []).map(l => LIST_LABEL[l] || l)].filter(Boolean).join(' · ');
const SP_KIND_WORDS = new Set(['pajaro', 'pajaros', 'ave', 'aves', 'arbol', 'arboles', 'planta', 'plantas', 'pez', 'peces',
                               'bird', 'birds', 'tree', 'trees', 'plant', 'plants', 'fish']);   // accents already removed by words()
async function indexSuggest(text) {
  const meta = await spMeta();
  if (!meta) return null;
  let ws = words(text).split(' ').filter(w => w.length >= meta.name_prefix_len);
  if (ws.some(w => !STOP.has(w))) ws = ws.filter(w => !STOP.has(w));
  // Words that only say what kind of organism («pájaro carpintero», «árbol de roble») are dropped when the whole phrase
  // finds nothing: most names leave them out, but some keep them («pájaro bobo»), so the phrase as typed is tried first.
  const tries = [ws];
  if (ws.some(w => SP_KIND_WORDS.has(w)) && ws.some(w => !SP_KIND_WORDS.has(w))) tries.push(ws.filter(w => !SP_KIND_WORDS.has(w)));
  const out = [];
  for (const tw of tries) {
    const key = tw.find(w => !(meta.skip_words || []).includes(w));   // filler words have no slice
    if (!key) continue;
    const rows = await spFile(`data/species/names/n_${key.slice(0, meta.name_prefix_len)}.json`) || [];
    const q = tw.join(' ');
    for (const r of rows) {
      let best = 9;
      for (const nm of [r[1], ...r[2], ...r[3]]) {
        const h = ' ' + words(nm) + ' ';
        if (!tw.every(w => h.includes(' ' + w))) continue;
        best = Math.min(best, h.trim() === q ? 0 : h.startsWith(' ' + q) ? 1 : 2);
      }
      if (best < 9) out.push([best, r]);
    }
    if (out.length) break;
  }
  if (!out.length) return ws.length ? [] : null;
  out.sort((a, b) => a[0] - b[0] || b[1][4] - a[1][4]);
  // Names come in display order (step 11: Puerto Rican sources first, then GBIF's, then iNaturalist's).
  // src: name → its source for names that aren't GBIF's alone (r[9]), to say where a shown name comes from.
  return out.slice(0, 6).map(([, r]) => ({ id: r[0], name: r[1], es: r[2], en: r[3], src: new Map((r[9] || []).map(m => [m[1], m[2]])),
                                         n: r[4], group: r[5], rank: r[6], iucn: r[7], lists: r[8] || [] }));
}
const gbif = path => {
  if (!cache.has(path)) cache.set(path, fetch(API + path)
    .then(r => { if (!r.ok) throw new Error('GBIF HTTP ' + r.status); return r.json(); })
    .catch(err => { cache.delete(path); throw err; }));
  return cache.get(path);
};
const pick = (names, lang) => [...new Set(names.filter(v => v.language === lang).map(v => v.vernacularName.trim()))];
let suggestSeq = 0;
async function suggestSpecies(text) {
  const box = $('sugg'), seq = ++suggestSeq;
  const q = text.trim();
  if (filt.sp || q.length < 3) { box.hidden = true; return; }
  await new Promise(r => setTimeout(r, 350));                     // wait for the typing to settle
  if (seq !== suggestSeq) return;
  try {
    const fromIndex = await indexSuggest(q);
    if (seq !== suggestSeq) return;
    if (fromIndex && fromIndex.length) { showSuggestions(fromIndex, t('En Puerto Rico, según el índice de especies (registros de GBIF):', 'In Puerto Rico, according to the species index (GBIF records):'),
      t('Nombres comunes de GBIF, iNaturalist, eBird y fuentes de Puerto Rico (DRNA; Little y Woodbury 1980; Sea Grant 2011; Dennis 2000), en español e inglés; aún faltan muchos nombres locales. Elige uno para ver los conjuntos que lo tienen y dónde hay registros.',
        'Common names from GBIF, iNaturalist, eBird and Puerto Rican sources (DRNA; Little & Woodbury 1980; Sea Grant 2011; Dennis 2000), in Spanish and English; many local names are still missing. Choose one to see the datasets that hold it and where it has records.')); return; }
    const enc = encodeURIComponent(q);
    const [sci, ver] = await Promise.all([
      gbif(`/species/suggest?q=${enc}&datasetKey=${BACKBONE}&limit=10`),
      gbif(`/species/search?q=${enc}&qField=VERNACULAR&datasetKey=${BACKBONE}&limit=20`).then(d => d.results),
    ]);
    // Up to 7 from each list, alternating, so neither scientific nor common names crowd the other out.
    const cands = new Map();                                        // accepted key → candidate
    const take = (list, max) => { let n = 0; for (const r of list) {
      if (n >= max) break;
      if (!RANKS.includes(r.rank)) continue;
      const key = r.acceptedKey || r.key;                           // synonyms point to the accepted name
      if (!cands.has(key)) { cands.set(key, { key, rank: r.rank, name: r.acceptedKey ? null : r.canonicalName }); n++; }
    } };
    take(ver, 7); take(sci, 7);
    const list = await Promise.all([...cands.values()].map(async c => {
      const [occ, sp, vn] = await Promise.all([
        gbif(`/occurrence/search?taxonKey=${c.key}&country=PR&limit=0`),
        c.name ? null : gbif(`/species/${c.key}`),
        gbif(`/species/${c.key}/vernacularNames?limit=200`),
      ]);
      return { ...c, name: c.name || sp.canonicalName, rank: sp ? sp.rank : c.rank, n: occ.count, es: pick(vn.results, 'spa'), en: pick(vn.results, 'eng') };
    }));
    if (seq !== suggestSeq) return;
    const found = list.filter(c => c.n > 0).sort((a, b) => b.n - a.n).slice(0, 6);
    showSuggestions(found, t('En Puerto Rico, según GBIF (consulta en vivo):', 'In Puerto Rico, according to GBIF (live lookup):'),
      t('Nombres comunes de GBIF, en español e inglés (nombres que no están en nuestro índice: sin fuentes de Puerto Rico). Elige uno para ver los conjuntos que lo tienen.',
        'Common names from GBIF, in Spanish and English (names not in our index: no Puerto Rican sources). Choose one to see the datasets that hold it.'));
  } catch (err) {
    if (seq !== suggestSeq) return;
    box.innerHTML = `<p class="fine">${t('No pudimos consultar GBIF ahora para buscar especies; la búsqueda por texto sigue funcionando.', 'We could not reach GBIF to look up species just now; text search still works.')}</p>`;
    box.hidden = false; console.error(err);
  }
}
function showSuggestions(found, head, fine) {
  const box = $('sugg');
  box.innerHTML = '';
  if (!found.length) { box.hidden = true; return; }
  const h = document.createElement('p'); h.textContent = head; box.appendChild(h);
  for (const c of found) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'sp';
    b.innerHTML = '<i></i><span></span><small></small>';
    b.children[0].textContent = c.name;
    const shown = (BBB.EN ? [c.en[0], c.es[0]] : [c.es[0], c.en[0]]).filter(Boolean);   // the page's language first
    b.children[1].textContent = shown.join(' · ');
    const from = [...new Set(shown.map(n => c.src && c.src.get(n)).filter(Boolean))];   // sources beyond GBIF, if the shown names come from them
    b.children[2].textContent = [RANK_LABEL[c.rank] || (c.rank || '').toLowerCase(), `${fmt(c.n)} ${t('registros', 'records')}`, statusText(c),
                                 from.length ? t('nombre: ', 'name: ') + from.join(', ') : ''].filter(Boolean).join(' · ');
    b.onclick = () => chooseSpecies(c);
    box.appendChild(b);
  }
  const note = document.createElement('p'); note.className = 'fine'; note.textContent = fine; box.appendChild(note);
  box.hidden = false;
}
// GBIF datasetKey → catalog row, for live lookups (the index already speaks in catalog rows).
let keyRow = null;
const rowOfKey = k => { if (!keyRow) { keyRow = new Map(); for (const e of CAT.entries) for (const g of e.gbif_keys) if (!keyRow.has(g)) keyRow.set(g, e.row); } return keyRow.get(k); };
async function chooseSpecies(c) {
  try {
    let key = c.key, byRow = new Map(), cells = null, blocks = null;
    const det = c.id != null ? ((await spFile(`data/species/sp/${c.id % SPMETA.buckets}.json`)) || {})[c.id] : null;
    if (det) {                                                      // from the index: datasets and cells
      key = det.k; byRow = new Map(det.d);
      if (det.c) cells = new Set(det.c); else blocks = det.b;
    } else {                                                        // live: which GBIF datasets hold it in PR
      if (key == null) throw new Error('species not in the index files: ' + c.name);
      const d = await gbif(`/occurrence/search?taxonKey=${key}&country=PR&limit=0&facet=datasetKey&facetLimit=2000`);
      for (const x of ((d.facets[0] || {}).counts || [])) { const r = rowOfKey(x.name); if (r != null) byRow.set(r, (byRow.get(r) || 0) + x.count); }
    }
    // Entries whose own text names it count too (datasets outside GBIF): the scientific name and the common names.
    const phrases = [c.name, ...c.es, ...c.en].map(t => ' ' + words(t) + ' ').filter(t => t.trim().length > 3);
    const short = c.name.includes(' ') ? c.name.replace(/^(\S)\S+ /, '$1. ') : c.name;
    const common = BBB.EN ? c.en[0] || c.es[0] : c.es[0] || c.en[0];
    const label = c.name + (common ? ` (${common})` : '') + (statusText(c) ? ` · ${statusText(c)}` : '');
    filt.sp = { key, name: c.name, short, label, n: c.n, byRow, phrases, cells, blocks, iucn: c.iucn || null };
    filt.q = []; $('q').value = ''; $('sugg').hidden = true; lastPlaces = '';
    resetPages(); render();
  } catch (err) {
    $('sugg').innerHTML = `<p class="fine">${t('No pudimos consultar GBIF ahora. Prueba de nuevo en un momento.', 'We could not reach GBIF just now. Try again in a moment.')}</p>`; $('sugg').hidden = false; console.error(err);
  }
}
const spCount = e => filt.sp.byRow.get(e.row) ?? null;
const spMatch = e => spCount(e) != null || filt.sp.phrases.some(t => e.hay.includes(t));
$('search').addEventListener('submit', e => { e.preventDefault(); setQuery($('q').value); });
let qTimer = null;
$('q').addEventListener('input', () => { clearTimeout(qTimer); qTimer = setTimeout(() => setQuery($('q').value), 200); });

// ── Shareable state in the address (#q=…&taxa=…&types=…&flags=…) ──────────────
// Only the text and chip filters: a drawn area or point is not kept (yet). ?q= comes from the homepage form.
function writeState() {
  const p = new URLSearchParams();
  if ($('q').value.trim()) p.set('q', $('q').value.trim());
  for (const k of ['taxa', 'flags', 'types']) if (filt[k].size) p.set(k, [...filt[k]].join(','));
  if (filt.sp) { p.set('sp', filt.sp.key); p.set('spn', filt.sp.name); }
  const h = p.toString();
  history.replaceState(null, '', location.pathname + (h ? '#' + h : ''));
}
function readState() {
  const p = new URLSearchParams(location.hash.slice(1)), qs = new URLSearchParams(location.search);
  const q = p.get('q') || qs.get('q');
  if (q) { $('q').value = q; const { rest, places } = findPlaces(q); applyPlaces(places); filt.q = parseQuery(rest); }
  if (p.get('sp')) {   // a shared link with a species: find it in the index by name, else ask GBIF again
    const key = p.get('sp'), spn = p.get('spn');
    (spn ? indexSuggest(spn) : Promise.resolve(null)).then(list => {
      const c = (list || []).find(x => x.name === spn);
      if (c) return chooseSpecies(c);
      return Promise.all([gbif(`/species/${key}`), gbif(`/species/${key}/vernacularNames?limit=200`), gbif(`/occurrence/search?taxonKey=${key}&country=PR&limit=0`)])
        .then(([sp, vn, occ]) => chooseSpecies({ key: Number(key), name: sp.canonicalName, rank: sp.rank, n: occ.count, es: pick(vn.results, 'spa'), en: pick(vn.results, 'eng') }));
    }).catch(err => console.error(err));
  }
  for (const k of ['taxa', 'flags', 'types']) for (const v of (p.get(k) || '').split(',').filter(Boolean)) filt[k].add(v);
}
addEventListener('hashchange', () => { for (const k of ['taxa', 'flags', 'types']) filt[k].clear(); filt.q = []; filt.sp = null; $('q').value = ''; readState(); resetPages(); render(); });

// ── CSV: the list, with links, licences and suggested citations ───────────────
// One row per dataset, all four groups. Nothing is fetched: the user follows each link to the
// original data. Each row keeps its DOI or URL so the dataset is cited by its own identifier (AGENTS.md rule 1).
const csvCell = v => { const s = v == null ? '' : String(v); return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
function citation(e) {
  const who = e.authors ? e.authors.replace(/;\s*$/, '') : repoName(e.repo);
  return `${who} (${e.published ?? t('s. f.', 'n.d.')}). ${e.title}. ${repoName(e.repo)}. ${e.url}`;   // «s. f.» / «n.d.»: no year given
}
$('download').onclick = () => {
  const head = t(['grupo', 'entry_id', 'titulo', 'enlace', 'repositorio', 'licencia', 'estado_del_enlace', 'autores', 'anio_publicacion',
                  'anios_cubiertos', 'registros_en_el_lugar_gbif', 'registros_de_la_especie_pr_gbif', 'registros_pr_gbif', 'grupos_taxonomicos', 'tipos', 'temas', 'serie', 'cita_sugerida'],
                 ['group', 'entry_id', 'title', 'link', 'repository', 'licence', 'link_status', 'authors', 'year_published',
                  'years_covered', 'gbif_records_in_place', 'gbif_records_of_species_pr', 'gbif_records_pr', 'taxon_groups', 'types', 'themes', 'series', 'suggested_citation']);
  const lines = [head.join(',')];
  let n = 0;
  for (const [k, list] of Object.entries(last)) for (const e of list) {
    n++;
    lines.push([
      GROUPS[k], e.id, e.title, e.url, repoName(e.repo), tag(e.licence), tag(e.link), e.authors, e.published,
      e.years[0] == null ? '' : `${e.years[0]}-${e.years[1]}`,
      placeN && k === 'reg' ? placeN.get(e.row) : '',   // empty = no place picked, or not placed by GBIF records; never 0
      filt.sp ? spCount(e) : '',                         // empty = no species chosen, or the entry names it but GBIF has no count
      e.pr_records,                                      // empty = not in GBIF, never 0
      e.taxa.map(tag).join('; '), e.types.map(tag).join('; '), e.flags.map(tag).join('; '), e.series, citation(e),
    ].map(csvCell).join(','));
  }
  const q = $('q').value.trim(), chosen = [...(filt.sp ? [t('especie ', 'species ') + filt.sp.name + ' (GBIF taxonKey ' + filt.sp.key + ')'] : []), ...['taxa', 'flags', 'types'].flatMap(k => [...filt[k]].map(tag))];
  const asked = GRID.gbif_asked_between[0].slice(0, 10), search = [q && t('«' + q + '»', '“' + q + '”'), ...chosen, $('ptitle').textContent].filter(Boolean).join(' · ');
  lines.push('', ...t([`# base-bio-bori, catálogo versión ${CAT.built} (reglas ${CAT.rules}). https://github.com/base-bio-bori/base-bio-bori`,
             `# Búsqueda: ${search}`,
             `# Registros en el lugar: cuadrícula de GBIF de ≈ 2 km consultada ${asked}; cuenta celdas que tocan el lugar.`,
             '# Cita cada conjunto por su propio DOI o enlace y respeta su licencia. «no indicada» no significa libre de uso.',
             '# Celdas vacías = dato no disponible (no es cero).'],
            [`# base-bio-bori, catalog version ${CAT.built} (rules ${CAT.rules}). https://github.com/base-bio-bori/base-bio-bori`,
             `# Search: ${search}`,
             `# Records in the place: GBIF ≈ 2 km grid queried ${asked}; counts the cells that touch the place.`,
             '# Cite each dataset by its own DOI or link and respect its licence. "not stated" does not mean free to use.',
             '# Empty cells = value not available (not zero).']));
  const blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });   // BOM so Excel reads the accents
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
  a.download = `base-bio-bori_${CAT.built.slice(0, 10)}_${n}-${t('conjuntos', 'datasets')}.csv`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

// =============================================================================
// map.js — the archipelago map, shared by the homepage and Explorar
// Draws the municipios, the coastline, island and sea labels (from the «Carta» design) and the
// GBIF record grid. Pages load it before their own script and call BBB.* below.
// Paths: <html data-root="…"> says where site/ is from the page ("./", "../" or "../../").
// Language: <html lang="en"> pages (site/en/) get English text from BBB.t(es, en); the data stay in Spanish
// (taxon groups, data types…), and BBB.tag() gives their English labels.
// =============================================================================

const BBB = (() => {
  const ROOT = document.documentElement.dataset.root || './';
  const EN = document.documentElement.lang === 'en';
  const t = (es, en) => EN ? en : es;              // the page's language picks the text
  // English labels for the Spanish values in the data files (catalog tags, licence and link states).
  const TAG_EN = {
    'aves': 'birds', 'plantas': 'plants', 'corales': 'corals', 'peces': 'fish', 'anfibios y reptiles': 'amphibians and reptiles',
    'mamíferos': 'mammals', 'invertebrados': 'invertebrates', 'hongos': 'fungi', 'microorganismos': 'microorganisms',
    'registros': 'occurrences', 'listas de especies': 'species lists', 'muestreos y monitoreo': 'surveys and monitoring',
    'rasgos': 'traits', 'genética': 'genetics', 'movimiento': 'movement',
    'invasoras': 'invasive', 'amenazadas': 'threatened', 'endémicas': 'endemic',
    'no indicada': 'not stated', 'varias': 'various', 'activo': 'active', 'no comprobable': 'cannot be checked', 'sin acceso': 'no access',
  };
  const tag = v => EN ? (TAG_EN[v] || v) : v;
  // Projection: lon/lat → SVG units. Equirectangular, x scaled by cos(18.2°) so the island keeps its shape.
  const K = Math.cos(18.2 * Math.PI / 180);
  const EXT = { w: -68.02, e: -65.15, s: 17.84, n: 18.56 };   // padded archipelago extent (Mona → Culebra)
  const W = 1000, H = Math.round(W * (EXT.n - EXT.s) / ((EXT.e - EXT.w) * K));
  const px = (lon, lat) => [(lon - EXT.w) / (EXT.e - EXT.w) * W, (EXT.n - lat) / (EXT.n - EXT.s) * H];
  const ringPath = r => 'M' + r.map(([x, y]) => px(x, y).map(v => v.toFixed(1)).join(',')).join('L') + 'Z';
  const geomPath = g => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map(p => p.map(ringPath).join('')).join('');
  const svgNS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs, parent) => { const e = document.createElementNS(svgNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); parent && parent.appendChild(e); return e; };
  const fmt = n => n.toLocaleString('en-US');      // 4,281,650: same separators as the rest of the project

  const getJSON = p => fetch(ROOT + p).then(r => { if (!r.ok) throw new Error(p + ': HTTP ' + r.status); return r.json(); });
  const load = () => Promise.all(['data/pr_municipios.geojson', 'data/pr_costa.geojson', 'data/catalog.json', 'data/grid.json'].map(getJSON));

  // Point in polygon (ray casting) on lon/lat rings; holes count by the even-odd rule.
  function inRings(lon, lat, rings) {
    let inside = false;
    for (const r of rings) for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  }

  // Base map. Layers, bottom to top: sea, municipios, selection, grid, coast, extra, labels, drawing.
  function drawBase(svg, munisFC, coast) {
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    el('rect', { x: 0, y: 0, width: W, height: H, class: 'sea' }, svg);
    const g = {};
    for (const k of ['muni', 'sel', 'grid', 'coast', 'hit', 'lbl', 'drag']) g[k] = el('g', {}, svg);
    munisFC.features.sort((a, b) => a.properties.municipio.localeCompare(b.properties.municipio, 'es'));
    const munis = [];
    for (const f of munisFC.features) {
      const d = geomPath(f.geometry), { geoid, municipio } = f.properties;
      const path = el('path', { d, class: 'muni', 'data-geoid': geoid, 'aria-label': municipio }, g.muni);
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      const coords = polys.flat(2), xs = coords.map(c => c[0]), ys = coords.map(c => c[1]);
      munis.push({ geoid, name: municipio, d, path, polys,
                   bbox: { w: Math.min(...xs), e: Math.max(...xs), s: Math.min(...ys), n: Math.max(...ys) } });
    }
    for (const f of coast.features) el('path', { d: geomPath(f.geometry), class: 'coast' }, g.coast);

    // Island labels, placed from the real geometry: the archipelago is the point.
    const parts = [];
    for (const f of munisFC.features) {
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      for (const poly of polys) { const xs = poly[0].map(c => c[0]), ys = poly[0].map(c => c[1]);
        parts.push({ m: f.properties.municipio, cx: (Math.min(...xs) + Math.max(...xs)) / 2, cy: (Math.min(...ys) + Math.max(...ys)) / 2, s: Math.max(...ys) }); }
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
      el('text', { x: x + dx, y: y + dy, class: 'lbl', 'text-anchor': 'middle' }, g.lbl).textContent = name; }
    const sea = (txt, lon, lat) => { const [x, y] = px(lon, lat); el('text', { x, y, class: 'lbl sea', 'text-anchor': 'middle' }, g.lbl).textContent = txt; };
    sea(t('OCÉANO ATLÁNTICO', 'ATLANTIC OCEAN'), -66.45, 18.54);
    sea(t('MAR CARIBE', 'CARIBBEAN SEA'), -67.25, 17.90);   // west of Caja de Muertos so the labels never collide
    return { g, munis };
  }

  // Record grid. Counts span 1 to over 100,000 per cell, so classes are powers of ten.
  const BREAKS = [10, 100, 1000, 10000];         // c1: 1–10 · c2: 11–100 · c3: 101–1,000 · c4: 1,001–10,000 · c5: > 10,000
  const cls = n => 'cell c' + (1 + BREAKS.filter(b => n > b).length);
  function drawGrid(layer, grid, value, fixedClass) {   // fixedClass: one colour for presence maps (Explorar)
    layer.replaceChildren();
    const d = grid.grid_deg;
    grid.cells.forEach((c, i) => {
      const n = value(c, i);
      if (!n) return;                              // no records (for this filter): nothing drawn, never a «0» colour
      const [x1, y1] = px(c[0], c[1] + d), [x2, y2] = px(c[0] + d, c[1]);
      el('rect', { x: x1.toFixed(1), y: y1.toFixed(1), width: (x2 - x1).toFixed(2), height: (y2 - y1).toFixed(2), class: fixedClass || cls(n) }, layer);
    });
  }
  // Heat map of the record grid (homepage). Same palette as the classes, as a continuous ramp.
  // 1. Each cell gets p = log10(records), on the cell grid itself (≈ 150 × 40 cells, padded).
  // 2. Light Gaussian smoothing as a normalized convolution: a cell with records keeps most of its own p,
  //    mixed with the local average over cells WITH records (empty neighbours never dilute it); empty
  //    cells next to records take the average, faintly. Opacity comes from the smoothed presence.
  // 3. Drawn at the screen's own resolution: opacity and premultiplied value are interpolated between
  //    cell centres with Catmull-Rom (smooth and sharp, no blur), then each pixel is coloured from the
  //    ramp. Interpolating the values, not the colours, keeps gradients clean.
  // 4. Placed in the SVG on the cells' own lon/lat corners (the projection is linear in lon and lat).
  // Smoothing reaches less than one cell (≈ 2 km) past where records are; Explorar keeps the exact cells.
  const RAMP = [[255, 233, 219], [255, 204, 173], [255, 168, 115], [255, 96, 0], [179, 67, 0]];   // c1…c5 as RGB (the CSS color-mix values of site.css)
  const RAMP_AT = [0.5, 1.5, 2.5, 3.5, 4.5];       // log10(records) at each colour: the middle of each class
  const HEAT_SIGMA = 0.55;                         // smoothing, in cells (0.9 washed out the hot spots; 0.4 looked speckled). No blur: edges stay crisp
  const HEAT_OWN = 0.55;                           // a cell with records keeps 55% of its own value (more looked speckled; less erased hot spots)
  const HEAT_MAX_ALPHA = 0.85;                     // a little see-through, so the coast and municipios show
  const HEAT_LOW_ALPHA = 0.3;                      // opacity also follows the count: 1–10 records at 30% of the maximum, 10,000+ at 100%,
                                                   // so sparse areas stay light and the hot spots stand out (a flat opacity laid a haze everywhere)
  const alphaAt = p => HEAT_MAX_ALPHA * (HEAT_LOW_ALPHA + (1 - HEAT_LOW_ALPHA) * Math.min(1, Math.max(0, p) / 4));
  function rampColor(p) {
    if (p <= RAMP_AT[0]) return RAMP[0];
    for (let i = 1; i < RAMP.length; i++) if (p <= RAMP_AT[i]) {
      const f = (p - RAMP_AT[i - 1]) / (RAMP_AT[i] - RAMP_AT[i - 1]);
      return RAMP[i].map((v, k) => Math.round(RAMP[i - 1][k] + f * (v - RAMP[i - 1][k])));
    }
    return RAMP[RAMP.length - 1];
  }
  const LUT = Array.from({ length: 256 }, (_, i) => rampColor(i / 255 * 5));   // p from 0 to 5 (1 to 100,000 records)
  const cr = t => [(-t * t * t + 2 * t * t - t) / 2, (3 * t * t * t - 5 * t * t + 2) / 2, (-3 * t * t * t + 4 * t * t + t) / 2, (t * t * t - t * t) / 2];
  function drawHeat(layer, grid, value) {
    layer.replaceChildren();
    const d = grid.grid_deg, PAD = 4;
    const w0 = Math.min(...grid.cells.map(c => c[0])) - PAD * d, n0 = Math.max(...grid.cells.map(c => c[1])) + d + PAD * d;
    const cols = Math.round((Math.max(...grid.cells.map(c => c[0])) + d + PAD * d - w0) / d);
    const rows = Math.round((n0 - (Math.min(...grid.cells.map(c => c[1])) - PAD * d)) / d);
    const P = new Float32Array(cols * rows), M = new Float32Array(cols * rows);
    for (const c of grid.cells) {
      const n = value(c);
      if (!n) continue;                              // no records: stays empty, never a «0» colour
      const i = Math.round((c[0] - w0) / d), j = Math.round((n0 - (c[1] + d)) / d);
      P[j * cols + i] = Math.log10(n); M[j * cols + i] = 1;
    }
    const R = Math.ceil(3 * HEAT_SIGMA), ker = [];
    for (let k = -R; k <= R; k++) ker.push(Math.exp(-k * k / (2 * HEAT_SIGMA * HEAT_SIGMA)));
    const blur = src => {                            // separable Gaussian, rows then columns
      const tmp = new Float32Array(src.length), out = new Float32Array(src.length);
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
        let s = 0; for (let k = -R; k <= R; k++) { const x = i + k; if (x >= 0 && x < cols) s += src[j * cols + x] * ker[k + R]; } tmp[j * cols + i] = s; }
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
        let s = 0; for (let k = -R; k <= R; k++) { const y = j + k; if (y >= 0 && y < rows) s += tmp[y * cols + i] * ker[k + R]; } out[j * cols + i] = s; }
      return out;
    };
    const PM = blur(P.map((p, k) => p * M[k])), MM = blur(M);
    const peak = ker.reduce((s, v) => s + v, 0) ** 2;  // smoothed presence of a cell with all neighbours filled
    const A = new Float32Array(cols * rows), AV = new Float32Array(cols * rows);   // opacity, opacity × value (premultiplied)
    for (let k = 0; k < cols * rows; k++) {
      if (MM[k] < 1e-3) continue;
      const avg = PM[k] / MM[k];
      const v = M[k] ? HEAT_OWN * P[k] + (1 - HEAT_OWN) * avg : avg;
      A[k] = Math.min(1, 2.2 * MM[k] / peak + 0.35 * M[k]);
      AV[k] = A[k] * v;
    }
    // Output size: the image's width on screen × the screen's pixel density (at least 8 px per cell).
    const [x1, y1] = px(w0, n0), [x2, y2] = px(w0 + cols * d, n0 - rows * d);
    const svgW = layer.ownerSVGElement.getBoundingClientRect().width || W;
    const S = Math.max(8, Math.min(32, Math.ceil(svgW / W * (x2 - x1) * (window.devicePixelRatio || 1) / cols)));
    const OW = cols * S, OH = rows * S;
    const wts = Array.from({ length: S }, (_, f) => { const u = (f + 0.5) / S - 0.5; return u < 0 ? [-1, cr(u + 1)] : [0, cr(u)]; });
    const clampI = (v, n) => v < 0 ? 0 : v >= n ? n - 1 : v;
    const pass = (src, w, h, horiz) => {             // Catmull-Rom along one axis
      const ow = horiz ? w * S : w, oh = horiz ? h : h * S, out = new Float32Array(ow * oh);
      for (let y = 0; y < oh; y++) for (let x = 0; x < ow; x++) {
        const o = horiz ? x : y, c = Math.floor(o / S), [off, wt] = wts[o % S];
        let s = 0;
        for (let m = 0; m < 4; m++) {
          const q = c + off + m - 1;
          s += wt[m] * (horiz ? src[y * w + clampI(q, w)] : src[clampI(q, h) * w + x]);
        }
        out[y * ow + x] = s;
      }
      return out;
    };
    const IA = pass(pass(A, cols, rows, true), OW, rows, false);
    const IAV = pass(pass(AV, cols, rows, true), OW, rows, false);
    const big = document.createElement('canvas'); big.width = OW; big.height = OH;
    const bctx = big.getContext('2d'), img = bctx.createImageData(OW, OH);
    for (let k = 0; k < OW * OH; k++) {
      const a = IA[k];
      if (a < 0.01) continue;
      const p = Math.max(0, IAV[k] / a), c = LUT[Math.min(255, Math.round(p / 5 * 255))];
      img.data[k * 4] = c[0]; img.data[k * 4 + 1] = c[1]; img.data[k * 4 + 2] = c[2];
      img.data[k * 4 + 3] = Math.round(255 * Math.min(1, a) * alphaAt(p));
    }
    bctx.putImageData(img, 0, 0);
    el('image', { href: big.toDataURL('image/png'), x: x1, y: y1, width: x2 - x1, height: y2 - y1, preserveAspectRatio: 'none', class: 'heat' }, layer);
  }
  const heatLegendHTML = `<b>${t('Registros en GBIF', 'GBIF records')}</b>` + '<span class="rampbox"><span class="ramp" style="background:linear-gradient(90deg,'
    + RAMP.map((c, i) => `rgba(${c},${alphaAt(RAMP_AT[i]).toFixed(2)}) ${i * 25}%`).join(',') + `)"></span><span class="ticks"><span>1–10</span><span>1,000</span><span>${t('más de 10,000', 'over 10,000')}</span></span></span>`;
  const legendHTML = `<b>${t('Registros en GBIF por celda de ≈ 2 km', 'GBIF records per ≈ 2 km cell')}</b>`
    + ['1–10', '11–100', '101–1,000', '1,001–10,000', t('más de 10,000', 'over 10,000')].map((t, i) => `<i class="cell c${i + 1}"></i>${t}`).join(' ');

  return { ROOT, EN, t, tag, K, EXT, W, H, px, el, fmt, load, getJSON, inRings, drawBase, drawGrid, drawHeat, legendHTML, heatLegendHTML };
})();

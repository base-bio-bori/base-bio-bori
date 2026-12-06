// =============================================================================
// map.js — the archipelago map, shared by the homepage and Explorar
// Draws the municipios, the coastline, island and sea labels (from the «Carta» design) and the
// GBIF record grid. Pages load it before their own script and call BBB.* below.
// Paths: <html data-root="…"> says where site/ is from the page ("./" or "../").
// =============================================================================

const BBB = (() => {
  const ROOT = document.documentElement.dataset.root || './';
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
    sea('OCÉANO ATLÁNTICO', -66.45, 18.54);
    sea('MAR CARIBE', -67.25, 17.90);   // west of Caja de Muertos so the labels never collide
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
  const legendHTML = '<b>Registros en GBIF por celda de ≈ 2 km</b>'
    + ['1–10', '11–100', '101–1,000', '1,001–10,000', 'más de 10,000'].map((t, i) => `<i class="cell c${i + 1}"></i>${t}`).join(' ');

  return { ROOT, K, EXT, W, H, px, el, fmt, load, getJSON, inRings, drawBase, drawGrid, legendHTML };
})();

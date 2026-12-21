// =============================================================================
// capas.js — the «Capas» / «Layers» page of base-bio-bori
// Purpose : list the island-wide layers by theme, each with what it shows, its resolution, years, licence and which
//           islands it covers, and links to its source. Layers that can be read from the cloud also get R and
//           Python code that clips them to the archipelago or one municipio.
// Inputs  : ../data/capas.json (scripts/11_build_site_data.py, from catalog/layers.yaml, kept by hand)
//           ../data/capas_imagenes.json and ../img/capas/<id>.webp (scripts/13_build_layer_previews.py): a small
//           picture of each layer that has one, with what it shows and its legend. Optional: without it, no pictures.
//           ../data/pr_municipios.geojson (step 01), loaded only when a code panel is first opened, for the names
//           and extents of the municipios
// Language: runs site/capas/ (Spanish) and site/en/layers/ (English); t(es, en) picks the text.
// =============================================================================
const $ = id => document.getElementById(id), { t, getJSON, ROOT } = BBB;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// The site's own copy of the municipio outlines, which the clip code downloads (it is CC0, from step 01)
const MUNIS_URL = 'https://basebiobori.org/data/pr_municipios.geojson';
const THEMES = [
  ['clima', 'Clima', 'Climate'], ['relieve', 'Relieve', 'Relief'], ['mar', 'Mar', 'Sea'],
  ['suelos', 'Suelos', 'Soils'], ['geologia', 'Geología', 'Geology'], ['agua', 'Agua', 'Water'],
  ['areas_protegidas', 'Áreas protegidas', 'Protected areas'], ['cobertura', 'Cobertura del terreno', 'Land cover'],
  ['bosques', 'Bosques', 'Forests'], ['imagenes', 'Imágenes de satélite', 'Satellite imagery'],
];
const ISLANDS = [['puerto_rico', 'Puerto Rico'], ['vieques', 'Vieques'], ['culebra', 'Culebra'], ['mona', 'Mona'],
                 ['desecheo', 'Desecheo'], ['cayos', t('cayos', 'cays')]];
// Words that layers.yaml keeps in Spanish (resolution, CRS and years notes), for the English page
const WORDS_EN = [[/\bno indicad[ao]s?( en la página)?/g, 'not stated$1'], [/ en la página/g, ' on the page'], [/geográfico/g, 'geographic'],
  [/alturas/g, 'heights'], [/dato vertical por confirmar/g, 'vertical datum to be confirmed'], [/polígonos/g, 'polygons'],
  [/sobre todo/g, 'mostly'], [/isla grande/g, 'main island'], [/interpretación de fotos aéreas/g, 'interpretation of aerial photos'],
  [/ y /g, ' and '], [/versión del/g, 'version of'], [/áreas de estudio/g, 'survey areas'], [/cuadrículas de/g, 'tiles of'],
  [/al presente/g, 'to present'], [/nivel medio del mar/g, 'mean sea level'], [/proyecciones/g, 'projections'],
  // access-link labels
  [/Rejillas ASCII/g, 'ASCII grids'], [/Página de descarga/g, 'Download page'], [/Recortar (y|and) descargar/g, 'Clip and download'],
  [/Cuadrículas/g, 'Tiles'], [/por cuadrícula/g, 'by tile'], [/\(consultas\)/g, '(queries)'], [/Descargas/g, 'Downloads'],
  [/Archivo/g, 'Archive'], [/^Mensual:/, 'Monthly:'], [/^Anual:/, 'Annual:'], [/geodatabase de Puerto Rico/g, 'Puerto Rico geodatabase'], [/Coberturas/g, 'Coverages']];
const en = s => BBB.EN ? WORDS_EN.reduce((a, [re, r]) => a.replace(re, r), String(s)) : String(s);
const list = items => items.length < 2 ? items.join('') : items.slice(0, -1).join(', ') + t(' y ', ' and ') + items.at(-1);

// «Cubre Puerto Rico, Vieques y Culebra · Mona, Desecheo y cayos: sin confirmar». In words, not symbols: the
// reader needs to know which islands, not to decode a key.
function islandsLine(isl) {
  const by = v => ISLANDS.filter(([k]) => isl[k] === v).map(([, n]) => n);
  const yes = by('si'), no = by('no'), unk = by('?');
  return [yes.length ? t('Cubre ', 'Covers ') + list(yes) : '',
          no.length ? t('No cubre ', 'Does not cover ') + list(no) : '',
          unk.length ? list(unk) + t(': sin confirmar', ': not confirmed') : ''].filter(Boolean).join(' · ');
}

// ── Clip code ──────────────────────────────────────────────────────────────────
// Both versions read only the part of each file the area needs (GDAL range requests), then cut it to the area:
// to its outline (mask), or to its bounding box for layers that include the sea, since municipio outlines stop at
// the coast. Tested on Culebra in R (terra 1.8) and Python (rasterio, geopandas) on 2026-12-18.
const slug = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
function codeR(L, area) {
  const c = L.code, one = c.urls.length === 1;
  const src = L.doi ? 'https://doi.org/' + L.doi : L.url;
  return [
    `# ${L.title}`,
    `# ${t('Fuente', 'Source')}: ${src}`,
    `# ${t('Licencia', 'Licence')}: ${L.licence || t('no indicada', 'not stated')}`,
    ...(c['note_' + t('es', 'en')] ? [`# ${c['note_' + t('es', 'en')]}`] : []),
    `library(terra)`,
    ``,
    `# ${t('Municipios de Puerto Rico (base bio bori, CC0)', 'Puerto Rico municipios (base bio bori, CC0)')}`,
    `area <- vect("${MUNIS_URL}")`,
    ...(area ? [`area <- area[area$municipio == "${area}", ]`] : []),
    ``,
    `# ${t('La capa se lee desde su fuente: solo se descarga la parte que cubre el área', 'The layer is read from its source: only the part covering the area is downloaded')}`,
    one ? `capa <- rast("/vsicurl/${c.urls[0]}")`
        : `capa <- vrt(paste0("/vsicurl/", c(\n${c.urls.map(u => `  "${u}"`).join(',\n')}\n)))`,
    c.mask ? `capa <- crop(capa, project(area, crs(capa)), mask = TRUE)`
           : `capa <- crop(capa, project(area, crs(capa)))   # ${t('rectángulo del área: la capa incluye el mar', "the area's rectangle: the layer includes the sea")}`,
    // Byte layers (land-cover classes, years of loss) stay bytes and keep their colour table; terra would widen them
    `writeRaster(capa, "${L.id}_${area ? slug(area) : t('archipielago', 'archipelago')}.tif"${c.dtype_bytes === 1 ? ', datatype = "INT1U"' : ''})`,
  ].join('\n');
}
function codePy(L, area) {
  const c = L.code;
  const src = L.doi ? 'https://doi.org/' + L.doi : L.url;
  return [
    `# ${L.title}`,
    `# ${t('Fuente', 'Source')}: ${src}`,
    `# ${t('Licencia', 'Licence')}: ${L.licence || t('no indicada', 'not stated')}`,
    ...(c['note_' + t('es', 'en')] ? [`# ${c['note_' + t('es', 'en')]}`] : []),
    `# ${t('Necesita', 'Needs')}: geopandas, rasterio, requests`,
    `import io`,
    ``,
    `import geopandas as gpd`,
    `import numpy as np`,
    `import rasterio`,
    `import requests`,
    ...(c.mask ? [`from rasterio.features import geometry_mask`] : []),
    `from rasterio.merge import merge`,
    ``,
    `# ${t('Municipios de Puerto Rico (base bio bori, CC0); se leen con requests', 'Puerto Rico municipios (base bio bori, CC0); read with requests')}`,
    `area = gpd.read_file(io.BytesIO(requests.get("${MUNIS_URL}", timeout=60).content))`,
    ...(area ? [`area = area[area["municipio"] == "${area}"]`] : []),
    ``,
    `# ${t('La capa se lee desde su fuente: solo se descarga la parte que cubre el área', 'The layer is read from its source: only the part covering the area is downloaded')}`,
    `urls = [\n${c.urls.map(u => `    "${u}",`).join('\n')}\n]`,
    `srcs = [rasterio.open(u) for u in urls]`,
    `area = area.to_crs(srcs[0].crs)`,
    `data, transform = merge(srcs, bounds=tuple(area.total_bounds))`,
    `nodata = srcs[0].nodata`,
    `if nodata is None:   # ${t('el archivo no define uno: el mayor valor de su tipo, que la capa no usa', 'the file sets none: the largest value of its type, which the layer does not use')}`,
    `    nodata = np.iinfo(data.dtype).max`,
    ...(c.mask ? [`outside = geometry_mask(area.geometry, out_shape=data.shape[1:], transform=transform)`,
                  `data[:, outside] = nodata`]
               : [`# ${t('sin máscara: la capa incluye el mar y se corta al rectángulo del área', "no mask: the layer includes the sea and is cut to the area's rectangle")}`]),
    `# ${t('Valores tal como están en el archivo; escala y desplazamiento', 'Values as stored in the file; scale and offset')}: srcs[0].scales, srcs[0].offsets`,
    `profile = {"driver": "GTiff", "dtype": data.dtype, "count": data.shape[0], "height": data.shape[1],`,
    `           "width": data.shape[2], "crs": srcs[0].crs, "transform": transform, "nodata": nodata, "compress": "deflate"}`,
    `with rasterio.open("${L.id}_${area ? slug(area) : t('archipielago', 'archipelago')}.tif", "w", **profile) as dst:`,
    `    dst.write(data)`,
  ].join('\n');
}
// Size of the clip before it runs: cells of the area's bounding box × bytes per cell, uncompressed. The outline
// does not shrink the file: cells outside it are kept as nodata.
function sizeLine(L, box) {
  const c = L.code, cells = ((box.e - box.w) / c.res_deg) * ((box.n - box.s) / c.res_deg);
  const mb = cells * c.dtype_bytes / 1e6;
  const txt = mb >= 1000 ? (mb / 1000).toLocaleString(t('es-PR', 'en-US'), { maximumFractionDigits: 1 }) + ' GB'
                         : Math.max(1, Math.round(mb)).toLocaleString(t('es-PR', 'en-US')) + ' MB';
  return t(`Resultado: unos ${txt} sin comprimir.`, `Result: about ${txt} uncompressed.`)
       + (mb >= 1000 ? t(' Es mucho: prueba con un municipio.', ' That is a lot: try one municipio.') : '');
}

let munis = null;   // [{name, box}], loaded when the first code panel opens
const loadMunis = () => munis ? Promise.resolve(munis) : getJSON('data/pr_municipios.geojson').then(fc => {
  const all = { w: 180, s: 90, e: -180, n: -90 };
  munis = fc.features.map(f => {
    const box = { w: 180, s: 90, e: -180, n: -90 };
    const walk = c => typeof c[0] === 'number'
      ? (box.w = Math.min(box.w, c[0]), box.e = Math.max(box.e, c[0]), box.s = Math.min(box.s, c[1]), box.n = Math.max(box.n, c[1]))
      : c.forEach(walk);
    walk(f.geometry.coordinates);
    all.w = Math.min(all.w, box.w); all.e = Math.max(all.e, box.e); all.s = Math.min(all.s, box.s); all.n = Math.max(all.n, box.n);
    return { name: f.properties.municipio, box };
  }).sort((a, b) => a.name.localeCompare(b.name, 'es'));
  munis.all = all;
  return munis;
});

function openCode(det, L) {
  if (det.dataset.ready) return;
  det.dataset.ready = '1';
  const body = det.querySelector('.code-body');
  loadMunis().then(M => {
    body.innerHTML = `
      <div class="code-ctl">
        <label>${t('Área', 'Area')} <select class="code-area"><option value="">${t('Todo el archipiélago', 'The whole archipelago')}</option>${
          M.map(m => `<option>${esc(m.name)}</option>`).join('')}</select></label>
        <span class="units code-lang" role="group" aria-label="${t('Lenguaje', 'Language')}">
          <button type="button" aria-pressed="true" data-lang="r">R</button><button type="button" aria-pressed="false" data-lang="py">Python</button></span>
        <button type="button" class="code-copy">${t('Copiar', 'Copy')}</button>
      </div>
      <p class="code-size"></p>
      <pre class="code"><code></code></pre>`;
    let lang = 'r';
    const draw = () => {
      const a = body.querySelector('.code-area').value, m = M.find(x => x.name === a);
      body.querySelector('code').textContent = lang === 'r' ? codeR(L, a) : codePy(L, a);
      body.querySelector('.code-size').textContent = sizeLine(L, m ? m.box : M.all);
    };
    body.querySelector('.code-area').addEventListener('change', draw);
    body.querySelectorAll('.code-lang button').forEach(b => b.addEventListener('click', () => {
      lang = b.dataset.lang;
      body.querySelectorAll('.code-lang button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      draw();
    }));
    const copy = body.querySelector('.code-copy');
    copy.addEventListener('click', () => navigator.clipboard.writeText(body.querySelector('code').textContent).then(() => {
      copy.textContent = t('Copiado', 'Copied'); setTimeout(() => { copy.textContent = t('Copiar', 'Copy'); }, 1600);
    }));
    draw();
  }).catch(err => { body.textContent = t('No se pudieron cargar los municipios.', 'Could not load the municipios.'); console.error(err); });
}

// ── The picture: one variable of the layer over the archipelago, its legend in words and colours ─────────────
// The legend is HTML, not part of the picture, so it reads in either language and at any size.
function legendHTML(g) {
  if (!g || (g.items && !g.items.length)) return '';   // satellite imagery: the picture is its own legend
  const lab = (es, enS) => esc(t(es, enS));
  if (g.kind === 'ramp') return `<p class="lg"><span class="lg-n">${esc(g.lo)}</span><span class="lg-ramp" style="background:linear-gradient(90deg,${g.stops.join(',')})"></span><span class="lg-n">${esc(g.hi)}</span> <span class="lg-u">${lab(g.unit_es, g.unit_en)}</span></p>`;
  if (g.kind === 'diverging') return `<p class="lg"><span class="lg-n">${esc(g.lo)}</span><span class="lg-ramp" style="background:linear-gradient(90deg,${[...g.sea].reverse().join(',')})"></span><span class="lg-n">${esc(g.mid)}</span><span class="lg-ramp" style="background:linear-gradient(90deg,${g.land.join(',')})"></span><span class="lg-n">${esc(g.hi)}</span> <span class="lg-u">${lab(g.unit_es, g.unit_en)}</span></p>`;
  return `<p class="lg lg-cl">${g.items.map(i => `<span><i class="${g.kind === 'lines' ? 'ln' : ''}" style="background:${esc(i.c)}"></i>${lab(i.es, i.en)}</span>`).join('')}</p>`;
}
function pictureHTML(L, P) {
  if (!P) return '';
  const notes = [
    P.grouped ? t('Colores: las clases de la capa, agrupadas por nosotros; la leyenda completa está en la fuente.',
                  "Colours: the layer's classes, grouped by us; the full legend is at the source.") : '',
    P.units ? t(`${P.units} unidades en la capa; aquí, por edad.`, `${P.units} units in the layer; here, by age.`) : '',
    P['pic_note_' + t('es', 'en')] || '',
    P.no_licence ? t('La fuente no indica licencia.', 'The source states no licence.') : '',
    P['credit_' + t('es', 'en')] || '',
  ].filter(Boolean);
  return `<figure class="capa-pic">
    <img src="${ROOT}${esc(P.img)}" width="${P.w}" height="${P.h}" loading="lazy" decoding="async"
         alt="${esc(t(P.what_es, P.what_en))}: ${esc(L.title)}">
    <figcaption><strong>${esc(t(P.what_es, P.what_en))}</strong>${legendHTML(P.legend)}${notes.length ? `<small>${notes.map(esc).join(' ')}</small>` : ''}</figcaption>
  </figure>`;
}

// ── The list ───────────────────────────────────────────────────────────────────
function layerHTML(L, P) {
  const lang = t('es', 'en');
  const link = L.doi ? `<a class="doi" href="https://doi.org/${esc(L.doi)}">doi:${esc(L.doi)}</a>` : '';
  const facts = [en(L.resolution), en(L.years), en(L.crs)].map(esc).join(' · ');
  const lic = L.licence ? esc(L.licence) : `<span class="nolic">${t('no indicada', 'not stated')}</span>`;
  return `<li id="${esc(L.id)}"${P ? ' class="has-pic"' : ''}>
    <div class="capa-text">
    <div class="capa-head"><a href="${esc(L.url)}"><strong>${esc(L.title)}</strong></a>${
      L.scope === 'global' ? ` <span class="tagg">${t('mundial', 'global')}</span>` : ''}</div>
    <p class="capa-about">${esc(L['about_' + lang])}</p>
    <p>${esc(L.publisher)} · ${facts}${link ? ' · ' + link : ''}</p>
    <p>${t('Licencia', 'Licence')}: ${lic}</p>
    <p>${esc(islandsLine(L.islands))}</p>
    ${L['note_' + lang] ? `<p>${esc(L['note_' + lang])}</p>` : ''}
    <p class="capa-acc">${L.access.map(a => `<a href="${esc(a.url)}">${esc(en(a.label))}</a>`).join('')}</p>
    ${L.code ? `<details class="capa-code"><summary>${t('Código para recortarla (R o Python)', 'Code to clip it (R or Python)')}</summary><div class="code-body"><p class="loading">${t('Cargando…', 'Loading…')}</p></div></details>` : ''}
    </div>
    ${pictureHTML(L, P)}
  </li>`;
}

// The pictures are optional: if their file is missing, the list still shows, without them
Promise.all([getJSON('data/capas.json'), getJSON('data/capas_imagenes.json').catch(() => ({ layers: {} }))]).then(([D, PICS]) => {
  const byTheme = THEMES.map(([k, es, enName]) => ({ k, name: t(es, enName), layers: D.layers.filter(L => L.theme === k) }))
                        .filter(g => g.layers.length);
  // Theme chips: one row that filters the list; «Todas» shows every theme
  let on = '';
  $('themes').innerHTML = `<button type="button" class="chip" aria-pressed="true" data-k="">${t('Todas', 'All')} <small>${D.layers.length}</small></button>`
    + byTheme.map(g => `<button type="button" class="chip" aria-pressed="false" data-k="${g.k}">${esc(g.name)} <small>${g.layers.length}</small></button>`).join('');
  $('list').innerHTML = byTheme.map(g => `<section class="capa-grp" data-k="${g.k}"><h2>${esc(g.name)} <span>${g.layers.length}</span></h2><ol>${
    g.layers.map(L => layerHTML(L, PICS.layers[L.id])).join('')}</ol></section>`).join('')
    + `<p class="capa-foot">${t(
      `${D.layers.length} capas revisadas a mano en su fuente (${esc(D.layers[0].checked)}). «Sin confirmar» quiere decir que la fuente no lo dice; no que falte. Para proponer una capa, abre un issue en <a href="https://github.com/base-bio-bori/base-bio-bori/issues">GitHub</a>.`,
      `${D.layers.length} layers checked by hand at their source (${esc(D.layers[0].checked)}). «Not confirmed» means the source does not say; not that it is missing. To suggest a layer, open an issue on <a href="https://github.com/base-bio-bori/base-bio-bori/issues">GitHub</a>.`)}</p>`;
  $('themes').addEventListener('click', ev => {
    const b = ev.target.closest('.chip'); if (!b) return;
    on = b.dataset.k;
    $('themes').querySelectorAll('.chip').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    document.querySelectorAll('.capa-grp').forEach(s => { s.hidden = on !== '' && s.dataset.k !== on; });
  });
  document.querySelectorAll('.capa-code').forEach(det => {
    const L = D.layers.find(x => x.id === det.closest('li').id);
    det.addEventListener('toggle', () => det.open && openCode(det, L));
  });
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}).catch(err => { $('list').innerHTML = `<p class="loading">${t('No se pudieron cargar las capas.', 'Could not load the layers.')}</p>`; console.error(err); });

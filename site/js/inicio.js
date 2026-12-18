// =============================================================================
// inicio.js — the homepage of base-bio-bori: draw the preview map and fill the numbers.
// Everything else lives on Explorar. Runs site/index.html (Spanish) and site/en/index.html (English).
// Inputs: data/catalog.json, data/grid.json (scripts/11_build_site_data.py), data/pr_*.geojson (step 01).
//         data/fotos.json and img/fotos/ (scripts/14_build_photos.py): the photo ribbon; without it the ribbon stays hidden.
// =============================================================================
const $ = id => document.getElementById(id), { t } = BBB;
const TAXA = ['aves', 'plantas', 'corales', 'peces', 'anfibios y reptiles', 'mamíferos', 'invertebrados', 'hongos', 'microorganismos'];
const EXPLORE = t('explorar/', 'explore/');   // both homepages sit one level above their Explorar page
$('legend').innerHTML = BBB.heatLegendHTML;
// Search: hand the words to Explorar after «#», which browsers never send to the server, so searches stay out of
// the hosting logs (privacy section of Acerca de). Without JavaScript the form still works, sending ?q=.
$('search').addEventListener('submit', e => {
  const q = $('q').value.trim();
  e.preventDefault();
  location.href = EXPLORE + (q ? '#q=' + encodeURIComponent(q) : '');
});
BBB.load().then(([munisFC, coast, cat, grid]) => {
  const { g } = BBB.drawBase($('map'), munisFC, coast);
  BBB.drawHeat(g.grid, grid, c => c[2]);
  // Tiles: datasets tagged with the group, and records of the group in the grid.
  const ti = cat.fields.indexOf('taxa');
  for (const tx of TAXA) {
    const nsets = cat.entries.filter(r => r[ti].includes(tx)).length;
    const gi = grid.groups.indexOf(tx);
    const nrec = grid.group_records ? grid.group_records[gi] : grid.cells.reduce((s, c) => s + c[3][gi], 0);   // totals include sensitive species; cells don't
    const a = document.createElement('a'); a.href = EXPLORE + '#taxa=' + encodeURIComponent(tx);   // the filter keeps the Spanish value
    a.innerHTML = '<strong></strong><span></span>';
    const label = BBB.tag(tx);
    a.firstChild.textContent = label.charAt(0).toUpperCase() + label.slice(1);
    a.lastChild.textContent = t(`${BBB.fmt(nsets)} conjuntos · ${BBB.fmt(nrec)} registros`, `${BBB.fmt(nsets)} datasets · ${BBB.fmt(nrec)} records`);
    $('tiles').appendChild(a);
  }
}).catch(err => {
  const msg = location.protocol === 'file:' ? t('Abre esta página desde un servidor, no como archivo.', 'Open this page from a server, not as a file.')
    : t('No se pudo cargar el mapa: ', 'Could not load the map: ') + err.message;
  BBB.el('text', { x: BBB.W / 2, y: BBB.H / 2, class: 'lbl', 'text-anchor': 'middle' }, $('map')).textContent = msg;
  console.error(err);
});

// Photo ribbon: one row of photos at their own shapes, in the order of catalog/fotos.yaml, scrolled sideways (arrows, swipe, keys,
// or the scroll bar). Captions say only the municipio and the year; the public copies carry no GPS.
BBB.getJSON('data/fotos.json').then(F => {
  if (!F.photos.length) return;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  $('fotos').innerHTML = F.photos.map(p => {
    const cap = [p.species ? `<i>${esc(p.species)}</i>` : '', p.place ? esc(p.place) : '', p.year || ''].filter(Boolean).join(', ');
    return `<li><figure><img src="${BBB.ROOT}${esc(p.img)}" width="${p.w}" height="${p.h}" loading="lazy" decoding="async"
      alt="${esc(t(p.alt_es, p.alt_en))}" title="${esc(t('Foto: ', 'Photo: ') + p.credit)}">${cap ? `<figcaption>${cap}</figcaption>` : ''}</figure></li>`;
  }).join('');
  // One credit line for the whole row: each photographer once, with their licence
  const by = [...new Map(F.photos.map(p => [p.credit + '|' + p.licence, p])).values()];
  $('fotos-credit').textContent = by.map(p => t('Fotos: ', 'Photos: ') + p.credit + '. ' + (p.licence === 'all rights reserved'
    ? t('Todos los derechos reservados.', 'All rights reserved.') : t('Licencia ', 'Licence ') + p.licence + '.')).join(' ');
  const track = $('fotos'), prev = $('fotos-prev'), next = $('fotos-next');
  const smooth = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  const arrows = () => {
    prev.disabled = track.scrollLeft <= 2;
    next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 2;
  };
  prev.addEventListener('click', () => track.scrollBy({ left: -track.clientWidth * 0.8, behavior: smooth }));
  next.addEventListener('click', () => track.scrollBy({ left: track.clientWidth * 0.8, behavior: smooth }));
  track.addEventListener('scroll', arrows, { passive: true });
  addEventListener('resize', arrows);
  $('fotos-box').hidden = false;
  arrows();
}).catch(() => {});   // no photo list: the ribbon simply stays hidden


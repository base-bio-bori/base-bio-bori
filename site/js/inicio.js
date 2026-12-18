// =============================================================================
// inicio.js — the homepage of base-bio-bori: draw the preview map and fill the numbers.
// Everything else lives on Explorar. Runs site/index.html (Spanish) and site/en/index.html (English).
// Inputs: data/catalog.json, data/grid.json (scripts/11_build_site_data.py), data/pr_*.geojson (step 01).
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
  $('nsets').textContent = BBB.fmt(cat.entries.length);
  $('built').textContent = t('versión del ', 'version of ') + cat.built.slice(0, 10);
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

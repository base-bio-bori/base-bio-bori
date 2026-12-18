// =============================================================================
// acerca.js — the «Acerca de» / «About» page: numbers from the species index, so the text never goes
// stale, the contact email, and the copy button of the sentence for AI assistants. Runs site/acerca/ (Spanish) and site/en/about/ (English).
// =============================================================================
const { t } = BBB;
BBB.getJSON('data/species/meta.json').then(m => {
  document.getElementById('nsp').textContent = BBB.fmt(m.species);
  document.getElementById('spbuilt').textContent = t('versión del ', 'version of ') + m.built.slice(0, 10);
}).catch(() => {
  document.getElementById('nsp').textContent = t('miles de', 'thousands of');
  document.getElementById('spbuilt').textContent = t('fecha no disponible', 'date not available');
});
// Contact email: kept out of the HTML; assembled only on click (reversed character codes, XOR 23).
document.getElementById('reveal').addEventListener('click', () => {
  const a = document.getElementById('mail');
  const addr = [122, 120, 116, 57, 123, 126, 118, 122, 112, 87, 113, 120, 127, 100, 123, 98, 127, 57, 114, 121, 126, 101, 114, 127, 99, 118, 116].map(c => String.fromCharCode(c ^ 23)).reverse().join('');
  a.href = 'mailto:' + addr; a.textContent = addr; a.hidden = false;
  document.getElementById('reveal').hidden = true;
});
// «Para tu asistente de IA»: copy the sentence. Without clipboard access (old browser, http) the text stays selectable.
document.getElementById('ia-copy').addEventListener('click', e => {
  const b = e.currentTarget, label = b.textContent;
  navigator.clipboard.writeText(document.getElementById('ia-prompt').textContent.trim())
    .then(() => { b.textContent = b.dataset.done; setTimeout(() => { b.textContent = label; }, 2000); })
    .catch(() => getSelection().selectAllChildren(document.getElementById('ia-prompt')));
});


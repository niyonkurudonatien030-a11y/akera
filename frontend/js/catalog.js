// The products, animals and farm materials that can be sold, with their units and label details (from the server's
// single list), and the service list. Every screen formats quantities with qty() and per(), never "litres" by hand.
import { html, icon, raw, rwf } from './ui.js';

export const C = { categories: {}, units: {}, fields: {}, items: {}, services: { fields: {}, services: {}, price_units: {} } };
export async function loadCatalog() {
  const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error('The product list could not load. Check your internet.'); return r.json(); };
  const [c, s] = await Promise.all([get('/api/public/catalog'), get('/api/public/services')]);
  Object.assign(C, c, { services: s });
}
export const num = (n) => Number(n).toLocaleString('en-US', { maximumFractionDigits: 2 });
const ONE = { bags: 'bag', boxes: 'box', bunches: 'bunch', trays: 'tray', packs: 'pack', bottles: 'bottle', jerrycans: 'jerrycan', hives: 'hive', sets: 'set', pcs: 'piece', animals: 'animal' };
export const unitName = (u) => (C.units[u] ? C.units[u].short : u);
export const oneUnit = (u) => ONE[unitName(u)] || unitName(u);
export const qty = (n, u) => (n == null ? '-' : html`<span class="qty"><span data-no-translate>${num(n)}</span> <span>${Number(n) === 1 ? oneUnit(u) : unitName(u)}</span></span>`);
export const qtyText = (n, u) => (n == null ? '-' : `${num(n)} ${Number(n) === 1 ? oneUnit(u) : unitName(u)}`);
export const per = (price, u) => html`${rwf(price)}<span class="muted small"> / <span>${oneUnit(u)}</span></span>`;
export const CAT_ICON = { food: 'food', animals: 'cow', materials: 'tractor' };
export const FIELD_ICON = { vet: 'vet', agronomy: 'sprout' };

const shown = (key, v) => {
  const f = C.fields[key];
  if (v === true) return 'Yes';
  if (f && f.type === 'select') return (f.options.find((o) => o[0] === v) || [0, v])[1];
  if (f && f.type === 'date') return new Date(v).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
  return v;
};
const ABOUT = { food: 'About this product', animals: 'About the animal', materials: 'About this material' };
const LABEL = ['brand', 'package_size', 'quality_grade', 'ingredients', 'safety'];

// "What the label says": brand, standard mark and its ID, package, ingredients, safety; then what belongs to the category.
export function labelCard(x) {
  const d = x.details || {}, rest = Object.keys(d).filter((k) => !LABEL.includes(k) && !k.startsWith('standard_'));
  const rows = (keys) => keys.filter((k) => d[k] != null && d[k] !== '').map((k) => html`<dt>${C.fields[k].label}</dt><dd>${shown(k, d[k])}</dd>`);
  if (!Object.keys(d).length) return '';
  return html`<div class="card label-card"><h3>${icon('tag')} <span>${rows(LABEL).length || d.standard_id ? 'What the label says' : ABOUT[x.category]}</span></h3>
    ${d.standard_id ? html`<div class="mark">${icon('shield')}<div><b>${d.standard_name || 'Standard mark'}</b><div class="small">ID <span data-no-translate>${d.standard_id}</span></div>
      <div class="small muted">Written by the seller, not checked by Akera. ${/s.?mark|rsb/i.test(d.standard_name || '') ? html`<a href="https://www.rsb.gov.rw/certifications/directories/products-with-s-marks" target="_blank" rel="noopener">Look it up at RSB</a>` : 'Compare it with the package.'}</div></div></div>` : ''}
    <dl class="kv">${rows(LABEL)}</dl>
    ${rest.length ? html`<h3 class="${rows(LABEL).length || d.standard_id ? 'mt12' : 'hidden'}">${ABOUT[x.category]}</h3><dl class="kv">${rows(rest)}</dl>` : ''}
    <p class="small muted mt8">These details were written by the person who posted. Akera does not test products or animals.</p></div>`;
}
export const thumb = (x, cls = '') => (x.photos && x.photos.length ? html`<img class="item-pic ${cls}" src="/api/listing-photos/${x.photos[0]}" alt="${x.title}" loading="lazy">`
  : html`<span class="item-pic none cat-${x.category} ${cls}">${icon(CAT_ICON[x.category])}</span>`);
export { raw };

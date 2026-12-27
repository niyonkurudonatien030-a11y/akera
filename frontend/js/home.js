// Homepage: what is for sale, what people want, services, live numbers, a tip and community posts.
// Visitors see no names, phones or exact places: only the product, district, role, badges, quantity and price.
import { html, icon, setHtml, rwf, ROLE_LABEL } from './ui.js';
import { getLang } from './prefs.js';
import { C, FIELD_ICON, loadCatalog, per, qty, thumb } from './catalog.js';
import { postCard, tipCard, joinSheet, watchForJoin } from './postcard.js';

const box = (sel) => document.querySelector(sel);
const dealCard = (d) => html`<div class="card deal-card item-card">${thumb({ ...d, photos: d.photo ? [d.photo] : [] })}<div class="grow"><b class="item-title">${d.title}</b>${d.kind ? html` <span class="small muted">${d.kind}</span>` : ''}
  <div class="price">${per(d.unit_price, d.unit)}</div><div class="small">${qty(d.quantity, d.unit)} - ${d.district || 'Rwanda'}</div>
  <div class="small"><span>${ROLE_LABEL[d.role] || d.role}</span> ${d.verified ? html`<span class="pill green">Verified</span>` : ''} ${d.standard ? html`<span class="pill gold">Standard mark</span>` : ''}</div>
  <button class="btn gold small mt8" data-join="${d.type === 'SELL' ? 'Create an account to buy this' : 'Create an account to supply this'}">${d.type === 'SELL' ? 'Buy' : 'I can supply this'}</button></div></div>`;
const serviceCard = (s) => html`<div class="card deal-card item-card"><span class="item-pic none svc-${s.field}">${icon(FIELD_ICON[s.field])}</span><div class="grow"><b class="item-title">${s.service_label}</b>
  <div class="price">${s.price_rwf == null ? 'Price to agree' : html`${rwf(s.price_rwf)}<span class="muted small"> / <span>${s.price_unit}</span></span>`}</div><div class="small muted">${s.districts.join(', ')}</div>
  <div class="small">${s.field === 'vet' ? html`<span class="pill green">Licensed vet</span>` : ''} ${s.urgent ? html`<span class="pill red">Answers emergencies</span>` : ''}</div>
  <button class="btn gold small mt8" data-join="Create an account to ask for this service">Ask for this service</button></div></div>`;

async function main() {
  const [r] = await Promise.all([fetch('/api/public/home?lang=' + getLang()), loadCatalog()]);
  const d = await r.json(), s = d.stats;
  setHtml(box('[data-home-tiles]'), html`<div class="tiles">${Object.entries(C.categories).map(([k, l]) => html`<button class="tile cat-${k}" data-join="Create an account to see everything">${icon({ food: 'food', animals: 'cow', materials: 'tractor' }[k])}<b>${l}</b></button>`)}</div>
    <div class="tiles two">${Object.entries(C.services.fields).map(([k, l]) => html`<button class="tile svc-${k}" data-join="Create an account to ask for this service">${icon(FIELD_ICON[k])}<b>${l}</b></button>`)}</div>`);
  setHtml(box('[data-home-stats]'), html`<div class="stat"><b>${s.open_offers}</b><span>Offers open now</span></div><div class="stat gold"><b>${s.products}</b><span>Kinds of products</span></div>
    <div class="stat navy"><b>${s.service_offers}</b><span>Services offered</span></div><div class="stat"><b>${s.completed_deals}</b><span>Deals completed</span></div>`);
  setHtml(box('[data-home-deals]'), d.hot_deals.length ? html`${d.hot_deals.map(dealCard)}` : html`<div class="card empty">Nothing for sale yet. Be the first to post.</div>`);
  setHtml(box('[data-home-buys]'), d.buy_requests.length ? html`${d.buy_requests.map(dealCard)}` : html`<div class="card empty">No buy requests right now.</div>`);
  setHtml(box('[data-home-services]'), d.services.length ? html`${d.services.map(serviceCard)}` : html`<div class="card empty">No services yet. Vets and agronomists can join and offer their work.</div>`);
  setHtml(box('[data-home-tip]'), tipCard(d.tip));
  const posts = box('[data-home-posts]');
  setHtml(posts, d.posts.length ? html`${d.posts.map((p) => postCard(p, { publicView: true }))}` : html`<div class="card empty">Be the first to share something.</div>`);
  watchForJoin(posts);
}

document.addEventListener('click', (e) => {
  const j = e.target.closest('[data-join]');
  if (j) { joinSheet(j.dataset.join); return; }
  if (e.target.closest('[data-act="joinPrompt"]')) joinSheet('Join to like and share');
});

main().catch(() => { const b = box('[data-home-deals]'); if (b) setHtml(b, html`<div class="card empty">Offers could not load. Check your internet and refresh.</div>`); });

// 1.7: my devices, "Protect my account", blocked people, product alerts, saved listings (ideas shared with Ingazi).
import { api } from './api.js';
import { S } from './state.js';
import { C, per, qty } from './catalog.js';
import { DISTRICTS, ROLE_LABEL, confirmSheet, fmtDate, formSheet, html, icon, pill, rwf, setHtml, toast } from './ui.js';

const refresh = () => S.rerender();

// ---------- devices ----------
export async function securityView(main) {
  const d = await api.get('/users/me/devices');
  const staff = S.user.role === 'admin';
  setHtml(main, html`<a href="#/settings">&larr; Settings</a><h1 class="mt8">My devices</h1>
    ${d.protected_until ? html`<div class="notice ok"><b>Your account is protected until ${fmtDate(d.protected_until)}.</b> Payment methods, phone number and email cannot change until then.</div>` : ''}
    <div class="card"><h3>${icon('lock')} Where you are logged in</h3>
      ${d.devices.length ? d.devices.map((x) => html`<div class="list-item row between"><div><b data-no-translate>${x.device}</b> ${x.this_one ? pill(['This device', 'green']) : ''}<div class="small muted">Last used ${fmtDate(x.seen_at)}</div></div>
        ${x.this_one ? '' : html`<button class="btn small ghost" data-act="signOutDevice" data-id="${x.id}">Sign out</button>`}</div>`) : html`<div class="empty">Log in again to see your devices here.</div>`}
      <button class="btn ghost block mt12" data-act="signOutOthers">Sign out every other device</button></div>
    ${staff ? '' : html`<div class="card danger-card"><h3>${icon('shield')} Somebody else used my account</h3>
      <p>An attack is not your fault. One button does the urgent work:</p>
      <ul class="small"><li>signs out every other device</li><li>sets a new password</li><li>takes away payment methods and listings the other person added</li><li>for 24 hours, nobody can change where your money goes, your phone number or your email</li></ul>
      <button class="btn danger block" data-act="protectAccount">Protect my account</button>
      <p class="hint">Then tell the Akera team in Help, and check your open deals.</p></div>`}`);
}

// ---------- blocked people ----------
export async function blockedView(main) {
  const list = await api.get('/users/me/blocked');
  setHtml(main, html`<a href="#/settings">&larr; Settings</a><h1 class="mt8">Blocked people</h1><div class="card">
    ${list.length ? list.map((u) => html`<div class="list-item row between"><div><b>${u.full_name}</b><div class="small muted">${ROLE_LABEL[u.role]}</div></div><button class="btn small ghost" data-act="unblockUser" data-id="${u.id}">Unblock</button></div>`) : html`<div class="empty">You have not blocked anyone.</div>`}
    <p class="hint">You and a blocked person do not see each other's listings, posts or profile, and cannot book each other. Deals you already have continue.</p></div>`);
}

// ---------- alerts and saved listings ----------
export async function itemAlertsView(main) {
  const [alerts, saved] = await Promise.all([api.get('/alerts'), api.get('/listings?saved=1')]);
  setHtml(main, html`<a href="#/market">&larr; Market</a><h1 class="mt8">Alerts and saved listings</h1>
    <div class="card"><h3>${icon('bell')} <span>Alerts</span></h3><p class="small">Tell us what you need once. You get a notification when a new listing fits.</p>
      ${alerts.map((a) => html`<div class="list-item row between"><div><b>${C.items[a.item].label}</b> <span class="small">${a.listing_type === 'SELL' ? 'for sale' : 'wanted'}</span><div class="small muted">${[a.district || 'Any district', a.price_limit ? (a.listing_type === 'SELL' ? 'up to ' : 'from ') + rwf(a.price_limit) : '', a.min_qty ? 'at least ' + a.min_qty : ''].filter(Boolean).join(' - ')}</div></div>
        <button class="btn small ghost" data-act="removeAlert" data-id="${a.id}">Remove</button></div>`)}
      <button class="btn gold block mt12" data-act="addAlert">${icon('plus', 'sm')} New alert</button></div>
    <div class="card"><h3>${icon('heart')} Saved listings</h3>${saved.length ? saved.map((l) => html`<a class="list-item" href="#/listing/${l.id}"><b>${l.title}</b> - ${qty(l.qty_left, l.unit)} - ${per(l.unit_price, l.unit)} <div class="small muted">${l.owner.name} - ${l.location_name}</div></a>`) : html`<div class="empty">Nothing saved yet. Open a listing and tap Save.</div>`}</div>`);
}

const openAlert = () => {
  const types = [{ value: 'SELL', label: 'Somebody sells it' }, { value: 'BUY', label: 'Somebody wants to buy it' }];
  const items = Object.entries(C.items).map(([value, x]) => ({ value, label: x.label }));
  formSheet({
    title: 'New alert', submitLabel: 'Save alert',
    fields: [{ name: 'item', label: 'Which product?', type: 'select', options: items, value: items[0].value }, { name: 'listing_type', label: 'Tell me when', type: 'select', options: types, value: types[0].value },
      { name: 'district', label: 'District', type: 'select', options: [{ value: '', label: 'Any district' }, ...DISTRICTS], value: S.user.district || '' },
      { name: 'price_limit', label: 'Price limit for one unit (RWF, optional)', type: 'number', min: 1, step: '1', inputmode: 'numeric', hint: 'When somebody sells: the highest price. When somebody buys: the lowest price.' },
      { name: 'min_qty', label: 'At least this quantity (optional)', type: 'number', min: 0.5, step: 'any', inputmode: 'decimal' }],
    onSubmit: async (v) => { await api.post('/alerts', Object.fromEntries(Object.entries(v).filter(([, x]) => x !== '' && x !== null))); toast('Alert saved'); refresh(); },
  });
};

export const actions = {
  signOutDevice: async (el) => { await api.post('/users/me/devices/sign-out', { id: Number(el.dataset.id) }); toast('Signed out'); refresh(); },
  signOutOthers: () => confirmSheet('Sign out every other device?', 'They must log in again with your password.', 'Sign out', async () => { const r = await api.post('/users/me/devices/sign-out'); toast(`${r.signed_out} signed out`); refresh(); }),
  protectAccount: () => formSheet({
    title: 'Protect my account', submitLabel: 'Protect now', danger: true,
    fields: [{ name: 'password', label: 'Password now', type: 'password', required: true, autocomplete: 'current-password' },
      { name: 'new_password', label: 'New password (8+ characters, letter and number)', type: 'password', required: true, autocomplete: 'new-password' },
      { name: 'hours', label: 'When did it start?', type: 'select', value: '24', options: [{ value: '24', label: 'In the last 24 hours' }, { value: '72', label: 'In the last 3 days' }, { value: '168', label: 'In the last 7 days' }, { value: '0', label: 'Nothing was added: keep my listings and payment methods' }],
        hint: 'Payment methods and open listings added in this time are removed. You can add your own again later.' }],
    onSubmit: async (v) => { const r = await api.post('/users/me/protect', { ...v, hours: Number(v.hours) }); toast(`Protected. Devices signed out: ${r.signed_out}. Payment methods removed: ${r.payment_methods_removed}. Listings cancelled: ${r.listings_cancelled}.`); refresh(); },
  }),
  blockUser: (el) => confirmSheet(`Block ${el.dataset.name}?`, "You will not see each other's listings, posts or profile, and cannot book each other. They are not told. Deals you already have continue.", 'Block', async () => { await api.post(`/users/${el.dataset.id}/block`); toast('Blocked'); refresh(); }, true),
  unblockUser: async (el) => { await api.del(`/users/${el.dataset.id}/block`); toast('Unblocked'); refresh(); },
  addAlert: () => openAlert(),
  removeAlert: async (el) => { await api.del(`/alerts/${el.dataset.id}`); toast('Alert removed'); refresh(); },
  saveListing: async (el) => { const r = await api.post(`/listings/${el.dataset.id}/save`); toast(r.saved ? 'Saved' : 'Removed from saved'); refresh(); },
};

// The market: buy or sell food products, animals and farm materials.
import { api } from './api.js';
import { S, go } from './state.js';
import { DISTRICTS, ROLE_LABEL, fmtDate, formSheet, getPosition, html, icon, makeForm, pill, rwf, setHtml, sg, toast } from './ui.js';
import { C, CAT_ICON, labelCard, oneUnit, per, qty, qtyText, thumb, unitName } from './catalog.js';

const refresh = () => S.rerender();
const m = { side: 'SELL', category: '', filters: {} };          // side SELL = things for sale (I buy); BUY = what people want (I sell)

export const listingCard = (l) => html`<a class="card card-link item-card" href="#/listing/${l.id}">${thumb(l)}<div class="grow">
  <div class="row between"><b class="item-title">${l.title}</b><span class="pill ${l.listing_type === 'SELL' ? 'green' : 'gold'}">${l.listing_type === 'SELL' ? 'For sale' : 'Wanted'}</span></div>
  <div class="price">${per(l.unit_price, l.unit)}</div>
  <div class="small">${qty(l.qty_left, l.unit)}${l.kind && l.kind !== l.title ? html` - <span>${l.kind}</span>` : ''}${l.details.brand ? html` - <span data-no-translate>${l.details.brand}</span>` : ''}</div>
  <div class="muted small">${icon('pin', 'sm')} ${l.location_name}${l.district ? ', ' + l.district : ''}${l.distance_km != null ? ` - ${l.distance_km} km away` : ''}</div>
  <div class="small">${l.details.standard_id ? pill(['Standard mark', 'gold']) : ''} ${l.owner.is_verified ? pill(['Verified', 'green']) : ''} ${l.mine ? pill(['Mine', '']) : ''} ${l.saved ? pill(['Saved', 'gold']) : ''} ${l.status !== 'OPEN' ? pill([l.status, 'red']) : ''}</div>
  ${l.why ? html`<div class="why small">${icon('check', 'sm')} ${l.why.join(', ')}</div>` : ''}</div></a>`;

export const catTiles = (href) => html`<div class="tiles">${Object.entries(C.categories).map(([k, label]) => html`<a class="tile cat-${k}" href="${href(k)}">${icon(CAT_ICON[k])}<b>${label}</b></a>`)}</div>`;

export async function marketView(main, side, category) {
  if (side) m.side = side === 'sell' ? 'BUY' : 'SELL';
  if (category !== undefined && category !== null) { if (m.category !== category) delete m.filters.item; m.category = category === 'all' ? '' : category; }
  const f = m.filters, active = Object.keys(f).length, buying = m.side === 'SELL';
  const qs = new URLSearchParams({ type: m.side, ...(m.category ? { category: m.category } : {}), ...f });
  const [items, mine, forYou] = await Promise.all([api.get('/listings?' + qs), api.get('/listings?mine=1'), active || m.category ? [] : api.get('/listings/for-you')]);
  const fit = forYou.filter((l) => l.listing_type === m.side), own = mine.filter((l) => l.status !== 'CANCELLED' && l.listing_type !== m.side);
  setHtml(main, html`<div class="seg" role="tablist"><a class="${buying ? 'on' : ''}" href="#/market/buy" role="tab">${icon('basket', 'sm')} <span>Buy</span></a><a class="${buying ? '' : 'on'}" href="#/market/sell" role="tab">${icon('tag', 'sm')} <span>Sell</span></a></div>
    <a class="btn gold block mt8" href="#/listing/new/${buying ? 'BUY' : 'SELL'}">${icon('plus', 'sm')} <span>${buying ? 'Ask for something I want to buy' : 'Post something for sale'}</span></a>
    <form class="search mt8" data-search><input type="search" name="q" value="${f.q || ''}" placeholder="Search: beans, goats, tractor..." aria-label="Search"><button class="btn small" type="submit">Search</button></form>
    <div class="chips"><button class="chip ${m.category ? '' : 'on'}" data-act="marketCat" data-cat="">All</button>${Object.entries(C.categories).map(([k, l]) => html`<button class="chip ${m.category === k ? 'on' : ''}" data-act="marketCat" data-cat="${k}">${l}</button>`)}
      <button class="chip" data-act="marketFilter">${icon('filter', 'sm')} <span>Filter${active ? ` (${active})` : ''}</span></button>${active ? html`<button class="chip" data-act="marketClear">Clear</button>` : ''}</div>
    ${m.category ? html`<div class="chips sub">${Object.entries(C.items).filter(([, x]) => x.category === m.category).map(([k, x]) => html`<button class="chip small ${f.item === k ? 'on' : ''}" data-act="marketItem" data-item="${k}">${x.label}</button>`)}</div>` : ''}
    <a class="market-link" href="#/alerts">${icon('bell', 'sm')} <span>Alerts and saved listings</span></a>
    ${fit.length ? html`<h3 class="mt8">${icon('spark', 'sm')} <span>For you</span></h3>${fit.map(listingCard)}<h3 class="mt18">${buying ? 'Everything for sale' : 'Everything people want'}</h3>` : html`<h3 class="mt8">${buying ? 'For sale' : 'What people want to buy'}</h3>`}
    ${items.length ? items.map(listingCard) : html`<div class="card empty">Nothing here yet. Remove a filter, or make an alert to be told first.</div>`}
    ${own.length ? html`<h3 class="mt18">${buying ? 'My buy requests' : 'My goods for sale'}</h3>${own.map(listingCard)}` : ''}`);
  main.querySelector('[data-search]').addEventListener('submit', (e) => { e.preventDefault(); const v = e.target.q.value.trim(); if (v) m.filters.q = v; else delete m.filters.q; refresh(); });
}

function marketFilter() {
  const f = m.filters, any = (label) => ({ value: '', label }), opts = (k) => C.fields[k].options.map(([value, label]) => ({ value, label }));
  const food = !m.category || m.category === 'food', mat = m.category === 'materials';
  formSheet({
    title: 'Filter', submitLabel: 'Apply',
    fields: [
      ...(food ? [{ name: 'use', label: 'To eat or to drink', type: 'select', options: [any('Any'), ...opts('use')], value: f.use || '' }, { name: 'form', label: 'Raw, processed or perishable', type: 'select', options: [any('Any'), ...opts('form')], value: f.form || '' }] : []),
      ...(mat ? [{ name: 'condition', label: 'New or used', type: 'select', options: [any('Any'), ...opts('condition')], value: f.condition || '' }] : []),
      { name: 'standard', label: 'Only with a standard mark', type: 'checkbox', value: f.standard === '1' },
      { name: 'district', label: 'District', type: 'select', options: [any('Any district'), ...DISTRICTS], value: f.district || '' },
      { name: m.side === 'SELL' ? 'max_price' : 'min_price', label: m.side === 'SELL' ? 'Highest price (RWF)' : 'Lowest price (RWF)', type: 'number', min: 0, inputmode: 'numeric', value: f.max_price ?? f.min_price },
      { name: 'min_qty', label: 'At least this quantity', type: 'number', min: 0, inputmode: 'decimal', value: f.min_qty },
      { name: 'sort', label: 'Sort by', type: 'select', value: f.sort || 'newest', options: [{ value: 'newest', label: 'Newest' }, { value: 'price_asc', label: 'Cheapest first' }, { value: 'price_desc', label: 'Highest price first' }, { value: 'quantity', label: 'Biggest quantity' }, { value: 'nearest', label: 'Nearest to me' }] },
      { name: 'use_location', label: 'Use my location for distance', type: 'checkbox', value: !!f.near_lat }],
    onSubmit: async (v) => {
      const nf = {};
      for (const k of ['item', 'q']) if (f[k]) nf[k] = f[k];
      for (const k of ['use', 'form', 'condition', 'min_qty', 'max_price', 'min_price', 'district', 'sort']) if (v[k] != null && v[k] !== '' && !(k === 'sort' && v[k] === 'newest')) nf[k] = v[k];
      if (v.standard) nf.standard = '1';
      if (v.use_location || v.sort === 'nearest') { const p = await getPosition(); nf.near_lat = p.latitude; nf.near_lng = p.longitude; }
      m.filters = nf; refresh();
    },
  });
}

// ---------- one listing ----------
export async function listingView(main, id) {
  const l = await api.get('/listings/' + id), q = l.quality_requirements, sell = l.listing_type === 'SELL', milk = l.item === 'milk';
  const hasMilk = q.min_lactometer != null || q.max_lactometer != null;
  setHtml(main, html`<a href="#/market">&larr; Market</a>
    ${l.photos.length ? html`<div class="photo-row mt8">${l.photos.map((p) => html`<figure><img src="/api/listing-photos/${p}" alt="${l.title}">${l.mine ? html`<button class="btn small danger" data-act="removeItemPhoto" data-id="${l.id}" data-ph="${p}">Remove</button>` : ''}</figure>`)}</div>` : ''}
    <div class="card mt8"><div class="row between"><h2>${l.title}</h2><span class="pill ${sell ? 'green' : 'gold'}">${sell ? 'For sale' : 'Wanted'}</span></div>
      <div class="small muted"><span>${l.item_label}</span>${l.kind ? html` - <span>${l.kind}</span>` : ''}</div>
      <div class="price big">${per(l.unit_price, l.unit)}</div>
      <dl class="kv"><dt>Available</dt><dd>${qty(l.qty_left, l.unit)} ${l.qty_left !== l.qty_total ? html`<span class="muted small">/ ${qtyText(l.qty_total, l.unit)}</span>` : ''}</dd><dt>Location</dt><dd>${l.location_name}${l.district ? ', ' + l.district : ''}</dd>
        <dt>From</dt><dd>${fmtDate(l.available_from)}</dd>${l.available_until ? html`<dt>Until</dt><dd>${fmtDate(l.available_until)}</dd>` : ''}
        <dt>Posted by</dt><dd><a href="#/user/${l.owner.id}">${l.owner.name}</a> (<span>${ROLE_LABEL[l.owner.role] || l.owner.role}</span>) ${l.owner.is_verified ? pill(['Verified', 'green']) : ''}</dd>
        ${l.reliability.requests ? html`<dt>Answers in time</dt><dd>${l.reliability.answered} / ${l.reliability.requests}</dd>` : ''}
        ${milk ? html`<dt>Lactometer agreed</dt><dd>${hasMilk ? `${sg(q.min_lactometer)} - ${sg(q.max_lactometer)}` : 'Not set'}</dd>` : ''}
        ${q.max_temperature_c != null ? html`<dt>Highest temperature</dt><dd>${q.max_temperature_c} °C</dd>` : ''}${q.max_transit_minutes ? html`<dt>Longest trip</dt><dd>${q.max_transit_minutes} min</dd>` : ''}
        ${l.terms ? html`<dt>Other terms</dt><dd>${l.terms}</dd>` : ''}</dl>
      ${l.status !== 'OPEN' ? pill([l.status, 'red']) : ''}
      ${l.licence && !l.mine ? html`<div class="notice ok small">Staff checked this seller's licence for this kind of product.</div>` : ''}
      ${l.can_book ? html`<button class="btn gold block" data-act="bookListing" data-id="${l.id}" data-max="${l.qty_left}" data-unit="${l.unit}" data-type="${l.listing_type}">${sell ? 'Buy' : 'I can supply this'}</button>
        <p class="hint center">You can take all of it or only a part. The other person confirms within a short time, or the booking ends and you can try again.</p>` : ''}
      ${l.mine && l.status === 'OPEN' ? html`<div class="btn-row">${l.photos.length < 4 ? html`<button class="btn small gold" data-act="addItemPhoto" data-id="${l.id}">${icon('camera', 'sm')} <span>Add a photo</span></button>` : ''}<button class="btn small ghost" data-act="cancelListing" data-id="${l.id}">Cancel this listing</button></div>` : ''}
      ${!l.mine ? html`<div class="btn-row mt8"><button class="btn small ${l.saved ? 'gold' : 'ghost'}" data-act="saveListing" data-id="${l.id}">${icon('heart', 'sm')} <span>${l.saved ? 'Saved' : 'Save'}</span></button><a class="btn small ghost" href="#/user/${l.owner.id}">Profile</a><button class="btn small ghost" data-act="report" data-listing="${l.id}">Report listing</button></div>` : ''}</div>
    ${labelCard(l)}
    ${l.category === 'animals' ? permitNotice() : ''}`);
}
export const permitNotice = () => html`<div class="notice small"><b>Moving animals needs a permit.</b> <span>Ask the sector veterinary officer for a movement permit at least 48 hours before transport, and keep a photo of it in the deal.</span></div>`;

function bookListing(el) {
  const max = Number(el.dataset.max), { id, unit, type } = el.dataset, sell = type === 'SELL', whole = C.units[unit].whole;
  formSheet({
    title: sell ? 'How much do you want?' : 'How much can you supply?', submitLabel: sell ? 'Send booking' : 'Send offer',
    intro: 'Your booking accepts the price and the terms of the listing. After the other person confirms, the seller must not sell these goods to anyone else.',
    fields: [{ name: 'quantity', hint: `${unitName(unit)}: 1 - ${max}`, label: 'Quantity', type: 'number', required: true, min: whole ? 1 : 0.5, max, step: whole ? '1' : 'any', value: whole ? Math.min(1, max) || max : max, inputmode: whole ? 'numeric' : 'decimal' },
      { name: 'delivery_at', label: 'Pickup time you prefer (optional)', type: 'datetime-local' }],
    onSubmit: async (v) => { const tx = await api.post(`/listings/${id}/book`, { quantity: v.quantity, ...(v.delivery_at ? { delivery_at: v.delivery_at } : {}) }); toast('Booking sent'); go('#/transaction/' + tx.id); },
  });
}

// ---------- post something: first what it is, then its label ----------
const asField = (k, spec) => {
  const f = C.fields[k], need = (spec.required || []).includes(k);
  const type = { text: 'text', long: 'textarea', number: 'number', date: 'date', bool: 'checkbox', select: 'select' }[f.type];
  return { name: k, label: f.label, type, required: need, hint: f.hint, placeholder: f.placeholder, maxlength: f.type === 'long' ? 600 : 160, min: f.min, max: f.max, step: type === 'number' ? 'any' : undefined,
    ...(f.options ? { options: [{ value: '', label: 'Choose' }, ...f.options.map(([value, label]) => ({ value, label }))] } : {}), value: spec.defaults[k] };
};

export function newListingView(main, side = 'SELL', item = null) {
  const sell = side === 'SELL';
  if (!item || !C.items[item]) {
    setHtml(main, html`<a href="#/market">&larr; Market</a><h1 class="mt8">${sell ? 'What do you sell?' : 'What do you want to buy?'}</h1>
      ${Object.entries(C.categories).map(([k, label]) => html`<div class="card"><h3>${icon(CAT_ICON[k])} <span>${label}</span></h3><div class="pick">${Object.entries(C.items).filter(([, x]) => x.category === k).map(([key, x]) => html`<a class="chip" href="#/listing/new/${side}/${key}">${x.label}${sell && x.licence ? html` ${icon('lock', 'sm')}` : ''}</a>`)}</div></div>`)}
      ${sell ? html`<p class="small muted">${icon('lock', 'sm')} <span>Needs a licence that staff approved. Upload it in Me, Verification.</span></p>` : ''}`);
    return;
  }
  const spec = C.items[item], label = spec.fields.slice(0, spec.fields.findIndex((k) => k === 'quality_grade') + 1), rest = spec.fields.filter((k) => !label.includes(k));
  const must = rest.filter((k) => (spec.required || []).includes(k) || spec.defaults[k]), more = rest.filter((k) => !must.includes(k));
  const milk = item === 'milk', food = spec.category === 'food';
  const fields = [
    ...(sell ? [{ name: 'photo', label: 'Photo of the goods', type: 'photo', hint: 'Everybody can see it, also people without an account. Show no ID card or phone number.' }] : []),
    ...(spec.types ? [{ name: 'kind', label: 'Category', type: 'select', required: sell, options: [{ value: '', label: 'Choose' }, ...spec.types] }] : []),
    { name: 'title', label: 'Short name', type: 'text', maxlength: 80, placeholder: spec.types ? 'e.g. Friesian cross heifer' : undefined, hint: 'What buyers see first.' },
    { name: 'quantity', label: sell ? 'Quantity for sale' : 'Quantity you want', type: 'number', required: true, min: 0.5, step: 'any', inputmode: 'decimal' },
    { name: 'unit', label: 'Unit', type: 'select', options: spec.units.map((u) => ({ value: u, label: C.units[u].label })), value: spec.units[0] },
    { name: 'unit_price', label: sell ? 'Price for one unit (RWF)' : 'Price you pay for one unit (RWF)', type: 'number', required: true, min: 1, step: '1', inputmode: 'numeric' },
    ...(sell ? [{ type: 'heading', label: 'The label' }, ...label.map((k) => asField(k, spec)), ...must.map((k) => asField(k, spec)),
      ...(more.length ? [{ type: 'open', label: { food: 'More about this product', animals: 'More about the animal', materials: 'More about this material' }[spec.category], open: spec.category === 'animals' }, ...more.map((k) => asField(k, spec)), { type: 'close' }] : [])]
      : [asField('quality_grade', spec)]),
    { type: 'heading', label: 'Place and time' },
    { name: 'location_name', label: sell ? 'Where the goods are' : 'Where to deliver', type: 'text', required: true, maxlength: 120, placeholder: 'e.g. Mukamira road junction' },
    { name: 'district', label: 'District', type: 'select', options: [{ value: '', label: 'Choose district' }, ...DISTRICTS], value: S.user.district || '' },
    { name: 'use_gps', label: 'Save my GPS position so people can find what is near', type: 'checkbox' },
    { type: 'open', label: 'More terms (optional)' },
    { name: 'available_from', label: 'Available from', type: 'datetime-local' }, { name: 'available_until', label: 'Available until', type: 'date' },
    ...(milk ? [{ name: 'min_lactometer', label: 'Lowest lactometer reading agreed', type: 'number', step: '0.001', min: 1, max: 1.1, placeholder: '1.026', hint: 'You and the other person decide these numbers. Akera only compares readings with them.' }, { name: 'max_lactometer', label: 'Highest lactometer reading agreed', type: 'number', step: '0.001', min: 1, max: 1.1, placeholder: '1.034' }] : []),
    ...(food ? [{ name: 'max_temperature_c', label: 'Highest temperature on the way (°C)', type: 'number', step: '0.5', min: -30, max: 60 }] : []),
    { name: 'max_transit_minutes', label: 'Longest trip allowed (minutes)', type: 'number', step: '5', min: 10, max: 1440, inputmode: 'numeric' },
    { name: 'terms', label: 'Other terms', type: 'textarea', placeholder: 'Pickup time, container, payment...' }, { type: 'close' },
  ];
  setHtml(main, html`<a href="#/listing/new/${side}">&larr; Choose another product</a><div class="card mt8"><h2>${sell ? 'Sell' : 'Buy'}: <span>${spec.label}</span></h2>
    ${sell && spec.licence ? html`<div class="notice small">Selling this needs a licence that staff approved. <a href="#/verify">Upload my licence</a></div>` : ''}${spec.category === 'animals' && sell ? permitNotice() : ''}
    <form id="lform" novalidate><div class="err hidden" data-err></div><button class="btn gold block mt14" type="submit">${sell ? 'Post for sale' : 'Post my request'}</button></form></div>`);
  const form = makeForm(fields), formEl = document.getElementById('lform');
  formEl.insertAdjacentHTML('afterbegin', form.html.s);
  form.bind(formEl);
  const box = formEl.querySelector('[name=standard_approved]'), mark = ['standard_name', 'standard_id'].map((k) => formEl.querySelector(`[data-f="${k}"]`));
  if (box) { const show = () => mark.forEach((x) => x.classList.toggle('hidden', !box.checked)); box.addEventListener('change', show); show(); }
  let posted = null;                                       // if only the photo fails, a second try must not post twice
  formEl.addEventListener('submit', async (e) => {
    e.preventDefault();
    const err = formEl.querySelector('[data-err]'), btn = formEl.querySelector('button[type=submit]');
    err.classList.add('hidden');
    formEl.querySelectorAll('details').forEach((d) => { if ([...d.querySelectorAll('input,select,textarea')].some((x) => !x.checkValidity())) d.open = true; });
    if (!formEl.reportValidity()) return;
    btn.disabled = true;
    try {
      const v = form.values(formEl), body = { listing_type: side, item, details: {} };
      for (const [k, val] of Object.entries(v)) {
        if (val === null || val === '' || val === false || k === 'use_gps' || k === 'photo') continue;
        if (C.fields[k]) { if (v.standard_approved || !['standard_name', 'standard_id'].includes(k)) body.details[k] = val; } else body[k] = val;
      }
      if (v.use_gps) Object.assign(body, await getPosition());
      if (!posted) posted = await api.post('/listings', body);
      if (v.photo) await sendPhoto(posted.id, v.photo);
      toast('Posted'); go('#/listing/' + posted.id);
    } catch (ex) { err.textContent = posted ? `Posted, but the photo was not saved: ${ex.message}` : ex.message; err.classList.remove('hidden'); err.scrollIntoView({ block: 'center' }); btn.disabled = false; }
  });
}
async function sendPhoto(id, file) { const fd = new FormData(); fd.append('photo', file); return api.upload(`/listings/${id}/photos`, fd); }

export const actions = {
  marketCat: (el) => { go('#/market/' + (m.side === 'SELL' ? 'buy' : 'sell') + '/' + (el.dataset.cat || 'all')); },
  marketItem: (el) => { if (m.filters.item === el.dataset.item) delete m.filters.item; else m.filters.item = el.dataset.item; refresh(); },
  marketClear: () => { m.filters = {}; refresh(); },
  marketFilter: () => marketFilter(),
  bookListing: (el) => bookListing(el),
  cancelListing: async (el) => { await api.post(`/listings/${el.dataset.id}/cancel`); toast('Listing cancelled'); go('#/market'); },
  addItemPhoto: (el) => formSheet({ title: 'Add a photo', submitLabel: 'Save photo', fields: [{ name: 'photo', label: 'Photo of the goods', type: 'photo', required: true, hint: 'Everybody can see it, also people without an account. Show no ID card or phone number.' }],
    onSubmit: async (v) => { await sendPhoto(el.dataset.id, v.photo); toast('Photo saved'); refresh(); } }),
  removeItemPhoto: async (el) => { await api.del(`/listings/${el.dataset.id}/photos/${el.dataset.ph}`); toast('Photo removed'); refresh(); },
};
export { oneUnit, rwf };

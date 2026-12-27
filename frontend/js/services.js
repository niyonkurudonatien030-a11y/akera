// Services mode: look for veterinary or agronomy work, or offer it.
import { api } from './api.js';
import { S, go } from './state.js';
import { DISTRICTS, contactLinks, confirmSheet, fmtDate, formSheet, html, icon, makeForm, pill, rwf, setHtml, toast } from './ui.js';
import { C, FIELD_ICON } from './catalog.js';

const refresh = () => S.rerender();
const v = { kind: 'OFFER', field: '', filters: {} };             // OFFER = I look for a service; NEED = I offer one and see who needs help
export const SB = { REQUESTED: ['Waiting for a price', 'gold'], QUOTED: ['Price sent - client decides', 'gold'], AGREED: ['Agreed', 'green'], DONE: ['Work done - payment', 'gold'],
  COMPLETED: ['Completed', 'green'], DECLINED: ['Declined', ''], CANCELLED: ['Cancelled', ''], PROBLEM: ['Problem', 'red'] };
const EVENT = { REQUESTED: 'Visit requested', QUOTED: 'Price sent', AGREED: 'Price accepted', DONE: 'Work recorded', PAYMENT_REPORTED: 'Payment reported', COMPLETED: 'Payment confirmed',
  DECLINED: 'Declined', CANCELLED: 'Cancelled', PROBLEM: 'Problem reported', SOLVED: 'Problem solved' };
const price = (s) => (s.price_rwf == null ? html`<span>Price to agree</span>` : html`${rwf(s.price_rwf)}<span class="muted small"> / <span>${s.price_unit}</span></span>`);
const licensed = (o) => (o.licences.includes('vet_licence') ? pill(['Licensed vet', 'green']) : '');
const cert = (o) => (o.licences.includes('agronomy_certificate') ? pill(['Certificate checked', 'green']) : '');

export const serviceCard = (s) => html`<a class="card card-link item-card" href="#/service/${s.id}"><span class="item-pic none svc-${s.field}">${icon(FIELD_ICON[s.field])}</span><div class="grow">
  <div class="row between"><b class="item-title">${s.title}</b><span class="pill ${s.kind === 'OFFER' ? 'green' : 'gold'}">${s.kind === 'OFFER' ? 'Offer' : 'Needed'}</span></div>
  <div class="price">${price(s)}</div><div class="small"><span>${s.service_label}</span>${s.about ? ` - ${s.about}` : ''}${s.amount ? ` - ${s.amount}` : ''}</div>
  <div class="muted small">${icon('pin', 'sm')} ${s.location_name ? s.location_name + ', ' : ''}${s.districts.join(', ')}</div>
  <div class="small">${s.owner.name} ${s.kind === 'OFFER' ? html`${s.field === 'vet' ? licensed(s.owner) : cert(s.owner)}` : ''} ${s.owner.is_verified ? pill(['Verified', 'green']) : ''} ${s.owner.rating.count ? html`<span data-no-translate>★ ${s.owner.rating.average}</span>` : ''} ${s.urgent ? pill([s.kind === 'OFFER' ? 'Answers emergencies' : 'Urgent', 'red']) : ''} ${s.mine ? pill(['Mine', '']) : ''} ${s.status !== 'OPEN' ? pill([s.status, 'red']) : ''}</div></div></a>`;

export const fieldTiles = (href) => html`<div class="tiles two">${Object.entries(C.services.fields).map(([k, l]) => html`<a class="tile svc-${k}" href="${href(k)}">${icon(FIELD_ICON[k])}<b>${l}</b></a>`)}</div>`;

export async function servicesView(main, side, field) {
  if (side) v.kind = side === 'offer' ? 'NEED' : 'OFFER';
  if (field) { const f = field === 'all' ? '' : field; if (v.field !== f) delete v.filters.service; v.field = f; }
  const look = v.kind === 'OFFER', act = Object.keys(v.filters).length;
  const [list, mine] = await Promise.all([api.get('/services?' + new URLSearchParams({ kind: v.kind, ...(v.field ? { field: v.field } : {}), ...v.filters })), api.get('/services?mine=1')]);
  const own = mine.filter((s) => s.kind !== v.kind);
  setHtml(main, html`<div class="seg" role="tablist"><a class="${look ? 'on' : ''}" href="#/services/look" role="tab">${icon('search', 'sm')} <span>Look for</span></a><a class="${look ? '' : 'on'}" href="#/services/offer" role="tab">${icon('hand', 'sm')} <span>Offer</span></a></div>
    <a class="btn gold block mt8" href="#/service/new/${look ? 'NEED' : 'OFFER'}">${icon('plus', 'sm')} <span>${look ? 'Tell what I need' : 'Offer my service'}</span></a>
    <div class="chips mt8"><button class="chip ${v.field ? '' : 'on'}" data-act="svcField" data-field="">All</button>${Object.entries(C.services.fields).map(([k, l]) => html`<button class="chip ${v.field === k ? 'on' : ''}" data-act="svcField" data-field="${k}">${l}</button>`)}
      <button class="chip" data-act="svcFilter">${icon('filter', 'sm')} <span>Filter${act ? ` (${act})` : ''}</span></button>${act ? html`<button class="chip" data-act="svcClear">Clear</button>` : ''}</div>
    <h3>${look ? 'Vets and agronomists' : 'Who needs help'}</h3>
    ${list.length ? list.map(serviceCard) : html`<div class="card empty">${look ? 'Nobody offers this here yet. Tell what you need, and professionals can answer with a price.' : 'Nobody asks for this now. Offer your service, and you are told when somebody in your districts needs it.'}</div>`}
    ${own.length ? html`<h3 class="mt18">${look ? 'What I asked for' : 'My offers'}</h3>${own.map(serviceCard)}` : ''}
    <div class="notice info small">If many animals fall sick or die suddenly, also tell the sector veterinary officer at once.</div>`);
}

function svcFilter() {
  const f = v.filters, list = v.field ? C.services.services[v.field] : null;
  formSheet({ title: 'Filter', submitLabel: 'Apply', fields: [
    ...(list ? [{ name: 'service', label: 'Service', type: 'select', value: f.service || '', options: [{ value: '', label: 'Any' }, ...Object.entries(list).map(([value, label]) => ({ value, label }))] }] : []),
    { name: 'district', label: 'District', type: 'select', value: f.district || '', options: [{ value: '', label: 'Any district' }, ...DISTRICTS] },
    { name: 'urgent', label: v.kind === 'OFFER' ? 'Only people who answer emergencies' : 'Only urgent', type: 'checkbox', value: f.urgent === '1' }],
  onSubmit: (x) => { v.filters = { ...(x.service ? { service: x.service } : {}), ...(x.district ? { district: x.district } : {}), ...(x.urgent ? { urgent: '1' } : {}) }; refresh(); } });
}

export async function serviceView(main, id) {
  const s = await api.get('/services/' + id), offer = s.kind === 'OFFER';
  setHtml(main, html`<a href="#/services">&larr; Services</a><div class="card mt8"><div class="row between"><h2>${s.title}</h2><span class="pill ${offer ? 'green' : 'gold'}">${offer ? 'Offer' : 'Needed'}</span></div>
      <div class="price big">${price(s)}</div>
      <dl class="kv"><dt>Field</dt><dd>${s.field_label}</dd><dt>Service</dt><dd>${s.service_label}</dd>${s.about ? html`<dt>For</dt><dd>${s.about}</dd>` : ''}${s.amount ? html`<dt>How much</dt><dd>${s.amount}</dd>` : ''}
        <dt>${offer ? 'Works in' : 'Place'}</dt><dd>${s.location_name ? s.location_name + ', ' : ''}${s.districts.join(', ')}</dd>${s.languages ? html`<dt>Languages</dt><dd>${s.languages}</dd>` : ''}${s.wanted_at ? html`<dt>When</dt><dd>${fmtDate(s.wanted_at)}</dd>` : ''}
        <dt>Posted by</dt><dd><a href="#/user/${s.owner.id}">${s.owner.name}</a> ${offer ? html`${licensed(s.owner)} ${cert(s.owner)}` : ''} ${s.owner.is_verified ? pill(['Verified', 'green']) : ''}</dd>
        ${offer ? html`<dt>Services done</dt><dd>${s.owner.services_done}${s.owner.rating.count ? html` - <span data-no-translate>★ ${s.owner.rating.average} (${s.owner.rating.count})</span>` : ''}</dd>` : ''}</dl>
      ${s.description ? html`<p>${s.description}</p>` : ''}${s.urgent ? pill([offer ? 'Answers emergencies' : 'Urgent', 'red']) : ''}
      ${offer && s.field === 'vet' ? html`<p class="small muted">Staff looked at this person's veterinary licence. It is not a guarantee of the result.</p>` : ''}
      ${s.can_answer ? html`<button class="btn gold block" data-act="${offer ? 'askVisit' : 'answerNeed'}" data-id="${s.id}" data-price="${s.price_rwf ?? ''}" data-districts="${s.districts.join('|')}">${offer ? 'Ask for this service' : 'Answer with my price'}</button>` : ''}
      ${s.mine && s.status !== 'CANCELLED' ? html`<button class="btn ghost block" data-act="closeService" data-id="${s.id}">${offer ? 'Stop this offer' : 'I do not need it any more'}</button>` : ''}
      ${!s.mine ? html`<div class="btn-row mt8"><a class="btn small ghost" href="#/user/${s.owner.id}">Profile</a><button class="btn small ghost" data-act="report" data-user="${s.owner.id}">Report</button></div>` : ''}</div>
    ${s.answers ? html`<div class="card"><h3>${offer ? 'Bookings' : 'Answers'} (${s.answers.length})</h3>${s.answers.length ? s.answers.map(bookingRow) : html`<div class="empty">Nothing yet.</div>`}</div>` : ''}`);
}

export const bookingRow = (b) => { const o = b.i_am === 'provider' ? b.client : b.provider;
  return html`<a class="list-item" href="#/booking/${b.id}"><div class="row between"><b>${b.title}</b>${pill(SB[b.status])}</div><div class="small">${o.name}${b.price_rwf != null ? html` - <b>${rwf(b.price_rwf)}</b>` : ''}</div><div class="small muted">${b.district || ''}${b.visit_at ? ' - ' + fmtDate(b.visit_at) : ''}</div></a>`; };

export async function bookingsView(main) {
  const list = await api.get('/bookings'), open = (b) => ['REQUESTED', 'QUOTED', 'AGREED', 'DONE', 'PROBLEM'].includes(b.status), part = (t, l) => (l.length ? html`<div class="card"><h3>${t}</h3>${l.map(bookingRow)}</div>` : '');
  setHtml(main, html`<h1>My bookings</h1>${part('I asked for', list.filter((b) => open(b) && b.i_am === 'client'))}${part('I work for', list.filter((b) => open(b) && b.i_am === 'provider'))}${part('Finished', list.filter((b) => !open(b)))}
    ${list.length ? '' : html`<div class="card empty">No bookings yet. Look for a vet or an agronomist, or offer your service.</div>`}`);
}

const BTN = { quote: ['Send my price', 'gold'], accept: ['Accept the price', 'gold'], done: ['Record the work', 'gold'], pay: ['I paid', 'gold'], 'confirm_payment': ['I received the money', 'gold'], rate: ['Rate', 'gold'],
  solved: ['The problem is solved', 'gold'], decline: ['Decline', 'ghost'], cancel: ['Cancel booking', 'ghost'], problem: ['There is a problem', 'ghost'] };
const NEXT = { REQUESTED: ['The client waits for your price.', 'The professional answers with a price.'], QUOTED: ['The client accepts or declines your price.', 'Accept the price or decline. Phone numbers appear after you accept.'],
  AGREED: ['Go to the client, do the work, then record it here.', 'The professional comes and records the work.'], DONE: ['Confirm when the money is on your account.', 'Read the advice, pay the professional directly, then report it here.'],
  COMPLETED: ['Finished. You can rate each other.', 'Finished. You can rate each other.'], PROBLEM: ['Talk together. The person who wrote the problem marks it as solved.', 'Talk together. The person who wrote the problem marks it as solved.'] };
const who = (p, title) => html`<div class="card flat"><div class="row between"><b>${title}</b>${p.is_verified ? pill(['Verified', 'green']) : ''}</div><a href="#/user/${p.id}">${p.name}</a><div class="small">${licensed(p)} ${cert(p)}</div>${contactLinks(p.phone)}</div>`;

export async function bookingView(main, id) {
  const b = await api.get('/bookings/' + id), r = b.record, n = NEXT[b.status];
  setHtml(main, html`<a href="#/bookings">&larr; My bookings</a><div class="card mt8"><div class="row between"><h2>${b.title}</h2>${pill(SB[b.status])}</div>
      <div class="small muted"><span>${b.field_label}</span> - <span data-no-translate>${b.id}</span></div>${b.price_rwf != null ? html`<div class="price big">${rwf(b.price_rwf)}</div>` : ''}${b.price_note ? html`<p class="small">${b.price_note}</p>` : ''}
      ${n && b.i_am !== 'staff' ? html`<p class="small">${n[b.i_am === 'provider' ? 0 : 1]}</p>` : ''}${b.problem_note ? html`<div class="notice"><b>Problem:</b> ${b.problem_note}</div>` : ''}
      ${b.actions.length ? html`<div class="btn-row">${b.actions.map((a) => html`<button class="btn ${BTN[a][1]}" data-act="bookingDo" data-do="${a}" data-id="${b.id}" data-price="${b.price_rwf ?? ''}">${BTN[a][0]}</button>`)}</div>` : ''}</div>
    <div class="grid2">${who(b.provider, 'Professional')}${who(b.client, 'Client')}</div>
    <div class="card"><h3>What is needed</h3><p>${b.problem || '-'}</p><dl class="kv"><dt>Place</dt><dd>${b.location_name || '-'}${b.district ? ', ' + b.district : ''}</dd><dt>Visit</dt><dd>${b.visit_at ? fmtDate(b.visit_at) : 'To agree'}</dd></dl></div>
    ${r ? html`<div class="card"><h3>${icon('file')} <span>Record of the work</span></h3>${r.wait_milk_days || r.wait_meat_days || r.wait_harvest_days ? html`<div class="notice wait"><b>Wait before you sell</b>${r.wait_milk_days ? html`<div>Milk: <b>${r.wait_milk_days}</b> <span>days</span></div>` : ''}${r.wait_meat_days ? html`<div>Meat: <b>${r.wait_meat_days}</b> <span>days</span></div>` : ''}${r.wait_harvest_days ? html`<div>Harvest: <b>${r.wait_harvest_days}</b> <span>days</span></div>` : ''}<div class="small">Counted from ${fmtDate(b.done_at)}</div></div>` : ''}
      <dl class="kv"><dt>Work done</dt><dd>${r.work_done}</dd>${r.advice ? html`<dt>Advice</dt><dd>${r.advice}</dd>` : ''}${r.medicine ? html`<dt>Medicine or product</dt><dd>${r.medicine}</dd>` : ''}${r.next_visit ? html`<dt>Next visit</dt><dd>${fmtDate(r.next_visit)}</dd>` : ''}</dl></div>` : ''}
    ${b.pay_to.length ? html`<div class="card"><h3>${icon('wallet')} <span>Pay the professional directly</span></h3>${b.pay_to.map((p) => html`<div class="list-item"><b>${p.label}</b>: <span data-no-translate>${p.account_value}</span></div>`)}<p class="small muted">Akera never holds or sends money.</p></div>` : ''}
    ${b.paid_reported_at ? html`<div class="card small">Payment reported ${fmtDate(b.paid_reported_at)} - ${b.paid_method.replace('_', ' ')} <span data-no-translate>${b.paid_reference}</span></div>` : ''}
    ${b.ratings.length ? html`<div class="card"><h3>Ratings</h3>${b.ratings.map((x) => html`<div class="list-item"><span class="stars">${'★'.repeat(x.stars)}${'☆'.repeat(5 - x.stars)}</span> <b>${x.from_name}</b>${x.comment ? html`<div class="small">${x.comment}</div>` : ''}</div>`)}</div>` : ''}
    <div class="card"><h3>${icon('clock')} <span>History</span></h3><ul class="timeline">${b.history.map((e) => html`<li><b>${EVENT[e.action] || e.action}</b>${e.note ? html`<div>${e.note}</div>` : ''}<div class="small muted">${e.actor || 'Akera'} - ${fmtDate(e.created_at)}</div></li>`)}</ul></div>
    ${b.i_am !== 'staff' ? html`<button class="btn small ghost" data-act="report" data-user="${b.i_am === 'provider' ? b.client.id : b.provider.id}">Report this person</button>` : ''}`);
}

export function newServiceView(main, kind = 'NEED', field = null) {
  const offer = kind === 'OFFER';
  if (!field) {
    setHtml(main, html`<a href="#/services">&larr; Services</a><h1 class="mt8">${offer ? 'What work do you offer?' : 'What help do you need?'}</h1>${fieldTiles((k) => `#/service/new/${kind}/${k}`)}
      ${offer ? html`<p class="small muted">Veterinary work needs a veterinary licence that staff approved. <a href="#/verify">Upload my licence</a></p>` : ''}`);
    return;
  }
  const units = Object.entries(C.services.price_units).map(([value, label]) => ({ value, label }));
  const form = makeForm([
    { name: 'service', label: 'Service', type: 'select', options: Object.entries(C.services.services[field]).map(([value, label]) => ({ value, label })) },
    { name: 'title', label: 'Short title (optional)', type: 'text', maxlength: 90 },
    { name: 'about', label: field === 'vet' ? 'Which animals?' : 'Which crop or land?', type: 'text', maxlength: 120 },
    ...(offer ? [] : [{ name: 'amount', label: 'How many animals, or how much land?', type: 'text', maxlength: 60 }]),
    { name: 'description', label: offer ? 'What you do, and what is not in the price' : 'Describe the problem or the work', type: 'textarea', required: !offer },
    { name: 'price_rwf', label: offer ? 'Price (RWF). Empty = to agree' : 'Price you can pay (RWF, optional)', type: 'number', min: 0, step: '1', inputmode: 'numeric' },
    { name: 'price_unit', label: 'Price for one', type: 'select', options: units },
    ...(offer ? [{ name: 'districts', label: 'Districts where you work', type: 'checks', options: DISTRICTS, value: [S.user.district] }, { name: 'languages', label: 'Languages you speak', type: 'text', maxlength: 80 }, { name: 'urgent', label: 'I also answer emergencies', type: 'checkbox' }]
      : [{ name: 'location_name', label: 'Place', type: 'text', required: true, maxlength: 120 }, { name: 'districts', label: 'District', type: 'select', required: true, options: [{ value: '', label: 'Choose district' }, ...DISTRICTS], value: S.user.district || '' }, { name: 'wanted_at', label: 'When (optional)', type: 'datetime-local' }, { name: 'urgent', label: 'It is urgent', type: 'checkbox' }]),
  ]);
  setHtml(main, html`<a href="#/service/new/${kind}">&larr; Back</a><div class="card mt8"><h2>${C.services.fields[field]}</h2><form id="sform" novalidate><div class="err hidden" data-err></div><button class="btn gold block mt14" type="submit">${offer ? 'Post my offer' : 'Post my need'}</button></form></div>`);
  const el = document.getElementById('sform');
  el.insertAdjacentHTML('afterbegin', form.html.s); form.bind(el);
  el.addEventListener('submit', async (e) => {
    e.preventDefault();
    const err = el.querySelector('[data-err]'), btn = el.querySelector('button[type=submit]');
    err.classList.add('hidden');
    if (!el.reportValidity()) return;
    btn.disabled = true;
    try { const s = await api.post('/services', { kind, field, ...clean(form.values(el)) }); toast('Posted'); go('#/service/' + s.id); }
    catch (ex) { err.textContent = ex.message; err.classList.remove('hidden'); err.scrollIntoView({ block: 'center' }); btn.disabled = false; }
  });
}

const clean = (x) => Object.fromEntries(Object.entries(x).filter(([, y]) => y !== '' && y !== null));
const send = async (id, step, body, msg) => { await api.post(`/bookings/${id}/${step}`, body || {}); toast(msg); refresh(); };
const DO = {
  quote: (id, el) => formSheet({ title: 'Send my price', submitLabel: 'Send', fields: [{ name: 'price_rwf', label: 'Whole price (RWF)', type: 'number', required: true, min: 0, step: '1', inputmode: 'numeric', value: el.dataset.price }, { name: 'visit_at', label: 'When can you come?', type: 'datetime-local' }, { name: 'note', label: 'What is in the price (optional)', type: 'textarea', maxlength: 500 }],
    onSubmit: (x) => send(id, 'quote', clean(x), 'Price sent') }),
  accept: (id, el) => confirmSheet('Accept the price?', `${rwf(Number(el.dataset.price))}. You and the professional then see each other's phone number.`, 'Accept the price', () => send(id, 'accept', {}, 'Accepted')),
  decline: (id) => formSheet({ title: 'Decline?', submitLabel: 'Decline', danger: true, fields: [{ name: 'note', label: 'Reason (optional)', type: 'text' }], onSubmit: (x) => send(id, 'decline', clean(x), 'Declined') }),
  cancel: (id) => formSheet({ title: 'Cancel this booking?', submitLabel: 'Cancel booking', danger: true, fields: [{ name: 'note', label: 'Reason', type: 'text', required: true }], onSubmit: (x) => send(id, 'cancel', x, 'Cancelled') }),
  done: (id) => formSheet({ title: 'Record the work', submitLabel: 'Save record', intro: 'The client keeps this record. It cannot be changed later.', fields: [{ name: 'work_done', label: 'What you did', type: 'textarea', required: true }, { name: 'advice', label: 'Advice for the client', type: 'textarea' }, { name: 'medicine', label: 'Medicine or product, and dose', type: 'textarea', maxlength: 500 },
    { name: 'wait_milk_days', label: 'Days to wait before selling milk', type: 'number', min: 0, max: 365, step: '1', inputmode: 'numeric' }, { name: 'wait_meat_days', label: 'Days to wait before meat', type: 'number', min: 0, max: 365, step: '1', inputmode: 'numeric' }, { name: 'wait_harvest_days', label: 'Days to wait before harvest', type: 'number', min: 0, max: 365, step: '1', inputmode: 'numeric' }, { name: 'next_visit', label: 'Next visit (optional)', type: 'datetime-local' }],
  onSubmit: (x) => send(id, 'done', clean(x), 'Record saved') }),
  pay: (id) => formSheet({ title: 'I paid', submitLabel: 'Report payment', fields: [{ name: 'method', label: 'How?', type: 'select', options: [{ value: 'momo_phone', label: 'MoMo wallet' }, { value: 'momo_code', label: 'MoMo Pay' }, { value: 'bank', label: 'Bank' }, { value: 'cash', label: 'Cash' }] }, { name: 'reference', label: 'Reference (or "cash")', type: 'text', required: true, maxlength: 80 }], onSubmit: (x) => send(id, 'pay', x, 'Payment reported') }),
  confirm_payment: (id) => confirmSheet('Did you receive the money?', 'Check your own balance first. A message on somebody\'s phone is not proof.', 'I received the money', () => send(id, 'confirm-payment', {}, 'Payment confirmed')),
  problem: (id) => formSheet({ title: 'What is the problem?', submitLabel: 'Send', fields: [{ name: 'note', label: 'Describe it', type: 'textarea', required: true, maxlength: 600 }], onSubmit: (x) => send(id, 'problem', x, 'Sent') }),
  solved: (id) => send(id, 'solved', {}, 'Marked as solved'),
  rate: (id) => formSheet({ title: 'Rate', submitLabel: 'Save', fields: [{ name: 'stars', label: 'Stars', type: 'select', value: '5', options: ['5', '4', '3', '2', '1'] }, { name: 'comment', label: 'Comment (optional)', type: 'textarea', maxlength: 500 }], onSubmit: (x) => send(id, 'rate', { ...clean(x), stars: Number(x.stars) }, 'Thank you') }),
};

export const actions = {
  svcField: (el) => go('#/services/' + (v.kind === 'OFFER' ? 'look' : 'offer') + '/' + (el.dataset.field || 'all')),
  svcClear: () => { v.filters = {}; refresh(); },
  svcFilter: () => svcFilter(),
  closeService: (el) => confirmSheet('Close this post?', 'People can no longer answer it. Bookings you already have continue.', 'Close', async () => { await api.post(`/services/${el.dataset.id}/close`); toast('Closed'); go('#/services'); }),
  askVisit: (el) => { const d = el.dataset.districts.split('|'); formSheet({ title: 'Ask for this service', submitLabel: 'Send', intro: 'The professional answers with a price. You decide after you see it.', fields: [{ name: 'problem', label: 'What is the problem or the work?', type: 'textarea', required: true }, { name: 'location_name', label: 'Place', type: 'text', required: true, maxlength: 120 }, { name: 'district', label: 'District', type: 'select', options: d, value: d.includes(S.user.district) ? S.user.district : d[0] }, { name: 'visit_at', label: 'When (optional)', type: 'datetime-local' }],
    onSubmit: async (x) => { const b = await api.post(`/services/${el.dataset.id}/book`, clean(x)); toast('Sent'); go('#/booking/' + b.id); } }); },
  answerNeed: (el) => formSheet({ title: 'Answer with my price', submitLabel: 'Send', fields: [{ name: 'price_rwf', label: 'Whole price (RWF)', type: 'number', required: true, min: 0, step: '1', inputmode: 'numeric', value: el.dataset.price }, { name: 'visit_at', label: 'When can you come?', type: 'datetime-local' }, { name: 'note', label: 'What is in the price (optional)', type: 'textarea', maxlength: 500 }],
    onSubmit: async (x) => { const b = await api.post(`/services/${el.dataset.id}/book`, clean(x)); toast('Price sent'); go('#/booking/' + b.id); } }),
  bookingDo: (el) => DO[el.dataset.do](el.dataset.id, el),
};

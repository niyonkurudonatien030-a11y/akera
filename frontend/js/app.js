// App shell: boot, router, navigation, dashboard, market, listings, deals list.
import { api } from './api.js';
import { S, go, canTrade, getMode, setMode } from './state.js';
import { ROLE_LABEL, STATUS, PAYSTATUS, html, icon, pill, rwf, setHtml, toast } from './ui.js';
import { loadCatalog, qty } from './catalog.js';
import * as market from './market.js';
import * as services from './services.js';
import * as deal from './deal.js';
import * as misc from './misc.js';
import * as acct from './account.js';
import * as staff from './staffui.js';
import { initPrefs, getLang, setTheme } from './prefs.js';
import * as alerts from './alerts.js';
import * as analytics from './analytics.js';
import * as community from './community.js';
import * as safety from './safety.js';

initPrefs();

const main = document.getElementById('main');
const nav = document.getElementById('nav');

// ---------- navigation ----------
function navItems() {
  const r = S.user.role;
  if (r === 'admin') return staff.staffTabs();
  if (getMode() === 'services') return [['#/dashboard', 'home', 'Home'], ['#/services', 'vet', 'Services'], ['#/bookings', 'deals', 'Bookings'], ['#/community', 'chat', 'Community'], ['#/me', 'user', 'Me']];
  return [['#/dashboard', 'home', 'Home'], ['#/market', 'market', 'Market'], ...(r === 'driver' ? [['#/jobs', 'truck', 'Jobs']] : []), ['#/deals', 'deals', 'Deals'], ...(r === 'driver' ? [] : [['#/disputes', 'alert', 'Disputes']]), ['#/me', 'user', 'Me']];
}
// The screens that belong to one mode switch the app to it, so a notification always opens in the right place.
const MODE_OF = [[/^#\/(market|listing|deals|transaction|disputes?|jobs|alerts)\b/, 'market'], [/^#\/(services?|bookings?)\b/, 'services']];
function drawMode() {
  const box = document.getElementById('modeSwitch');
  if (S.user.role === 'admin') { box.classList.add('hidden'); return; }
  const hit = MODE_OF.find(([re]) => re.test(location.hash));
  setMode(hit ? hit[1] : getMode());
  const now = getMode();
  setHtml(box, html`<button type="button" class="${now === 'market' ? 'on' : ''}" data-act="mode" data-mode="market" aria-pressed="${now === 'market'}">${icon('market', 'sm')} <span>Market</span></button><button type="button" class="${now === 'services' ? 'on' : ''}" data-act="mode" data-mode="services" aria-pressed="${now === 'services'}">${icon('vet', 'sm')} <span>Services</span></button>`);
}
function drawNav() {
  const cur = location.hash || '#/dashboard';
  setHtml(nav, html`${navItems().map(([h, ic, label]) => html`<a href="${h}" class="${(h === '#/staff' ? cur === h : cur.startsWith(h)) || (h === '#/deals' && cur.startsWith('#/transaction')) || (h === '#/market' && cur.startsWith('#/listing')) || (h === '#/services' && cur.startsWith('#/service/')) || (h === '#/bookings' && cur.startsWith('#/booking/')) || (h === '#/disputes' && cur.startsWith('#/dispute')) ? 'active' : ''}">${icon(ic)}<span>${label}</span></a>`)}`);
}

// ---------- router ----------
const routes = [
  [/^#\/dashboard$/, dashboardView], [/^#\/market(?:\/(buy|sell)(?:\/(all|food|animals|materials))?)?$/, (side, cat) => market.marketView(main, side, cat)],
  [/^#\/listing\/new(?:\/(SELL|BUY)(?:\/(\w+))?)?$/, (side, item) => market.newListingView(main, side, item)], [/^#\/listing\/(L-[0-9A-Z]+)$/, (id) => market.listingView(main, id)],
  [/^#\/services(?:\/(look|offer)(?:\/(all|vet|agronomy))?)?$/, (side, f) => services.servicesView(main, side, f)], [/^#\/service\/new(?:\/(NEED|OFFER)(?:\/(vet|agronomy))?)?$/, (kind, f) => services.newServiceView(main, kind, f)],
  [/^#\/service\/(SV-[0-9A-Z]+)$/, (id) => services.serviceView(main, id)], [/^#\/bookings$/, () => services.bookingsView(main)], [/^#\/booking\/(SB-[0-9A-Z]+)$/, (id) => services.bookingView(main, id)],
  [/^#\/deals$/, dealsView], [/^#\/transaction\/(AK-[0-9A-Z]+)(?:\/(\w+))?$/, (id, tab) => deal.dealView(main, id, tab)],
  [/^#\/jobs$/, () => misc.jobsView(main)], [/^#\/disputes$/, () => misc.disputesView(main)], [/^#\/dispute\/(D-[0-9A-Z]+)$/, (id) => misc.disputeView(main, id)],
  [/^#\/me$/, () => misc.profileView(main)], [/^#\/admin$/, () => go('#/staff')], [/^#\/notifications$/, () => misc.notificationsView(main)],
  [/^#\/settings$/, () => acct.settingsView(main)], [/^#\/verify$/, () => acct.verifyView(main)], [/^#\/help$/, () => acct.helpView(main)],
  [/^#\/user\/(U-[0-9A-Z]+)$/, (id) => acct.userView(main, id)], [/^#\/following$/, () => acct.followingView(main)], [/^#\/subscription$/, () => acct.subscriptionView(main)],
  [/^#\/staff$/, () => staff.consoleView(main)], [/^#\/staff\/users(?:\?(.*))?$/, (q) => staff.usersView(main, q)], [/^#\/staff\/user\/(U-[0-9A-Z_]+)$/, (id) => staff.userDetailView(main, id)],
  [/^#\/staff\/docs$/, () => staff.docsView(main)], [/^#\/staff\/resets$/, () => staff.resetsView(main)], [/^#\/staff\/reports$/, () => staff.reportsView(main)],
  [/^#\/staff\/appeals$/, () => staff.appealsView(main)], [/^#\/staff\/feedback$/, () => staff.feedbackView(main)], [/^#\/staff\/subs$/, () => staff.subsView(main)],
  [/^#\/security$/, () => safety.securityView(main)], [/^#\/blocked$/, () => safety.blockedView(main)], [/^#\/alerts$/, () => safety.itemAlertsView(main)], [/^#\/staff\/bans$/, () => staff.bansView(main)],
  [/^#\/analytics$/, () => analytics.analyticsView(main)], [/^#\/community(?:\/(P-[0-9A-Z]+))?$/, (pid) => community.communityView(main, pid)],
  [/^#\/staff\/members$/, () => staff.membersView(main)], [/^#\/staff\/kb$/, () => staff.kbView(main)], [/^#\/staff\/email$/, () => staff.emailView(main)], [/^#\/staff\/site$/, () => staff.siteView(main)],
];

async function render() {
  S.timers.splice(0).forEach(clearInterval);
  const hash = location.hash || '#/dashboard';
  drawMode();
  drawNav();
  document.getElementById('alertBanner').classList.toggle('hidden', hash !== '#/dashboard');      // the question about alerts stays on Home
  window.scrollTo(0, 0);
  setHtml(main, html`<div class="spinner" role="status" aria-label="Loading"></div>`);
  for (const [re, fn] of routes) {
    const m = hash.match(re);
    if (m) {
      try { await fn(...m.slice(1)); }
      catch (e) { setHtml(main, html`<div class="card"><h3>Something went wrong</h3><div class="err">${e.message}</div><button class="btn" data-act="reload">Try again</button> <button class="btn ghost" type="button" data-help>Ask Bwiyando AI</button> <a class="btn ghost" href="#/help">Contact the help desk</a></div>`); }
      return;
    }
  }
  go(S.user.role === 'admin' ? '#/staff' : '#/dashboard');
}
S.rerender = render;

// ---------- global click handling (one listener for every data-act button) ----------
const ACTIONS = { reload: () => render(), ...deal.actions, ...misc.actions, ...acct.actions, ...staff.actions, ...analytics.actions, ...community.actions, ...safety.actions, ...market.actions, ...services.actions, listingFilterDeals, mode: (el) => { setMode(el.dataset.mode); go('#/dashboard'); }, logout, goBack: () => history.back(),
  alertsOn: async () => { const r = await alerts.enableAlerts(); alerts.drawBanner(document.getElementById('alertBanner'));
    toast(r === 'granted' ? 'Alerts are on' : r === 'denied' ? 'Alerts are blocked. Allow notifications for this site in the browser settings.' : 'Sound is on. This browser cannot show phone notifications.', r === 'denied'); if (location.hash === '#/settings') render(); },
  alertsLater: () => alerts.dismissBanner(document.getElementById('alertBanner')) };
document.addEventListener('change', async (e) => {          // <select> and checkboxes with data-act fire on change, not click
  const el = e.target.closest('select[data-act], input[type=checkbox][data-act]');
  if (el && ACTIONS[el.dataset.act]) { try { await ACTIONS[el.dataset.act](el); } catch (err) { toast(err.message, true); } }
});
document.addEventListener('click', async (e) => {
  const el = e.target.closest('[data-act]');
  if (!el || el.tagName === 'SELECT' || el.tagName === 'INPUT' || !ACTIONS[el.dataset.act]) return;
  e.preventDefault();
  try { await ACTIONS[el.dataset.act](el); } catch (err) { toast(err.message, true); }
});

async function logout() { const staffUser = S.user.role === 'admin'; await alerts.phoneOff(); await api.post('/auth/logout'); location.href = staffUser ? '/staff.html' : '/login.html'; }

// ---------- dashboard ----------
const SETUP = {
  payment_method: ['Add how you can be paid: MoMo Pay code, MoMo wallet or bank account', '#/me'],
  identity_document: ['Upload your ID or another identity document', '#/verify'],
  legal_document: ['Upload your legal documents (RDB registration, RCA certificate...)', '#/verify'],
};
async function dashboardView() {
  const [d, me] = await Promise.all([api.get('/dashboard'), api.get('/auth/me')]);
  S.user = me.user;
  const missing = S.user.setup_missing || [];
  const s = d.stats;
  const role = S.user.role;
  const sv = getMode() === 'services' && role !== 'admin', x = d.services;
  const jobs = role === 'driver' && !sv ? html`<a class="btn light block mt8" href="#/jobs">${icon('truck', 'sm')} <span>Find delivery jobs (${d.driver.open_jobs})</span></a>` : '';
  const quick = role === 'admin' ? '' : sv
    ? html`<div class="btn-row"><a class="btn gold" href="#/services/look">${icon('search', 'sm')} <span>Look for</span></a><a class="btn light" href="#/services/offer">${icon('hand', 'sm')} <span>Offer</span></a></div>`
    : html`<div class="btn-row"><a class="btn gold" href="#/market/buy">${icon('basket', 'sm')} <span>Buy</span></a><a class="btn light" href="#/market/sell">${icon('tag', 'sm')} <span>Sell</span></a></div>${jobs}`;
  const pro = role === 'vet' && !x.licences.includes('vet_licence');
  setHtml(main, html`
    <div class="hero"><h1>Hello, ${d.name.replace(/^(dr|mr|mrs|ms|eng|prof)\.?\s+/i, '').split(' ')[0]}</h1><p><span>${ROLE_LABEL[role]}</span>${S.user.is_verified ? html` - <span>verified</span>` : ''} - ${S.user.district || 'Rwanda'}</p>${quick}</div>
    ${role === 'admin' ? '' : sv ? services.fieldTiles((k) => '#/services/look/' + k) : market.catTiles((k) => '#/market/buy/' + k)}
    ${missing.length && canTrade() ? html`<div class="card setup-card"><h3>${icon('alert')} <span>Finish your account</span></h3><p class="small">Before you can post or book:</p>${missing.map((m) => html`<a class="list-item" href="${SETUP[m][1]}">${SETUP[m][0]}</a>`)}</div>` : ''}
    ${pro ? html`<a class="card card-link setup-card" href="#/verify"><b>Add your veterinary licence</b><div class="small muted">Staff check it, then you can offer your services.</div></a>` : ''}
    ${d.todo.length ? html`<div class="card"><h3>${icon('clock')} <span>Needs your attention</span></h3>${d.todo.map((t) => html`<a class="list-item" href="${t.tx ? '#/transaction/' + t.tx : t.link || '#/deals'}">${t.text}</a>`)}</div>` : ''}
    ${d.admin ? html`<div class="grid2">${Object.entries(d.admin).map(([k, v]) => html`<div class="stat navy"><b>${v}</b><span>${k.replace(/_/g, ' ')}</span></div>`)}</div><div class="spacer"></div>` : ''}
    ${sv ? html`<div class="grid2 wide"><div class="stat"><b>${x.open}</b><span>Open bookings</span></div><div class="stat navy"><b>${x.completed}</b><span>Completed</span></div>
      <div class="stat gold"><b>${rwf(x.earned_rwf)}</b><span>Earned from services</span></div><div class="stat red"><b>${rwf(x.paid_rwf)}</b><span>Paid for services</span></div></div>
      <a class="card card-link row mt12" href="#/bookings">${icon('deals')} <span><b>My bookings</b><br><span class="small muted">Prices, visits, records of the work and payments</span></span></a>`
    : html`<div class="grid2 wide">
      <div class="stat"><b>${s.active}</b><span>Active deals</span></div>
      <div class="stat gold"><b>${s.pending_acceptance}</b><span>Waiting for my acceptance</span></div>
      <div class="stat"><b>${s.pending_delivery}</b><span>Pickup / on the way</span></div>
      <div class="stat gold"><b>${s.payments_unconfirmed}</b><span>Payments unconfirmed</span></div>
      <div class="stat red"><b>${s.disputed}</b><span>Disputes</span></div>
      <div class="stat navy"><b>${s.completed}</b><span>Completed</span></div>
      ${role === 'driver' ? html`<div class="stat"><b>${d.driver.my_active_jobs}</b><span>My active jobs</span></div><div class="stat navy"><b>${d.driver.completed_jobs}</b><span>Jobs completed</span></div>` : ''}<div class="stat navy"><b>${rwf(s.completed_value_rwf)}</b><span>Value completed</span></div>
    </div>
    ${role !== 'admin' ? html`<a class="card card-link row mt12 an-link" href="#/analytics">${icon('chart')} <span><b>My analytics</b><br><span class="small muted">${role === 'driver' ? 'Wages earned, jobs and the customers who hire you most' : 'What you sold and bought, money earned, top partners and recent deals'}</span></span></a>` : ''}
    <div class="card mt12"><div class="row between"><h3>Recent deals</h3><a href="#/deals">See all</a></div>
      ${d.recent.length ? d.recent.map(dealRow) : html`<div class="empty">No deals yet. Buy or sell something to start.</div>`}</div>`}
    <a class="card card-link row inka-link" href="#/community">${icon('chat')} <span><b>Community</b><br><span class="small muted">Farming tips, photos of your farm, poems and sayings</span></span></a>
    ${!S.user.is_verified && role !== 'admin' ? html`<a class="card card-link notice" href="#/verify"><b>Get the Verified badge.</b> <span>Upload your document so people trust you.</span></a>` : ''}
    <a class="card card-link row install-card" href="/download.html" data-install>${icon('download')} <span><b>Download the app</b><br><span class="small muted">Put Akera on your home screen and get alerts when it is closed</span></span></a>
    <a class="card card-link row" href="#/help">${icon('chat')} <span><b>Questions?</b> <span>Ask the help chat or write to the team.</span></span></a>
    <p class="muted small center">Akera records deals and services. It holds no money and does not certify goods, animals or work.</p>`);
}

export const dealRow = (t) => html`<a class="list-item" href="#/transaction/${t.id}${t.unread_messages ? '/chat' : ''}"><div class="row between"><b>${t.id}${t.unread_messages ? html` <span class="count-badge" title="Unread messages">${icon('chat', 'sm')} ${t.unread_messages}</span>` : ''}</b>${pill(STATUS[t.status])}</div>
  <div class="muted small">${t.seller_name} to ${t.buyer_name}</div><div>${t.title} - ${qty(t.quantity, t.unit)} - <b>${rwf(t.total_value)}</b></div>
  ${t.status === 'ACCEPTED' || t.status === 'COMPLETED' ? html`<div class="small">Payment: ${pill(PAYSTATUS[t.payment_status])}</div>` : ''}</a>`;

// ---------- deals list ----------
let dealFilter = '';
async function dealsView() {
  const list = await api.get('/transactions' + (dealFilter ? `?status=${dealFilter}` : ''));
  const chips = [['', 'All'], ['REQUESTED', 'Waiting'], ['AGREED', 'Agreed'], ['IN_TRANSIT', 'On the way'], ['DELIVERED', 'Arrived'], ['ACCEPTED', 'Payment'], ['COMPLETED', 'Completed'], ['DISPUTED', 'Disputed'], ['EXPIRED', 'Expired']];
  setHtml(main, html`<h1>${S.user.role === 'driver' ? 'My deals' : 'Deals'}</h1><div class="chips">${chips.map(([v, l]) => html`<button class="chip ${dealFilter === v ? 'on' : ''}" data-act="listingFilterDeals" data-v="${v}">${l}</button>`)}</div>
    <div class="card">${list.length ? list.map(dealRow) : html`<div class="empty">No deals here yet.</div>`}</div>`);
}
function listingFilterDeals(el) { dealFilter = el.dataset.v; render(); }

// ---------- boot ----------
async function boot() {
  try { S.user = (await api.get('/auth/me')).user; } catch { return; }
  document.getElementById('shell').classList.remove('hidden');
  try { await loadCatalog(); } catch (e) { setHtml(main, html`<div class="card"><h3>Something went wrong</h3><div class="err">${e.message}</div><a class="btn" href="/app.html">Try again</a> <button class="btn ghost" type="button" data-help>Ask Bwiyando AI</button></div>`); return; }
  // the account's saved language/theme win over this browser's (so they follow the user to a new phone)
  if (S.user.theme && S.user.theme !== document.documentElement.dataset.theme) setTheme(S.user.theme);
  if (S.user.language && S.user.language !== getLang() && !sessionStorage.getItem('as_lang_synced')) {
    sessionStorage.setItem('as_lang_synced', '1'); localStorage.setItem('as_ui_lang', S.user.language); location.reload(); return;
  }
  sessionStorage.setItem('as_lang_synced', '1');
  if (S.user.language !== getLang()) api.patch('/users/me/settings', { language: getLang() }).catch(() => {});  // header EN|RW switch
  document.getElementById('shell').classList.remove('hidden');
  if (S.user.role !== 'admin') document.getElementById('analyticsLink').classList.remove('hidden');
  const note = sessionStorage.getItem('as_note'); if (note) { sessionStorage.removeItem('as_note'); toast(note); }
  if (S.user.role === 'admin' && (!location.hash || location.hash === '#/dashboard')) location.hash = '#/staff';
  window.addEventListener('hashchange', () => {
    document.querySelectorAll('.overlay').forEach((o) => o.remove());   // a sheet left open must not cover the next page
    render();
  });
  alerts.drawBanner(document.getElementById('alertBanner'));
  alerts.startAlerts(misc.setBell);     // bell count, loud sound and phone notification for new events
  render();
}
boot();

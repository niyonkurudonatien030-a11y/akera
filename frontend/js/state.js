// Shared application state and tiny helpers used by all views.
export const S = { user: null, timers: [], rerender: () => {} };
export const go = (hash) => { if (location.hash === hash) S.rerender(); else location.hash = hash; };
export const canTrade = () => S.user.role !== 'admin';          // every member can buy, sell and ask for services
// Two modes: 'market' (buy and sell goods) and 'services' (vets and agronomists). Remembered on this phone.
export const getMode = () => { try { return localStorage.getItem('ak_mode') === 'services' ? 'services' : 'market'; } catch { return S.mode || 'market'; } };
export const setMode = (m) => { S.mode = m; try { localStorage.setItem('ak_mode', m); } catch { /* private mode */ } document.documentElement.dataset.mode = m; };
export const aiLanguage = () => localStorage.getItem('as_lang') || 'en';

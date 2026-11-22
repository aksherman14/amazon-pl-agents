// Amazon in-page helpers (paste into the Amazon tab; also saved to localStorage.pl_helpers)
// srch(q) -> [{a, p, rv, b, t}]   det(asin) -> "ASIN brand | Item Weight .. | #rank in cat | say: ..."
window.srch = async (q) => {
  const h = await (await fetch('/s?k=' + encodeURIComponent(q), {credentials: 'include'})).text();
  const doc = new DOMParser().parseFromString(h, 'text/html');
  const out = [];
  doc.querySelectorAll('div[data-component-type="s-search-result"][data-asin]').forEach(el => {
    const a = el.getAttribute('data-asin'); if (!a) return;
    const pt = el.querySelector('.a-price .a-offscreen'); const p = pt ? +pt.textContent.replace(/[^\d.]/g, '') : 0;
    const txt = el.innerText || el.textContent || '';
    let rv = 0; const rl = el.querySelector('[aria-label*="ratings"], a[href*="customerReviews"] span');
    const rm = (rl && (rl.getAttribute('aria-label') || rl.textContent) || '').replace(/,/g, '').match(/([\d.]+)\s*(K)?/);
    if (rm) rv = Math.round(+rm[1] * (rm[2] ? 1000 : 1));
    const bm = txt.match(/([\d.]+)(K)?\+?\s*bought in past month/i);
    const b = bm ? Math.round(+bm[1] * (bm[2] ? 1000 : 1)) : 0;
    const t = (el.querySelector('h2') || {}).textContent || '';
    out.push({a, p, rv, b, t: t.trim()});
  });
  return out;
};
window.det = async (asin) => {
  const h = await (await fetch('/dp/' + asin, {credentials: 'include'})).text();
  const doc = new DOMParser().parseFromString(h, 'text/html');
  const brand = ((doc.querySelector('#bylineInfo') || {}).textContent || '').replace(/Visit the|Store|Brand:/g, '').trim();
  const body = (doc.querySelector('#prodDetails, #detailBullets_feature_div, #productDetails_feature_div') || doc.body).textContent.replace(/\s+/g, ' ');
  const w = (body.match(/Item Weight\s*:?\s*\u200e?\s*([\d.]+ (?:pounds|ounces|grams|kilograms))/i) || [])[1];
  const rank = (body.match(/#[\d,]+ in [A-Za-z&,' ]+/) || [''])[0];
  // "Customers say" summary is a base64 JSON fragment after the heading
  let say = '';
  const i = h.indexOf('Customers say');
  if (i > 0) { for (const m of h.slice(i, i + 60000).matchAll(/k\+b64 ([A-Za-z0-9+\/=]+)/g)) { try { const j = JSON.parse(decodeURIComponent(escape(atob(m[1])))); const fr = j['k-data']?.fragments; if (fr && fr.length) { say = fr.map(f => f.inertText || '').join(' '); break; } } catch (e) {} } }
  return `${asin} ${brand} | ${w ? 'Item Weight ' + w : ''} | ${rank} | say: ${say}`;
};

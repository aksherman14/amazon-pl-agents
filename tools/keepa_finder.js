// Segmented Keepa Product Finder sweep — paste/eval in Ali's EXISTING Keepa tab (never open new tabs).
// Usage (from Claude in Chrome javascript_tool):
//   eval(localStorage.kfSweep || '<this file>');  await kfPage({root:1055398, lo:1, hi:100, page:0, price:null})
// Returns {rows:[...], page, pages, total, capped, keys}. Python side: pl/screen.ingest + pl/coverage.checkpoint.
// Field names are mapped defensively; `keys` lists raw row fields seen so the mapping can be calibrated.
window.kfSel = function ({root, lo, hi, price, salesMin}) {
  const f = {
    rootCategory: {filterType: "autocomplete", type: "equals", filter: String(root)},
    SALES_current: {filterType: "number", type: "inRange", filter: lo, filterTo: hi},
  };
  if (price) f.BUY_BOX_SHIPPING_current = {filterType: "number", type: "inRange", filter: price[0], filterTo: price[1]};
  if (salesMin) f.monthlySold = {filterType: "number", type: "greaterThanOrEqual", filter: salesMin}; // verify colId
  return {f, s: [{colId: "SALES_current", sort: "asc"}], t: "g", u: "METRIC"};
};
window.kfGrid = () => document.querySelector('.ag-root-wrapper')?.__agComponent;
const pick = (d, names) => { for (const n of names) { const v = n.split('.').reduce((o, k) => o?.[k], d); if (v !== undefined && v !== null && v !== '') return v; } return null; };
window.kfRow = d => ({
  asin: pick(d, ['asin', 'ASIN']),
  parent: pick(d, ['parentAsin', 'parentASIN', 'parent']),
  title: pick(d, ['title', 'TITLE']),
  brand: pick(d, ['brand', 'BRAND']),
  rank: pick(d, ['SALES_current', 'salesRank', 'current_SALES']),
  units: pick(d, ['monthlySold', 'MONTHLY_SOLD', 'boughtPastMonth']),
  units_scope: d.parentAsin ? 'child-or-parent (Keepa: badge is per listing)' : 'asin',
  units_source: 'Amazon "bought in past month" via Keepa (estimate, lower bound)',
  price: (v => v == null ? null : (v > 1000 ? v / 100 : v))(pick(d, ['BUY_BOX_SHIPPING_current', 'buyBoxPrice', 'NEW_current'])),
  reviews: pick(d, ['COUNT_REVIEWS_current', 'reviewCount']),
  weight_g: pick(d, ['packageWeight', 'itemWeight']),
  amazon_retail: (v => v == null ? null : v > 0)(pick(d, ['AMAZON_current'])) ,
  cat: pick(d, ['categoryTreeString', 'subCategory', 'productGroup']),
});
window.kfPage = async function (task, waitMs = 6000) {
  const sel = kfSel(task);
  const want = '#!finder/' + encodeURIComponent(JSON.stringify(sel));
  if (location.hash !== want) { location.hash = want; await new Promise(r => setTimeout(r, waitMs)); }
  const g = kfGrid(); if (!g) return {error: 'grid not found'};
  const api = g.gridOptions?.api || g.gridApi || g.api;
  api.paginationGoToPage(task.page || 0); await new Promise(r => setTimeout(r, 1500));
  const rows = []; let keys = null;
  api.forEachNodeAfterFilterAndSort?.(() => {});
  const start = api.paginationGetPageSize() * api.paginationGetCurrentPage();
  for (let i = start; i < start + api.paginationGetPageSize(); i++) {
    const n = api.getDisplayedRowAtIndex(i); if (!n?.data) break;
    keys = keys || Object.keys(n.data); rows.push({...kfRow(n.data), root: task.root});
  }
  const total = api.getDisplayedRowCount(); const pages = api.paginationGetTotalPages();
  const txt = document.body.innerText;
  const capped = /limit(ed)? to|maximum of|showing first/i.test(txt);  // provider cap hint → split segment
  return {rows: rows.filter(r => r.asin), page: task.page || 0, pages, total, capped, keys};
};
'ok';

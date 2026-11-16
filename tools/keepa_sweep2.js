// In-page Stage A sweep for Ali's existing Keepa Product Finder tab (v2, 2026-11-16).
// Why in-page: the browser tool returns only ~1 KB per call, so rows can't be shipped out.
// Keepa does the heavy filtering server-side; this engine scrolls the grid, screens every survivor,
// groups them into niches (leaf category) and keeps state in localStorage so runs resume.
// Start: sw.start(maxMinutes)   Poll: sw.status()   Results: sw.niches(offset, n)
function __swCode() {
  const ROOTS = [[1055398,"Home & Kitchen"],[3760901,"Health & Household"],[3375251,"Sports & Outdoors"],
    [228013,"Tools & Home Improvement"],[2619533011,"Pet Supplies"],[3760911,"Beauty & Personal Care"],
    [15684181,"Automotive"],[1064954,"Office Products"],[2617941011,"Arts, Crafts & Sewing"],
    [2972638011,"Patio, Lawn & Garden"],[165796011,"Baby"],[165793011,"Toys & Games"],[172282,"Electronics"],
    [16310091,"Industrial & Scientific"],[11091801,"Musical Instruments"]];
  const SEGS = [[1,100],[101,500],[501,1000],[1001,2500],[2501,5000],[5001,10000],
                [10001,25000],[25001,50000],[50001,100000],[100001,250000]]; // last 4 = sales-based discovery
  // Roots already exclude Grocery and Clothing. Here: alcohol-related, haram, tobacco, consumable drinks.
  const EXCL = /\b(wine|beer|whiskey|whisky|bourbon|liquor|vodka|tequila|cocktail|bar tools|bartender|corkscrew|decanter|brewing|vape|vaping|cigar|cigarette|hookah|tobacco|pork|bacon|gelatin|lard|drink mix)\b/i;
  const BIG = new Set(["3m","amazon basics","amazonbasics","mueller","copper fit","dr. scholl's","futuro","ace","oxo","rubbermaid","cuisinart","kitchenaid","anker","apple","samsung","philips","braun","nike","adidas","under armour","lego","hasbro","mattel","l'oreal paris","loreal","neutrogena","cerave","olay","dove","gillette","colgate","crest","oral-b","purina","kong","black+decker","dewalt","milwaukee","stanley","bosch","makita","ryobi","craftsman","scotch","post-it","sharpie","bic","crayola","elmer's","hp","logitech","sony","lg","ninja","keurig","yeti","hydro flask","contigo","zojirushi","vitamix","dyson","shark","bissell","owala","simple modern","lodge","pyrex","ziploc","glad","clorox","lysol","bounty","charmin","tide","gain","method","mrs. meyer's","burt's bees","nivea","aveeno","vaseline","the ordinary","la roche-posay","revlon","maybelline","e.l.f.","schick","philips norelco","waterpik","fitbit","garmin","jbl","bose","beats","cricut","melissa & doug","fisher-price","pampers","huggies","graco","chicco","dr. brown's","philips avent","greenies","blue buffalo","weber","traeger","coleman","igloo","stanley 1913","energizer","duracell","amazon"]);
  const kTime = m => new Date((m + 21564000) * 60000);
  const LS = "sw2";
  // keepa.com clears localStorage on reload → state lives in IndexedDB "swdb" (mirrored in window.__swState).
  const idb = () => new Promise((ok, no) => { const r = indexedDB.open("swdb", 1); r.onupgradeneeded = () => r.result.createObjectStore("kv"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
  const idbGet = async k => { const db = await idb(); return new Promise(ok => { const q = db.transaction("kv").objectStore("kv").get(k); q.onsuccess = () => ok(q.result); q.onerror = () => ok(null); }); };
  const idbPut = async (k, v) => { const db = await idb(); return new Promise(ok => { const t = db.transaction("kv", "readwrite"); t.objectStore("kv").put(v, k); t.oncomplete = () => ok(true); t.onerror = () => { window.__swSaveErr = String(t.error); ok(false); }; }); };
  const load = () => window.__swState || null;
  const save = s => { window.__swState = s; idbPut(LS, JSON.stringify(s)); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const grid = () => { const g = document.querySelector('.ag-root-wrapper')?.__agComponent; return g && (g.gridOptions?.api || g.gridApi || g.api) };

  function fresh() {
    const q = []; for (const [id, name] of ROOTS) for (const [lo, hi] of SEGS) q.push({root: id, name, lo, hi});
    return {v: 2, started: new Date().toISOString(), queue: q, i: 0, seg: {}, niches: {}, cnt: {rows: 0, cand: 0, main: 0, watch: 0},
            rej: {}, limits: [], seen: 0, keepaTotal: 0, running: false, log: []};
  }
  function filt(t) {
    return {rootCategory: {filterType: "autocomplete", type: "equals", filter: String(t.root)},
      SALES_current: {filterType: "number", type: "inRange", filter: t.lo, filterTo: t.hi},
      monthlySold: {filterType: "number", type: "greaterThanOrEqual", filter: t.ms ?? 500},
      BUY_BOX_SHIPPING_current: {filterType: "number", type: "inRange", filter: t.plo ?? 20, filterTo: t.phi ?? 60},
      packageWeight: {filterType: "number", type: "inRange", filter: 1, filterTo: 900}};
  }
  function screen(d, s) {
    const tree = (d.categoryTree || []).map(c => c.name).join(" > ");
    const brand = (d.brand || "").toLowerCase().trim();
    const rej = r => { s.rej[r] = (s.rej[r] || 0) + 1; return null };
    if (EXCL.test(d.title + " " + tree)) return rej("excluded category/haram");
    // ingestibles / OTC drugs: food-like, gelatin risk, gated + testing → out of the private-label track
    if (/Vitamins, Minerals & Supplements|Sports Nutrition|Medications & Treatments|Oral Care|Baby Foods|Diet & Sports Nutrition/.test(tree)) return rej("ingestible/OTC");
    if (BIG.has(brand)) return rej("big brand");
    if (d.availabilityAmazon != null && d.availabilityAmazon >= 0) return rej("Amazon Retail sells");
    if (d.hazardousMaterials && d.hazardousMaterials.length) return rej("hazmat");
    if (d.isAdultProduct) return rej("adult");
    const leaf = (d.categoryTree || []).slice(-1)[0] || {catId: d.rootCategory, name: "?"};
    return {a: d.asin, p: d.parentAsin || null, b: d.brand || "?", u: d.monthlySold, pr: (d.BUY_BOX_SHIPPING_current || 0) / 100,
            rv: d.COUNT_REVIEWS_current || 0, r: d.SALES_current, w: d.packageWeight, ls: d.listedSince ? kTime(d.listedSince).toISOString().slice(0, 7) : null,
            lf: leaf.catId, ln: leaf.name, path: tree, t: (d.title || "").slice(0, 70), it: d.itemTypeKeyword || null,
            s90: d.SALES_avg90 || null, s365: d.SALES_avg365 || null, fba: d.fbaFees?.pickAndPackFee ? d.fbaFees.pickAndPackFee / 100 : null};
  }
  function addNiche(s, c, rootName) {
    const n = s.niches[c.lf] || (s.niches[c.lf] = {lf: c.lf, ln: c.ln, root: rootName, path: c.path.split(" > ").slice(-3).join(" > "), items: []});
    const parentKey = c.p || c.a;
    const ex = n.items.find(x => (x.p || x.a) === parentKey);
    if (ex) { if (ex.fba == null) Object.assign(ex, {r: c.r, s365: c.s365, fba: c.fba, w: c.w}); return; }   // parent counted once (avoid double counting)
    n.items.push({a: c.a, p: c.p, b: c.b, u: c.u, pr: c.pr, rv: c.rv, ls: c.ls, t: c.t, r: c.r, s365: c.s365, fba: c.fba, w: c.w}); if (n.items.length > 40) { n.items.sort((x, y) => y.u - x.u); n.items.length = 40; }
  }
  async function collect(t, s) {
    location.hash = '#!finder/' + encodeURIComponent(JSON.stringify({f: filt(t), s: [{colId: "SALES_current", sort: "asc"}], t: "g", u: "METRIC"}));
    await sleep(7000);
    let api = grid(); if (!api) { await sleep(5000); api = grid(); }
    if (!api) throw new Error("grid not found");
    try { api.paginationSetPageSize(1000) } catch (e) {}
    const total = api.getDisplayedRowCount();
    const got = new Map();
    const grab = () => api.forEachNode(n => { if (n.data && !got.has(n.data.asin)) got.set(n.data.asin, n.data) });
    for (let pass = 0; pass < 2 && got.size < total; pass++) {
      for (let p = 0; p < api.paginationGetTotalPages(); p++) {
        api.paginationGoToPage(p); await sleep(300);
        for (let i = p * 1000; i < Math.min(total, (p + 1) * 1000); i += 20) {
          api.ensureIndexVisible(i, 'top');
          for (let k = 0; k < 40 && !api.getDisplayedRowAtIndex(i)?.data; k++) await sleep(100);  // wait for the block
          grab(); await sleep(150);   // pace requests — fast scrolling makes Keepa drop the connection
        }
      }
    }
    return {total, rows: [...got.values()]};
  }
  async function run(maxMin) {
    if (!window.__swState) { const j = await idbGet(LS); window.__swState = j ? JSON.parse(j) : null; }
    const s = load() || fresh(); s.running = true; s.needReload = false; s.stopAt = Date.now() + maxMin * 60000; save(s);
    while (s.i < s.queue.length && Date.now() < s.stopAt && !window.__swStop) {
      const qn = +((document.body.innerText.match(/Quota\s*(\d+)%/) || [])[1] || 100);
      if (qn <= (s.quotaFloor ?? 12)) { s.limits.push(`paused: Keepa quota ${qn}% ≤ floor`); s.pausedQuota = true; break; }   // Ali: never exhaust Keepa
      const t = s.queue[s.i]; const key = `${t.root}:${t.lo}-${t.hi}` + (t.plo != null ? `:$${t.plo}-${t.phi}` : "");
      try {
        const {total, rows} = await collect(t, s);
        if (total >= 10000 && !t.plo) {   // provider cap → split by price band, dedupe via parent/asin
          for (const [a, b] of [[20, 25], [25, 30], [30, 40], [40, 60]]) s.queue.splice(s.i + 1, 0, {...t, plo: a, phi: b});
          s.limits.push(`${key}: Keepa shows max 10,000 rows → split by price`);
          s.seg[key] = {total, got: 0, split: true}; s.i++; save(s); continue;
        }
        if (rows.length < total * 0.97) { await sleep(60000); const again = await collect(t, s); if (again.rows.length > rows.length) { rows.length = 0; rows.push(...again.rows); } }
        if (rows.length < total * 0.97) {
          s.needReload = true; s.log.push(`${key} partial ${rows.length}/${total} — Keepa connection dropped; reload tab and resume`);
          save(s); break;   // segment NOT marked done → retried after reload
        }
        let c = 0;
        for (const d of rows) { s.cnt.rows++; const x = screen(d, s); if (!x) continue; c++; s.cnt.cand++; x.u >= 1000 ? s.cnt.main++ : s.cnt.watch++; addNiche(s, x, t.name); }
        s.seg[key] = {total, got: rows.length, cand: c, at: new Date().toISOString().slice(0, 16)};
        if (rows.length < total) s.limits.push(`${key}: loaded ${rows.length}/${total} rows`);
      } catch (e) { s.seg[key] = {error: String(e).slice(0, 120)}; s.log.push(`${key} ${e}`); }
      s.i++; save(s); await sleep(2000);
    }
    s.running = false; s.finishedAt = new Date().toISOString(); save(s);
  }
  function scoreNiches(s) {
    const now = new Date(); const out = [];
    for (const n of Object.values(s.niches)) {
      const by = {}; let tot = 0;
      for (const x of n.items) { by[x.b] = (by[x.b] || 0) + x.u; tot += x.u; }
      const bm = Object.keys(by).filter(b => n.items.some(x => x.b === b && x.u >= 1000));
      const bw = Object.keys(by).filter(b => n.items.some(x => x.b === b && x.u >= 500));
      const [tb, tu] = Object.entries(by).sort((a, b) => b[1] - a[1])[0] || ["?", 0];
      const newc = n.items.filter(x => x.ls && (now - new Date(x.ls + "-01")) / 2.63e9 <= 18 && x.u >= 300);
      const lowRev = n.items.filter(x => x.rv < 500).length;
      const tier = bm.length >= 2 ? "main" : bw.length >= 2 ? "secondary" : "single";
      // seasonality: today's rank much better than the 365-day average = seasonal spike (e.g. Christmas decor in Nov)
      const sp = n.items.filter(x => x.s365 && x.r).map(x => x.s365 / x.r).sort((a, b) => a - b);
      const spike = sp.length ? sp[Math.floor(sp.length / 2)] : null;
      const seasonal = (spike != null && spike > 2.5) || /ornament|christmas|garland|wreath|tree skirt|halloween|easter|stocking|advent/i.test(n.ln + " " + n.path);
      // FBA fee share of price (Keepa pick&pack): bulky/heavy items fail the 30% margin — keep ≤ 22%
      const fs = n.items.filter(x => x.fba && x.pr).map(x => x.fba / x.pr).sort((a, b) => a - b);
      const fbaShare = fs.length ? fs[Math.floor(fs.length / 2)] : null;
      const pass = tier !== "single" && tu / tot <= 0.40 && lowRev >= 3 && new Set(newc.map(x => x.b)).size >= 2 && !seasonal
                   && fbaShare != null && fbaShare <= 0.22;
      out.push({lf: n.lf, ln: n.ln, path: n.path, root: n.root, tier, pass, brandsMain: bm.length, brandsWatch: bw.length,
                topBrand: tb, topShare: +(tu / tot).toFixed(2), units: tot, listings: n.items.length, lowRev, newcomers: newc.length,
                seasonal, spike: spike && +spike.toFixed(1), fbaShare: fbaShare && +fbaShare.toFixed(2),
                top: n.items.sort((a, b) => b.u - a.u).slice(0, 6).map(x => [x.a, x.b, x.u, x.pr, x.rv, x.ls, x.fba, x.w])});
    }
    const rk = {main: 0, secondary: 1, single: 2};
    return out.sort((a, b) => (b.pass - a.pass) || (rk[a.tier] - rk[b.tier]) || (b.units - a.units));
  }
  window.sw = {
    start(maxMin = 50) { if (window.__swRunning) return "already running"; window.__swStop = false; window.__swRunning = true; run(maxMin).finally(() => window.__swRunning = false); return "started"; },
    stop() { window.__swStop = true; return "stopping after current segment"; },
    reset() { save(fresh()); return "reset"; },
    async restore() { const j = await idbGet(LS); window.__swState = j ? JSON.parse(j) : null; return window.__swState ? `restored i=${window.__swState.i}` : "no saved state"; },
    status() { const s = load(); if (!s) return "no state"; const q = (document.body.innerText.match(/Quota\s*(\d+%)/) || [])[1]; return JSON.stringify({quota: q, needReload: !!s.needReload, i: s.i, of: s.queue.length, cur: s.queue[s.i] && `${s.queue[s.i].name} ${s.queue[s.i].lo}-${s.queue[s.i].hi}`, running: !!window.__swRunning, cnt: s.cnt, niches: Object.keys(s.niches).length, rej: s.rej, limits: s.limits.length, errs: s.log.length}); },
    niches(off = 0, n = 3, onlyPass = true) { const s = load(); const all = scoreNiches(s).filter(x => !onlyPass || x.pass); return JSON.stringify({count: all.length, items: all.slice(off, off + n)}); },
    segs() { const s = load(); return s.seg; },
    raw: load,
  };
  return "sw ready";
}
__swCode();
(async () => { const db = await new Promise(ok => { const r = indexedDB.open("swdb", 1); r.onupgradeneeded = () => r.result.createObjectStore("kv"); r.onsuccess = () => ok(r.result); });
  const t = db.transaction("kv", "readwrite"); t.objectStore("kv").put('(' + __swCode.toString() + ')()', "code"); })();
// After a reload: (async()=>{const db=await new Promise(o=>{const r=indexedDB.open("swdb",1);r.onsuccess=()=>o(r.result)});const q=db.transaction("kv").objectStore("kv").get("code");q.onsuccess=()=>(0,eval)(q.result)})()

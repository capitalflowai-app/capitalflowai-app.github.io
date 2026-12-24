/* v731: czy narzędzia z zakładki „Wykresy” miały dawniej rację? Ten sam silnik co na stronie (wycięty z index.html), lata świec, bez zaglądania w przyszłość:
   w każdej sprawdzanej chwili narzędzia widzą tylko 500 wcześniejszych świec, a wynik to kierunek ceny po H następnych. Porównanie z przypadkiem = jak często ta sama cena
   i tak szła w tę stronę. Rynki ruszają się razem, więc niepewność liczona po chwilach, nie po pojedynczych wskazaniach. Zapis: ai/narzedzia-at.json (strona: data/narzedzia-at.json).
   Ocena raz na 6 dni albo po zmianie silnika. Codziennie samokontrola: te same linie policzone drugi raz, innym zapisem wzorów, na świeżych świecach; narzędzie, które się nie zgadza,
   trafia do listy `zle` i strona przestaje je pokazywać. Bez kluczy i kont. Błąd pobrania = poprzedni plik zostaje, przebieg zielony. */
const MONETY = ['BTC', 'ETH', 'XRP', 'BNB', 'SOL', 'DOGE', 'ADA', 'TRX', 'LINK', 'LTC'], ST = {'30m': 18e5, '1h': 36e5, '4h': 144e5, '1d': 864e5, '1w': 6048e5};
const LINIE = ['sma', 'rsi', 'macd', 'sto', 'adx', 'sup', 'cci', 'mfi', 'bol', 'ich', 'don', 'psar', 'obv'];
const ILE = {'30m': 8000, '1h': 8000, '4h': 8000, '1d': 4000, '1w': 700}, H = 10, OKNO = 500, MIN = 200;

/* wycięcie silnika ze strony: od WF_F do końca WF_T */
function silnik(html) {
  const a = html.indexOf('const WF_F=(()=>{'), k = 'szac,fkier,strefy,sma,', b = html.indexOf('})();', html.indexOf(k)) + 5; if (a < 0 || html.indexOf(k) < 0 || b < a) throw new Error('nie ma silnika w index.html');
  const M = new Function('const WF_MIN=40;' + html.slice(a, b) + ';return {WF_F,WF_T};')(); let s = 0; for (const z of html.slice(a, b)) s = (s * 31 + z.codePointAt(0)) >>> 0; M.s = s; return M;
}
/* K: {moneta: świece}; wszystkie mają wspólny koniec, dlatego chwile liczone od końca są te same */
function ocena(K, iv, M) {
  const T = {}, okno = iv === '1w' ? 200 : OKNO, zap = (id, j, e, tr, p) => { const t = T[id] || (T[id] = {n: 0, u: 0, p: 0, E: {}}); t.n++; t.u += tr; t.p += p; t.E[j] = (t.E[j] || 0) + e; };
  let m = 0, od = null;
  for (const c in K) {
    const S = K[c], n = S.length, C = []; for (let i = n - 1 - H; i >= okno; i -= H) C.push(i); if (C.length < 10) continue; m++; od = od == null ? S[okno][0] : Math.min(od, S[okno][0]);
    const g = i => S[i + H][4] > S[i][4] ? 1 : 0, pu = C.reduce((s, i) => s + g(i), 0) / C.length;
    for (const i of C) {
      const X = S.slice(i + 1 - okno, i + 1), F = M.WF_F.szukaj(X, iv === '1w' ? 2 : 3); F.n = X.length;
      const B = M.WF_T.licz(X, iv, F); if (!B) continue; const R = M.WF_T.zywa(B, X, S[i][4], null), G = R.glos, up = g(i), z = (id, k) => { if (!k) return; const tr = k > 0 ? up : 1 - up, p = k > 0 ? pu : 1 - pu; zap(id, n - i, tr - p, tr, p); };
      for (const q in G.G) for (const id in G.G[q]) z(id, G.G[q][id]);
      z('piv', R.piv ? Math.sign(S[i][4] - R.piv.P) : 0); z('wid', R.wid ? R.wid.k : 0);   // mają strzałkę na obrazie, ale nie głosują
      z('raz', G.k);
    }
  }
  const O = {}; for (const id in T) { const t = T[id]; if (t.n < MIN) continue; const e = Object.values(t.E), v = Math.sqrt(e.reduce((s, x) => s + x * x, 0)) || 1; O[id] = [t.n, Math.round(1000 * t.u / t.n) / 10, Math.round(1000 * t.p / t.n) / 10, Math.round(10 * e.reduce((s, x) => s + x, 0) / v) / 10]; }
  return {m, od, o: O};
}

/* samokontrola: wzory z podręcznika zapisane inaczej niż na stronie (sumy liczone od nowa, bez wspólnych funkcji) → {narzędzie: [[linia ze strony, linia wzorcowa]…]} */
function wzor(S, R) {
  const n = S.length, H = S.map(s => s[2]), L = S.map(s => s[3]), C = S.map(s => s[4]), V = S.map(s => s[5]), I = [...Array(n).keys()], W = {}, su = X => X.reduce((a, b) => a + b, 0), od = (X, i, p) => X.slice(i - p + 1, i + 1), mx = X => Math.max(...X), mn = X => Math.min(...X);
  const ema = (X, p) => { const s = X.findIndex(x => x != null), Z = Array(n).fill(null); Z[s + p - 1] = su(X.slice(s, s + p)) / p; for (let i = s + p; i < n; i++) Z[i] = X[i] * 2 / (p + 1) + Z[i - 1] * (1 - 2 / (p + 1)); return Z; };
  const odch = (i, p) => { const w = od(C, i, p), m = su(w) / p; return [m, Math.sqrt(su(w.map(x => (x - m) ** 2)) / p)]; }, sr = (i, p) => i < p - 1 ? null : (mx(od(H, i, p)) + mn(od(L, i, p))) / 2;
  W.sma = [[R.sma.a, ema(C, 20)], [R.sma.c, I.map(i => i < 199 ? null : su(od(C, i, 200)) / 200)]];
  { const r = Array(n).fill(null); let g = 0, l = 0; for (let i = 1; i < n; i++) { const d = C[i] - C[i - 1]; if (i <= 14) { g += Math.max(d, 0) / 14; l += Math.max(-d, 0) / 14; } else { g = (g * 13 + Math.max(d, 0)) / 14; l = (l * 13 + Math.max(-d, 0)) / 14; } if (i >= 14) r[i] = 100 - 100 / (1 + g / l); } W.rsi = [[R.rsi.v, r]]; }
  { const a = ema(C, 12), b = ema(C, 26), m = I.map(i => a[i] == null || b[i] == null ? null : a[i] - b[i]); W.macd = [[R.macd.m, m], [R.macd.s, ema(m, 9)]]; }
  { const k = I.map(i => i < 13 ? null : 100 * (C[i] - mn(od(L, i, 14))) / (mx(od(H, i, 14)) - mn(od(L, i, 14)))), s = I.map(i => i < 15 ? null : su(od(k, i, 3)) / 3); W.sto = [[R.sto.k, s], [R.sto.d, I.map(i => i < 17 ? null : su(od(s, i, 3)) / 3)]]; }
  { const T = I.map(i => i ? Math.max(H[i], C[i - 1]) - Math.min(L[i], C[i - 1]) : 0), u = I.map(i => i ? H[i] - H[i - 1] : 0), d = I.map(i => i ? L[i - 1] - L[i] : 0), w = X => { const Z = Array(n).fill(null); let s = su(X.slice(1, 15)); Z[14] = s; for (let i = 15; i < n; i++) { s = s - s / 14 + X[i]; Z[i] = s; } return Z; };
    const t = w(T), p = w(I.map(i => u[i] > d[i] && u[i] > 0 ? u[i] : 0)), m = w(I.map(i => d[i] > u[i] && d[i] > 0 ? d[i] : 0)), pd = I.map(i => t[i] == null ? null : 100 * p[i] / t[i]), md = I.map(i => t[i] == null ? null : 100 * m[i] / t[i]), dx = I.map(i => t[i] == null ? null : 100 * Math.abs(pd[i] - md[i]) / (pd[i] + md[i])), a = Array(n).fill(null);
    a[27] = su(dx.slice(14, 28)) / 14; for (let i = 28; i < n; i++) a[i] = (a[i - 1] * 13 + dx[i]) / 14; W.adx = [[R.adx.p, pd], [R.adx.m, md], [R.adx.a, a]];
    const tr = [H[0] - L[0], ...T.slice(1)], at = Array(n).fill(null), l = Array(n).fill(null), k = Array(n).fill(0); let gu, gl, z; at[9] = su(tr.slice(0, 10)) / 10; for (let i = 10; i < n; i++) at[i] = (at[i - 1] * 9 + tr[i]) / 10;
    for (let i = 9; i < n; i++) { const q = (H[i] + L[i]) / 2, a1 = q + 3 * at[i], a2 = q - 3 * at[i]; if (i === 9) { gu = a1; gl = a2; z = C[i] >= q ? 1 : -1; } else { gu = a1 < gu || C[i - 1] > gu ? a1 : gu; gl = a2 > gl || C[i - 1] < gl ? a2 : gl; z = z === 1 ? (C[i] < gl ? -1 : 1) : (C[i] > gu ? 1 : -1); } k[i] = z; l[i] = z === 1 ? gl : gu; } W.sup = [[R.sup.l, l], [R.sup.k, k]]; }
  const tp = I.map(i => (H[i] + L[i] + C[i]) / 3);
  W.cci = [[R.cci, I.map(i => { if (i < 19) return null; const w = od(tp, i, 20), m = su(w) / 20; return (tp[i] - m) / (.015 * su(w.map(x => Math.abs(x - m))) / 20); })]];
  W.mfi = [[R.mfi, I.map(i => { if (i < 14) return null; let p = 0, q = 0; for (let j = i - 13; j <= i; j++) { if (tp[j] > tp[j - 1]) p += tp[j] * V[j]; if (tp[j] < tp[j - 1]) q += tp[j] * V[j]; } return q ? 100 - 100 / (1 + p / q) : 100; })]];
  W.bol = [[R.bol.g, I.map(i => { if (i < 19) return null; const [m, s] = odch(i, 20); return m + 2 * s; })], [R.bol.d, I.map(i => { if (i < 19) return null; const [m, s] = odch(i, 20); return m - 2 * s; })]];
  W.ich = [[R.ich.k, I.map(i => sr(i, 26))], [R.ich.a.slice(0, n), I.map(i => i - 26 < 25 ? null : (sr(i - 26, 9) + sr(i - 26, 26)) / 2)], [R.ich.b.slice(0, n), I.map(i => i < 26 ? null : sr(i - 26, 52))]];
  W.don = [[R.don.g, I.map(i => i < 19 ? null : mx(od(H, i, 20)))], [R.don.d, I.map(i => i < 19 ? null : mn(od(L, i, 20)))]];
  { let z = C[1] >= C[0] ? 1 : -1, e = z > 0 ? H[0] : L[0], f = .02; const P = [z > 0 ? L[0] : H[0]]; for (let i = 1; i < n; i++) { let x = P[i - 1] + f * (e - P[i - 1]); const a = Math.max(0, i - 2); if (z > 0) { x = Math.min(x, ...L.slice(a, i)); if (L[i] < x) { z = -1; x = e; e = L[i]; f = .02; } else if (H[i] > e) { e = H[i]; f = Math.min(.2, f + .02); } } else { x = Math.max(x, ...H.slice(a, i)); if (H[i] > x) { z = 1; x = e; e = H[i]; f = .02; } else if (L[i] < e) { e = L[i]; f = Math.min(.2, f + .02); } } P.push(x); } W.psar = [[R.psar.l, P]]; }
  if (R.vwap) { const o = R.vwap.od; let a = 0, b = 0; W.vwap = [[R.vwap.v, I.map(i => { if (i < o) return null; a += tp[i] * V[i]; b += V[i]; return a / b; })]]; }
  { let s = 0; W.obv = [[R.obv.v, I.map(i => i ? s += Math.sign(C[i] - C[i - 1]) * V[i] : 0)]]; }
  return W;
}
/* narzędzia, których linie różnią się od wzorca albo których w ogóle nie ma */
function niezgodne(S, iv, M) {
  const F = M.WF_F.szukaj(S, 3); F.n = S.length; const R = M.WF_T.licz(S, iv, F), Z = []; for (const k of LINIE) if (!R || !R[k]) Z.push(k); if (Z.length) return Z;
  const W = wzor(S, R), rozne = (a, b) => a.length !== b.length || a.some((x, i) => (x == null) !== (b[i] == null) || (x != null && !(Math.abs(x - b[i]) <= 1e-6 * Math.max(Math.abs(b[i]), S[i][4] / 1e3)))); for (const k in W) if (W[k].some(([a, b]) => rozne(a, b))) Z.push(k); return Z;
}

async function swiece(c, iv, ile, now) {
  const W = []; let kon = now;
  while (W.length < ile) {
    const r = await fetch(`https://data-api.binance.vision/api/v3/klines?symbol=${c}USDT&interval=${iv}&limit=1000&endTime=${kon}`, {signal: AbortSignal.timeout(20000)}); if (!r.ok) throw new Error(`${c} ${iv}: HTTP ${r.status}`);
    const j = await r.json(); if (!Array.isArray(j) || !j.length) break; W.unshift(...j.map(x => [+x[0], +x[1], +x[2], +x[3], +x[4], +x[7]])); kon = j[0][0] - 1; if (j.length < 1000) break;
  }
  const o = W.filter(x => x.every(Number.isFinite) && x[3] > 0 && x[0] + ST[iv] <= now); if (o.length && now - o[o.length - 1][0] > 3 * ST[iv]) throw new Error(`${c} ${iv}: stare świece`); return o.slice(-ile);
}

async function main() {
  const fs = require('fs'), path = require('path'), K0 = path.join(__dirname, '..'), P = path.join(K0, 'ai', 'narzedzia-at.json'), now = Date.now(); let st = null;
  try { st = JSON.parse(fs.readFileSync(P, 'utf8')); } catch (e) { /* pierwszy raz */ }
  const M = silnik(fs.readFileSync(path.join(K0, 'index.html'), 'utf8'));
  const zap = o => { fs.mkdirSync(path.dirname(P), {recursive: true}); fs.writeFileSync(P, JSON.stringify(o)); }, L = {}; let ile = 0;
  for (const c of MONETY.slice(0, 5)) for (const iv of ['4h', '1d']) try { for (const k of niezgodne(await swiece(c, iv, 500, now), iv, M)) L[k] = (L[k] || 0) + 1; ile++; } catch (e) { console.log(String(e.message || e)); }
  if (st && st.v === 1 && ile > 3) { st.zle = Object.keys(L); st.spr = new Date(now).toISOString(); zap(st); } console.log(`samokontrola: ${ile} wykresów, niezgodne: ${Object.keys(L).join(', ') || 'żadne'}`);
  if (st && st.v === 1 && st.s === M.s && now - Date.parse(st.at) < 6 * 864e5) { console.log('ocena narzędzi: świeża, bez zmian'); return; }
  const I = {}; for (const iv in ST) { const K = {}; for (const c of MONETY) try { K[c] = await swiece(c, iv, ILE[iv], now); } catch (e) { console.log(String(e.message || e)); } if (Object.keys(K).length < 7) throw new Error(iv + ': za mało rynków'); I[iv] = ocena(K, iv, M); console.log(iv, JSON.stringify(I[iv].o)); }
  if (ile > 3) zap({v: 1, at: new Date(now).toISOString(), s: M.s, h: H, i: I, spr: new Date(now).toISOString(), zle: Object.keys(L)});
}
if (typeof module !== 'undefined') { module.exports = {silnik, ocena, niezgodne}; if (require.main === module) main().catch(e => { console.log('ocena narzędzi: pominięta — ' + (e.message || e)); }); }

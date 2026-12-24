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
  if (R.delta) { const B = [0], U = [0]; S.forEach((s, i) => { B.push(B[i] + s[6]); U.push(U[i] + s[5]); }); W.delta = [[R.delta.v, I.map(i => i < 19 ? null : 100 * (B[i + 1] - B[i - 19]) / (U[i + 1] - U[i - 19]))]]; }
  { let s = 0; W.obv = [[R.obv.v, I.map(i => i ? s += Math.sign(C[i] - C[i - 1]) * V[i] : 0)]]; }
  return W;
}
/* narzędzia, których linie różnią się od wzorca albo których w ogóle nie ma */
function niezgodne(S, iv, M) {
  const F = M.WF_F.szukaj(S, 3); F.n = S.length; const R = M.WF_T.licz(S, iv, F), Z = []; for (const k of LINIE) if (!R || !R[k]) Z.push(k); if (S[S.length - 1].length > 6 && !(R && R.delta)) Z.push('delta'); if (Z.length) return Z;
  const W = wzor(S, R), rozne = (a, b) => a.length !== b.length || a.some((x, i) => (x == null) !== (b[i] == null) || (x != null && !(Math.abs(x - b[i]) <= 1e-6 * Math.max(Math.abs(b[i]), S[i][4] / 1e3)))); for (const k in W) if (W[k].some(([a, b]) => rozne(a, b))) Z.push(k); return Z;
}

/* v735: samokontrola kształtów. Kształtu nie da się policzyć jednym wzorem, więc sprawdzane jest to, co musi być prawdą na świecach: punkty leżą na szczytach i dołkach,
   poziomy wynikają z tych punktów, reguły z podręcznika są spełnione. R — wynik strony (zywa), → narzędzia, które się nie zgadzają */
function ksztalty(S, iv, R) {
  const n = S.length, Z = new Set(), O = S.map(s => s[1]), H = S.map(s => s[2]), L = S.map(s => s[3]), C = S.map(s => s[4]), V = S.map(s => s[5]), c = R.c, mx = X => X.reduce((a, b) => Math.max(a, b), -Infinity), mn = X => X.reduce((a, b) => Math.min(a, b), Infinity), su = X => X.reduce((a, b) => a + b, 0);
  const ro = (a, b, t = 1e-6) => Math.abs(a - b) <= t * Math.max(Math.abs(b), 1e-12), w = (k, ...T) => { if (T.some(t => !t)) Z.add(k); }, spr = (k, f) => { if (R[k]) try { f(R[k]); } catch (e) { Z.add(k); } }, na = (i, p) => i >= 0 && i < n && (ro(p, H[i]) || ro(p, L[i])), ros = X => X.every((x, i) => !i || x > X[i - 1]);
  /* zwroty: rosnący czas, każdy na szczycie albo dołku świecy, na przemian wyżej i niżej */
  const zw = Q => ros(Q.map(q => q.i)) && Q.every(q => na(q.i, q.p)) && Q.every((q, i) => i < 2 || (q.p - Q[i - 1].p) * (Q[i - 1].p - Q[i - 2].p) < 0);
  spr('fib', f => {
    const od = Math.max(0, n - 180), g = f.k > 0, gora = g ? f.b : f.a, dol = g ? f.a : f.b, z = r => f.b.p + (f.a.p - f.b.p) * r;
    w('fib', f.a.i < f.b.i, ro(gora.p, H[gora.i]), ro(dol.p, L[dol.i]), ro(gora.p, mx(H.slice(od))), ro(dol.p, mn(L.slice(od))), String(f.lv.map(x => x[0])) === '0,0.236,0.382,0.5,0.618,0.786,1', f.lv.every(([r, p]) => ro(p, z(r))), f.ex.every(([r, p]) => (r === 1.272 || r === 1.618) && ro(p, z(1 - r))));
  });
  spr('ell', e => {
    const k = e.k, p = e.Q.map(q => k * q.p), d = (a, b) => Math.abs(Math.log(e.Q[a].p / e.Q[b].p)), m = e.L;
    w('ell', e.Q.length === m, m >= 5 && m <= 9, zw(e.Q), p[1] > p[0], p[2] > p[0], p[3] > p[1], p[4] > p[1], m < 7 || (p[5] > p[3] && d(3, 2) >= Math.min(d(1, 0), d(5, 4)) - 1e-9), m < 8 || p[7] < p[5], e.kt === (m === 5 || m === 7 || m === 9 ? -k : k), [...e.cel, e.gr].every(x => x > 0 && isFinite(x)));
  });
  spr('har', h => {
    const [X, A, B, D, E] = h.Q.map(q => q.p), xa = A - X, T = {gart: [.618, .786, .786], nie: [.382, .5, .886], mot: [.786, 1.27, 1.618], kra: [.382, .618, 1.618]}[h.r], ab = (A - B) / xa, ad = (A - E) / xa, bc = (D - B) / (A - B), t = .06;
    w('har', h.Q.length === 5, zw(h.Q), T, bc > .35 && bc < .92, h.r === 'gart' || h.r === 'mot' ? Math.abs(ab - T[0]) < t : ab > T[0] - t && ab < T[1] + t, h.r === 'gart' ? Math.abs(ad - .786) < t : h.r === 'mot' ? ad > T[1] - t && ad < T[2] + t : Math.abs(ad - T[2]) < .1, h.k === (E < D ? 1 : -1), h.cel.every(x => (x - E) * h.k > 0));
  });
  spr('prof', f => {
    const od = f.od, W = f.V, a = mn(L.slice(od)), b = mx(H.slice(od)), all = su(V.slice(od)), suma = W.map(x => x[2] + x[3]), q = suma.indexOf(mx(suma));
    const U = W.map(([x, y], j) => { let s = 0; for (let i = od; i < n; i++) if (H[i] > L[i]) s += V[i] * Math.max(0, Math.log(Math.min(y, H[i])) - Math.log(Math.max(x, L[i]))) / Math.log(H[i] / L[i]); else if (L[i] >= x && (L[i] < y || j === W.length - 1)) s += V[i]; return s; });
    w('prof', od === Math.max(0, n - 180), ro(W[0][0], a), ro(W[W.length - 1][1], b), W.every((x, i) => x[1] > x[0] && (!i || ro(x[0], W[i - 1][1]))), ro(su(suma), all, 1e-4), suma.every((x, i) => Math.abs(x - U[i]) <= .02 * mx(suma)), f.poc > W[q][0] && f.poc < W[q][1], f.val < f.poc && f.poc < f.vah, su(suma.filter((x, i) => W[i][0] >= f.val * (1 - 1e-9) && W[i][1] <= f.vah * (1 + 1e-9))) >= .7 * all * (1 - 1e-4));
  });
  spr('poz', z => {
    const X = z.o.concat(z.w), il = r => { let s = 0; for (let i = Math.max(0, n - 300); i < n; i++) for (const p of [H[i], L[i]]) if (p >= r.a * (1 - 1e-9) && p <= r.b * (1 + 1e-9)) s++; return s; };
    w('poz', X.length > 0, z.o.every(r => r.p > c), z.w.every(r => r.p <= c), X.every(r => r.n >= 2 && r.a <= r.p * (1 + 1e-9) && r.p <= r.b * (1 + 1e-9) && il(r) >= r.n && r.o < n && (ro(H[r.o], r.a) || ro(L[r.o], r.a) || (H[r.o] >= r.a && H[r.o] <= r.b * (1 + 1e-9)) || (L[r.o] >= r.a && L[r.o] <= r.b * (1 + 1e-9)))));
  });
  spr('piv', f => {
    const kl = t => { const d = new Date(t), s = d.toISOString(); return iv === '1w' ? s.slice(0, 4) : iv === '1d' ? s.slice(0, 7) : iv === '4h' ? new Date(t - ((d.getUTCDay() + 6) % 7) * 864e5).toISOString().slice(0, 10) : s.slice(0, 10); }, K = S.map(s => kl(s[0])), te = kl(S[n - 1][0] + ST[iv]), I = K.map((k, i) => i).filter(i => K[i] !== te), po = K[I[I.length - 1]], G = I.filter(i => K[i] === po);
    const h = mx(G.map(i => H[i])), l = mn(G.map(i => L[i])), z = C[G[G.length - 1]], P = (h + l + z) / 3, W = {R3: h + 2 * (P - l), R2: P + h - l, R1: 2 * P - l, P, S1: 2 * P - h, S2: P - h + l, S3: l - 2 * (h - P)}, X = Object.keys(W).filter(k => W[k] > 0);
    w('piv', String(f.lv.map(x => x[0])) === String(X), f.lv.every(([k, p]) => Math.abs(p - W[k]) <= 1e-6 * h), f.od === G[G.length - 1] + 1);
  });
  spr('kan', f => {
    const N = f.N, y = C.slice(n - N).map(Math.log), sx = (N - 1) / 2, sy = su(y) / N, m = su(y.map((v, i) => (i - sx) * (v - sy))) / su(y.map((v, i) => (i - sx) ** 2)), e = su(y.map((v, i) => (v - sy - m * (i - sx)) ** 2)), al = su(y.map(v => (v - sy) ** 2)), s = Math.sqrt(e / N), r = al ? 1 - e / al : 0, t = 1e-6;
    w('kan', f.od === n - N, Math.abs(f.m - m) <= t * (Math.abs(m) + s), Math.abs(f.b + f.m * sx - sy) <= t, Math.abs(f.s - s) <= t * (s + t), Math.abs(f.r - r) <= 1e-5, Math.abs(r - .35) < 1e-5 || f.k === (r < .35 ? 0 : Math.sign(m)));
  });
  spr('lin', f => {
    const y = C.map(Math.log), ok = z => { const l = i => z.p + z.m * (i - z.i), W = z.k > 0 ? L : H, kon = z.kon == null ? n : z.kon; if (!(z.k * z.m > 0) || z.T.length < 3 || !ros(z.T) || z.T[0] !== z.i || !ro(z.c, Math.exp(l(n))) || !ro(Math.exp(z.p), W[z.i])) return false;
      if (!z.T.every(i => i < kon && Math.abs(Math.log(W[i]) - l(i)) <= .351 * R.A[i])) return false; for (let i = z.i + 1; i < kon; i++) if (z.k * (y[i] - l(i)) < -.2501 * R.A[i]) return false; return z.kon == null || (z.k * (y[kon] - l(kon)) < 0 && n - 1 - kon <= 5); };
    const X = [f.w, f.s].filter(Boolean); w('lin', X.length > 0, X.every(ok), !f.w || f.w.k === 1, !f.s || f.s.k === -1, f.k === Math.sign(su(X.map(z => z.t ? 0 : z.kon == null ? z.k : -z.k))));
  });
  spr('wid', f => {
    const Q = [f.a, f.b, f.c].map(q => ({i: q.i, p: Math.exp(q.p)})), l = i => f.a.p + f.m * (i - f.a.i);
    w('wid', zw(Q), Math.abs(l((f.b.i + f.c.i) / 2) - (f.b.p + f.c.p) / 2) < 1e-9, Math.abs(f.d - Math.abs(f.c.p - l(f.c.i))) < 1e-9, Math.abs(f.d - Math.abs(f.b.p - l(f.b.i))) < 1e-9, f.k === (f.m > 0 ? 1 : -1));
  });
  spr('str', f => {
    const po = (k, i, p) => k > 0 ? C[i] > p * (1 + 1e-9) : C[i] < p * (1 - 1e-9);
    w('str', f.Z.length > 0 && f.ost === f.Z[f.Z.length - 1], f.k === f.ost.k, f.Z.every((z, j) => { for (let i = z.z + 1; i < z.i; i++) if (po(z.k, i, z.p)) return false; return z.z < z.i && ro(z.p, z.k > 0 ? H[z.z] : L[z.z]) && po(z.k, z.i, z.p) && (!j || z.r === (z.k === f.Z[j - 1].k ? 'bos' : 'ch')); }));
    w('str', f.ob.every(o => ro(o.a, L[o.i]) && ro(o.b, H[o.i]) && (o.k > 0 ? C[o.i] < O[o.i] && C[n - 1] >= o.a : C[o.i] > O[o.i] && C[n - 1] <= o.b)));
    w('str', f.luki.every(x => x.a < x.b && (x.k > 0 ? ro(x.a, H[x.i - 1]) && ro(x.b, mn(L.slice(x.i + 1))) : ro(x.b, L[x.i - 1]) && ro(x.a, mx(H.slice(x.i + 1))))));
  });
  spr('swi', f => {
    const T = i => Math.abs(C[i] - O[i]), z = i => C[i] > O[i], g = i => H[i] - Math.max(O[i], C[i]), d = i => Math.min(O[i], C[i]) - L[i], sr = i => (O[i - 2] + C[i - 2]) / 2;
    const W = {oh: i => z(i) && !z(i - 1) && C[i] >= O[i - 1] && O[i] <= C[i - 1], ob: i => !z(i) && z(i - 1) && O[i] >= C[i - 1] && C[i] <= O[i - 1], ml: i => d(i) >= 2 * T(i) && d(i) > 3 * g(i), gs: i => g(i) >= 2 * T(i) && g(i) > 3 * d(i),
      gp: i => !z(i - 2) && z(i) && C[i] > sr(i) && T(i - 1) < T(i - 2) / 2, gw: i => z(i - 2) && !z(i) && C[i] < sr(i) && T(i - 1) < T(i - 2) / 2, zo: i => [0, 1, 2].every(q => z(i - q)) && C[i] > C[i - 1] && C[i - 1] > C[i - 2], kr: i => [0, 1, 2].every(q => !z(i - q)) && C[i] < C[i - 1] && C[i - 1] < C[i - 2]};
    w('swi', ros(f.L.map(x => x.i)), f.L.every(x => W[x.r] && W[x.r](x.i) && x.k === ('oh ml gp zo'.includes(x.r) ? 1 : -1)), !f.o || (f.o === f.L[f.L.length - 1] && n - 1 - f.o.i <= 3));
  });
  spr('lik', f => {
    let lo = Infinity, hi = -Infinity, u = 0, d = 0; for (let i = n - 1; i >= Math.max(0, n - 180); i--) { const s = (O[i] + H[i] + L[i] + C[i]) / 4, v = V[i] / 2 ** ((n - 1 - i) / 60); for (const [k, q] of [[10, .3], [25, .35], [50, .25], [100, .1]]) { const a = s * (1 - 1 / k + .005), b = s * (1 + 1 / k - .005); if (a < lo && a < C[n - 1]) d += v * q; if (b > hi && b > C[n - 1]) u += v * q; } lo = Math.min(lo, L[i]); hi = Math.max(hi, H[i]); }
    const D = f.b.filter(x => x[1] > 0), U = f.b.filter(x => x[2] > 0), naj = X => X.length ? [mx(X.map(x => x[1] + x[2]))] : [];
    w('lik', f.sza === true, ros(f.b.map(x => x[0])), D.every(x => x[0] < C[n - 1] && !x[2]), U.every(x => x[0] > C[n - 1] && !x[1]), ro(su(D.map(x => x[1])), d, .02) || d < 1e-9 * u, ro(su(U.map(x => x[2])), u, .02) || u < 1e-9 * d, String(f.naj.map(x => x[1])) === String([...naj(U), ...naj(D)]));
  });
  /* formacje: skala logarytmiczna, linie górna (U) i dolna (L) */
  spr('F', F => {
    const lx = (l, i) => l.p + l.m * (i - l.i), y = C.map(Math.log), h = H.map(Math.log), d = L.map(Math.log), ok = f => {
      const T = 'pr kg kd tr tg td wg wd gr go s2 d2 s3 d3 fw fs fu fo'.split(' '), Q = f.Q.map(q => ({i: q.i, p: Math.exp(q.p)})); if (!T.includes(f.r) || !(f.a >= 0 && f.a < f.b && f.b < n && f.b <= f.kon && f.kon < n && f.w > 0) || !(f.r[0] === 'f' ? Q.every(q => na(q.i, q.p)) : zw(Q)) || !(lx(f.U, f.b) > lx(f.L, f.b))) return false;
      const od = f.ls == null ? f.a : f.ls + 1; let poza = 0; const lq = Q.map(q => Math.log(q.p)), tol = .061 * Math.max(f.w, mx(lq) - mn(lq)); for (let i = od; i <= f.b; i++) if (y[i] > lx(f.U, i) + tol || y[i] < lx(f.L, i) - tol) poza++; if (!/^f[uo]$/.test(f.r) && poza > .05 * (f.b - od + 1) + 1) return false;
      const po = i => y[i] > lx(f.U, i) ? 1 : y[i] < lx(f.L, i) ? -1 : 0; if (f.st === 'b' && (po(f.kon) !== f.k || !ro(f.cel, (f.k > 0 ? lx(f.U, f.kon) : lx(f.L, f.kon)) + f.k * f.w, 1e-6) || (f.ty && f.ty !== f.k))) return false;
      if (f.st === 'b' && f.wy === 1 && !(f.kw > f.kon && (f.k > 0 ? h[f.kw] >= f.cel - 1e-9 : d[f.kw] <= f.cel + 1e-9))) return false; if (f.st !== 'b' && f.st !== 't') return false;
      const P = Q.map(q => q.p); if (f.r === 'gr' || f.r === 'go') { const k = f.r === 'gr' ? 1 : -1, [, r1, n1, gl, n2, r2] = P.map(p => k * p); return gl > Math.max(r1, r2) && Math.min(r1, r2) > Math.max(n1, n2) && f.ty === -k; }
      if (/^[sd][23]$/.test(f.r)) { const k = f.r[0] === 's' ? 1 : -1, W = f.r[1] === '2' ? [P[1], P[3]] : [P[1], P[3], P[5]]; return mx(W.map(Math.log)) - mn(W.map(Math.log)) <= .151 * f.w && f.ty === -k; } return true;
    };
    if (!F.every(ok)) Z.add('form');
  });
  return [...Z];
}
/* wszystkie wykresy razem: narzędzie z niezgodnością na którymkolwiek; do tego takie, którego nie ma na żadnym wykresie, choć zwykle jest prawie na każdym (fale i harmoniczne bywają rzadko, ich brak nic nie znaczy) */
const STALE = ['fib', 'poz', 'prof', 'piv', 'kan', 'wid', 'str', 'swi', 'lik'];
function samokontrola(W, M) {
  const L = new Set(), P = {}; let ile = 0;
  for (const [S, iv] of W) try {
    const F = M.WF_F.szukaj(S, 3); F.n = S.length; const R = M.WF_T.zywa(M.WF_T.licz(S, iv, F), S, S[S.length - 1][4], null);
    for (const k of [...niezgodne(S, iv, M), ...ksztalty(S, iv, R)]) L.add(k); for (const k of STALE) if (!R[k]) P[k] = (P[k] || 0) + 1; if (!F.length) P.form = (P.form || 0) + 1; ile++;
  } catch (e) { console.log(`${iv}: ${e.message || e}`); }
  if (ile > 7) for (const k in P) if (P[k] === ile) L.add(k); return {ile, zle: [...L]};
}

async function swiece(c, iv, ile, now) {
  const W = []; let kon = now;
  while (W.length < ile) {
    const r = await fetch(`https://data-api.binance.vision/api/v3/klines?symbol=${c}USDT&interval=${iv}&limit=1000&endTime=${kon}`, {signal: AbortSignal.timeout(20000)}); if (!r.ok) throw new Error(`${c} ${iv}: HTTP ${r.status}`);
    const j = await r.json(); if (!Array.isArray(j) || !j.length) break; W.unshift(...j.map(x => [+x[0], +x[1], +x[2], +x[3], +x[4], +x[7], +x[10]])); kon = j[0][0] - 1; if (j.length < 1000) break;
  }
  const o = W.filter(x => x.every(Number.isFinite) && x[3] > 0 && x[0] + ST[iv] <= now); if (o.length && now - o[o.length - 1][0] > 3 * ST[iv]) throw new Error(`${c} ${iv}: stare świece`); return o.slice(-ile);
}

async function main() {
  const fs = require('fs'), path = require('path'), K0 = path.join(__dirname, '..'), P = path.join(K0, 'ai', 'narzedzia-at.json'), now = Date.now(); let st = null;
  try { st = JSON.parse(fs.readFileSync(P, 'utf8')); } catch (e) { /* pierwszy raz */ }
  const M = silnik(fs.readFileSync(path.join(K0, 'index.html'), 'utf8'));
  const zap = o => { fs.mkdirSync(path.dirname(P), {recursive: true}); fs.writeFileSync(P, JSON.stringify(o)); }, W = [];
  for (const c of MONETY) for (const iv of ['1h', '4h', '1d']) try { W.push([await swiece(c, iv, 500, now), iv]); } catch (e) { console.log(String(e.message || e)); }
  const {ile, zle} = samokontrola(W, M);
  if (st && st.v === 1 && ile > 7) { st.zle = zle; st.spr = new Date(now).toISOString(); zap(st); } console.log(`samokontrola: ${ile} wykresów, niezgodne: ${zle.join(', ') || 'żadne'}`);
  if (st && st.v === 1 && st.s === M.s && now - Date.parse(st.at) < 6 * 864e5) { console.log('ocena narzędzi: świeża, bez zmian'); return; }
  const I = {}; for (const iv in ST) { const K = {}; for (const c of MONETY) try { K[c] = await swiece(c, iv, ILE[iv], now); } catch (e) { console.log(String(e.message || e)); } if (Object.keys(K).length < 7) throw new Error(iv + ': za mało rynków'); I[iv] = ocena(K, iv, M); console.log(iv, JSON.stringify(I[iv].o)); }
  if (ile > 7) zap({v: 1, at: new Date(now).toISOString(), s: M.s, h: H, i: I, spr: new Date(now).toISOString(), zle});
}
if (typeof module !== 'undefined') { module.exports = {silnik, ocena, niezgodne, ksztalty, samokontrola}; if (require.main === module) main().catch(e => { console.log('ocena narzędzi: pominięta — ' + (e.message || e)); }); }

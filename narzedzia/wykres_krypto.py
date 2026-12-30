#!/usr/bin/env python3
"""Trzy grafiki krypto 1080x1350 (angielskie; polskie robi potem wersja_pl.py) i teksty postow w dwoch jezykach z wyniku pobierz_at.py. Uzycie: wykres_krypto.py <at.json> <folder wyjsciowy> <folder tymczasowy> [k1|k2|k3 ...]
Z podanym k1-k3 robi tylko te grafike i zapisuje liczby do krypto.json (tak uzywa go tematy.py)."""
import json, sys, subprocess, math, datetime as dt, pathlib, concurrent.futures as cf
AT, OUT, TMP = (pathlib.Path(x).resolve() for x in sys.argv[1:4]); o = json.loads(AT.read_text()); CHCE, DANE = set(sys.argv[4:]), {}; robic = lambda k: not CHCE or k in CHCE
import sens
from miejsca import CHROME, OPCJE, REPO
fonts = ''.join(f"@font-face{{font-family:IS;font-weight:{w};src:url('file://{REPO}/fonts/InstrumentSans-{w}-latin.woff2')}}" for w in (500, 600, 700))
CSS = fonts + """*{box-sizing:border-box;margin:0}html{background:#000}body{width:1080px;height:1350px;background:#000;color:#f5f5f7;font-family:IS;font-weight:500;padding:72px 72px 60px;display:flex;flex-direction:column;font-variant-numeric:tabular-nums}
.top{display:flex;justify-content:space-between;align-items:center}.logo{font-weight:700;font-size:44px;letter-spacing:-1.2px}.logo b{color:#0A84FF}.pill{border:2px solid #3a3a3c;border-radius:99px;padding:10px 24px;font-size:26px;color:#c7c7cc}
h1{font-size:66px;line-height:1.07;letter-spacing:-2px;font-weight:700;margin-top:46px;text-wrap:balance}.sub{font-size:31px;line-height:1.35;color:#a1a1a6;margin-top:18px}.leg{display:flex;gap:34px;font-size:26px;color:#d1d1d6;margin-top:26px}.leg i{display:inline-block;width:30px;vertical-align:middle;margin-right:12px}
.ch{flex:1;margin:22px 0 24px}.src{font-size:21px;color:#8e8e93;margin-bottom:20px}.foot{border-top:2px solid #2c2c2e;padding-top:24px;display:flex;justify-content:space-between;font-size:27px;color:#a1a1a6}.foot b{color:#f5f5f7;font-weight:600}
text{font-family:IS;font-weight:500;fill:#a1a1a6;font-size:24px}.v{fill:#f5f5f7;font-weight:600;font-size:27px}.h{stroke:#000;stroke-width:8px;paint-order:stroke}""" + sens.STYL
def page(pill, h1, sub, leg, svg, src, temat):
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><style>{CSS}</style><body><div class="top"><div class="logo">CapitalFlow<b>AI</b></div><div class="pill">{pill}</div></div><h1>{h1}</h1><div class="sub">{sub}</div><div class="leg">{leg}</div><div class="ch">{svg}</div>{sens.ramka(temat, "en")}<div class="src">{src}</div><div class="foot"><b>capitalflowai-app.github.io</b><span>Not investment advice</span></div><div class="kan">{sens.KANALY}</div></body></html>'
U = lambda ms: dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc); dm = lambda ms: U(ms).strftime('%b ') + str(U(ms).day); dml = lambda ms: U(ms).strftime('%B ') + str(U(ms).day)
D = lambda v: f'${v:,.0f}'; M = lambda v: f'${v/1e6:,.0f}M' if v >= 1e6 else '<$1M'
teraz = U(o['czas'] * 1000); PILL = dm(o['czas'] * 1000) + teraz.strftime(', %Y'); CZAS = PILL + teraz.strftime(', %H:%M UTC')
GR, RD, BL, YE = '#30D158', '#FF453A', '#0A84FF', '#FFD60A'
W, H, LF, RT = 936, 540, 98, 148
def rozsun(w, dol, gora=0):
    """Etykiety obok wykresu: kolejnosc jak na osi ceny, bez nachodzenia, jak najblizej swoich miejsc. w: [(srodek, ile w gore, ile w dol, waga)] od gory."""
    o = [0]
    for (_, _, d, _), (_, g, _, _) in zip(w, w[1:]): o.append(o[-1] + d + g)
    b = []  # grupy [srednia, waga, ile]: gdy kolejna wchodzi na poprzednia, lacza sie
    for (y, _, _, m), p in zip(w, o):
        b.append([y - p, m, 1])
        while len(b) > 1 and b[-2][0] > b[-1][0]:
            y2, m2, n2 = b.pop(); y1, m1, n1 = b.pop(); b.append([(y1 * m1 + y2 * m2) / (m1 + m2), m1 + m2, n1 + n2])
    r = [y for y, _, n in b for _ in range(n)]
    return [max(gora + w[0][1], min(dol - w[-1][2] - o[-1], y)) + p for y, p in zip(r, o)]
def swiece(v, i0, lo, hi, strefy, linie=None, os=(), datyOs=()):
    S = v['S']; n = len(S); st = (W - LF - RT) / (n - i0); X = lambda i: LF + (i - i0 + .5) * st; Y = lambda p: 12 + (math.log(hi) - math.log(p)) / (math.log(hi) - math.log(lo)) * (H - 60); s = ''
    for p in os: s += f'<line x1="{LF}" x2="{W-RT}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="#2c2c2e" stroke-width="2"/><text x="{LF-12}" y="{Y(p)+8:.1f}" text-anchor="end">${p//1000}k</text>'
    for z in strefy: s += f'<rect x="{LF}" width="{W-RT-LF}" y="{Y(z["b"]):.1f}" height="{max(6, Y(z["a"])-Y(z["b"])):.1f}" fill="{YE}" fill-opacity=".26"/>'
    w = max(1.6, st * .68)
    for i in range(i0, n):
        _, a, h, l, c = S[i][:5]; k = GR if c >= a else RD; t, b = Y(max(a, c)), Y(min(a, c))
        s += f'<path d="M{X(i):.1f} {Y(h):.1f}V{Y(l):.1f}" stroke="{k}" stroke-width="{max(1, st*.14):.1f}"/><rect x="{X(i)-w/2:.1f}" y="{t:.1f}" width="{w:.1f}" height="{max(1.2, b-t):.1f}" fill="{k}"/>'
    if linie:
        f, i1 = linie
        for q in 'UL':
            L = f[q]; g = lambda i: math.exp(L['p'] + L['m'] * (i - L['i'])); s += f'<line x1="{X(f["a"]):.1f}" y1="{Y(g(f["a"])):.1f}" x2="{X(i1):.1f}" y2="{Y(g(i1)):.1f}" stroke="{BL}" stroke-width="5" stroke-linecap="round"/>'
    c = v['c']; yc = Y(c); et = sorted([(Y(z['p']), 24, 34, 1, z) for z in strefy] + [(yc, 27, 27, 3, None)], key=lambda e: e[0])
    y = rozsun([e[:4] for e in et], H - 42); yt = next(q for e, q in zip(et, y) if e[4] is None)
    for z, q in ((e[4], q) for e, q in zip(et, y) if e[4]): s += f'<text class="v" x="{W}" y="{q+2:.1f}" text-anchor="end">{D(z["p"])}</text><text x="{W}" y="{q+27:.1f}" text-anchor="end" style="font-size:21px">{z["n"]} tools</text>'
    s += f'<line x1="{LF}" x2="{W-RT+8}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="#f5f5f7" stroke-width="2" stroke-dasharray="3 7"/>'
    s += f'<rect x="{W-132}" y="{yt-22:.1f}" width="132" height="44" rx="8" fill="#f5f5f7"/><text x="{W-66}" y="{yt+9:.1f}" text-anchor="middle" style="fill:#000;font-weight:700;font-size:26px">{D(c)}</text>'
    for i, a in datyOs: s += f'<text x="{X(i):.1f}" y="{H-8}" text-anchor="{a}">{dm(S[i][0])}</text>'
    return s, X, Y
svg = lambda s: f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{s}</svg>'
LEG_Z = f'<span><i style="height:18px;background:{YE};opacity:.45"></i>Zone where tools agree</span><span><i style="border-top:4px dotted #f5f5f7"></i>Price</span>'
SRC = f'Price at {CZAS}. Prices: Binance Vision, CC BY-NC-SA 4.0'
P, TX = {}, {}; STR = 'capitalflowai-app.github.io\n\nNot investment advice.\nTo nie porada inwestycyjna.'; STX = 'capitalflowai-app.github.io\nNot investment advice · To nie porada inwestycyjna'
MIES = 'stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia'.split(); dmp = lambda ms: f'{U(ms).day} {MIES[U(ms).month-1]}'
DP = lambda v: f'{v:,.0f} USD'.replace(',', ' '); MP = lambda v: f'{v/1e6:,.0f} mln USD'.replace(',', ' '); NZ = lambda n: f'{n} ' + ('narzędzia' if 2 <= n <= 4 else 'narzędzi'); LP = lambda q: f'od {DP(q["a"])} do {DP(q["b"])} ({NZ(q["n"])})'; CZN = teraz.strftime('%d.%m.%Y, %H:%M UTC')
# 1. formacja na wykresie dziennym
v = o['BTC|1d']; F = v['F'][0] if v['F'] else None
if robic('k1') and F and F['r'] == 'pr' and F['st'] == 'b':
    S = v['S']; k = S[F['kon']]; up = F['k'] > 0; z = sorted(v['strefy'], key=lambda q: -q['p'])[:3]; i0 = F['a'] - 8; raz = v['sk']['raz']; assert raz and 30 < raz[1] < 70, 'Brak danych o trafnosci'
    s, X, Y = swiece(v, i0, min(x[3] for x in S[i0:]) * .97, max(x[2] for x in S[i0:]) * 1.02, z, (F, F['kon']), (50000, 60000, 80000, 100000), ((F['a'], 'middle'), ((F['a'] + F['kon']) // 2, 'middle'), (F['kon'], 'middle')))
    xk, yk = X(F['kon']), Y(k[4]); s += f'<circle cx="{xk:.1f}" cy="{yk:.1f}" r="9" fill="{BL}" stroke="#000" stroke-width="3"/><text class="v h" x="{xk-22:.1f}" y="{yk+30:.1f}" text-anchor="end">{dm(k[0])}: closed at {D(k[4])}</text>'
    P['k1-bitcoin-range'] = page(PILL, f'Bitcoin broke {"above" if up else "below"} its 2026 range', f'Daily candles. The range lasted from {dm(S[F["a"]][0])} to {dm(k[0])}.', f'<span><i style="height:5px;background:{BL}"></i>Range</span>' + LEG_Z, svg(s), SRC, 'btc-zakres')
    zz = ' and '.join(f'{D(q["a"])} to {D(q["b"])} ({q["n"]} tools)' for q in reversed(z)); zp = ' i '.join(map(LP, reversed(z))); tr = round(raz[1])
    gd = ('above', 'powyżej') if up else ('below', 'poniżej')
    TX['Instagram 4 (k1-bitcoin-range.png)'] = f'🇬🇧 Bitcoin traded inside a wide range for most of 2026. On {dml(k[0])} it closed {gd[0]} that range, at {D(k[4])}.\n\nBlue lines: the range that began on {dml(S[F["a"]][0])}. Yellow bands: price zones where several chart tools agree, {zz}.\n\nAn honest note: we test these tools on past data. On daily crypto charts their combined signal was right {tr} times out of 100, no better than guessing. A chart describes the past. It does not predict the future.\n\n🇵🇱 Przez większość 2026 roku bitcoin poruszał się w szerokim zakresie. {dmp(k[0])} zamknął dzień {gd[1]} tego zakresu, na poziomie {DP(k[4])}.\n\nNiebieskie linie: zakres, który zaczął się {dmp(S[F["a"]][0])}. Żółte pasy: strefy cen, na które wskazuje kilka narzędzi naraz, {zp}.\n\nUczciwie: sprawdzamy te narzędzia na danych z przeszłości. Na dziennych wykresach krypto ich wspólny sygnał miał rację {tr} razy na 100, czyli nie częściej niż zgadywanie. Wykres opisuje przeszłość. Nie przewiduje przyszłości.\n\nPrice / cena: {D(v["c"])} ({CZAS})\nData / dane: Binance Vision, CC BY-NC-SA 4.0\n{STR}\n\n#bitcoin #btc #crypto #kryptowaluty #charts'
    TX['X 4 (k1-bitcoin-range.png)'] = f'🇬🇧 Bitcoin closed {gd[0]} its 2026 range on {dm(k[0])}, at {D(k[4])}.\n🇵🇱 {dmp(k[0])} bitcoin zamknął dzień {gd[1]} zakresu z 2026 roku: {DP(k[4])}.\n\nCharts describe the past / Wykres opisuje przeszłość\n\n{STX}'
    assert not F['k'] or raz[3] < 2, 'Trafnosc sie zmienila: popraw zdanie o zgadywaniu'
    DANE['k1'] = {'up': up, 'dzien': k[0], 'od': S[F['a']][0], 'zamk': k[4], 'c': v['c']}
# 2. strefy (POI) na wykresie 4 h
if robic('k2'):
    v = o['BTC|4h']; S = v['S']; i0 = len(S) - 126; z = sorted(v['strefy'], key=lambda q: -q['p']); lo = min(min(x[3] for x in S[i0:]), z[-1]['a']) * .985; hi = max(max(x[2] for x in S[i0:]), z[0]['b']) * 1.012
    s, X, Y = swiece(v, i0, lo, hi, z, None, [p for p in range(30000, 130000, 4000) if lo < p < hi], ((i0 + 6, 'middle'), (i0 + 60, 'middle'), (i0 + 114, 'middle')))
    P['k2-bitcoin-zones'] = page(PILL, 'Bitcoin: where the chart tools agree', '4-hour candles. Several tools point to the same prices.', LEG_Z, svg(s), SRC, 'btc-strefy')
    ab, be = [q for q in z if q['g'] > 0], [q for q in z if q['g'] < 0]; L = lambda q: f'{D(q["a"])} to {D(q["b"])} ({q["n"]} tools)'
    TX['Instagram 5 (k2-bitcoin-zones.png)'] = '🇬🇧 Points of interest on the bitcoin chart: price zones where several tools agree.\n\nAbove the price:\n' + '\n'.join(map(L, reversed(ab))) + '\n\nBelow or at the price:\n' + '\n'.join(map(L, be)) + f'\n\nThe zones come from support and resistance, Fibonacci levels, pivots, moving averages and volume on 4-hour candles. This describes the chart. It is not a forecast.\n\n🇵🇱 Ważne miejsca na wykresie bitcoina: strefy cen, na które wskazuje kilka narzędzi naraz.\n\nPowyżej ceny:\n' + '\n'.join(map(LP, reversed(ab))) + '\n\nPoniżej ceny lub przy cenie:\n' + '\n'.join(map(LP, be)) + f'\n\nStrefy wynikają ze wsparć i oporów, poziomów Fibonacciego, pivotów, średnich kroczących i wolumenu na świecach 4-godzinnych. To opis wykresu, a nie prognoza.\n\nPrice / cena: {D(v["c"])} ({CZAS})\nData / dane: Binance Vision, CC BY-NC-SA 4.0\n{STR}\n\n#bitcoin #btc #crypto #kryptowaluty #charts'
    TX['X 5 (k2-bitcoin-zones.png)'] = f'🇬🇧 Bitcoin zones where several chart tools agree (4h)\n🇵🇱 Strefy bitcoina, na które wskazuje kilka narzędzi (4h)\n\n' + ', '.join(D(q["p"]) for q in z) + f'\n\nPrice / cena: {D(v["c"])}, {CZN}\n\n{STX}'
    DANE['k2'] = {'c': v['c'], 'z': [{q: x[q] for q in 'pabng'} for x in z]}
# 3. likwidacje duzych graczy
if robic('k3'):
    g = o['BTC|1d']['lig']; c = o['BTC|1d']['c']; B = {}; KR = 5000
    for p, a, b in g['b']: q = B.setdefault(int(p // KR), [0, 0]); q[0] += a; q[1] += b
    ks = list(range(max(B), min(B) - 1, -1)); mx = max(max(q) for q in B.values()); rh = (H - 10) / len(ks); s = ''; kc = int(c // KR); x0, xm = 190, W - 150
    q = [t for t in B.get(kc, [0, 0]) if t > 0]  # w wierszu z cena musi sie zmiescic slupek, jego liczby i dymek z cena
    if q: xm = min(xm, x0 + max(120, W - 200 - x0 - 12 - 120 * len(q)) * mx / max(q))
    for r, k in enumerate(ks):
        a, b = B.get(k, [0, 0]); y = 5 + r * rh; s += f'<text x="{x0-20}" y="{y+rh/2+8:.1f}" text-anchor="end">${k*KR//1000}–{(k+1)*KR//1000}k</text>'
        P2 = [(b, RD), (a, GR)]; P2 = [t for t in P2 if t[0] > 0]; hh = (rh - 12) / max(1, len(P2))
        for j, (val, kol) in enumerate(P2):
            w = max(3, val / mx * (xm - x0)); yy = y + 6 + j * hh; big = val == max(q[kol == RD] for q in B.values()); e = min(4, w / 2)
            s += f'<path fill="{kol}" d="M{x0} {yy:.1f}H{x0+w-e:.1f}q{e} 0 {e} {e}V{yy+hh-2-e:.1f}q0 {e} -{e} {e}H{x0}Z"/>'
            if len(P2) == 1: s += f'<text class="{"v" if big else ""}" x="{x0+w+12:.1f}" y="{yy+hh/2+8:.1f}">{M(val).replace("<", "&lt;")}</text>'
        if len(P2) == 2:  # dwa cienkie slupki: obie liczby obok siebie, za dluzszym
            s += f'<text x="{x0+max(3, max(a, b)/mx*(xm-x0))+12:.1f}" y="{y+rh/2+8:.1f}">' + ''.join(f'<tspan dx="{14*j}" style="fill:{kol}">{M(val).replace("<", "&lt;")}</tspan>' for j, (val, kol) in enumerate(P2)) + '</text>'
        if k == kc:
            yy = y + (1 - (c / KR - k)) * rh; lx = min(W - 190, x0 + (max(3, max(q[0] for q in P2) / mx * (xm - x0)) + 12 + 120 * len(P2) if P2 else 20)); s += (f'<line x1="{lx:.0f}" x2="{W-190}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#f5f5f7" stroke-width="2" stroke-dasharray="3 7"/>' if W - 190 - lx > 24 else '') + f'<rect x="{W-186}" y="{yy-22:.1f}" width="186" height="44" rx="8" fill="#f5f5f7"/><text x="{W-93}" y="{yy+9:.1f}" text-anchor="middle" style="fill:#000;font-weight:700;font-size:25px">now {D(c)}</text>'
    al, sh = sum(x[1] for x in g['b']), sum(x[2] for x in g['b']); nl, ns = (max(((k, q[j]) for k, q in B.items()), key=lambda x: x[1]) for j in (0, 1)); zk = lambda n: f'{D(n[0]*KR)} and {D((n[0]+1)*KR)} ({M(n[1])})'; tln = U(g['at']).strftime('%d.%m.%Y, %H:%M UTC'); zkp = lambda n: f'{DP(n[0]*KR)} a {DP((n[0]+1)*KR)} ({MP(n[1])})'; tl = dm(g['at']) + U(g['at']).strftime(', %Y, %H:%M UTC')
    P['k3-bitcoin-liquidations'] = page(PILL, 'Where big bitcoin traders get liquidated', f'The largest traders on one exchange, by liquidation price.', f'<span><i style="height:18px;background:{RD};border-radius:3px"></i>Shorts: {M(sh)}</span><span><i style="height:18px;background:{GR};border-radius:3px"></i>Longs: {M(al)}</span>', svg(s), f'Positions at {tl}. One exchange, not the whole market.', 'btc-likwidacje')
    TX['Instagram 6 (k3-bitcoin-liquidations.png)'] = f'🇬🇧 A liquidation is when an exchange closes a losing position by force. This map shows at which bitcoin price that would happen to the largest traders on one exchange.\n\nLongs (bets on a rise): {M(al)}. The largest part sits between {zk(nl)}.\nShorts (bets on a fall): {M(sh)}. The largest part sits between {zk(ns)}.\n\nGood to know: these are real open positions, but from one exchange and only its largest traders. Traders can close or change them at any time.\n\n🇵🇱 Likwidacja jest wtedy, gdy giełda sama zamyka stratną pozycję. Ta mapa pokazuje, przy jakiej cenie bitcoina spotkałoby to największych graczy na jednej giełdzie.\n\nLongi (gra na wzrost): {MP(al)}. Najwięcej jest między {zkp(nl)}.\nShorty (gra na spadek): {MP(sh)}. Najwięcej jest między {zkp(ns)}.\n\nWarto wiedzieć: to prawdziwe otwarte pozycje, ale z jednej giełdy i tylko od jej największych graczy. Gracze mogą je w każdej chwili zamknąć lub zmienić.\n\nPrice / cena: {D(c)} ({CZAS})\nData / dane: {tl}\n{STR}\n\n#bitcoin #btc #crypto #kryptowaluty #liquidations'
    TX['X 6 (k3-bitcoin-liquidations.png)'] = f'🇬🇧 Where big BTC traders on one exchange get liquidated\n🇵🇱 Likwidacje dużych graczy na jednej giełdzie\n\nLongs {M(al)}, peak/szczyt ${nl[0]*KR//1000}–{(nl[0]+1)*KR//1000}k\nShorts {M(sh)}, peak/szczyt ${ns[0]*KR//1000}–{(ns[0]+1)*KR//1000}k\n\nData / dane: {tln}\n\n{STX}'
    DANE['k3'] = {'c': c, 'al': al, 'sh': sh, 'nl': [nl[0] * KR, nl[1]], 'ns': [ns[0] * KR, ns[1]], 'kr': KR, 'at': g['at']}
def shot(kv):
    k, h = kv; f = TMP / f'{k}.html'; f.write_text(h, encoding='utf8')
    subprocess.run([CHROME, *OPCJE, f'--user-data-dir={TMP}/p-{k}', f'--screenshot={OUT}/{k}.png', f'file://{f}'], capture_output=True, timeout=50); return k, (OUT / f'{k}.png').exists()
with cf.ThreadPoolExecutor(3) as ex: print(*ex.map(shot, P.items()))
if CHCE:
    (OUT / 'krypto.json').write_text(json.dumps({**DANE, 'czas': o['czas']})); sys.exit(0)
def tagi(k, t, *g):  # X: 1-2 hashtagi, tylko jesli zmieszcza sie w 280 znakach
    for ile in (2, 1):
        n = t + '\n' + ' '.join(g[:ile])
        if len(n.replace('capitalflowai-app.github.io', 'x' * 23)) <= 280: return n
    return t
for k in [q for q in TX if q[0] == 'X']: TX[k] = tagi(k, TX[k], '#bitcoin', '#krypto')
for k, t in TX.items():
    n = len(t.replace('capitalflowai-app.github.io', 'x' * 23)); print(k, n); assert not k.startswith('X') or n <= 280, f'{k}: za dlugi ({n})'
(OUT / 'szkice-krypto.md').write_text(f'# Szkice krypto, {CZAS}\n\nStatus: SZKICE.\n\n' + '\n\n'.join(f'## {k}\n{t}' for k, t in sorted(TX.items(), key=lambda q: (q[0][0] != 'X', q[0]))) + '\n', encoding='utf8')

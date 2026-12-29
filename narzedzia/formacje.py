"""Automatyczne wykresy krypto w stylu wykresow gieldowych: swiece, dwie srednie, wolumen i formacja, ktora akurat widac.

Formacje, linie i trafnosc liczy kod strony (pobierz_at.py), tu powstaje tylko rysunek i opis. Opis pokazuje oba scenariusze i nigdy nie jest prognoza.
"""
import datetime as dt, json, math, pathlib, subprocess, sys, tempfile

import grafiki_telegram as g

TU = pathlib.Path(__file__).resolve().parent
MONETY = {'BTC': 'Bitcoin', 'ETH': 'Ethereum', 'SOL': 'Solana'}
NAZWY = {'d2': ('double bottom', 'podwójny dołek'), 'd3': ('triple bottom', 'potrójny dołek'), 's2': ('double top', 'podwójny szczyt'), 's3': ('triple top', 'potrójny szczyt'),
         'fu': ('cup and handle', 'filiżanka z uchem'), 'fo': ('inverted cup and handle', 'odwrócona filiżanka z uchem'), 'fw': ('bull flag', 'flaga wzrostowa'), 'fs': ('bear flag', 'flaga spadkowa'),
         'gr': ('head and shoulders', 'głowa z ramionami'), 'go': ('inverted head and shoulders', 'odwrócona głowa z ramionami'), 'kd': ('falling channel', 'kanał spadkowy'), 'kg': ('rising channel', 'kanał wzrostowy'),
         'pr': ('sideways range', 'konsolidacja'), 'td': ('descending triangle', 'trójkąt zniżkujący'), 'tg': ('ascending triangle', 'trójkąt zwyżkujący'), 'tr': ('triangle', 'trójkąt'),
         'wd': ('falling wedge', 'klin zniżkujący'), 'wg': ('rising wedge', 'klin zwyżkujący')}
SWIECE = {'4h': ('4-hour', '4-godzinne', '4-godzinnym', '4-godzinny'), '1d': ('daily', 'dzienne', 'dziennym', 'dzienny')}
GODZ = {'4h': 4, '1d': 24}
GR, RD, BL, YE, FI = '#30D158', '#FF453A', '#0A84FF', '#FFD60A', '#BF5AF2'
W, H, LF, RT, WOL = 936, 520, 4, 150, 70
_at = {}


def _dane():
    """Jedno pobranie dla wszystkich monet w tym przebiegu."""
    if not _at:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            r = subprocess.run([sys.executable, TU / 'pobierz_at.py', t, *MONETY], capture_output=True, text=True, timeout=140)
            f = pathlib.Path(t) / 'at.json'
            if r.returncode or not f.exists():
                raise ValueError('nie pobrano wykresow: ' + (r.stderr or r.stdout)[-120:])
            _at.update(json.loads(f.read_text()))
    return _at


def usd(v, pl=False):
    s = f'{v:,.0f}' if v >= 1000 else f'{v:,.1f}' if v >= 100 else f'{v:,.2f}'
    return s.replace(',', '\u00a0').replace('.', ',') + '\u00a0$' if pl else '$' + s


def ema(S, n):
    a, w = 2 / (n + 1), []
    for x in S:
        w.append(x[4] if not w else w[-1] + a * (x[4] - w[-1]))
    return w


def cena(L, i):
    return math.exp(L['p'] + L['m'] * (i - L['i']))


def wybierz(o, m):
    """Najciekawszy wykres monety: najpierw formacja, ktora trwa, potem swiezo przebita. Zwraca (przedzial, dane, formacja albo None)."""
    lista = []
    for nr, i in enumerate(('4h', '1d')):
        v = o.get(f'{m}|{i}')
        if not v or v['zr'] != 'b' or o['czas'] - v['S'][-1][0] / 1000 > GODZ[i] * 3600 * 1.5:
            continue
        n = len(v['S'])
        for f in v['F']:
            if f['r'] in NAZWY and f.get('U') and f.get('L') and n - f['a'] <= 260 and (f['st'] == 't' or f['st'] == 'b' and not f.get('wy') and n - 1 - f['kon'] <= 12):
                lista.append(((nr, f['st'] != 't', n - f['a']), i, v, f))
        lista.append(((8 + nr, False, 0), i, v, None))
    if not lista:
        raise ValueError('nie pobrano swiezych swiec')
    return min(lista, key=lambda q: q[0])[1:]


def rysunek(v, f, pl):
    S = v['S']
    n = len(S)
    i0 = max(0, min(n - 110, f['a'] - 8 if f else n))
    trwa = bool(f and f['st'] == 't')
    kon = n + 9 if trwa else f['kon'] if f else n
    while f and kon > f['kon'] and cena(f['U'], kon) <= cena(f['L'], kon):  # linie nie przechodza za swoje przeciecie
        kon -= 1
    ile = max(n, kon) - i0 + 1
    st = (W - LF - RT) / ile
    X = lambda i: LF + (i - i0 + .5) * st
    sr = [(ema(S, 200), YE), (ema(S, 50), FI)]
    linie = [cena(f[q], i) for q in 'UL' for i in (f['a'], kon)] if f else []
    lo, hi = min([x[3] for x in S[i0:]] + linie) * .994, max([x[2] for x in S[i0:]] + linie) * 1.006
    Y = lambda c: 6 + (math.log(hi) - math.log(c)) / (math.log(hi) - math.log(lo)) * (H - WOL - 50)
    s = f'<clipPath id="k"><rect x="{LF}" y="0" width="{W-LF-RT}" height="{H-WOL-36}"/></clipPath>'
    dol, mx, w = H - 34, max(x[5] for x in S[i0:]), max(1.4, st * .68)
    for i in range(i0, n):
        _, a, h, l, c, wol = S[i][:6]
        k = GR if c >= a else RD
        s += f'<rect x="{X(i)-w/2:.1f}" y="{dol-wol/mx*WOL:.1f}" width="{w:.1f}" height="{wol/mx*WOL:.1f}" fill="{k}" fill-opacity=".38"/>'
        s += f'<path d="M{X(i):.1f} {Y(h):.1f}V{Y(l):.1f}" stroke="{k}" stroke-width="{max(1, st*.14):.1f}"/><rect x="{X(i)-w/2:.1f}" y="{Y(max(a, c)):.1f}" width="{w:.1f}" height="{max(1.2, abs(Y(a)-Y(c))):.1f}" fill="{k}"/>'
    for q, k in sr:
        s += f'<path clip-path="url(#k)" d="M' + 'L'.join(f'{X(i):.1f} {Y(q[i]):.1f}' for i in range(i0, n)) + f'" fill="none" stroke="{k}" stroke-width="3" stroke-opacity=".9"/>'
    c = v['c']
    et = [(Y(c), 24, 24, 3, None)]
    if f:
        for q in 'UL':
            L = f[q]
            s += f'<line x1="{X(f["a"]):.1f}" y1="{Y(cena(L, f["a"])):.1f}" x2="{X(kon):.1f}" y2="{Y(cena(L, kon)):.1f}" stroke="{BL}" stroke-width="5" stroke-linecap="round"/>'
        if trwa:
            et += [(Y(cena(f[q], n - 1)), 20, 20, 1, cena(f[q], n - 1)) for q in 'UL']
        else:
            z = S[f['kon']]
            s += f'<circle cx="{X(f["kon"]):.1f}" cy="{Y(z[4]):.1f}" r="10" fill="{BL}" stroke="#000" stroke-width="3"/>'
    s += f'<line x1="{LF}" x2="{W-RT+6}" y1="{Y(c):.1f}" y2="{Y(c):.1f}" stroke="#f5f5f7" stroke-width="2" stroke-dasharray="3 7"/>'
    et.sort(key=lambda q: q[0])
    for (_, _, _, _, x), y in zip(et, rozsun([q[:4] for q in et], H - WOL - 40)):
        if x is None:
            s += f'<rect x="{W-RT+10}" y="{y-22:.1f}" width="{RT-10}" height="44" rx="8" fill="#f5f5f7"/><text x="{W-RT/2+5:.1f}" y="{y+9:.1f}" text-anchor="middle" style="fill:#000;font-weight:700;font-size:26px">{usd(c, pl)}</text>'
        else:
            s += f'<text x="{W-8}" y="{y+9:.1f}" text-anchor="end" style="fill:{BL};font-weight:600;font-size:26px">{usd(x, pl)}</text>'
    for i, a in ((i0 + ile * .06, 'start'), (i0 + ile * .47, 'middle'), (n - 1 - ile * .04, 'end')):
        d = dt.datetime.fromtimestamp(S[int(i)][0] / 1000, dt.timezone.utc)
        s += f'<text x="{X(int(i)):.1f}" y="{H-4}" text-anchor="{a}">{dzien(d, pl)}</text>'
    leg = [(BL, 5, ('Pattern', 'Formacja')[pl])] * bool(f) + [(FI, 3, ('Average of 50 candles', 'Średnia z 50 świec')[pl]), (YE, 3, ('Average of 200', 'Średnia z 200')[pl])]
    leg = ''.join(f'<span><i style="display:inline-block;width:30px;height:{h}px;background:{k};vertical-align:middle;margin-right:12px"></i>{t}</span>' for k, h, t in leg)
    return f'<div style="display:flex;gap:30px;font-size:25px;color:#d1d1d6">{leg}</div><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{s}</svg>'


def rozsun(w, dol, gora=0):
    """Etykiety cen w kolejnosci osi, bez nachodzenia. w: [(srodek, w gore, w dol, waga)] od gory."""
    y = [max(gora + q[1], q[0]) for q in w]
    for _ in range(40):
        for i in range(len(w) - 1):
            brak = w[i][2] + w[i + 1][1] - (y[i + 1] - y[i])
            if brak > 0:
                a, b = w[i][3], w[i + 1][3]
                y[i] -= brak * b / (a + b)
                y[i + 1] += brak * a / (a + b)
        y = [max(gora + sum(q[1] + q[2] for q in w[:i]) + w[i][1], v) for i, v in enumerate(y)]
        y = [min(dol - sum(q[1] + q[2] for q in w[i + 1:]) - w[i][2], v) for i, v in enumerate(y)]
    return y


def dzien(d, pl):
    M = ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 'sty lut mar kwi maj cze lip sie wrz paź lis gru'.split())[pl]
    return f'{d.day} {M[d.month-1]}' if pl else f'{M[d.month-1]} {d.day}'


def opis(m, i, v, f, czas):
    """Teksty w dwoch jezykach: (podtytul, fakt, co to znaczy, krotko na X)."""
    S, c, n, w = v['S'], v['c'], len(v['S']), []
    traf = round(v['sk']['form'][1]) if v['sk'].get('form') else None
    if traf is None or not 30 < traf < 70:
        raise ValueError('brak danych o trafnosci formacji')
    rzut = (', like a coin toss', ', czyli jak rzut monetą') if 45 < traf < 55 else ('', '')
    for pl in (False, True):
        nz, sw = MONETY[m], SWIECE[i]
        if f and f['st'] == 't':
            naz, (a, b) = NAZWY[f['r']][pl], sorted(cena(f[q], n - 1) for q in 'UL')
            A, B = usd(a, pl), usd(b, pl)
            w.append((f'Świece {sw[1]}. Formacja jeszcze trwa.' if pl else f'{sw[0].capitalize()} candles. The pattern is still in progress.',
                      f'{nz} na wykresie {sw[2]}: {naz}. Cena {usd(c, pl)}, linie formacji są teraz przy {A} i {B}.' if pl else f'{nz} on the {sw[0]} chart: {naz}. Price {usd(c)}, the pattern lines are now at {A} and {B}.',
                      f'Zamknięcie nad {B} wielu czyta jako siłę, pod {A} jako słabość. W naszych testach takie formacje miały rację {traf} razy na 100{rzut[1]}.' if pl else f'Many read a close above {B} as strength and below {A} as weakness. In our tests such patterns were right {traf} times out of 100{rzut[0]}.',
                      f'{nz}, wykres {sw[3]}: {naz}. Linie: {A} i {B}.| To opis, nie prognoza.' if pl else f'{nz}, {sw[0]} chart: {naz}. Lines: {A} and {B}.| Not a forecast.'))
        elif f:
            naz, gora = NAZWY[f['r']][pl], f['k'] > 0
            z = S[f['kon']]
            d = dzien(dt.datetime.fromtimestamp(z[0] / 1000, dt.timezone.utc), pl)
            k = (('down', 'up')[gora], ('dołem', 'górą')[gora])[pl]
            s = (('weakness', 'strength')[gora], ('słabość', 'siłę')[gora])[pl]
            w.append((f'Świece {sw[1]}. {d} cena wyszła {k} z formacji.' if pl else f'{sw[0].capitalize()} candles. The price broke {k} on {d}.',
                      f'{nz} na wykresie {sw[2]}: {naz}. {d} cena wyszła z formacji {k}, przy {usd(z[4], pl)}. Teraz {usd(c, pl)}.' if pl else f'{nz} on the {sw[0]} chart: {naz}. On {d} the price broke {k} at {usd(z[4])}. Now {usd(c)}.',
                      f'Wielu czyta to jako {s}. Ale w naszych testach takie formacje miały rację tylko {traf} razy na 100, więc jeden sygnał to za mało.' if pl else f'Many read it as {s}. But in our tests such patterns were right only {traf} times out of 100, so one signal is not enough.',
                      f'{nz}, wykres {sw[3]}: {naz}, wyjście {k} {d}.| To opis, nie prognoza.' if pl else f'{nz}, {sw[0]} chart: {naz}, broke {k} on {d}.| Not a forecast.'))
        else:
            e5, e2 = ema(S, 50)[-1], ema(S, 200)[-1]
            nad = lambda q: (('below', 'above')[c > q], ('poniżej', 'powyżej')[c > q])[pl]
            w.append((f'Świece {sw[1]}. Teraz nie widać wyraźnej formacji.' if pl else f'{sw[0].capitalize()} candles. No clear pattern right now.',
                      f'{nz} kosztuje {usd(c, pl)}. Cena jest {nad(e5)} średniej z 50 świec ({usd(e5, pl)}) i {nad(e2)} średniej z 200 ({usd(e2, pl)}), wykres {sw[3]}.' if pl else
                      f'{nz} is at {usd(c)}: {nad(e5)} the average of 50 candles ({usd(e5)}) and {nad(e2)} the average of 200 ({usd(e2)}), {sw[0]} chart.',
                      'Średnia pokazuje, ile ostatnio płacono. Cena nad średnią to kupujący na plusie, pod średnią na minusie. To opis, a nie prognoza.' if pl else 'An average shows what people paid lately. Above it, recent buyers are in profit, below it at a loss. Not a forecast.',
                      f'{nz}: {usd(c, pl)}, {nad(e5)} średniej z 50 świec i {nad(e2)} z 200.| To opis, nie prognoza.' if pl else f'{nz}: {usd(c)}, {nad(e5)} the 50-candle average and {nad(e2)} the 200.| Not a forecast.'))
    return w


def temat(m, plik):
    """Zwraca (odcisk, teksty) tak jak tematy w tematy.py."""
    o = _dane()
    i, v, f = wybierz(o, m)
    czas = dt.datetime.fromtimestamp(o['czas'], dt.timezone.utc)
    en, pl = opis(m, i, v, f, czas)
    if plik:
        t = [f'{MONETY[m]}: {NAZWY[f["r"]][j]}' if f else (f'{MONETY[m]} and its averages', f'{MONETY[m]} i jego średnie' if m != 'SOL' else 'Solana i jej średnie')[j] for j in (0, 1)]
        zr = f'{czas:%d.%m.%Y, %H:%M} UTC. '
        g.zapisz(g.karta('en', f'{dzien(czas, False)}, {czas.year}', t[0], en[0], rysunek(v, f, False), f'Price at {zr}Data: Binance Vision, CC BY-NC-SA 4.0', sens_=en[2]),
                 g.karta('pl', f'{dzien(czas, True)} {czas.year}', t[1], pl[0], rysunek(v, f, True), f'Cena z {zr}Dane: Binance Vision, CC BY-NC-SA 4.0', sens_=pl[2]), plik)
    x = {'en': en[1], 'pl': pl[1], 'dane': f'Binance Vision, CC BY-NC-SA 4.0, {czas:%d.%m.%Y, %H:%M} UTC', 'xen': en[3], 'xpl': pl[3], 'sens': (en[2], pl[2])}
    return [m, i, f and [f['r'], f['a'] - len(v['S']) + v['S'][-1][0] // (GODZ[i] * 3600000), f['st']], str(czas.date())], x

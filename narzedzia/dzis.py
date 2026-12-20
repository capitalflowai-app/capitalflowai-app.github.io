#!/usr/bin/env python3
"""v547 (F1/H1-H3, 10.12.2026): reguły ekranu „Dziś” — temperatura rynku (A1), co się zmieniło (A2), co mówi historia (A3). Zasady i progi: robocze/armia/master/METODY_P2.md,
rozdział „F1”. Bez sieci, bez AI, tylko biblioteka standardowa; wszystko liczone „do dnia D” (żadna funkcja nie czyta obserwacji późniejszych niż dzień obliczenia).
Wejście: serie dzienne {'d': [dni], 'c': [zamknięcia]} (rosnąco). Wyjście build(): jeden mały słownik (data/dzis-hist.json) — strona tylko go pokazuje szablonami.
Brak danych = stan N albo brak pola, nigdy zero i nigdy zgadywanie."""
import bisect
import datetime as _dt
import math

V = 1
W_EQ, W_CR = 750, 1095           # okno „typowego” ruchu (sesje / doby): 3 lata, kończące się przed bieżącym okresem (ruchy k-dniowe zakończone najpóźniej w D-k)
MIN_EQ, MIN_CR = 250, 365        # min. obserwacji okna (rok)
PQ = (0.50, 0.80, 0.90, 0.93, 0.98)   # percentyle |ruchu|: mediana (typowy), wyjście Y, wejście Y, wyjście R, wejście R
KS = {'i': (5, 21), 't': (1, 3)}      # horyzonty ruchu: inwestor tydzień i miesiąc, trader sesja i 3 sesje
DWELL = {'i': 21, 't': 10}             # minimalny czas trwania stanu Y przed obniżeniem do G (sesje / doby)
DWELL_R = {'i': 10, 't': 5}             # minimalny czas trwania stanu R przed obniżeniem do Y (czerwony nie wisi miesiącami)
STALE_EQ, STALE_CR = 5, 2        # dni kalendarzowe od dnia przebiegu
Y_TH, R_TH = 1.5, 2.5            # tylko złoty (PLN): progi w razy odchylenie miesięcznych zmian (brak serii dziennej)
MIN_CASES = 8                    # poniżej — „za mało podobnych przypadków”
HOR_I, HOR_T = (63, 252), (1, 5, 10)
HOR_I_CR = (91, 365)
WIN_I, WIN_T = 5, 1              # okno „co się zmieniło”: sesje (krypto: doby 7 i 1)
WIN_I_CR = 7
SP_N = 22                        # v554: punkty wykresiku kafla „Dziś” (21 zmian = okno „miesiąc” stanu inwestora)
FG_ZONE = {'Extreme Fear': 'EF', 'Fear': 'F', 'Neutral': 'N', 'Greed': 'G', 'Extreme Greed': 'EG'}
ASSETS = ('swiat', 'krypto', 'zloto', 'pln')
ORDER = {a: i for i, a in enumerate(ASSETS)}
EXTREME_PL = 0.05                # finansowanie: dolne / górne 5%
FUND_WIN, FUND_MIN, FUND_AGE = 365, 180, 3
CAL_W_MIN, CAL_H, CAL_BACK_H, CAL_MAX = 2, 72, 2, 12
NAST_H, NAST_MAX = 14 * 24, 2      # v665: najbliższe ważne wydarzenie — do 14 dni, najwyżej 2 o tej samej godzinie


def _day(s):
    return _dt.date.fromisoformat(s[:10])


def _age_days(day, today):
    return (_day(today) - _day(day)).days


# ---------------------------------------------------------------------------------------------------- serie i miary
def world_series(P, cal, syms, minf=10):
    """P {fundusz: {dzień: zamknięcie}}, cal dni rosnąco → {'d': dni, 'c': indeks (start 100)}: średnia arytmetyczna zmian funduszy (od ich ostatniego notowania) w dniu, min. minf funduszy."""
    last, days, idx = {}, [], []
    for d in cal:
        rets = [P[s][d] / last[s] - 1 for s in syms if d in (P.get(s) or {}) and s in last]
        if len(rets) >= minf:
            m = 0.0
            for x in rets:
                m += x
            m /= len(rets)
            idx.append((idx[-1] if idx else 100.0) * (1 + m))
            days.append(d)
        for s in syms:
            if d in (P.get(s) or {}):
                last[s] = P[s][d]
    return {'d': days, 'c': idx}


def series_from_rows(rows, col=1, until=None):
    """[[dzień, zamknięcie, …]] → {'d','c'}; wiersze z dniem > until (np. niepełny dzisiejszy dzień) pominięte; błędne wiersze pominięte."""
    d, c = [], []
    for r in rows or []:
        if isinstance(r, (list, tuple)) and len(r) > col and isinstance(r[0], str) and len(r[0]) >= 10 and isinstance(r[col], (int, float)) \
                and not isinstance(r[col], bool) and r[col] > 0 and math.isfinite(r[col]):
            if until and r[0][:10] > until:
                continue
            if d and r[0][:10] <= d[-1]:
                continue
            d.append(r[0][:10]); c.append(float(r[col]))
    return {'d': d, 'c': c}


def thresholds(c, k, win, minobs):
    """Dla każdego dnia i: percentyle PQ z |ruchów k-dniowych| zakończonych w oknie (i-k-win, i-k] — bieżący okres (ostatnie k dni) NIE wchodzi do odniesienia; None gdy < minobs."""
    n = len(c); out = [None] * n; L = []
    for i in range(n):
        ja = i - k
        if ja >= k:
            bisect.insort(L, abs(c[ja] / c[ja - k] - 1))
        jr = i - k - win
        if jr >= k:
            del L[bisect.bisect_left(L, abs(c[jr] / c[jr - k] - 1))]
        if len(L) >= minobs:
            m = len(L)
            out[i] = tuple(L[min(m - 1, int(q * m))] for q in PQ)
    return out


def make_ths(c, crypto, ks=(1, 3, 5, 21)):
    win, mo = (W_CR, MIN_CR) if crypto else (W_EQ, MIN_EQ)
    return {k: thresholds(c, k, win, mo) for k in ks}


def _r1(x):
    return round(x, 1) + 0.0


# ---------------------------------------------------------------------------------------------------- H1 temperatura
def level_path(S, mode, crypto, ths, extra=None):
    """Ścieżka stanu 0 (G) / 1 (Y) / 2 (R) dzień po dniu, tylko z danych ≤ dnia. Surowy poziom z ruchów k-dniowych (KS[mode]): wejście Y ≥ P90, R ≥ P98 typowych |ruchów| z 3 lat;
    wyjście niżej: Y trzymany do ruchu < P80, R do < P93 (histereza). Podwyższenie jest od razu, obniżenie dopiero po DWELL[mode] dniach od ostatniej zmiany.
    extra(i) → kod dodatku (podnosi G do Y; w poziomach wejścia i wyjścia). Brak danych = None."""
    c = S['c']; n = len(c); D = DWELL[mode]
    path = [None] * n; s = None; last = 0
    for i in range(n):
        best = None; en = stay = 0
        for k in KS[mode]:
            T = ths[k][i]
            if T is None or i < k:
                continue
            r = c[i] / c[i - k] - 1; a = abs(r)
            if a > 0:   # zerowy ruch nie jest alarmem nawet przy zerowych progach (płaska seria)
                en = max(en, 2 if a >= T[4] else 1 if a >= T[2] else 0)
                stay = max(stay, 2 if a >= T[3] else 1 if a >= T[1] else 0)
            q = a / T[2] if T[2] > 0 else 0.0
            if best is None or q > best[0]:
                best = (q, k, r, a / T[0] if T[0] > 0 else 0.0)
        if best is None:
            s = None; continue
        mv = en
        ex = extra(i) if extra else None
        if ex:
            en = max(en, 1); stay = max(stay, 1)
        if s is None or en > s:
            s = en; last = i
        elif stay < s and i - last >= (DWELL_R[mode] if s == 2 else D):
            s = max(stay, s - 1) if s == 2 else stay; last = i   # w dół o jeden stopień (R → Y, Y → G)
        path[i] = {'s': s, 'mv': mv, 'ex': ex, 'k': best[1], 'r': best[2], 'x': best[3]}
    return path


def render(p):
    """wpis ścieżki → stan dla strony: {'s': G|Y|R|N, 'k': przyczyna (mv ruch, fg, cy, fu dodatek, ho trzymany po niedawnych ruchach, nd brak danych), 'h','p','x'}."""
    if p is None:
        return {'s': 'N', 'k': 'nd'}
    lv = p['s']; base = {'h': p['k'], 'p': _r1(p['r'] * 100), 'x': _r1(p['x'])}
    if lv == 0 or p['mv'] >= lv:
        return dict({'s': 'GYR'[lv], 'k': 'mv'}, **base)
    ex = p['ex']
    if ex and lv == 1:
        key = {'fg': 'z', 'cy': 'f', 'fu': 'u'}[ex[0]]
        return dict({'s': 'Y', 'k': ex[0], key: ex[1]}, **base)
    return dict({'s': 'GYR'[lv], 'k': 'ho'}, **base)


def make_extra(S, mode, crypto, fgp=None, phase_by_day=None, fund_rows=None, world=False):
    """dodatki podnoszące G do Y: krypto — skrajne nastroje (fg), akcje świata (inwestor) — faza „schładzanie” (cy), krypto (trader) — skrajne finansowanie (fu)."""
    def f(i):
        d = S['d'][i]
        if crypto:
            g = lookup(fgp or [], d, 2)
            if g and g[2] in ('Extreme Fear', 'Extreme Greed'):
                return ('fg', FG_ZONE[g[2]])
            if mode == 't' and fund_rows:
                u = fund_extreme(fund_rows, d)
                if u in ('H', 'L'):
                    return ('fu', u)
        elif mode == 'i' and phase_by_day and phase_by_day.get(d) == 'S' and world:
            return ('cy', 'S')
        return None
    return f


def state_pln(fx, s_m, mode):
    """Złoty z odczytów kursów (fx = {'now': {date, rates}, '1M': …, '1T': …, '1D': …}, kursy za 1 USD) i s_m (odchylenie miesięcznych zmian średnich EBC). Brak odczytu = N."""
    def rate(key, ccy):
        e = fx.get(key) if isinstance(fx, dict) else None
        r = e.get('rates') if isinstance(e, dict) else None
        v = r.get(ccy) if isinstance(r, dict) else None
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None

    def pair(key):
        a, b, e1, e2 = rate('now', 'PLN'), rate(key, 'PLN'), rate('now', 'EUR'), rate(key, 'EUR')
        if not (a and b):
            return None
        usd = a / b - 1
        eur = (a / e1) / (b / e2) - 1 if e1 and e2 else None
        return usd, eur
    if not s_m or s_m <= 0:
        return {'s': 'N', 'k': 'nd'}
    keys = (('1M', 1.0, 'm'),) if mode == 'i' else (('1D', math.sqrt(21), 'd'), ('1T', math.sqrt(4.35), 'w'))
    best = None
    for key, div, h in keys:
        pr = pair(key)
        if not pr:
            continue
        for ccy, r in zip(('USD', 'EUR'), pr):
            if r is None:
                continue
            z = r / (s_m / div)
            if best is None or abs(z) > abs(best[2]):
                best = (h, r, z, ccy)
    if best is None:
        return {'s': 'N', 'k': 'nd'}
    h, r, z, ccy = best
    m = abs(z)
    return {'s': 'R' if m >= R_TH else 'Y' if m >= Y_TH else 'G', 'k': 'mv', 'h': h, 'p': _r1(r * 100), 'x': _r1(m), 'c': ccy, 'w': 1}


def s_month_pln(kursy):
    """odchylenie standardowe miesięcznych zmian średnich miesięcznych EBC kursu USD/PLN (PLN i USD za 1 EUR); min. 12 zmian, inaczej None."""
    m = kursy.get('m') if isinstance(kursy, dict) else None
    if not isinstance(m, dict):
        return None
    pl = {r[0]: r[1] for r in m.get('PLN') or [] if isinstance(r, list) and len(r) >= 2 and isinstance(r[1], (int, float))}
    us = {r[0]: r[1] for r in m.get('USD') or [] if isinstance(r, list) and len(r) >= 2 and isinstance(r[1], (int, float))}
    mo = sorted(set(pl) & set(us))
    v = [pl[x] / us[x] for x in mo if us[x]]
    ch = [v[j] / v[j - 1] - 1 for j in range(1, len(v))]
    if len(ch) < 12:
        return None
    mu = sum(ch) / len(ch)
    var = sum((x - mu) ** 2 for x in ch) / (len(ch) - 1)
    return math.sqrt(var) if var > 0 else None


def fund_extreme(rows, day):
    """rows [(dzień, % rocznie)] rosnąco. Ostatni wiersz ≤ day (nie starszy niż FUND_AGE dni) w górnych / dolnych 5% rozkładu z FUND_WIN poprzednich dni → 'H' / 'L', inaczej None."""
    if not rows:
        return None
    j = -1
    for t in range(len(rows) - 1, -1, -1):
        if rows[t][0] <= day:
            j = t; break
    if j < 0 or _age_days(rows[j][0], day) > FUND_AGE:
        return None
    hist = [x[1] for x in rows[max(0, j - FUND_WIN):j]]
    if len(hist) < FUND_MIN:
        return None
    v = rows[j][1]
    below = sum(1 for x in hist if x < v) / len(hist)
    above = sum(1 for x in hist if x > v) / len(hist)
    return 'H' if above <= EXTREME_PL else 'L' if below <= EXTREME_PL else None


def lookup(pairs, day, maxage=None):
    """[(dzień, wartość…)] rosnąco → ostatni wiersz z dniem ≤ day (i nie starszy niż maxage dni) albo None."""
    r = None
    for p in pairs:
        if p[0] <= day:
            r = p
        else:
            break
    if r and maxage is not None and _age_days(r[0], day) > maxage:
        return None
    return r


# ---------------------------------------------------------------------------------------------------- A2 zmiany
def a2_items(now_st, prev_st, mode, phase_now, phase_prev, fg_now, fg_prev):
    """now_st / prev_st: {pozycja: stan}; phase_*: faza cyklu; fg_*: etykieta strachu i chciwości. Lista kandydatów z punktami (najwyższe pierwsze, najwyżej 3)."""
    out = []
    pts = {('G', 'Y'): 60, ('Y', 'R'): 100, ('G', 'R'): 100, ('R', 'Y'): 40, ('Y', 'G'): 30, ('R', 'G'): 30}
    for a in ASSETS:
        n, p = now_st.get(a), prev_st.get(a)
        if n and p and n['s'] != 'N' and p['s'] != 'N' and n['s'] != p['s']:
            out.append({'k': 'ts', 'a': a, 'f': p['s'], 's': n['s'], 'r': pts[(p['s'], n['s'])]})
    if phase_now and phase_prev and phase_now != phase_prev:
        out.append({'k': 'cy', 'a': 'swiat', 'f': phase_prev, 's': phase_now, 'r': 80})
    if fg_now and fg_prev and fg_now != fg_prev and fg_now in FG_ZONE and fg_prev in FG_ZONE:
        ext = fg_now.startswith('Extreme') or fg_prev.startswith('Extreme')
        out.append({'k': 'fz', 'a': 'krypto', 'f': FG_ZONE[fg_prev], 's': FG_ZONE[fg_now], 'r': 70 if ext else 40})
    out.sort(key=lambda x: (-x['r'], ORDER[x['a']]))
    return out[:3]


def calendar(events, now_iso, ile_h=CAL_H):
    """lista zdarzeń {t, k, w, …} z kalendarzy → najbliższe CAL_H godzin (od now − CAL_BACK_H), ważność ≥ CAL_W_MIN; bez duplikatów; najwyżej CAL_MAX."""
    now = _dt.datetime.fromisoformat(now_iso.replace('Z', '+00:00'))
    lo, hi = now - _dt.timedelta(hours=CAL_BACK_H), now + _dt.timedelta(hours=ile_h)
    seen, out = set(), []
    for e in events:
        try:
            t = _dt.datetime.strptime(e['t'], '%Y-%m-%dT%H:%MZ').replace(tzinfo=_dt.timezone.utc)
            w = int(e['w'])
        except Exception:  # noqa
            continue
        if w < CAL_W_MIN or not (lo <= t <= hi) or (e['t'], e['k']) in seen or not isinstance(e.get('k'), str):
            continue
        seen.add((e['t'], e['k']))
        o = {'t': e['t'], 'k': e['k'], 'w': w}
        if e.get('g') == 'r':
            o['g'] = 'r'
        if isinstance(e.get('p'), str):
            o['p'] = e['p']
        out.append(o)
    out.sort(key=lambda x: (x['t'], -x['w'], x['k']))
    return out[:CAL_MAX]


def najblizsze(events, now_iso):
    """v665: pierwsze ważne wydarzenia po chwili przebiegu (wszystkie o tej samej godzinie, najwyżej NAST_MAX) — strona pokazuje je tylko, gdy dziś i jutro nic ważnego nie ma."""
    ev = [e for e in calendar(events, now_iso, NAST_H) if e['t'] > now_iso[:16] + 'Z']
    return [e for e in ev if e['t'] == ev[0]['t']][:NAST_MAX]


def flat_events(*files):
    """pliki kalendarza {'e': {część: [zdarzenie…]}} → jedna lista zdarzeń."""
    out = []
    for f in files:
        e = f.get('e') if isinstance(f, dict) else None
        if isinstance(e, dict):
            for lst in e.values():
                if isinstance(lst, list):
                    out.extend(x for x in lst if isinstance(x, dict))
    return out


# ---------------------------------------------------------------------------------------------------- A3 historia
def conds(S, i, mode, crypto=False, phase=None, ths=None):
    """kody sytuacji prawdziwych w dniu i (z danych ≤ i). Trader: ruch ≥ P90 typowych |ruchów| z 3 lat (jak wejście do Y) w górę / w dół."""
    c = S['c']; out = []
    if mode == 'i':
        n = 365 if crypto else 252
        if i >= n - 1:
            mx = max(c[i - n + 1:i + 1])
            dd = c[i] / mx - 1
            if dd <= -0.20:
                out.append('dd20')
            elif dd <= -0.10:
                out.append('dd10')
        if phase in ('R', 'S', 'O', 'Z') and not crypto:
            out.append('cy' + phase)
    else:
        def mv(k):
            T = ths[k][i] if ths and i >= k else None
            return (c[i] / c[i - k] - 1, T[2]) if T else None
        m1, m5 = mv(1), mv(5)
        if m1 and m1[0] <= -m1[1]:
            out.append('dn1')
        if m1 and m1[0] >= m1[1]:
            out.append('up1')
        if m5 and m5[0] <= -m5[1]:
            out.append('dn5')
    return out


def thin(idxs, h, n):
    """dni z sytuacją (rosnąco) → indeksy niezależnych przypadków: wynik znany (i+h ≤ n−1), kolejne przypadki co najmniej h sesji od siebie (zachłannie od najstarszego)."""
    out, last = [], None
    for i in idxs:
        if i + h > n - 1:
            break
        if last is None or i - last >= h:
            out.append(i); last = i
    return out


def stats(c, idxs, h):
    """{'n','u','w','m'} dla niezależnych przypadków (u: wyżej, w: najgorszy wynik %, m: mediana %) albo {'n': liczba} gdy za mało."""
    cs = thin(idxs, h, len(c))
    r = sorted(c[i + h] / c[i] - 1 for i in cs)
    n = len(r)
    if n < MIN_CASES:
        return {'n': n}
    med = r[n // 2] if n % 2 else (r[n // 2 - 1] + r[n // 2]) / 2
    return {'n': n, 'u': sum(1 for x in r if x > 0), 'w': round(r[0] * 100, 1) + 0.0, 'm': round(med * 100, 1) + 0.0}


def cond_days(S, mode, crypto=False, phase_by_day=None, i0=0, ths=None):
    """{kod: [indeksy dni]} dla całej serii (każdy dzień oceniany tylko danymi ≤ jego)."""
    out = {}
    for i in range(i0, len(S['c'])):
        ph = (phase_by_day or {}).get(S['d'][i])
        for k in conds(S, i, mode, crypto, ph, ths):
            out.setdefault(k, []).append(i)
    return out


def a3_block(S, mode, crypto, phase_by_day, a, ths):
    """sytuacje prawdziwe w ostatnim dniu serii S → [{'a','c','d','h': [{h, n, u, w, m, bn, bu}]}] (liczby tylko przy N ≥ 8; zwykły wynik 'bn','bu' przy M ≥ 8)."""
    c = S['c']; n = len(c)
    if n < 2:
        return []
    now_c = conds(S, n - 1, mode, crypto, (phase_by_day or {}).get(S['d'][-1]), ths)
    if not now_c:
        return []
    hs = (HOR_T if mode == 't' else HOR_I_CR if crypto else HOR_I)
    cd = cond_days(S, mode, crypto, phase_by_day, 0, ths)
    base_idx = list(range(max(1, 364 if crypto else 251) if mode == 'i' else 1, n))
    out = []
    for code in now_c:
        row = {'a': a, 'c': code, 'od': S['d'][0], 'h': []}
        for h in hs:
            st = stats(c, cd.get(code, []), h)
            b = stats(c, base_idx, h)
            e = {'h': h, 'n': st['n']} if st['n'] < MIN_CASES else {'h': h, **st}
            if st['n'] >= MIN_CASES and b['n'] >= MIN_CASES:
                e['bn'], e['bu'] = b['n'], b['u']
            row['h'].append(e)
        out.append(row)
    return out


def a3_order(rows, mode):
    """kolejność kart: akcje świata (faza cyklu, potem spadek / ruch), złoto, krypto. Najwyżej 2, druga tylko z INNEGO rynku niż pierwsza i tylko z liczbami (N ≥ 8);
    gdy takiej nie ma — jedna karta."""
    rk = {'swiat': 0, 'zloto': 1, 'krypto': 2}
    ck = {'fgEF': 0, 'fgEG': 0, 'cyR': 0, 'cyS': 0, 'cyO': 0, 'cyZ': 0, 'dd20': 1, 'dd10': 2, 'dn5': 3, 'dn1': 4, 'up1': 5}
    rows = sorted(rows, key=lambda r: (rk[r['a']], ck.get(r['c'], 9)))
    if not rows:
        return []
    num = lambda r: any('u' in e for e in r['h'])
    first = next((r for r in rows if num(r)), rows[0])
    sec = next((r for r in rows if r['a'] != first['a'] and num(r)), None)
    return [first] + ([sec] if sec else [])


# ---------------------------------------------------------------------------------------------------- v551: czas odrabiania spadków od szczytu (F2, METODY_P2.md)
REC_X = (10, 20)                 # progi spadku od szczytu (%)
REC_ASSETS = ('swiat', 'zloto')


def dd_episodes(c, d, x):
    """Epizody spadku od szczytu (maksimum zamknięć do dnia). Epizod trwa od szczytu do powrotu zamknięcia na ten szczyt lub wyżej i „sięga x%”, gdy zamknięcie spadło o ≥ x% od szczytu.
    Zwraca (zakończone, otwarty): zakończone = [(dzień szczytu, dzień pierwszego −x%, dzień powrotu, sesji od pierwszego −x% do powrotu)], otwarty = (dzień szczytu, dzień pierwszego −x%, sesji do ostatniego dnia) albo None.
    Każdy dzień oceniany tylko danymi ≤ jego (seria obcięta do dnia D daje te same zakończone epizody z powrotem ≤ D)."""
    out, pk, cross = [], 0, None
    for i, v in enumerate(c):
        if v >= c[pk]:
            if cross is not None:
                out.append((d[pk], d[cross], d[i], i - cross)); cross = None
            pk = i
            continue
        if cross is None and v / c[pk] - 1 <= -x / 100.0:
            cross = i
    op = (d[pk], d[cross], len(c) - 1 - cross) if cross is not None else None
    return out, op


def rec_block(S):
    """{'od', 'x': {'10': {'n'} | {'n','m','w'}, '20': …}, 'now': {'p','pk'} (tylko gdy ostatni dzień ≥ 10% poniżej szczytu)} — m, w: mediana i najdłuższy czas odrabiania w SESJACH (tylko N ≥ MIN_CASES)."""
    c, d = S['c'], S['d']
    out = {'od': d[0], 'x': {}}
    for x in REC_X:
        ep, _ = dd_episodes(c, d, x)
        t = sorted(e[3] for e in ep); n = len(t)
        if n < MIN_CASES:
            out['x'][str(x)] = {'n': n}
        else:
            med = t[n // 2] if n % 2 else (t[n // 2 - 1] + t[n // 2]) / 2
            out['x'][str(x)] = {'n': n, 'm': int(round(med)), 'w': t[-1]}
    pk = max(range(len(c)), key=lambda i: (c[i], i))
    dd = c[-1] / c[pk] - 1
    if dd <= -REC_X[0] / 100.0:
        out['now'] = {'p': round(dd * 100, 1) + 0.0, 'pk': d[pk]}
    return out


# ---------------------------------------------------------------------------------------------------- całość
PLN_P = 3                        # v664: % — wzrost średniego miesięcznego kursu waluty wobec poprzedniego miesiąca (złoty mocno osłabł)
PLN_H = (1, 3, 12)               # miesiące później


def pln_block(kp):
    """v664: co działo się z kursem po miesiącach, w których waluta zdrożała o ≥ PLN_P% (plik kursy-pln: średnie miesięczne od 1999 r.) → {'od','asof','p','w': {waluta: [{h, n, u, bn, bu}]}}
    albo None (brak lub zły plik). Te same zasady co reszta historii: przypadki się nie nakładają, liczby tylko przy N ≥ MIN_CASES; bn, bu = dowolny miesiąc."""
    w = kp.get('w') if isinstance(kp, dict) else None
    if not isinstance(w, dict) or not isinstance(kp.get('od'), str) or not isinstance(kp.get('asof'), str):
        return None
    out = {}
    for k in ('USD', 'EUR', 'GBP', 'CHF'):
        c = w.get(k)
        if not isinstance(c, list) or len(c) < 120 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or x <= 0 for x in c):
            return None
        dni, out[k] = [i for i in range(1, len(c)) if c[i] / c[i - 1] - 1 >= PLN_P / 100], []
        for h in PLN_H:
            s, b = stats(c, dni, h), stats(c, range(1, len(c)), h)
            e = {'h': h, 'n': s['n']}
            if 'u' in s and 'u' in b:
                e.update(u=s['u'], bn=b['n'], bu=b['u'])
            out[k].append(e)
    return {'od': kp['od'], 'asof': kp['asof'], 'p': PLN_P, 'w': out}


FG_H = (30, 91, 365)             # v666: dni później
FG_PROG = (('EF', 25), ('F', 46), ('N', 54), ('G', 75), ('EG', 100))   # górne granice stref — jak w etykietach źródła (cała historia od 2018 r.)


def fg_block(h):
    """v666: cena bitcoina po dniach z danym nastrojem (plik strach-hist) → {'od','asof','z': {strefa: [{h, n, u, w, m}]}, 'b': [{h, n, u, …}]} albo None. Przypadki się nie nakładają, liczby tylko przy N ≥ MIN_CASES; b = dowolny dzień."""
    try:
        fg, c, od, asof = h['fg'], h['btc'], h['od'], h['asof']
        if len(fg) != len(c) or len(c) < 1000:
            return None
    except (KeyError, TypeError):
        return None
    dni = {k: [] for k, _ in FG_PROG}
    for i, v in enumerate(fg):
        if v is not None:
            dni[next(k for k, g in FG_PROG if v <= g)].append(i)
    licz = lambda idx: [{'h': x, **stats(c, idx, x)} for x in FG_H]   # noqa: E731
    return {'od': od, 'asof': asof, 'z': {k: licz(d) for k, d in dni.items()}, 'b': licz(range(len(c)))}


def build(world, gold, btc, fg_rows, phase_by_day, fx, kursy, fund_rows, events, now_iso, fg_hist=None):
    """world, gold, btc: serie {'d','c'} (btc bez niepełnego dnia), fg_rows [[dzień, wartość, etykieta]], phase_by_day {dzień: R|S|O|Z}, fx = rynki['fx'], kursy = plik kursów EBC,
    fund_rows [(dzień, % rocznie)], events = lista zdarzeń kalendarza, now_iso = chwila przebiegu. Zwraca słownik pliku data/dzis-hist.json."""
    today = now_iso[:10]
    fgp = [(r[0][:10], r[1], r[2]) for r in fg_rows or [] if isinstance(r, list) and len(r) >= 3 and isinstance(r[0], str) and isinstance(r[2], str)]
    sm = s_month_pln(kursy)
    ser = {'swiat': (world, False), 'zloto': (gold, False), 'krypto': (btc, True)}
    out = {'at': now_iso, 'v': V, 'src': 'obliczenia własne CapitalFlowAI: temperatura rynku, zmiany i historia podobnych sytuacji (reguły F1/H1-H3)', 'a1': {}, 'a2': {}, 'a3': {}}
    st = {'i': {}, 't': {}}; prev = {'i': {}, 't': {}}; day = {}; THS = {}
    for a, (S, cr) in ser.items():
        if not S or not S['c']:
            out['a1'][a] = None; continue
        i = len(S['c']) - 1
        d = S['d'][i]
        age = _age_days(d, today)
        if age > (STALE_CR if cr else STALE_EQ) or age < -1:
            out['a1'][a] = None; continue
        day[a] = d
        THS[a] = ths = make_ths(S['c'], cr)
        ent = {'d': d, 'sp': [float('%.6g' % v) for v in S['c'][max(0, i - SP_N + 1):i + 1]]}   # v554: wykresik kafla z tej samej serii co stan
        for mode in ('i', 't'):
            path = level_path(S, mode, cr, ths, make_extra(S, mode, cr, fgp, phase_by_day, fund_rows, a == 'swiat'))
            st[mode][a] = render(path[i]); ent[mode] = st[mode][a]
            w = (WIN_I_CR if cr else WIN_I) if mode == 'i' else WIN_T
            if i - w >= 0:
                prev[mode][a] = render(path[i - w])
        out['a1'][a] = ent
    # złoty
    ent = {}
    fx_day = fx.get('now', {}).get('date') if isinstance(fx, dict) and isinstance(fx.get('now'), dict) else None
    if fx_day and _age_days(fx_day, today) <= STALE_EQ and sm:
        ent['d'] = fx_day
        for mode in ('i', 't'):
            st[mode]['pln'] = state_pln(fx, sm, mode); ent[mode] = st[mode]['pln']
        out['a1']['pln'] = ent
    else:
        out['a1']['pln'] = None
    # A2
    for mode in ('i', 't'):
        sw = ser['swiat'][0]
        dsw = day.get('swiat')
        w = WIN_I if mode == 'i' else WIN_T
        phn = (phase_by_day or {}).get(dsw) if dsw else None
        phv = (phase_by_day or {}).get(sw['d'][len(sw['d']) - 1 - w]) if dsw and len(sw['d']) > w else None
        dk = day.get('krypto')
        fgn = lookup(fgp, dk, 2) if dk else None
        wk = (WIN_I_CR if mode == 'i' else 1)
        fgv = lookup(fgp, ser['krypto'][0]['d'][len(ser['krypto'][0]['d']) - 1 - wk], 2) if dk and len(ser['krypto'][0]['d']) > wk else None
        # PLN: porównanie stanu sprzed okna niemożliwe (brak serii dziennej) — pozycja złotego nie bierze udziału w zmianach
        items = a2_items({a: s for a, s in st[mode].items() if a != 'pln'}, {a: s for a, s in prev[mode].items()}, mode, phn, phv,
                         fgn[2] if fgn else None, fgv[2] if fgv else None)
        out['a2'][mode] = items
    out['a2']['cal'] = calendar(events, now_iso)
    out['a2']['nast'] = najblizsze(events, now_iso)   # v665
    # A3
    rows = {'i': [], 't': []}
    for mode in ('i', 't'):
        for a, (S, cr) in ser.items():
            if a in day:
                rows[mode].extend(a3_block(S, mode, cr, phase_by_day if a == 'swiat' else None, a, THS[a]))
        if mode == 'i' and 'krypto' in day:   # v666: skrajny nastrój dziś → co było po takich dniach
            B, g = fg_block(fg_hist), lookup(fgp, day['krypto'], 2)
            z = FG_ZONE.get(g[2]) if g else None
            if B:
                out['a3']['fg'] = B
            if B and z in ('EF', 'EG'):
                rows['i'].append({'a': 'krypto', 'c': 'fg' + z, 'od': B['od'], 'h': [{**e, 'bn': b['n'], 'bu': b['u']} if 'u' in e and 'u' in b else e for e, b in zip(B['z'][z], B['b'])]})
        out['a3'][mode] = a3_order(rows[mode], mode)
    rec_a = {a: rec_block(ser[a][0]) for a in REC_ASSETS if a in day and len(ser[a][0]['c']) >= 250}
    if rec_a:
        out['a3']['rec'] = {'a': rec_a}   # v551: czas odrabiania spadków (tylko tryb Inwestor na stronie); bez serii — bez klucza
    out['day'] = day.get('swiat') or day.get('zloto') or day.get('krypto')
    return out

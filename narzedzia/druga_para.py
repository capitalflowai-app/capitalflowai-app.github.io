"""v579: druga para oczu — najważniejsze liczby strony porównane przed publikacją z drugim, niezależnym odczytem (pliki tego samego przebiegu, bez sieci).
Gdy odczyty się nie zgadzają: (1) trzeci odczyt rozstrzyga — wchodzi liczba, którą potwierdza; (2) bez rozstrzygnięcia nowa liczba nie wchodzi na stronę: zostaje
ostatnia zgodna, z własną datą; (3) spór dłuższy niż TRZYMA_D dób: przyjmujemy źródło główne, a kontrola dzienna ostrzega.
Progi pochodzą z porównania całej dostępnej historii par (14.12.2026): próg ≥ 2 × największa dotychczasowa różnica. Moduł nie zna sieci ani zegara — dostaje je z zewnątrz."""
import datetime

TRZYMA_D = 3       # dób — najdłuższe wstrzymanie
PAMIEC_D = 10      # dób — po tylu dobach wpis bez sporu znika
OKNO = 5           # tyle ostatnich wspólnych dni porównujemy
OKNO_DNI = 12      # … nie starszych niż tyle dni przed ostatnim dniem serii
KROK = 5           # sesji — odległość zmiany porównywanej z trzecim odczytem
SKOK = 15          # % — dzień, którego drugie źródło jeszcze nie ma: większy skok wobec ostatniego wspólnego dnia czeka na potwierdzenie
SKOK_PP = 0.6      # to samo dla rentowności i stóp (punkty procentowe)
ZYWE_DNI = 4       # zamknięcie starsze niż tyle dni nie jest porównywane z ceną bieżącą

WYNIK = {'wstrz': 'nowa liczba wstrzymana', 'druga': 'przyjęto drugie źródło', 'glowna': 'potwierdzone źródło główne', 'przyj': 'przyjęto źródło główne mimo sporu'}
IX_ETF = {'GSPTSE': ('EWC', 6), 'BVSP': ('EWZ', 14), 'TA125': ('EIS', 14), 'XU100': ('TUR', 20), 'KS11': ('EWY', 30), 'SSEC': ('MCHI', 16), 'BSESN': ('INDA', 10),
          'AXJO': ('EWA', 12), 'MXX': ('EWW', 10), 'WIG20': ('EPOL', 10), 'JKSE': ('EIDO', 11), 'HSI': ('MCHI', 9), 'GDAXI': ('EZU', 9), 'FCHI': ('EZU', 9), 'IBEX': ('EZU', 14),
          'AEX': ('EZU', 12), 'SSMI': ('VGK', 12), 'FTSE': ('VGK', 8), 'OMXS30': ('VGK', 11)}   # v581: kraj bez własnego funduszu w danych — fundusz regionu
IX_NAZWA = {'GSPC': 'S&P 500', 'IXIC': 'Nasdaq', 'DJI': 'Dow Jones', 'N225': 'Nikkei 225', 'GSPTSE': 'S&P/TSX', 'BVSP': 'Bovespa', 'TA125': 'TA-125', 'XU100': 'BIST 100',
            'KS11': 'KOSPI', 'SSEC': 'SSE Composite', 'BSESN': 'Sensex', 'AXJO': 'ASX 200', 'MXX': 'IPC', 'WIG20': 'WIG20', 'JKSE': 'IDX Composite', 'HSI': 'Hang Seng', 'GDAXI': 'DAX', 'FCHI': 'CAC 40',
            'IBEX': 'IBEX 35', 'AEX': 'AEX', 'SSMI': 'SMI', 'FTSE': 'FTSE 100', 'OMXS30': 'OMX Stockholm 30'}
METALE = (('cu', 'miedz', 'miedź', 'copper'), ('al', 'aluminium', 'aluminium', 'aluminium'), ('ni', 'nikiel', 'nikiel', 'nickel'), ('zn', 'cynk', 'cynk', 'zinc'),
          ('pb', 'olow', 'ołów', 'lead'), ('sn', 'cyna', 'cyna', 'tin'))   # v622
MONETY = ('XRP', 'BNB', 'SOL', 'DOGE', 'ADA', 'TRX', 'LINK', 'AVAX')


def liczba(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float('inf') else None


def wez(o, sc):
    for k in sc:
        o = o.get(k) if isinstance(o, dict) else (o[k] if isinstance(o, list) and isinstance(k, int) and -len(o) <= k < len(o) else None)
    return o


def seria(x, k=1):
    """[[dzień, …, wartość na miejscu k]] → {dzień: wartość} (tylko prawdziwe liczby)."""
    return {r[0]: r[k] for r in x if isinstance(r, list) and len(r) > k and isinstance(r[0], str) and liczba(r[k]) is not None} if isinstance(x, list) else {}


def _dni(a, b):
    try:
        return (datetime.date.fromisoformat(str(b)[:10] if len(str(b)) >= 10 else str(b) + '-01') - datetime.date.fromisoformat(str(a)[:10] if len(str(a)) >= 10 else str(a) + '-01')).days
    except ValueError:
        return None


def pary(czyt, dzis):
    """Lista par. Rodzaje: 's' — seria [[dzień, wartość]] wobec serii {dzień: wartość} (próg 'tol' w procentach albo 'pp' w jednostkach serii);
    'z' — zmiana z KROK sesji wobec zmiany funduszu na ten sam rynek ('tol5' w punktach proc.); 'k' — jedna liczba wobec drugiej ('odn' = jej poprzednia wartość)."""
    P = []
    f = lambda n: czyt(n) if isinstance(czyt(n), dict) else {}   # noqa: E731
    def s(id, n, sc, b, pl, en=None, **kw):
        P.append(dict({'r': 's', 'id': id, 'f': n, 'p': sc, 'b': b, 'pl': pl, 'en': en or pl}, **kw))
    ix, sw, ce, ng = f('indeksy'), f('swiat-dzien'), f('ceny'), f('ng-ceny')
    fundusz = lambda t: seria(wez(sw, ('px', t, 'd')), 2) or seria(wez(ng, ('px', t, 'd')), 2) or seria(wez(ce, ('q', t, 'd'))) or seria(wez(ix, ('etf', 'q', t)))   # noqa: E731
    for k, t, tt in (('GSPC', 'SPY', 1.5), ('IXIC', 'XLK', 8), ('DJI', 'SPY', 5), ('N225', 'EWJ', 19)):
        s(f'ix/{k}', 'indeksy', ('ix', k, 'd'), seria(wez(ix, ('wyd', 'd', k))), IX_NAZWA[k], tol=0.1, t=fundusz(t), tol5=tt)
    kor = seria(f('korea-dzien').get('ix'))
    if kor:   # v582: oficjalne zamknięcie z banku centralnego — przy niezgodzie wygrywa
        s('ix/KS11', 'indeksy', ('ix', 'KS11', 'd'), kor, IX_NAZWA['KS11'], tol=0.1, t=fundusz('EWY'), tol5=30, urz=True)
    gpw = seria(wez(f('polska-rynek'), ('gpw', 'idx', 'WIG20', 'd')))
    if gpw:   # v622: zamknięcie ogłoszone przez samą giełdę — przy niezgodzie wygrywa (265 dni historii: różnica zawsze 0)
        s('ix/WIG20', 'indeksy', ('ix', 'WIG20', 'd'), gpw, IX_NAZWA['WIG20'], tol=0.1, t=fundusz('EPOL'), tol5=10, urz=True)
    for k, (t, tt) in IX_ETF.items():
        if (k == 'KS11' and kor) or (k == 'WIG20' and gpw):
            continue
        P.append({'r': 'z', 'id': f'ix/{k}', 'f': 'indeksy', 'p': ('ix', k, 'd'), 'b': fundusz(t), 'tol5': tt, 'pl': IX_NAZWA[k], 'en': IX_NAZWA[k]})
    # waluty wobec dolara: dwa zestawy kursów; trzeci odczyt = własny kurs z poprzedniego dnia
    ry, wa = f('rynki'), f('waluty')
    W = {r[0]: r[1] for r in (wez(wa, ('fx', 'wiersze')) or []) if isinstance(r, list) and len(r) > 2 and liczba(r[1]) and (_dni(r[2], dzis) or 0) <= ZYWE_DNI}
    for c in sorted(wez(ry, ('fx', 'now', 'rates')) or {}):
        P.append({'r': 'k', 'id': f'fx/{c}', 'f': 'rynki', 'p': ('fx', 'now', 'rates', c), 'b': W.get(c), 'tol': 5, 'odn': liczba(wez(ry, ('fx', '1D', 'rates', c))), 'tol1': 4,
                  'd': wez(ry, ('fx', 'now', 'date')), 'pl': f'USD/{c}', 'en': f'USD/{c}'})
    # rentowności i stopy
    kz, pu, fr = f('krzywe'), f('plynnosc-usa'), f('fred')
    kr10 = lambda k: {wez(kz, ('c', k, 'asof')): wez(kz, ('c', k, 'now', '10Y'))} if liczba(wez(kz, ('c', k, 'now', '10Y'))) is not None else {}   # noqa: E731
    s('ust10', 'rynki', ('ust',), kr10('us'), 'rentowność 10-letnich obligacji USA', 'US 10-year yield', pp=0.1)
    s('de10', 'rynki', ('buba',), kr10('ea_aaa'), 'rentowność 10-letnich obligacji Niemiec', 'German 10-year yield', pp=0.5)
    s('sofr', 'plynnosc-usa', ('stopy', 'sofr'), seria(wez(pu, ('wol', 'sofr_r'))), 'SOFR', pp=0.05)
    s('rrp', 'fred', ('series', 'RRPONTSYD', 'd'), {d: v / 1000 for d, v in seria(wez(pu, ('repo', 'rrp'))).items()}, 'nadwyżki gotówki w Fed (RRP)', 'Fed overnight reverse repo', pp=1.0)
    # inflacja
    s('cpi/US', 'inflacja', ('c', 'US', 's'), seria(wez(f('usa-makro'), ('s', 'cpi', 'yoy'))), 'inflacja w USA', 'US inflation', pp=0.15)
    s('cpi/PL', 'inflacja', ('c', 'PL', 's'), _cpi_pl(wez(f('polska-2'), ('sdds', 'cpi'))), 'inflacja w Polsce', 'inflation in Poland', pp=0.2)
    # krypto: zamknięcia z giełdy wobec wyceny z łańcucha (BTC, ETH) i ceny bieżącej z innego miejsca (pozostałe monety)
    cm, pr = f('cm'), f('premie')
    for k in ('BTC', 'ETH'):
        b = {r[0]: r[4] / r[1] for r in (wez(cm, ('assets', k.lower(), 'd')) or []) if isinstance(r, list) and len(r) > 4 and liczba(r[1]) and liczba(r[4]) and r[1] > 0}
        s(f'kr/{k}', 'ceny-krypto', ('q', k, 'd'), b, k, tol=4, zyw=liczba(wez(pr, ('now', 'cb', k.lower(), 'cb'))), tolz=20)
    T = {}
    for g in (f('krypto-top10').get('g') or {}).values():
        for r in (g.get('c') or []) if isinstance(g, dict) else []:
            if isinstance(r, list) and len(r) > 3 and liczba(r[3]):
                T.setdefault(r[1], r[3])
    for k in MONETY:
        s(f'kr/{k}', 'ceny-krypto', ('q', k, 'd'), {}, k, tol=30, b_zyw=T.get(k))
    # surowce: zamknięcie wobec ceny bieżącej z innego rynku
    R = f('surowce-247').get('rows') or {}
    for id, k, z, t, pl, en in (('zloto', 'gold', 'zloto', 12, 'złoto', 'gold'), ('srebro', 'silver', 'srebro', 22, 'srebro', 'silver'), ('brent', 'brent_fut', 'brent', 22, 'ropa Brent', 'Brent crude'),
                                ('wti', 'wti', 'wti', 22, 'ropa WTI', 'WTI crude'), ('gaz', 'hh', 'gaz', 50, 'gaz ziemny w USA', 'US natural gas')):
        s(f'su/{id}', 'surowce', ('ceny', k, 'd'), {}, pl, en, tol=t, b_zyw=liczba(wez(R, (z, 'px'))))
    # v622: metale — średnia miesiąca z dwóch miejsc (13 miesięcy: różnica do 0,7%)
    for m, k, pl, en in METALE:
        s(f'me/{m}', 'surowce', ('mies', 's', k, 'd'), seria(wez(f('metale'), ('lme', 'm', m, 'mies'))), f'{pl} (średnia miesiąca)', f'{en} (monthly average)', tol=2)
    # v622: prąd w Polsce (zł/MWh) — dwa odczyty rynku dnia następnego (60 dni: różnica do 52 zł); w złotych, bo cena bywa bliska zeru
    s('prad/PL', 'polska', ('energia', 'prad', 'd'), seria(wez(f('prad'), ('pl', 'hist'))), 'prąd w Polsce', 'power price in Poland', pp=110)
    # v622: kursy, którymi liczymy pieniądz na świecie (średnia miesiąca) — z drugiego banku centralnego (15 miesięcy: różnica do 0,24%); błąd = wraca cały poprzedni plik
    pf, ku = f('pieniadz'), f('kursy')
    za_eur = {c: seria(wez(ku, ('m', c))) for c in ('USD', 'JPY', 'GBP')}
    for c in ('EUR', 'JPY', 'GBP'):
        m = wez(pf, ('fx', c, -1, 0))
        usd, kr = za_eur['USD'].get(m), 1 if c == 'EUR' else za_eur[c].get(m)
        P.append({'r': 'k', 'id': f'm2/{c}', 'f': 'pieniadz', 'p': ('fx', c, -1, 1), 'b': usd / kr if usd and kr else None, 'tol': 3, 'caly': (), 'd': m,
                  'pl': f'kurs {c}/USD w karcie M2', 'en': f'{c}/USD rate in the M2 card'})
    # kapitalizacje: rynek krypto = kapitalizacja BTC z drugiego miejsca / udział BTC; stablecoiny z dwóch miejsc (zwykle 6% różnicy zakresu)
    cc, mk = f('cmc'), seria(wez(f('krypto'), ('mk', 'rows')))
    dom = liczba(cc.get('btc_dom'))
    P.append({'r': 'k', 'id': 'kap/krypto', 'f': 'cmc', 'p': ('total_mcap',), 'b': mk['BTC'] / dom * 100 if dom and mk.get('BTC') else None, 'tol': 8, 'caly': (), 'd': str(cc.get('asof') or '')[:10],
              'pl': 'kapitalizacja rynku krypto', 'en': 'crypto market cap'})
    P.append({'r': 'k', 'id': 'kap/stable', 'f': 'krypto', 'p': ('stabh', 'cur'), 'b': liczba(cc.get('stable_mcap')), 'tol': 20, 'caly': ('stabh',), 'd': wez(f('krypto'), ('stabh', 'asof')),
              'pl': 'podaż stablecoinów', 'en': 'stablecoin supply'})
    return P


def _cpi_pl(c):
    """Indeks cen (miesięczny od 'od') → {miesiąc: zmiana rok do roku w %}."""
    v, od = (c.get('v'), c.get('od')) if isinstance(c, dict) else (None, None)
    if not isinstance(v, list) or not isinstance(od, str) or len(od) != 7:
        return {}
    m0 = int(od[:4]) * 12 + int(od[5:]) - 1
    return {f'{(m0 + i) // 12}-{(m0 + i) % 12 + 1:02d}': (v[i] / v[i - 12] - 1) * 100 for i in range(max(12, len(v) - 14), len(v)) if liczba(v[i]) and liczba(v[i - 12])}


def rozne(p, a, b):
    return abs(a - b) > p['pp'] if p.get('pp') is not None else (not b or abs(a / b - 1) * 100 > p['tol'])


def _zmiana(S, D, d):
    """Zmiana (%) serii między dniem KROK wspólnych sesji wcześniej a dniem d."""
    i = D.index(d)
    return (S[d] / S[D[i - KROK]] - 1) * 100 if i >= KROK and S[D[i - KROK]] else None


def ocen_serie(p, A, dzis):
    """→ (porównano?, None | (dzień sporu, a, b, 'glowna' | 'druga' | 'wstrz')) dla najstarszego spornego dnia z ostatnich OKNO wspólnych."""
    if len(A) < 3:
        return False, None
    ost = max(A)
    if p['r'] == 'z':
        D = sorted(set(A) & set(p['b']))
        por = False
        for d in D[-OKNO:]:
            if _dni(d, ost) is None or _dni(d, ost) > OKNO_DNI:
                continue
            za, zb = _zmiana(A, D, d), _zmiana(p['b'], D, d)
            if za is None or zb is None:
                continue
            por = True
            if abs(za - zb) > p['tol5']:   # fundusz z podziałem jednostek skacze sam — wtedy zostaje indeks
                return True, (d, A[d], None, 'wstrz' if abs(za) > abs(zb) else 'glowna')
        j = _bez_pary(p, A, A, D, p['tol5'], dzis)
        return (por or j[0]), j[1]
    B = dict(p['b'])
    if p.get('b_zyw') is not None and 0 <= (_dni(ost, dzis) if _dni(ost, dzis) is not None else -1) <= ZYWE_DNI:
        B[ost] = p['b_zyw']
    D = [d for d in sorted(set(A) & set(B)) if (_dni(d, ost) or 0) <= max(OKNO_DNI, 62 if len(ost) == 7 else 0)][-OKNO:]
    for d in D:
        if not rozne(p, A[d], B[d]):
            continue
        return True, (d, A[d], B[d], _trzeci(p, A, B[d], d, dzis))
    j = _bez_pary(p, A, B, D, None, dzis) if p.get('pp') is None or p['pp'] < 1 else (False, None)
    return (bool(D) or j[0]), j[1]


def _bez_pary(p, A, B, D, tol, dzis):
    """Dni nowsze niż ostatni wspólny: drugie źródło jeszcze ich nie ma, więc sprawdzamy tylko, czy liczba nie skoczyła nienaturalnie."""
    if not D or len(D[-1]) != 10 or not B[D[-1]] or (_dni(D[-1], max(A)) or 0) > OKNO_DNI:
        return False, None
    for i, d in enumerate(sorted(x for x in A if x > D[-1]), 1):
        m = i ** 0.5   # im dłuższa przerwa, tym większy ruch jest zwyczajny
        if (abs(A[d] - B[D[-1]]) > m * max(SKOK_PP, p['pp'])) if p.get('pp') is not None else (abs(A[d] / B[D[-1]] - 1) * 100 > m * max(SKOK, tol or p['tol'])):
            if p.get('zyw') and 0 <= (_dni(d, dzis) or 0) <= ZYWE_DNI and abs(A[d] / p['zyw'] - 1) * 100 <= p['tolz']:
                continue   # skok potwierdza cena bieżąca z innego miejsca
            return True, (d, A[d], None, 'wstrz')
    return False, None


def _trzeci(p, A, b, d, dzis):
    """Trzeci odczyt: cena bieżąca ('zyw') albo zmiana funduszu na ten sam rynek ('t', 'tol5'). Potwierdza dokładnie jedną liczbę → ona wygrywa."""
    ok = None
    if p.get('zyw') and 0 <= (_dni(d, dzis) or 0) <= ZYWE_DNI:
        ok = [abs(x / p['zyw'] - 1) * 100 <= p['tolz'] for x in (A[d], b)]
    elif p.get('t'):
        D = sorted(set(A) & set(p['t']))
        zt = _zmiana(p['t'], D, d) if d in D else None
        if zt is not None:
            o = A[D[D.index(d) - KROK]]
            ok = [abs((x / o - 1) * 100 - zt) <= p['tol5'] for x in (A[d], b)]
    if p.get('urz') and ok in (None, [True, True]):
        return 'druga'
    return 'glowna' if ok == [True, False] else 'druga' if ok == [False, True] else 'wstrz'


def ocen_liczbe(p, a):
    if a is None or p['b'] is None or (p.get('tol') and not p['b']):
        return False, None
    if not rozne(p, a, p['b']):
        return True, None
    w = 'wstrz'
    if p.get('odn'):
        ok = [abs(x / p['odn'] - 1) * 100 <= p['tol1'] for x in (a, p['b'])]
        w = 'glowna' if ok == [True, False] else 'druga' if ok == [False, True] else 'wstrz'
    return True, (p.get('d'), a, p['b'], w)


def _wstaw(o, sc, v):
    wez(o, sc[:-1])[sc[-1]] = v


def _popraw(p, o, stary, spor, w):
    """Zmienia plik `o` w miejscu. True = zmieniono; False = nie ma czym zastąpić (zostaje liczba źródła głównego)."""
    d, a, b, _ = spor
    if p['r'] == 'k':
        if w == 'druga':
            _wstaw(o, p['p'], b)
            return True
        if 'caly' in p:   # liczba należy do większej całości — wraca cała poprzednia część
            c = wez(stary, p['caly'])
            if not isinstance(c, dict) or liczba(wez(stary, p['p'])) is None or rozne(p, wez(stary, p['p']), b):
                return False
            if p['caly']:
                _wstaw(o, p['caly'], c)
            else:
                o.clear(); o.update(c)
            return True
        v = liczba(wez(stary, p['p'])) or p.get('odn')
        if v is None:
            return False
        _wstaw(o, p['p'], v)
        return True
    L = wez(o, p['p'])
    i = next((n for n, r in enumerate(L) if r[0] == d), None)
    if i is None:
        return False
    if w == 'druga':
        L[i] = [d, b] + list(L[i][2:])
    elif i < 2 or len(L) - i > OKNO + 2:
        return False
    else:
        del L[i:]
    r = wez(o, p['p'][:-1])   # pola ostatniego odczytu obok serii (inflacja: m, v; serie: asof)
    if isinstance(r, dict):
        if r.get('m') and 'v' in r:
            r['m'], r['v'] = L[-1][0], L[-1][1]
        if r.get('asof'):
            r['asof'] = L[-1][0]
    return True


def sprawdz(czyt, stary, pam, teraz):
    """czyt(nazwa) → plik tego przebiegu (zmieniany w miejscu), stary(nazwa) → plik poprzedniego przebiegu, pam — pamięć sporów, teraz — chwila (UTC).
    → {'zm': [pliki zmienione], 'n': liczb porównanych, 'pam': nowa pamięć}. Wpis pamięci: {'d': dzień, 'od': chwila, 'w': wynik, 'a', 'b', 'pl', 'en'}."""
    dzis, pam, nowa, zm, n = teraz.date().isoformat(), pam if isinstance(pam, dict) else {}, {}, [], 0
    for p in pary(czyt, dzis):
        o = czyt(p['f'])
        if not isinstance(o, dict):
            continue
        x = wez(o, p['p'])
        por, spor = ocen_liczbe(p, liczba(x)) if p['r'] == 'k' else ocen_serie(p, seria(x), dzis)
        n += por
        st = pam.get(p['id']) if isinstance(pam.get(p['id']), dict) else None
        wiek = None
        if st:
            try:
                wiek = (teraz - datetime.datetime.fromisoformat(st['od'])).total_seconds() / 86400
            except Exception:  # noqa — zły wpis = brak wpisu
                st = None
        if not spor:
            if st and st.get('w') == 'wstrz' and p['r'] != 'k' and wiek <= PAMIEC_D and max(seria(x) or {'': 0}) < str(st.get('d')):
                nowa[p['id']] = st   # sporny dzień nadal nie wrócił
            continue
        od = st['od'] if st and wiek is not None and wiek >= 0 else teraz.isoformat(timespec='seconds')
        w = spor[3]
        if w != 'glowna' and st and wiek is not None and wiek > TRZYMA_D:
            w = 'przyj'
        if w in ('druga', 'wstrz') and not _popraw(p, o, stary(p['f']), spor, w):
            w = 'przyj'
        elif w in ('druga', 'wstrz') and p['f'] not in zm:
            zm.append(p['f'])
        nowa[p['id']] = {'d': spor[0], 'od': od, 'w': w, 'a': spor[1], 'b': spor[2], 'pl': p['pl'], 'en': p['en']}
    return {'zm': zm, 'n': n, 'pam': nowa}

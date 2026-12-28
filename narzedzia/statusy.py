#!/usr/bin/env python3
"""v523 (etap P0): wspólny zestaw statusów danych liczony z RYTMU PUBLIKACJI każdej części (nie z samego czasu pobrania).
Statusy i kryteria (okno = prog z RYTMY; to te same progi, które kontrola dzienna sprawdziła wstecz na 427 raportach, v115/v225):
  UNAVAILABLE  brak danych (plik albo data danych nieczytelna / nie ma)
  INVALID      dane odrzucone przez sprawdzenie: dzień danych z przyszłości (o ponad 1 dzień wobec chwili sprawdzenia)
  STALE        wiek danych > 2 okna (bez względu na to, czy ostatnie pobranie się udało)
  CACHED       ostatnie pobranie nie udało się (meta.json: ok = False), pokazujemy ostatnią dobrą wartość; wiek <= 2 okna
  LIVE         część o rytmie <= 15 min (live_min) i wiek danych <= live_min
  CURRENT      wiek <= okno: najnowsza oczekiwana publikacja jest
  DELAYED      okno < wiek <= 2 okna: publikacja spóźniona, ale mniej niż 2 cykle
Rytm kategorii (kat): 'h' godziny (wiek od znacznika czasu), 'd' dzienne (godziny robocze — dane dzienne nie starzeją się przez weekend), 'w' tygodniowe,
'm' miesięczne (wiek od końca dnia / miesiąca danych — okno obejmuje zwykłe opóźnienie publikacji źródła). Python 3.12, biblioteka standardowa."""
import datetime as dt

STATUSY = ('LIVE', 'CURRENT', 'DELAYED', 'CACHED', 'STALE', 'UNAVAILABLE', 'INVALID')
LIVE_MAX_MIN = 15   # LIVE tylko dla danych odświeżanych co <= 15 minut

# id, plik, seria (tylko fred: kod serii z pola series), kat, okno (min), klucze ok w meta.json (część nieudana = którykolwiek False), live_min
RYTMY = (
    ('rynki', 'rynki', None, 'h', 180, ('rynki_fx', 'rynki_ust'), None),
    ('wieloryby', 'wieloryby', None, 'h', 180, ('wieloryby',), None),
    ('dzwignia', 'dzwignia', None, 'h', 180, ('dzwignia',), None),
    ('premie', 'premie', None, 'h', 180, ('premie_cb', 'premie_bn', 'premie_up'), LIVE_MAX_MIN),
    ('tga', 'instytucje', None, 'd', 48 * 60, ('tga', 'instytucje'), None),
    ('etf', 'etf', None, 'd', 36 * 60, ('sosovalue',), None),
    ('fred_d', 'fred', 'RRPONTSYD', 'd', 36 * 60, ('fred',), None),
    ('energia_d', 'energia', None, 'w', 9 * 24 * 60, ('eia',), None),
    ('cftc', 'cftc', None, 'w', 13 * 24 * 60, ('cftc',), None),
    ('fred_w', 'fred', 'WALCL', 'w', 9 * 24 * 60, ('fred',), None),
    ('tic', 'tic', None, 'm', (45 + 40) * 24 * 60, ('tic',), None),
    ('oecd', 'oecd', None, 'm', 45 * 24 * 60, ('oecd',), None),
    ('bls', 'usa-makro', None, 'm', 45 * 24 * 60, ('bls',), None),
)


# ---- v526: dalsze części (pliki z własną datą danych; progi = stałe kontroli dziennej, sprawdzane testem) ------------------------------------------------------
def _g(j, *ks):
    """Wartość pod ścieżką kluczy albo None (brak / zły kształt)."""
    for k in ks:
        if not isinstance(j, dict):
            return None
        j = j.get(k)
    return j


def _ostatnia(e):
    """Data ostatniego punktu szeregu e = {'d': [[data, liczba], ...]} (punkty bez liczby pomijane) albo None."""
    d = e.get('d') if isinstance(e, dict) else None
    r = [x for x in d if isinstance(x, list) and len(x) == 2 and isinstance(x[1], (int, float)) and not isinstance(x[1], bool)] if isinstance(d, list) else []
    return r[-1][0] if r else None


def _tekst(v, rodzaj):
    return (v, rodzaj) if isinstance(v, str) and v else None


def _sciezka(*ks, rodzaj='day'):
    """Wyciąg daty z pliku: tekst pod ścieżką kluczy."""
    return lambda j: _tekst(_g(j, *ks), rodzaj)


def _ceny_ropa(j):   # najnowszy z dwóch szeregów (Brent, WTI) — jak kontrola
    ds = [x for x in (_ostatnia(_g(j, 'ceny', 'brent')), _ostatnia(_g(j, 'ceny', 'wti'))) if x]
    return _tekst(max(ds), 'day') if ds else None


def _seria(*ks):
    return lambda j: _tekst(_ostatnia(_g(j, *ks)), 'day')


def _pozycje_raport(j):   # najstarsza z trzech części tego samego raportu (zalegająca część widać) — jak kontrola
    a = []
    for sub in ('cftc', 'cit', 'tff'):
        v = [e['asof'] for e in (_g(j, 'pozycje', sub) or {}).values() if isinstance(e, dict) and isinstance(e.get('asof'), str)] if isinstance(_g(j, 'pozycje', sub), dict) else []
        if v:
            a.append(max(v))
    return _tekst(min(a), 'day') if a else None


def _dolar(j):   # najnowsza z części Argentyny, Wenezueli i Boliwii — jak kontrola
    pa = _g(j, 'part_at')
    v = max((pa[k] for k in ('ar', 've', 'bo') if isinstance(pa.get(k), str)), default=None) if isinstance(pa, dict) else None
    return _tekst(v, 'ts')


_DZ = 24 * 60
# id, plik, wyciąg daty (plik → (tekst, rodzaj) | None), kat, okno (min), klucze ok w meta.json, live_min — ten sam kształt co RYTMY
RYTMY2 = (
    ('su_ceny', 'surowce', _ceny_ropa, 'd', 36 * 60, ('surowce_ceny',), None),
    ('su_zloto', 'surowce', _seria('ceny', 'gold'), 'd', 36 * 60, ('surowce_ceny',), None),
    ('su_zapasy', 'surowce', _seria('zapasy', 'us_crude'), 'w', 13 * _DZ, ('surowce_zapasy',), None),
    ('su_mies', 'surowce', _sciezka('mies', 'asof', rodzaj='month'), 'm', 45 * _DZ, ('surowce_mies',), None),
    ('su_pozycje', 'surowce', _pozycje_raport, 'w', 13 * _DZ, ('surowce_pozycje',), None),
    ('su_fundusze', 'surowce', _sciezka('fundusze', 'f', 'GLD', 'asof'), 'd', 36 * 60, ('surowce_fundusze',), None),
    ('sz_cies', 'szlaki', _sciezka('cies', 'asof'), 'w', 10 * _DZ, ('szlaki_cies',), None),
    ('sz_presja', 'szlaki', _sciezka('presja', 'asof', rodzaj='month'), 'm', 45 * _DZ, ('szlaki_presja',), None),
    ('sz_bcpi', 'szlaki', _sciezka('bcpi', 'asof'), 'w', 16 * _DZ, ('szlaki_bcpi',), None),
    ('porty_sw', 'porty', _sciezka('sw', 'asof'), 'w', 18 * _DZ, ('porty_sw',), None),
    ('porty_pt', 'porty', _sciezka('pt', 'asof'), 'w', 18 * _DZ, ('porty_pt',), None),
    ('lng_pl', 'lng', _sciezka('dz', 'pl', 'asof'), 'w', 3 * _DZ, ('lng_dz',), None),
    ('lng_ue', 'lng', _sciezka('dz', 'ue', 'asof'), 'w', 5 * _DZ, ('lng_dz',), None),
    ('lng_skad_ue', 'lng', _sciezka('skad', 'ue', 'm', rodzaj='month'), 'm', 120 * _DZ, ('lng_skad',), None),
    ('lng_skad_pl', 'lng', _sciezka('skad', 'pl', 'm', rodzaj='month'), 'm', 90 * _DZ, ('lng_skad',), None),
    ('lng_zap_ue', 'lng', _sciezka('zapasy', 'k', 'EU27_2020', 'm', rodzaj='month'), 'm', 120 * _DZ, ('lng_zapasy',), None),
    ('lng_zap_pl', 'lng', _sciezka('zapasy', 'k', 'PL', 'm', rodzaj='month'), 'm', 90 * _DZ, ('lng_zapasy',), None),
    ('gieldy_cex', 'gieldy', _sciezka('cex', 'src_at', rodzaj='ts'), 'k', 240, ('gieldy',), None),
    ('gieldy_dex', 'dex', _sciezka('dex', 'day'), 'k', 3600, ('dex',), None),
    ('gieldy_oi', 'dex', _sciezka('oi', 'src_at', rodzaj='ts'), 'k', 240, ('dex_oi',), None),
    ('sr_ropa', 'surowce-raporty', _sciezka('ropa', 'wyd'), 'w', 38 * _DZ, ('surowce_raporty_ropa',), None),
    ('sr_zboza', 'surowce-raporty', _sciezka('zboza', 'wyd'), 'w', 40 * _DZ, ('surowce_raporty_zboza',), None),
    ('sr_uran', 'surowce-raporty', _sciezka('uran', 'asof'), 'w', 45 * _DZ, ('surowce_raporty_uran',), None),
    ('zd_goi', 'zboza-dzien', _sciezka('goi', 'asof'), 'd', 96 * 60, ('zboza_dzien_goi',), None),
    ('zd_fracht', 'zboza-dzien', _sciezka('fracht', 'asof'), 'w', 14 * _DZ, ('zboza_dzien_fracht',), None),
    ('zd_fao', 'zboza-dzien', _sciezka('fao', 'asof', rodzaj='month'), 'm', 45 * _DZ, ('zboza_dzien_fao',), None),
    ('zd_ue', 'zboza-dzien', _sciezka('ue', 'asof'), 'w', 14 * _DZ, ('zboza_dzien_ue',), None),
    ('zd_nawozy', 'zboza-dzien', _sciezka('nawozy', 'asof', rodzaj='month'), 'm', 50 * _DZ, ('zboza_dzien_nawozy',), None),
    ('mt_lme', 'metale', _sciezka('lme', 'asof'), 'k', 6 * _DZ, ('metale_lme',), None),
    ('mt_sh', 'metale', _sciezka('sh', 'asof'), 'k', 12 * _DZ, ('metale_sh',), None),
    ('mt_shd', 'metale', _sciezka('shd', 'asof'), 'k', 12 * _DZ, ('metale_shd',), None),
    ('mt_shw', 'metale', _sciezka('shw', 'asof'), 'k', 15 * _DZ, ('metale_shw',), None),
    ('mt_cu', 'metale', _sciezka('cu', 'asof'), 'k', 14 * _DZ, ('metale_cu',), None),
    ('kr_us', 'krzywe', _sciezka('c', 'us', 'asof'), 'd', 72 * 60, ('krzywe_us',), None),
    ('kr_de', 'krzywe', _sciezka('c', 'de', 'asof'), 'd', 96 * 60, ('krzywe_de',), None),
    ('kr_jp', 'krzywe', _sciezka('c', 'jp', 'asof'), 'd', 144 * 60, ('krzywe_jp',), None),
    ('kr_ea', 'krzywe', _sciezka('c', 'ea', 'asof'), 'd', 96 * 60, ('krzywe_ea',), None),
    ('kr_ca', 'krzywe', _sciezka('c', 'ca', 'asof'), 'd', 96 * 60, ('krzywe_ca',), None),
    ('fed', 'fed', _sciezka('part_at', 'ks', rodzaj='ts'), 'h', 90, ('fed',), None),
    ('dolar', 'dolar', _dolar, 'h', 180, ('dolar',), None),
)
# v535: historia faz Cyklu rynku (data/cykl.json) — dzień ostatniej sesji z fazą; rytm dzienny jak ETF (okno 48 h roboczych); część bez własnego klucza ok (awaria = uwaga w meta, status z wieku)
RYTMY3 = (
    ('cykl', 'cykl', _sciezka('day'), 'd', 48 * 60, (), None),
)

def godziny_robocze(od, do):
    """Godziny między od i do (UTC) bez sobót i niedziel — dane dzienne nie starzeją się przez weekend."""
    if do <= od:
        return 0.0
    h, t = 0.0, od
    while t < do:
        nxt = min(do, (t + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))
        if t.weekday() < 5:
            h += (nxt - t).total_seconds() / 3600
        t = nxt
    return h


def data_danych(name, j):
    """Data/czas danych z pliku wg jego kształtu → (tekst daty, rodzaj: 'ts' | 'day' | 'month') albo None."""
    try:
        if name in ('rynki', 'dzwignia'):
            pa = j.get('part_at') or {}
            if name == 'dzwignia':   # v126: część `cz` (źródło zbiorcze, dobierana co przebieg) nie świadczy o świeżości odczytów bezpośrednich
                pa = {k: x for k, x in pa.items() if k != 'cz'}
            v = max((x for x in pa.values() if isinstance(x, str)), default=None)
            return (v, 'ts') if v else None
        if name == 'premie':   # v128: najnowsza minuta odczytu na żywo (koniec okna) spośród bloków now.*
            N = j.get('now') or {}
            v = max((B['win'][1] for B in N.values() if isinstance(B, dict) and isinstance(B.get('win'), list) and len(B['win']) == 2
                     and isinstance(B['win'][1], str)), default=None)
            return (v, 'ts') if v else None
        if name == 'wieloryby':
            v = (j.get('part_at') or {}).get('salda') or j.get('at')
            return (v, 'ts') if isinstance(v, str) else None
        if name == 'instytucje':
            return (j['tga']['asof'], 'day')
        if name == 'etf':
            return (j['asof'], 'day')
        if name == 'energia':
            d = j['s']['wti']['d']; return (d[-1][0], 'day')
        if name == 'cftc':
            return (j['asof'], 'day')
        if name == 'tic':
            return (j['asof'], 'month')
        if name == 'oecd':
            last = None
            for part in ('cli', 'irlt', 'share'):
                for rows in (j.get(part) or {}).values():
                    if rows and isinstance(rows[-1], list):
                        last = max(last or '', str(rows[-1][0]))
            return (last, 'month') if last else None
        if name == 'usa-makro':
            d = j['s']['cpi']['d']; return (d[-1][0], 'month')
    except Exception:
        return None
    return None


def wiek_danych(txt, kind, kat, now=None):
    """Wiek danych w minutach dla kategorii progu: 'ts' → od znacznika czasu; 'day' → od końca dnia danych; 'month' → od końca
    miesiąca danych; kategoria 'd' liczy godziny robocze (bez sobót i niedziel). None = nie da się policzyć."""
    now = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    try:
        if kind == 'ts':
            t = dt.datetime.fromisoformat(str(txt).replace('Z', '+00:00'))
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            return max(0, int((now - t).total_seconds() // 60))
        if kind == 'day':
            d = dt.datetime.fromisoformat(str(txt)[:10]).replace(tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
        else:   # month 'YYYY-MM' → pierwszy dzień następnego miesiąca
            y, m = int(str(txt)[:4]), int(str(txt)[5:7])
            d = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=dt.timezone.utc)
        if kat == 'd':
            return int(godziny_robocze(d, now) * 60)
        return max(0, int((now - d).total_seconds() // 60))
    except Exception:
        return None


def data_rytmu(r, files):
    """Data danych części r (wiersz RYTMY) z wczytanych plików: (tekst, rodzaj) albo None."""
    j = files.get(r[1])
    if not isinstance(j, dict):
        return None
    if callable(r[2]):   # v526: wyciąg daty własny części (RYTMY2)
        try:
            return r[2](j)
        except Exception:
            return None
    if r[2]:
        try:
            return j['series'][r[2]]['asof'], 'day'
        except Exception:
            return None
    return data_danych(r[1], j)


def _z_przyszlosci(txt, kind, now):
    """Dzień (miesiąc) danych leży po dniu bieżącym o więcej niż 1 dzień (miesiąc: po bieżącym) = dane z przyszłości."""
    try:
        if kind == 'ts':
            t = dt.datetime.fromisoformat(str(txt).replace('Z', '+00:00'))
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            return t > now + dt.timedelta(days=1)
        if kind == 'day':
            return dt.date.fromisoformat(str(txt)[:10]) > now.date() + dt.timedelta(days=1)
        return (int(str(txt)[:4]), int(str(txt)[5:7])) > (now.year, now.month)
    except Exception:
        return False


def status_danych(wiek, okno, nieudane=False, niepoprawne=False, live_min=None):
    """Jeden status z wieku danych (min; None = brak), okna rytmu (min), znacznika nieudanego ostatniego pobrania i oceny poprawności."""
    if niepoprawne:
        return 'INVALID'
    if wiek is None:
        return 'UNAVAILABLE'
    if wiek > 2 * okno:
        return 'STALE'
    if nieudane:
        return 'CACHED'
    if live_min is not None and wiek <= live_min:
        return 'LIVE'
    return 'CURRENT' if wiek <= okno else 'DELAYED'


def us_wolne(d, gielda=False):
    """v828: czy dzień roboczy d jest w USA wolny — święta banku centralnego (Fed i Skarb) albo (gielda=True) dni bez sesji w Nowym Jorku. Liczone z reguł, bez listy do dopisywania co rok."""
    nty = lambda m, dz, n: next(x for x in (dt.date(d.year, m, 1 + 7 * (n - 1) + i) for i in range(7)) if x.weekday() == dz)   # noqa: E731 — n-ty dzień tygodnia miesiąca
    if d in (nty(1, 0, 3), nty(2, 0, 3), nty(9, 0, 1), nty(11, 3, 4)) or (d.month == 5 and d.weekday() == 0 and d.day > 24):
        return True
    for m, dz in ((1, 1), (6, 19), (7, 4), (12, 25)) + (() if gielda else ((11, 11),)):
        for r in (d.year, d.year + 1):   # niedziela → poniedziałek po; sobota → piątek przed tylko na giełdzie (bez Nowego Roku)
            s = dt.date(r, m, dz)
            if d == s + dt.timedelta(days={5: -1 if gielda and m > 1 else 0, 6: 1}.get(s.weekday(), 0)):
                return True
    if not gielda:
        return d == nty(10, 0, 2)
    a, b, c = d.year % 19, d.year // 100, d.year % 100   # Wielki Piątek: giełda zamknięta, urzędy pracują
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    q = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * q) // 451
    return d == dt.date(d.year, (h + q - 7 * m + 114) // 31, (h + q - 7 * m + 114) % 31 + 1) - dt.timedelta(days=2)


US_KROKI = {'tga': (2, False), 'fred_d': (1, False), 'etf': (1, True)}   # ile dni pracy mija do następnej publikacji (gotówka Skarbu: następnego dnia pracy wieczorem); czy liczy się kalendarz giełdy


def okno_swieta(idr, okno, txt):
    """v786: tygodniowy bilans Fed (środa) ukazuje się w czwartek, a po święcie w piątek (wiek do 8,9 doby). W tygodniu Bożego Narodzenia dopiero w poniedziałek (29.12.2014,
    28.12.2020, 29.12.2025; 1591 dat wydań od 1996 r.) — okno dłuższe o 3 doby tylko dla środy 16–18 grudnia.
    v828: dane dzienne z USA — doba więcej za każde święto przed spodziewaną publikacją (gotówka Skarbu, 1172 dni od IV 2022: 98 fałszywych opóźnień → 0)."""
    if idr in US_KROKI:
        try:
            d, (kroki, gielda) = dt.date.fromisoformat(str(txt)[:10]), US_KROKI[idr]
        except ValueError:
            return okno
        while kroki:
            d += dt.timedelta(days=1)
            if d.weekday() < 5:
                if us_wolne(d, gielda):
                    okno += _DZ
                else:
                    kroki -= 1
        return okno
    return okno + 3 * _DZ if idr == 'fred_w' and str(txt)[5:10] in ('12-16', '12-17', '12-18') else okno


def status_rytmu(r, files, ok, now):
    """Wiersz RYTMY → {'s': status, 'w': wiek w min albo None, 'd': data danych albo None}; ok = META['ok'] tego przebiegu."""
    dd = data_rytmu(r, files)
    if not dd:
        return {'s': status_danych(None, r[4]), 'w': None, 'd': None}
    txt, kind = dd
    w = wiek_danych(txt, kind, r[3], now)
    nieudane = any((ok or {}).get(k) is False for k in r[5])
    return {'s': status_danych(w, okno_swieta(r[0], r[4], txt), nieudane, _z_przyszlosci(txt, kind, now), r[6]), 'w': w, 'd': str(txt)[:25]}


def statusy_meta(files, ok, now, zapas=None):
    """Pole `statusy` meta.json: {id: {'s', 'w', 'd'}} dla każdego wiersza RYTMY i RYTMY2 (id neutralne, bez nazw dostawców). zapas(nazwa) → plik z pamięci
    przebiegu dla pliku, którego ten przebieg nie zapisał (v526; brak = UNAVAILABLE, nie fałszywy alarm o nieaktualności)."""
    out = {}
    for r in RYTMY + RYTMY2 + RYTMY3:
        f = files
        if zapas is not None and not isinstance(files.get(r[1]), dict):
            try:
                z = zapas(r[1])
            except Exception:
                z = None
            if isinstance(z, dict):
                f = dict(files); f[r[1]] = z
        out[r[0]] = status_rytmu(r, f, ok, now)
    return out

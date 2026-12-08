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


def status_rytmu(r, files, ok, now):
    """Wiersz RYTMY → {'s': status, 'w': wiek w min albo None, 'd': data danych albo None}; ok = META['ok'] tego przebiegu."""
    dd = data_rytmu(r, files)
    if not dd:
        return {'s': status_danych(None, r[4]), 'w': None, 'd': None}
    txt, kind = dd
    w = wiek_danych(txt, kind, r[3], now)
    nieudane = any((ok or {}).get(k) is False for k in r[5])
    return {'s': status_danych(w, r[4], nieudane, _z_przyszlosci(txt, kind, now), r[6]), 'w': w, 'd': str(txt)[:25]}


def statusy_meta(files, ok, now):
    """Pole `statusy` meta.json: {id: {'s', 'w', 'd'}} dla każdego wiersza RYTMY (id neutralne, bez nazw dostawców)."""
    return {r[0]: status_rytmu(r, files, ok, now) for r in RYTMY}

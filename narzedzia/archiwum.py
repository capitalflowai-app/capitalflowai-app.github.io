#!/usr/bin/env python3
"""Własne archiwum danych CapitalFlowAI (v113, część B zadania z 26.09.2026) — raz dziennie ok. 00:20 UTC z GitHub Actions.

Repozytorium jest publiczne, więc w archiwum są tylko (1) nasze własne wyliczenia z danych publicznych i (2) dane z domeny publicznej
albo otwartych licencji: łańcuch Ethereum (odczyt własny), FRED (serie Rady Gubernatorów Fed), U.S. Treasury (TIC, rentowności),
CFTC, Deutsche Bundesbank, a od v408 trzy pliki historii pochodnych krypto z publicznych archiwów plików (licencje i opis niżej). Żadnych danych z API osobistych ani od dostawców z własnymi warunkami (CoinGecko, SoSoValue, CoinPaprika,
Coin Metrics, Finnhub, Twelve Data, CoinMarketCap, giełdy z ich API (poza trzema plikami historii pochodnych), Tiingo, Massive, EODHD, FMP, Alpha Vantage, Etherscan, CryptoPanic).

Pliki CSV (UTF-8, przecinek, kropka dziesiętna, nagłówek po angielsku bez polskich znaków) w katalogu `archiwum/`:
  wieloryby.csv        dzień × giełda × aktywo — salda ogłoszonych portfeli giełd (z data/wieloryby.json, wyliczenie własne v105–v112)
  stablecoiny-eth.csv  dzień × token — własny odczyt totalSupply() USDT i USDC w sieci Ethereum (tylko ta sieć)
  plynnosc.csv         dzień — FRED WALCL, WDTGAL (TGA, stan na środę; do v293 WTREGEN — średnia tygodnia), RRPONTSYD; net = WALCL − TGA − RRP;
                       serie tygodniowe przenoszone do przodu (kolumna method; seria.json: pole obs = dzień obserwacji ostatniego punktu);
                       v296: każdy przebieg pobiera okno od pierwszego wiersza pliku (cały plik jedną miarą i z tymi samymi rewizjami)
  tic.csv              miesiąc × kraj — TIC SLT tabela 1 (zagranica kupuje papiery USA) i tabela 2 (USA kupują papiery zagraniczne), od 2020-01
  cftc-krypto.csv      tydzień × kontrakt × grupa — CFTC COT (TFF, futures-only) BTC i ETH na CME, 2 lata
  rentownosci.csv      dzień — rentowność 10-letnia USA (Skarb USA) i Niemiec (Bundesbank) oraz różnica, 2 lata
  krypto-dziennik.csv  doba × moneta — dziennik kart sygnałów dziennych krypto (v125; obliczenie własne zbieracza: karta tak, jak była
                       na stronie przed oknem pomiaru, i wynik okna 06:00 → 06:00 UTC); zbieracz odtwarza z niej zgubiony dziennik
  swiat-dziennik.csv   sesja × fundusz — dziennik kart sygnałów dziennych świata (v127; obliczenie własne zbieracza: karta tak, jak była
                       na stronie o 9:00 w Nowym Jorku, i wynik sesji od otwarcia do zamknięcia); zbieracz odtwarza z niej zgubiony dziennik
  swiat-dziennik-pk.csv wersja reguły × linia — zamrożone punkty kontrolne tego dziennika i sumy poprzednich wersji reguły (v127);
                       z nimi odtworzony dziennik zachowuje punkty kontrolne i listę poprzednich wersji
  surowce-dziennik.csv dzień × linia × symbol — dziennik kart reguł „w cieniu” działu SUROWCE (v303; obliczenie własne zbieracza: karta
                       liczona przed granicą 09:00 NY / 05:30 UTC, i wynik); zbieracz odtwarza z niej zgubiony dziennik
  ng-dziennik.csv      dzień × linia × symbol — dziennik kart reguł „w cieniu” nowych grup danych (v373; obliczenie własne zbieracza: karta liczona przed granicą
                       9:00 NY, i wynik); zbieracz odtwarza z niej zgubiony dziennik
  binance-metrics.csv  dzień × kontrakt (BTCUSDT od 2020-09-01, ETHUSDT od 2021-12-01) — podsumowanie doby UTC z dziennych plików metryk kontraktów wieczystych
                       (v408; otwarte pozycje, stosunki kont i pozycji, kupno/sprzedaż po rynku; CC BY-NC-SA 4.0, użycie niekomercyjne); dane wejściowe testów wstecznych
  binance-funding.csv  dzień × kontrakt (od 2020-01) — suma i ostatnie rozliczenie doby ze stawek finansowania (pliki miesięczne, punkty bazowe; ta sama licencja)
  deribit-dvol.csv     dzień × moneta (BTC, ETH od 2021-03) — dzienne świece indeksu zmienności opcji (pełne doby); szczegóły i filtr przyczynowy: narzedzia/backfill_pochodne.py
  global-dzien.csv     dzień — dziennik GLOBAL (v536; obliczenie własne): faza cyklu rynku, statusy danych, ostatnie liczby wejściowe kafli; od v537 na końcu: wiersz rentowności macierzy klas aktywów (M1) i nogi/werdykty zgodności rynków (M2) liczone w Pythonie z danych archiwum; najwyżej 400 ostatnich dni
  fw-dziennik.csv      dzień × linia × symbol — dziennik kart reguł „w cieniu” najnowszych źródeł danych (v413; obliczenie własne zbieracza: karta liczona przed granicą
                       9:00 NY, i wynik); zbieracz odtwarza z niej zgubiony dziennik
  tygodnie.csv         tydzień — „Tydzień w liczbach” (v621; obliczenie własne zbieracza: sumy i zmiany procentowe tygodnia); zbieracz odtwarza z niej brakujące tygodnie
Zasady: operacja idempotentna (jeden wiersz na klucz; ponowne uruchomienie tego samego dnia nadpisuje ten sam dzień); brak danych
danego dnia = brak wiersza, nigdy zero; rewizje (np. FRED) nadpisywane najnowszą wartością i zliczane w `archiwum/indeks.json`.
Każde źródło osobno: awaria jednego nie blokuje pozostałych; kod wyjścia 1 gdy którekolwiek zawiodło (e-mail z GitHuba).
Python 3.12, biblioteka standardowa; parsery wspólne ze zbieraczem (import zbieraj_dane)."""
import csv
import datetime
import io
import json
import os
import sys
import time
import urllib.error
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import zbieraj_dane as zd  # noqa: E402 — parsery, adresy źródeł, maskowanie kluczy
sys.path.insert(0, os.path.join(ROOT, 'narzedzia'))
import backfill_pochodne as bp  # noqa: E402 — v408: historia pochodnych krypto (moduł bez zapytań przy imporcie)

ARCH = os.environ.get('ARCHIWUM_DIR', os.path.join(ROOT, 'archiwum'))
SITE = os.environ.get('SITE_URL', 'https://capitalflowai-app.github.io').rstrip('/')
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
TODAY = NOW.date()
CREDIT = 'Archiwum własne CapitalFlowAI'

# nazwa → plik, kolumny, kolumny klucza (jeden wiersz na klucz), lata wstecz przy pierwszym zasileniu (None = od dziś), źródło bazowe
FILES = {
    'wieloryby': {'file': 'wieloryby.csv', 'cols': ['date', 'exchange', 'asset', 'balance', 'balance_usd', 'inflow_24h', 'outflow_24h', 'net_24h', 'block'],
                  'key': ['date', 'exchange', 'asset'], 'back': None,
                  'src': 'Obliczenia własne z publicznego łańcucha Ethereum (salda ogłoszonych portfeli giełd; przepływy = suma przelewów ≥ 1 mln USD z pełnej doby UTC poprzedzającej datę wiersza)'},
    'stablecoiny-eth': {'file': 'stablecoiny-eth.csv', 'cols': ['date', 'token', 'total_supply'], 'key': ['date', 'token'], 'back': None,
                        'src': 'Odczyt własny totalSupply() USDT i USDC przez publiczny węzeł JSON-RPC — tylko sieć Ethereum'},
    'plynnosc': {'file': 'plynnosc.csv', 'cols': ['date', 'walcl_musd', 'tga_musd', 'rrp_musd', 'net_liquidity_musd', 'method'], 'key': ['date'], 'back': 3,
                 'src': 'Source: Federal Reserve, via FRED (WALCL, WDTGAL, RRPONTSYD); net = WALCL − TGA − RRP, obliczenie własne'},
    'tic': {'file': 'tic.csv', 'cols': ['month', 'country', 'net_flow_musd', 'table'], 'key': ['month', 'country', 'table'], 'back': None,
            'src': 'U.S. Department of the Treasury — Treasury International Capital (TIC), SLT tabele 1 i 2 (domena publiczna)'},
    'cftc-krypto': {'file': 'cftc-krypto.csv', 'cols': ['date', 'contract', 'group', 'long', 'short', 'net'], 'key': ['date', 'contract', 'group'], 'back': 2,
                    'src': 'CFTC — Commitments of Traders, Traders in Financial Futures (futures-only), BTC i ETH na CME (domena publiczna)'},
    'rentownosci': {'file': 'rentownosci.csv', 'cols': ['date', 'ust10y', 'bund10y', 'spread'], 'key': ['date'], 'back': 2,
                    'src': 'U.S. Department of the Treasury (krzywa rentowności, 10 lat) i Deutsche Bundesbank (rentowność 10-letnia, BBSIS)'},
    'krypto-dziennik': {'file': 'krypto-dziennik.csv', 'cols': ['date', 'coin', 'n', 'state', 'votes', 'saved_at', 'y', 'v', 'since'],
                        'key': ['date', 'coin', 'v', 'since'], 'back': None,
                        'src': 'Obliczenia własne CapitalFlowAI: dziennik kart sygnałów dziennych krypto zapisanych tak, jak były na stronie przed oknem pomiaru (n = suma głosów, votes = głosy powodów), y = zmiana ceny w oknie 06:00 → 06:00 UTC w %'},
    'swiat-dziennik': {'file': 'swiat-dziennik.csv', 'cols': ['date', 'sym', 'n', 'state', 'votes', 'saved_at', 'y', 'v', 'since'],
                       'key': ['date', 'sym', 'v', 'since'], 'back': None,
                       'src': 'Obliczenia własne CapitalFlowAI: dziennik kart sygnałów dziennych świata zapisanych tak, jak były na stronie o 9:00 w Nowym Jorku, przed otwarciem sesji (n = suma głosów, votes = głosy powodów), y = zmiana ceny funduszu od otwarcia do zamknięcia sesji w %'},
    'swiat-dziennik-pk': {'file': 'swiat-dziennik-pk.csv',
                          'cols': ['since', 'v', 'line', 'kind', 'c', 'k', 'n', 'days', 'b0', 'h1', 'h2', 'lo', 'hi', 'vd', 'date_c', 'at', 'b0t', 'thr'],
                          'key': ['since', 'v', 'line', 'kind', 'c'], 'back': None,
                          'src': 'Obliczenia własne CapitalFlowAI: zamrożone punkty kontrolne licznika „od wdrożenia” sygnałów dziennych świata (kind cp: po c = 100, 200 i 400 sesjach z sygnałem — k z n, zwykła sesja b0 i b0t, połowy h1 i h2, zakres lo–hi, ocena vd, próg thr) i sumy poprzednich wersji reguły (kind oos: k z n w days sesjach); każda wersja reguły (v, since) osobno'},
    'surowce-dziennik': {'file': 'surowce-dziennik.csv', 'cols': ['date', 'line', 'sym', 'g', 'state', 'z', 'saved_at', 'y', 'dd', 'v', 'reg'],
                         'key': ['date', 'line', 'sym', 'v', 'reg'], 'back': None,
                         'src': 'Obliczenia własne CapitalFlowAI: dziennik kart reguł „w cieniu” działu SUROWCE (rejestracja z góry 08.10.2026) zapisanych przed granicą karty — 9:00 w Nowym Jorku (sesja) albo 05:30 UTC (doba krypto); g = głos, z = odchylenie wejścia, y = wynik w %, dd = dzień danych wejścia'},
    'ng-dziennik': {'file': 'ng-dziennik.csv', 'cols': ['date', 'line', 'sym', 'g', 'state', 'z', 'saved_at', 'y', 'dd', 'v', 'reg'],
                    'key': ['date', 'line', 'sym', 'v', 'reg'], 'back': None,
                    'src': 'Obliczenia własne CapitalFlowAI: dziennik kart reguł „w cieniu” nowych grup danych (rejestracja z góry 14.10.2026: fundusze regionów i sektorów, fundusz Polski, indeksy giełdy w Warszawie, zapasy miedzi, indeks zbóż) zapisanych przed granicą karty — 9:00 w Nowym Jorku; g = głos, z = odchylenie wejścia, y = wynik sesji w %, dd = dzień danych wejścia'},
    'binance-metrics': {'file': 'binance-metrics.csv', 'cols': bp.COLS_METRICS, 'key': ['date', 'sym'], 'back': None,
                        'src': 'Binance Vision (data.binance.vision), licencja CC BY-NC-SA 4.0 („Binance Vision Dataset Terms” v1.0), tylko użycie niekomercyjne: dzienne pliki metryk kontraktów wieczystych USDT (BTCUSDT od 2020-09-01, ETHUSDT od 2021-12-01) sprowadzone do jednego wiersza doby UTC — n = liczba odczytów 5-minutowych, last_t = godzina ostatniego odczytu otwartych pozycji, oi = otwarte pozycje (monety), oi_usd, top_ls i top_pos = stosunek kont i pozycji największych graczy, ls = stosunek kont wszystkich, taker = kupno do sprzedaży po rynku (ostatnia poprawna wartość doby), taker_avg = średnia doby; puste pole = źródło nie ma tej wartości (np. w części 2022 r.), plik doby X powstaje u źródła ok. 07:00 UTC doby X+1 (dane wejściowe do testów wstecznych, bez sygnałów)'},
    'binance-funding': {'file': 'binance-funding.csv', 'cols': bp.COLS_FUNDING, 'key': ['date', 'sym'], 'back': None,
                        'src': 'Binance Vision (data.binance.vision), licencja CC BY-NC-SA 4.0 („Binance Vision Dataset Terms” v1.0), tylko użycie niekomercyjne: miesięczne pliki stawek finansowania kontraktów wieczystych (od 2020-01) sprowadzone do wiersza doby UTC — n = liczba rozliczeń, sum_bp = suma stawek doby w punktach bazowych (stawka × 10 000), last_bp = ostatnie rozliczenie doby; plik miesiąca powstaje po jego końcu (dane wejściowe do testów wstecznych, bez sygnałów)'},
    'deribit-dvol': {'file': 'deribit-dvol.csv', 'cols': bp.COLS_DVOL, 'key': ['date', 'cur'], 'back': None,
                     'src': 'Publiczne dane rynkowe giełdy opcji Deribit (bez klucza): dzienne świece indeksu zmienności opcji BTC i ETH (DVOL, od 2021-03; punkty indeksu: otwarcie, maksimum, minimum, zamknięcie) — tylko pełne doby UTC (dane wejściowe do testów wstecznych, bez sygnałów)'},
    'tygodnie': {'file': 'tygodnie.csv', 'cols': ['week', 'start', 'end', 'final', *zd.TYG_POLA], 'key': ['week'], 'back': None,
                 'src': 'Obliczenia własne CapitalFlowAI: podsumowanie każdego zakończonego tygodnia (poniedziałek–niedziela) — sumy przepływów w mln USD i zmiany cen w %; final = 1, gdy tydzień jest zamknięty i już się nie zmieni'},
    'fw-dziennik': {'file': 'fw-dziennik.csv', 'cols': ['date', 'line', 'sym', 'g', 'state', 'z', 'saved_at', 'y', 'dd', 'v', 'reg'],
                    'key': ['date', 'line', 'sym', 'v', 'reg'], 'back': None,
                    'src': 'Obliczenia własne CapitalFlowAI: dziennik kart reguł „w cieniu” najnowszych źródeł danych (rejestracja z góry 17.10.2026: pozycje zagranicznych inwestorów w Indiach i na Tajwanie, put/call na Tajwanie, indeks CSI 300, napięcie na rynku repo w USA, lokalne premie stablecoina) zapisanych przed granicą karty — 9:00 w Nowym Jorku; g = głos, z = odchylenie wejścia, y = wynik sesji w %, dd = dzień danych wejścia'},
    'global-dzien': {'file': 'global-dzien.csv', 'cols': ['date', 'saved_at', 'cyc_day', 'cyc_phase', 'cyc_since', 'cyc_sessions', 'cyc_up', 'cyc_n', 'st_total', 'st_ok', 'st_bad', 'gold_day', 'gold', 'gold_chg', 'brent_day', 'brent', 'brent_chg', 'ust10_day', 'ust10', 'ust10_chg', 'fg_day', 'fg'] + ['mxa_ust_day', 'mxa_ust_1m', 'mxa_ust_vol', 'zgz_ust_x', 'zgz_ust_end', 'zgz_liq_x', 'zgz_liq_end', 'zgz_gold_x', 'zgz_gold_end', 'zgz_dolar_akcje', 'zgz_rent_akcje', 'zgz_plyn_krypto', 'zgz_etf_btc', 'zgz_zloto_dolar'], 'key': ['date'], 'back': None, 'cap': 400,
                     'src': 'Obliczenia własne CapitalFlowAI: dziennik GLOBAL — raz dziennie zrzut stanu (faza cyklu rynku akcji z danych 14 funduszy, liczby statusów danych i lista części nie-bieżących, ostatnie liczby wejściowe kafli: złoto, ropa, rentowność 10L USA, strach i chciwość); najwyżej 400 ostatnich dni; od v537 także wiersz rentowności macierzy klas aktywów (M1) i nogi/werdykty zgodności rynków (M2) liczone z danych archiwum (nogi bez danych w archiwum: puste pola); kolumny: robocze/armia/master/METODY_P2.md (M4)'},
}
TIC_OD = '2020-01'
STABLE = {'USDT': zd.WH_USDT, 'USDC': zd.WH_USDC}   # oba po 6 miejsc
FRED_OBS = 'https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={key}&file_type=json&observation_start={od}&sort_order=asc'


def lata_wstecz(d, n):
    """Ten sam dzień n lat wcześniej (29 lutego → 28 lutego)."""
    try:
        return d.replace(year=d.year - n)
    except ValueError:
        return d.replace(year=d.year - n, day=28)


def fmt(v):
    """Wartość do CSV: brak → puste pole (nigdy 0); liczby z kropką, bez zbędnych zer; teksty bez zmian."""
    if v is None:
        return ''
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v != v or v in (float('inf'), float('-inf')):
            return ''
        s = repr(v)   # najkrótszy zapis, który wraca do tej samej liczby (88304342264.55, nie 88304342264.550003)
        if 'e' in s or 'E' in s:
            s = ('%.6f' % v).rstrip('0').rstrip('.')
        elif s.endswith('.0'):
            s = s[:-2]
        return s if s not in ('', '-0') else '0'
    return str(v)


def read_csv(path, cols):
    """Istniejący plik → {klucz: wiersz (lista tekstów)}; brak pliku albo inny nagłówek = pusto (nagłówek jest częścią umowy)."""
    if not os.path.exists(path):
        return {}, None
    with open(path, encoding='utf-8', newline='') as f:
        r = csv.reader(f)
        head = next(r, None)
        if head and len(head) < len(cols) and cols[:len(head)] == head:   # v537: kolumny dopisane na końcu — stare wiersze dostają puste pola, historia zostaje
            pad = [''] * (len(cols) - len(head))
            return {tuple(row + pad): row + pad for row in r if len(row) == len(head)}, f'kolumny dopisane na końcu ({len(pad)}): stare wiersze z pustymi polami'
        if head != cols:
            return {}, f'nagłówek {head} ≠ {cols} — plik zapisany od nowa'
        return {tuple(row): row for row in r if len(row) == len(cols)}, None


def merge(old, new_rows, cols, key):
    """Stare i nowe wiersze → (wiersze wg klucza, dodane, zrewidowane). Nowy wiersz z tym samym kluczem nadpisuje stary (rewizja
    liczona, gdy zmieniła się choć jedna wartość). Wiersze spoza tego przebiegu zostają (archiwum rośnie, nigdy nie kurczy)."""
    ki = [cols.index(k) for k in key]
    out = {tuple(row[i] for i in ki): row for row in old.values()}
    added = revised = 0
    for row in new_rows:
        row = [fmt(v) for v in row]
        if len(row) != len(cols):
            raise ValueError(f'wiersz ma {len(row)} pól, kolumn jest {len(cols)}')
        k = tuple(row[i] for i in ki)
        if k in out:
            if out[k] != row:
                revised += 1; out[k] = row
        else:
            added += 1; out[k] = row
    return out, added, revised


def write_csv(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(cols)
        for k in sorted(rows):
            w.writerow(rows[k])


# ------------------------------------------------------------------ źródła: każde zwraca listę wierszy (listy wartości) ------------
def src_wieloryby(today=None):
    """data/wieloryby.json ze strony (obliczenie własne z łańcucha): saldo każdej giełdy w ETH/USDT/USDC z ostatniego bloku,
    saldo w USD po kursie z pliku, przepływy = sumy dobowe zbieracza (`dobowe`, pełna lista przelewów ≥ 1 mln USD, nie obcięta tabela)
    za pełną dobę UTC poprzedzającą datę wiersza (zapis o 00:20). Dzień bez sum albo część bez odpowiedzi (ok=False) = pole puste,
    nie zero; giełda bez tokena na liście = bez wiersza."""
    today = today or TODAY
    d = zd.get_json(f'{SITE}/data/wieloryby.json?t={int(time.time())}', timeout=60)
    salda, gieldy, ok = d.get('salda') or {}, d.get('gieldy') or {}, d.get('ok') or {}
    if not isinstance(salda, dict) or not salda:
        raise RuntimeError('plik wielorybów bez sald')
    px = d.get('eth_usd') if isinstance(d.get('eth_usd'), (int, float)) and d.get('eth_usd') > 0 else None
    wczoraj = (today - datetime.timedelta(days=1)).isoformat()
    dob = (d.get('dobowe') or {}).get(wczoraj) if isinstance(d.get('dobowe'), dict) else None
    od = str(d.get('dobowe_od') or '')[:10]
    if not isinstance(dob, dict):
        dob = None; NOTES.append(f'brak sum dobowych za {wczoraj} — przepływy puste')
    elif not od or od >= wczoraj:   # zbieranie sum zaczęło się w tej dobie (albo później) — doba niepełna, nie udajemy pełnej
        dob = None; NOTES.append(f'sumy dobowe zbierane od {od or "?"} — doba {wczoraj} niepełna, przepływy puste')
    # v118.1: doba jest pełna tylko, gdy skan przekroczył północ UTC: stablecoiny — ostatni zeskanowany blok (ostatni_t) już dziś i bez luki;
    # ETH — najstarszy odczyt portfela (czas głowicy − lag_min) też już dziś (portfele w rotacji ~80 min). Inaczej pola puste, z uwagą.
    polnoc = datetime.datetime(today.year, today.month, today.day, tzinfo=datetime.timezone.utc)
    try:
        ost = datetime.datetime.fromisoformat(str(d.get('ostatni_t')))
        cov_stab = ost >= polnoc and not d.get('luka')
    except Exception:
        cov_stab = False
    try:
        e = d.get('eth') or {}
        cov_eth = datetime.datetime.fromisoformat(str(d.get('blk_t'))) - datetime.timedelta(minutes=float(e.get('lag_min'))) >= polnoc
    except Exception:
        cov_eth = False
    if dob is not None and not cov_stab:
        NOTES.append(f'doba {wczoraj}: skan USDT/USDC nie sięga północy (ostatni blok {str(d.get("ostatni_t"))[:16]}) — przepływy USDT/USDC puste')
    if dob is not None and not cov_eth:
        NOTES.append(f'doba {wczoraj}: rotacja portfeli ETH nie objęła całej doby — przepływy ETH puste')
    flows_ok = {'USDT': ok.get('transfery') is True and cov_stab, 'USDC': ok.get('transfery') is True and cov_stab, 'ETH': ok.get('eth') is True and cov_eth}
    rows = []
    for g, s in salda.items():
        if not isinstance(s, dict):
            continue
        toks = (gieldy.get(g) or {}).get('tokeny') or ['USDT', 'USDC', 'ETH']
        for asset, fld in (('ETH', 'eth'), ('USDT', 'usdt'), ('USDC', 'usdc')):
            if asset not in toks or not isinstance(s.get(fld), (int, float)):
                continue
            bal = float(s[fld])
            usd = (None if px is None else round(bal * px, 2)) if asset == 'ETH' else round(bal, 2)   # ETH bez kursu = brak, nie zero
            ds = (dob.get(g) or {}).get(asset) if dob else None   # sumy dobowe tej giełdy i aktywa (nie nadpisywać `s` = salda giełdy)
            if flows_ok[asset] and dob is not None:   # doba obserwowana: giełda/aktywo bez wpisu = 0 dużych przelewów (zmierzone), nie brak
                inn = round(float(ds['in']), 2) if isinstance(ds, dict) else 0.0
                out = round(float(ds['out']), 2) if isinstance(ds, dict) else 0.0
                net = round(inn - out, 2)
            else:
                inn = out = net = None
            rows.append([today.isoformat(), g, asset, round(bal, 6), usd, inn, out, net, s.get('blk') if isinstance(s.get('blk'), int) else None])
    if not rows:
        raise RuntimeError('żadna giełda bez salda w pliku')
    return rows


def src_stable(today=None):
    """totalSupply() USDT i USDC z publicznego węzła (jedno żądanie zbiorcze); wynik bez liczby = brak wiersza tokena."""
    today = today or TODAY
    calls = [('eth_call', [{'to': a, 'data': '0x18160ddd'}, 'latest']) for a in STABLE.values()]
    res = zd.wh_rpc(calls, termin=time.monotonic() + 40)
    rows = []
    for (tok, _), r in zip(STABLE.items(), res):
        v = zd.wh_hex(r)
        if v is None or v <= 0:
            continue
        rows.append([today.isoformat(), tok, round(v / 1e6, 2)])
    if len(rows) < len(STABLE):
        raise RuntimeError('brak podaży dla: ' + ', '.join(t for t in STABLE if t not in {r[1] for r in rows}))
    return rows


def fred_obs(sid, key, od):
    j = zd.get_json(FRED_OBS.format(sid=sid, key=key, od=od.isoformat()), timeout=60)
    if not isinstance(j, dict) or 'observations' not in j:
        raise RuntimeError(f'{sid}: odpowiedź bez observations' + (f" ({j.get('error_message')})" if isinstance(j, dict) and j.get('error_message') else ''))
    out = {}
    for o in j['observations']:
        d = str(o.get('date', ''))[:10]
        v = zd._num(o.get('value')) if str(o.get('value', '')).strip() != '.' else None
        if v is not None and len(d) == 10:
            out[d] = v
    if not out:
        raise RuntimeError(f'{sid}: brak obserwacji z wartością')
    return out


def plynnosc_rows(walcl, tga, rrp, od):
    """Dzienne wiersze płynności: kalendarz z serii dziennej RRPONTSYD (mld USD → mln), WALCL i TGA (mln USD, stan na środę) przeniesione
    do przodu do następnej publikacji; dzień bez którejkolwiek wartości = brak wiersza. method = daty przeniesionych obserwacji."""
    dw, dt = sorted(walcl), sorted(tga)
    rows = []
    for d in sorted(rrp):
        if d < od:
            continue
        w = max((x for x in dw if x <= d), default=None); t = max((x for x in dt if x <= d), default=None)
        if w is None or t is None:
            continue
        r = round(rrp[d] * 1000.0, 3)
        rows.append([d, walcl[w], tga[t], r, round(walcl[w] - tga[t] - r, 3), f'walcl@{w},tga@{t}'])
    return rows


def _plyn_od(today, arch=None):
    """v296 (runda 2, G2): początek okna pobrania płynności — lata_wstecz(today, back) albo pierwszy dzień istniejącego pliku, jeśli wcześniejszy.
    Każdy przebieg nadpisuje wtedy CAŁY plik tą samą miarą: od v293 TGA = WDTGAL (stan na środę), a okno 3 lat od pierwszego przebiegu po zmianie
    (08.10.2026 → od 08.10.2023) zostawiłoby na zawsze 9 pierwszych wierszy (26.09–06.10.2023) z WTREGEN — średnią tygodnia. Plik nieczytelny,
    z innym nagłówkiem albo bez wierszy — samo okno lat."""
    od = lata_wstecz(today, FILES['plynnosc']['back'])
    rows, _ = read_csv(os.path.join(arch or ARCH, FILES['plynnosc']['file']), FILES['plynnosc']['cols'])
    try:
        first = min(datetime.date.fromisoformat(k[0]) for k in rows) if rows else None
    except (ValueError, TypeError):
        first = None
    return min(od, first) if first else od


def src_plynnosc(key, today=None, arch=None):
    today = today or TODAY
    if not key:
        raise RuntimeError('brak FRED_KEY')
    od = _plyn_od(today, arch)   # v296 (runda 2, G2): od pierwszego wiersza pliku, gdy starszy niż okno lat
    marg = od - datetime.timedelta(days=45)   # zapas na przeniesienie serii tygodniowych do przodu na początku okresu
    walcl = fred_obs('WALCL', key, marg); time.sleep(zd.FRED_SLEEP)
    tga = fred_obs('WDTGAL', key, marg); time.sleep(zd.FRED_SLEEP)   # v293 (audyt G2): stan na środę jak WALCL (WTREGEN = średnia tygodnia);
    # pierwszy przebieg po zmianie nadpisze kolumnę tga_musd w całym pliku (v296: okno od pierwszego wiersza — _plyn_od; rewizje w indeks.json) —
    # jedna miara w całej historii
    rrp = fred_obs('RRPONTSYD', key, marg)
    rows = plynnosc_rows(walcl, tga, rrp, od.isoformat())
    if not rows:
        raise RuntimeError('brak dni z kompletem serii')
    return rows


def tic_rows(t1, t2, od=TIC_OD):
    rows = []
    for tab, col, tag in ((t1, 'for_lt_total_net', 'slt1_for_lt_total_net'), (t2, 'us_lt_total_net', 'slt2_us_lt_total_net')):
        if not isinstance(tab, dict):
            continue
        for country, months in tab.items():
            for m, rec in months.items():
                v = rec.get(col) if isinstance(rec, dict) else None
                if m >= od and v is not None:
                    rows.append([m, country, int(round(v)), tag])
    return rows


def src_tic():
    t1 = zd.parse_tic_table(zd.get_bytes(zd.TIC_BASE + 'slt_table1.txt', timeout=120))
    try:
        t2 = zd.parse_tic_table(zd.get_bytes(zd.TIC_BASE + 'slt_table2.txt', timeout=120))
    except Exception as e:  # noqa — tabela 2 osobno: jej awaria nie kasuje tabeli 1 (wiersze tabeli 2 z poprzednich przebiegów zostają)
        t2 = None; NOTES.append(f'TIC tabela 2: {e}')
    rows = tic_rows(t1, t2)
    if not rows:
        raise RuntimeError('TIC: brak wierszy od ' + TIC_OD)
    return rows


def cftc_rows(tables, od):
    """{kod: {data: wiersz}} → wiersze (data, kontrakt, grupa, long, short, net) od dnia od; grupa bez obu liczb = brak wiersza."""
    names = {v: k.upper() for k, v in zd.CFTC_MARKETS.items() if k in ('btc', 'eth')}
    rows = []
    for code, days in tables.items():
        if code not in names:
            continue
        for day, r in days.items():
            if day < od:
                continue
            for key, pos, _ in zd.CFTC_GROUPS:
                lo, sh = zd._cftc_int(r.get(f'{pos}_Long_All')), zd._cftc_int(r.get(f'{pos}_Short_All'))
                if lo is None or sh is None:
                    continue
                rows.append([day, names[code], key, lo, sh, lo - sh])
    return rows


def src_cftc(today=None, fetch=None):
    today = today or TODAY
    fetch = fetch or (lambda u: zd.get_bytes(u, timeout=120))
    od = lata_wstecz(today, FILES['cftc-krypto']['back'])
    codes = [zd.CFTC_MARKETS['btc'], zd.CFTC_MARKETS['eth']]
    tables = {}
    for y in range(od.year, today.year + 1):
        try:
            with zipfile.ZipFile(io.BytesIO(fetch(zd.CFTC_YEAR_URL.format(y)))) as z:
                names = [n for n in z.namelist() if n.lower().endswith('.txt')]
                if not names:
                    raise RuntimeError('brak pliku .txt w archiwum')
                text = z.read(names[0]).decode('utf-8', 'replace')
            for code, days in zd.parse_cftc_csv(text, codes=codes).items():
                tables.setdefault(code, {}).update(days)
        except Exception as e:  # noqa — rok osobno
            NOTES.append(f'CFTC rok {y}: {e}')
    try:
        for code, days in zd.parse_cftc_csv(fetch(zd.CFTC_WEEK_URL).decode('utf-8', 'replace'), header=zd.CFTC_COLS, codes=codes).items():
            tables.setdefault(code, {}).update(days)
    except Exception as e:  # noqa
        NOTES.append(f'CFTC tydzień: {e}')
    rows = cftc_rows(tables, od.isoformat())
    if not rows:
        raise RuntimeError('CFTC: brak wierszy BTC/ETH' + ('; ' + '; '.join(NOTES[-3:]) if NOTES else ''))
    return rows


def rent_rows(ust, buba, od):
    """[[dzień, %]] × 2 → (dzień, ust10y, bund10y, spread) dla dni ≥ od z choć jedną wartością; spread tylko, gdy są obie."""
    u = {d: v for d, v in ust if d >= od}; b = {d: v for d, v in buba if d >= od}
    rows = []
    for d in sorted(set(u) | set(b)):
        x, y = u.get(d), b.get(d)
        rows.append([d, x, y, round(x - y, 4) if x is not None and y is not None else None])
    return rows


def src_rentownosci(today=None):
    today = today or TODAY
    od = lata_wstecz(today, FILES['rentownosci']['back'])
    ust = []
    for y in range(od.year, today.year + 1):
        try:
            ust += zd.ust_parse(zd.get(zd.UST_URL.format(y=y), timeout=90)[1])
        except Exception as e:  # noqa
            NOTES.append(f'Skarb USA {y}: {e}')
    try:
        buba = zd.buba_parse(zd.get_json(zd.BUBA_URL.format(f=od.isoformat()), timeout=90))
    except Exception as e:  # noqa
        buba = []; NOTES.append(f'Bundesbank: {e}')
    if not ust and not buba:
        raise RuntimeError('rentowności: żadne źródło nie odpowiedziało' + ('; ' + '; '.join(NOTES[-2:]) if NOTES else ''))
    return rent_rows(ust, buba, od.isoformat())


def src_krypto_dziennik():
    """v125: data/krypto-dziennik.json ze strony (obliczenie własne zbieracza: karty sygnałów dziennych krypto zapisane tak, jak były na
    stronie przed oknem pomiaru, i wynik okna) → wiersze [doba, moneta, N, stan, głosy, zapisano, y, wersja, od]; y bez liczby = puste pole.
    Pliku jeszcze nie ma (404: pierwsze godziny po wdrożeniu, zanim wersja 2 ruszy) albo dziennik jeszcze bez wierszy (pierwsza karta trafia
    do niego dopiero o 06:00 UTC doby po dniu wdrożenia) → brak wierszy i uwaga, nie błąd (bez e-maila). Plik bez listy wierszy, wersji albo
    daty wdrożenia, niepusta lista bez żadnego poprawnego wiersza albo inny błąd HTTP → wyjątek (to źródło pada osobno). Utratę dziennika
    później zgłasza zbieracz (błąd „Dziennik krypto” w meta), a zbieracz odtwarza go z tej kopii (_td_cr_from_csv)."""
    try:
        d = zd.get_json(f'{SITE}/data/krypto-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika na stronie (404) — nic do zapisania')
            return []
        raise
    rows = d.get('rows') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('since'), str):
        raise RuntimeError('plik dziennika bez wierszy, wersji albo daty wdrożenia')
    if not rows:
        NOTES.append(f"dziennik wersji {d['v']} od {d['since']} jeszcze bez wierszy — nic do zapisania")
        return []
    out = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], d['v'], d['since']] for r in rows if isinstance(r, list) and len(r) == 7]
    if not out:
        raise RuntimeError('dziennik bez poprawnych wierszy')
    return out


def src_swiat_dziennik():
    """v127: data/swiat-dziennik.json ze strony (obliczenie własne zbieracza: karty sygnałów dziennych świata zapisane tak, jak były na
    stronie o 9:00 w Nowym Jorku, i wynik sesji od otwarcia do zamknięcia) → wiersze [sesja, fundusz, N, stan, głosy, zapisano, y, wersja, od];
    y bez liczby = puste pole. 404 (pierwsze godziny po wdrożeniu) albo dziennik bez wierszy → brak wierszy i uwaga, nie błąd. Plik bez listy
    wierszy, wersji albo daty wdrożenia, niepusta lista bez poprawnego wiersza albo inny błąd HTTP → wyjątek (to źródło pada osobno).
    Zbieracz odtwarza z tej kopii zgubiony dziennik (_tdw_from_csv)."""
    try:
        d = zd.get_json(f'{SITE}/data/swiat-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika świata na stronie (404) — nic do zapisania')
            return []
        raise
    rows = d.get('rows') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('since'), str):
        raise RuntimeError('plik dziennika świata bez wierszy, wersji albo daty wdrożenia')
    if not rows:
        NOTES.append(f"dziennik świata wersji {d['v']} od {d['since']} jeszcze bez wierszy — nic do zapisania")
        return []
    out = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], d['v'], d['since']] for r in rows if isinstance(r, list) and len(r) == 7]
    if not out:
        raise RuntimeError('dziennik świata bez poprawnych wierszy')
    return out


def src_surowce_dziennik():
    """v303: data/surowce-dziennik.json ze strony (obliczenie własne zbieracza: karty reguł „w cieniu” działu SUROWCE zapisane przed granicą
    karty, i wynik) → wiersze [dzień, linia, symbol, głos, stan, z, zapisano, y, dzień danych, wersja, rejestracja]; brak liczby = puste pole.
    404 (pierwsze godziny po wdrożeniu) albo dziennik bez wierszy → brak wierszy i uwaga, nie błąd. Plik bez listy wierszy, wersji albo daty
    rejestracji, niepusta lista bez poprawnego wiersza albo inny błąd HTTP → wyjątek (to źródło pada osobno). Zbieracz odtwarza z tej kopii
    zgubiony dziennik (_sut_from_csv)."""
    try:
        d = zd.get_json(f'{SITE}/data/surowce-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika surowców na stronie (404) — nic do zapisania')
            return []
        raise
    rows = d.get('rows') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('reg'), str):
        raise RuntimeError('plik dziennika surowców bez wierszy, wersji albo daty rejestracji')
    if not rows:
        NOTES.append(f"dziennik surowców wersji {d['v']} z rejestracji {d['reg']} jeszcze bez wierszy — nic do zapisania")
        return []
    out = [list(r) + [d['v'], d['reg']] for r in rows if isinstance(r, list) and len(r) == 9]
    if not out:
        raise RuntimeError('dziennik surowców bez poprawnych wierszy')
    return out


def src_ng_dziennik():
    """v373: data/ng-dziennik.json ze strony (obliczenie własne zbieracza: karty reguł „w cieniu” nowych grup zapisane przed granicą karty, i wynik) → wiersze
    [dzień, linia, symbol, głos, stan, z, zapisano, y, dzień danych, wersja, rejestracja]; brak liczby = puste pole. 404 (pierwsze godziny po wdrożeniu) albo
    dziennik bez wierszy → brak wierszy i uwaga, nie błąd. Plik bez listy wierszy, wersji albo daty rejestracji, niepusta lista bez poprawnego wiersza albo inny
    błąd HTTP → wyjątek (to źródło pada osobno). Zbieracz odtwarza z tej kopii zgubiony dziennik (_ngt_from_csv)."""
    try:
        d = zd.get_json(f'{SITE}/data/ng-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika nowych grup na stronie (404) — nic do zapisania')
            return []
        raise
    rows = d.get('rows') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('reg'), str):
        raise RuntimeError('plik dziennika nowych grup bez wierszy, wersji albo daty rejestracji')
    if not rows:
        NOTES.append(f"dziennik nowych grup wersji {d['v']} z rejestracji {d['reg']} jeszcze bez wierszy — nic do zapisania")
        return []
    out = [list(r) + [d['v'], d['reg']] for r in rows if isinstance(r, list) and len(r) == 9]
    if not out:
        raise RuntimeError('dziennik nowych grup bez poprawnych wierszy')
    return out


def src_fw_dziennik():
    """v413: data/fw-dziennik.json ze strony (obliczenie własne zbieracza: karty reguł „w cieniu” najnowszych źródeł zapisane przed granicą karty, i wynik) → wiersze
    [dzień, linia, symbol, głos, stan, z, zapisano, y, dzień danych, wersja, rejestracja]; brak liczby = puste pole. 404 (pierwsze godziny po wdrożeniu) albo
    dziennik bez wierszy → brak wierszy i uwaga, nie błąd. Plik bez listy wierszy, wersji albo daty rejestracji, niepusta lista bez poprawnego wiersza albo inny
    błąd HTTP → wyjątek (to źródło pada osobno). Zbieracz odtwarza z tej kopii zgubiony dziennik (_fwt_from_csv)."""
    try:
        d = zd.get_json(f'{SITE}/data/fw-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika najnowszych źródeł na stronie (404) — nic do zapisania')
            return []
        raise
    rows = d.get('rows') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('reg'), str):
        raise RuntimeError('plik dziennika najnowszych źródeł bez wierszy, wersji albo daty rejestracji')
    if not rows:
        NOTES.append(f"dziennik najnowszych źródeł wersji {d['v']} z rejestracji {d['reg']} jeszcze bez wierszy — nic do zapisania")
        return []
    out = [list(r) + [d['v'], d['reg']] for r in rows if isinstance(r, list) and len(r) == 9]
    if not out:
        raise RuntimeError('dziennik najnowszych źródeł bez poprawnych wierszy')
    return out


# ------------------------------------------------------------------ v536: Dziennik GLOBAL (raz dziennie mały zrzut stanu; bez interfejsu odtwarzania) ----------
GD_COLS = FILES['global-dzien']['cols']
GD_LIT = {'LIVE': 'L', 'CURRENT': 'C', 'DELAYED': 'D', 'CACHED': 'H', 'STALE': 'S', 'UNAVAILABLE': 'U', 'INVALID': 'I'}
GD_CAP = 400   # najwyżej tyle ostatnich dni w pliku (kolejne dni wypychają najstarsze)
GD_FDIG = 4    # v538: liczby zmiennoprzecinkowe wiersza zaokrąglone do 4 miejsc (zmienność miała 18 cyfr)


def _gd_num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float('inf') else None


def _gd_seria(d, proc):
    """[[dzień, liczba], …] → (dzień ostatniego punktu, ostatnia liczba, zmiana względem poprzedniego punktu albo None); proc=True: zmiana w %, inaczej różnica (pkt proc.)."""
    r = [x for x in d if isinstance(x, list) and len(x) >= 2 and isinstance(x[0], str) and _gd_num(x[1]) is not None] if isinstance(d, list) else []
    if not r:
        return (None, None, None)
    a = r[-1]; b = r[-2] if len(r) > 1 else None
    chg = None
    if b is not None:
        chg = round((a[1] / b[1] - 1) * 100, 3) if proc and b[1] else (None if proc else round(a[1] - b[1], 3))
    return (a[0][:10], a[1], chg)


def gd_row(today, now, cykl, meta, surowce, nastroj, ust, ext=None):
    """Pliki strony (cykl.json, meta.json, surowce.json, nastroj.json) + ostatnie wiersze rentownosci.csv ([[dzień, rentowność 10L USA]]) → jeden wiersz GD_COLS albo wyjątek,
    gdy nie ma żadnych danych. Brak części = puste pola (nigdy 0). Tylko stan z chwili zapisu — nic z przyszłości."""
    cy = [None] * 5
    runs = cykl.get('runs') if isinstance(cykl, dict) and cykl.get('v') == 1 else None
    if isinstance(runs, list) and runs and isinstance(runs[-1], list) and len(runs[-1]) == 4 and runs[-1][0] in ('R', 'S', 'O', 'Z') and isinstance(cykl.get('day'), str):
        cy = [cykl['day'], runs[-1][0], runs[-1][1], runs[-1][3], None]
    st = meta.get('statusy') if isinstance(meta, dict) and isinstance(meta.get('statusy'), dict) else None
    tot = ok = None; bad = ''
    if st:
        s = {k: v.get('s') for k, v in st.items() if isinstance(v, dict) and v.get('s') in GD_LIT}
        tot = len(s); ok = sum(1 for v in s.values() if v in ('LIVE', 'CURRENT'))
        bad = ';'.join('%s:%s' % (k, GD_LIT[v]) for k, v in sorted(s.items()) if v not in ('LIVE', 'CURRENT'))
    sc = surowce.get('ceny') if isinstance(surowce, dict) and isinstance(surowce.get('ceny'), dict) else {}
    gold = _gd_seria((sc.get('gold') or {}).get('d') if isinstance(sc.get('gold'), dict) else None, True)
    brent = _gd_seria((sc.get('brent') or {}).get('d') if isinstance(sc.get('brent'), dict) else None, True)
    u = _gd_seria(ust, False)
    nw = nastroj.get('now') if isinstance(nastroj, dict) and isinstance(nastroj.get('now'), dict) else {}
    fg = (str(nw['date'])[:10], nw['v']) if isinstance(nw.get('date'), str) and _gd_num(nw.get('v')) is not None else (None, None)
    a = cykl.get('a') if cy[0] else None; n = cykl.get('n') if cy[0] else None
    row = [today.isoformat(), now.isoformat(), cy[0], cy[1], cy[2], cy[3], _gd_num(a), _gd_num(n), tot, ok, bad or None,
           gold[0], gold[1], gold[2], brent[0], brent[1], brent[2], u[0], u[1], u[2], fg[0], fg[1]]
    if ext is not None and len(ext) != len(GD_COLS) - len(row):   # v537: kolumny na końcu (M1/M2) z gd_ext
        raise ValueError('dziennik GLOBAL: zła liczba pól rozszerzenia')
    row = row + (list(ext) if ext is not None else [None] * (len(GD_COLS) - len(row)))
    row = [round(x, GD_FDIG) if isinstance(x, float) else x for x in row]   # v538: ta sama precyzja wszystkich liczb zmiennoprzecinkowych w CSV
    if all(x is None for x in row[2:10]) and all(x is None for x in row[11:]):
        raise RuntimeError('dziennik GLOBAL: żadna część danych nie odpowiedziała')
    return row


def _gd_ust(arch=None):
    """Ostatnie wiersze rentownosci.csv (z dysku, ten sam przebieg archiwum) → [[dzień, ust10y]] bez pustych."""
    p = os.path.join(arch or ARCH, FILES['rentownosci']['file'])
    rows, _ = read_csv(p, FILES['rentownosci']['cols'])
    out = []
    for r in sorted(rows.values(), key=lambda x: x[0])[-5:]:
        try:
            out.append([r[0], float(r[1])])
        except (ValueError, IndexError):
            pass
    return out


# ------------------------------------------------------------------ v537: Dziennik GLOBAL — macierz klas aktywów (M1) i zgodność rynków (M2) liczone w Pythonie ----------
# Port reguł strony (index.html: mxaRows/mxaChg/mxaVol/pdFresh, zgzLeg/zgzFlow/zgzState/zgzVerdict/zgzPair) — ta sama arytmetyka, te same progi; zgodność sprawdzają testy na 35 nagraniach strony.
# Dane tylko z tego, co archiwum już ma: rentownosci.csv, plynnosc.csv (dysk), surowce.json i meta.json (pobrane w tym przebiegu do v536). Nogi bez danych w archiwum (dolar, akcje USA, bitcoin,
# przepływy ETF) — puste pola (nigdy zero ani zgadywanie); werdykt pary tylko gdy obie nogi są policzone.
GD_TH = {'spy': 2.9, 'dxy': 1.2, 'gold': 5, 'us10': .12, 'btc': 8, 'liq': 1.5, 'etf': 2200}
GD_DP = {'spy': 1, 'dxy': 1, 'gold': 1, 'us10': 2, 'btc': 1, 'liq': 1, 'etf': 0}
GD_ZGZ_PAIRS = [('dolar-akcje', 'dxy', 'spy', -1), ('rent-akcje', 'us10', 'spy', -1), ('plyn-krypto', 'liq', 'btc', 1), ('etf-btc', 'etf', 'btc', 1), ('zloto-dolar', 'gold', 'dxy', -1)]
GD_ZGZ_SID = {'dxy': 'rynki', 'us10': 'rynki', 'gold': 'su_zloto', 'etf': 'etf'}
GD_PD_BAD = ('STALE', 'UNAVAILABLE', 'INVALID')
GD_MAXAGE, GD_LIQAGE, GD_GAP, GD_END, GD_MINFL, GD_VOLN, GD_K1M = 4, 10, 5, 3, 15, 21, 21
GD_EXT = GD_COLS[22:]   # kolumny dopisane na końcu w v537 (starsze wiersze: puste pola)


def _gd_valid_day(s):
    try:
        return len(s) == 10 and datetime.date.fromisoformat(s).isoformat() == s
    except (ValueError, TypeError):
        return False


def gd_mxa_rows(a, any_=False):
    """JS mxaRows: [[dzień, liczba]] → ostatnia liczba dnia, poprawny dzień (pierwsze 10 znaków), liczba skończona (i > 0, gdy nie any_), rosnąco."""
    m = {}
    for r in a if isinstance(a, list) else []:
        if not isinstance(r, (list, tuple)) or len(r) < 2 or not isinstance(r[0], str):
            continue
        d, v = r[0].strip()[:10], r[1]
        if _gd_valid_day(d) and _gd_num(v) is not None and (any_ or v > 0):
            m[d] = v
    return sorted(m.items())


def gd_su_rows(a):
    """JS suVal(suRows(a, SU_D)): [[dzień RRRR-MM-DD, liczba|None]] → tylko liczby, rosnąco, ostatnia liczba dnia."""
    import re
    m = {}
    for r in a if isinstance(a, list) else []:
        if isinstance(r, (list, tuple)) and len(r) >= 2 and isinstance(r[0], str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', r[0]) and (r[1] is None or _gd_num(r[1]) is not None):
            m[r[0]] = r[1]
    return [[d, v] for d, v in sorted(m.items()) if v is not None]


def gd_mxa_chg(rows, k, pp=False):
    """JS mxaChg: zmiana % (pp, gdy pp) wobec k obserwacji wcześniej; za krótka historia albo zły poziom wyjściowy = None."""
    if k < 1 or len(rows) <= k:
        return None
    a, b = rows[-1][1], rows[-1 - k][1]
    return a - b if pp else ((a / b - 1) * 100 if b > 0 else None)


def gd_mxa_vol(rows, pp=False):
    """JS mxaVol: odch. std. (n−1) 21 kolejnych zmian dziennych z 22 ostatnich wierszy; za mało wierszy albo zły poziom = None. Sumy po kolei (jak JS reduce)."""
    import math
    if len(rows) < GD_VOLN + 1:
        return None
    w, r = rows[-(GD_VOLN + 1):], []
    for i in range(1, len(w)):
        a, b = w[i][1], w[i - 1][1]
        if pp:
            r.append(a - b)
        else:
            if not b > 0:
                return None
            r.append((a / b - 1) * 100)
    s = 0.0
    for x in r:
        s += x
    m = s / len(r); q = 0.0
    for x in r:
        q += (x - m) * (x - m)
    return math.sqrt(q / (len(r) - 1))


def gd_pd_fresh(day, sid, statusy, td):
    """JS pdFresh: dzień poprawny, nie z przyszłości, nie starszy niż 4 dni, status części poza STALE / UNAVAILABLE / INVALID."""
    if not day or not _gd_valid_day(day):
        return False
    q = ''
    if sid and isinstance(statusy, dict) and isinstance(statusy.get(sid), dict):
        q = statusy[sid].get('s')
    age = (datetime.date.fromisoformat(td) - datetime.date.fromisoformat(day)).days
    return 0 <= age <= GD_MAXAGE and q not in GD_PD_BAD


def gd_mxa_ust(td, rows, statusy):
    """Wiersz „Rentowność 10L USA” macierzy M1 dla okna 1M (21 sesji): (dzień ostatniej obserwacji, zmiana w pp po zaokrągleniu do 0,01, zmienność 21 zmian dziennych w pp). Dane nieaktualne
    (starsze niż 4 dni albo status STALE / UNAVAILABLE / INVALID) = zmiana i zmienność puste (dzień zostaje). Pozostałych wierszy macierzy (kafle i ceny funduszy w JS) archiwum nie ma — brak."""
    import math
    if not rows:
        return (None, None, None)
    day = rows[-1][0]
    if not gd_pd_fresh(day, 'rynki', statusy, td):
        return (day, None, None)
    x = gd_mxa_chg(rows, GD_K1M, True)
    if x is not None:
        a = math.floor(abs(x) * 100 + .5) / 100   # JS Math.round(|x|·f)/f
        x = -a if x < 0 and a > 0 else a
    v = gd_mxa_vol(rows, True)
    return (day, x, v if v is not None and v >= 0 else None)


def _zg_days(a, b):
    return (datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days


def _zg_back(d0):
    """JS gFxBack(d0, '1M'): ten sam dzień miesiąc wcześniej, koniec miesiąca przycięty (31 → 30 itd.)."""
    import calendar
    y, m, d = int(d0[:4]), int(d0[5:7]) - 1, int(d0[8:10])
    M = y * 12 + m - 1; Y, mo = M // 12, M % 12
    return datetime.date(Y, mo + 1, min(d, calendar.monthrange(Y, mo + 1)[1])).isoformat()


def _zg_r(x, dp):
    import math
    f = 10.0 ** dp; a = math.floor(abs(x) * f + .5 + 1e-9) / f
    return -a if x < 0 and a > 0 else a


def zgz_leg(kind, rows, td, obs=None):
    """JS zgzLeg: noga pary — zmiana za miesiąc kalendarzowy; {'x', 'end', 'ref'} albo {'why': brak|stare|historia, 'end'}."""
    import math
    R = [r for r in rows if r[0] <= td]
    if not R:
        return {'why': 'brak'}
    last = R[-1]; ed = obs(last[0]) if kind == 'liq' and callable(obs) else last[0]; age = _zg_days(td, ed)
    if age < 0 or age > (GD_LIQAGE if kind == 'liq' else GD_MAXAGE):
        return {'why': 'stare', 'end': ed}
    rd = _zg_back(last[0]); ref = None
    for i in range(len(R) - 1, -1, -1):
        if R[i][0] <= rd:
            ref = R[i]; break
    if ref is None or _zg_days(rd, ref[0]) > GD_GAP:
        return {'why': 'historia', 'end': ed}
    x = last[1] - ref[1] if kind == 'us10' else ((last[1] / ref[1] - 1) * 100 if ref[1] > 0 else None)
    if x is None or not math.isfinite(x):
        return {'why': 'historia', 'end': ed}
    return {'x': _zg_r(x, GD_DP[kind]), 'end': ed, 'ref': ref[0]}


def zgz_flow(rows, td):
    """JS zgzFlow: suma dziennych napływów w oknie miesiąca kalendarzowego (min. 15 sesji, historia sięga początku okna)."""
    R = [r for r in rows if r[0] <= td]
    if not R:
        return {'why': 'brak'}
    e = R[-1][0]; age = _zg_days(td, e)
    if age < 0 or age > GD_MAXAGE:
        return {'why': 'stare', 'end': e}
    rd = _zg_back(e); w = [r for r in R if rd < r[0] <= e]
    if len(w) < GD_MINFL or rows[0][0] > rd:
        return {'why': 'historia', 'end': e}
    s = 0.0
    for r in w:
        s += r[1]
    return {'x': _zg_r(s, 0), 'end': e, 'ref': rd}


def zgz_state(x, kind):
    th = GD_TH[kind]; a = abs(x)
    return (1 if x > 0 else -1) if a >= th * 1.25 - 1e-9 else (0 if a < th * .75 - 1e-9 else 9)


def zgz_verdict(la, lb, ka, kb, rel):
    if 'x' not in la or 'x' not in lb:
        return ('Z', la.get('why') or lb.get('why') or 'brak')
    if abs(_zg_days(la['end'], lb['end'])) > GD_END:
        return ('Z', 'koniec')
    sa, sb = zgz_state(la['x'], ka), zgz_state(lb['x'], kb)
    if sa in (0, 9) or sb in (0, 9):
        return ('M', '')
    return ('P' if sa * sb == rel else 'K', '')


def zgz_pair(p, S, td, bad=None, obs=None):
    """JS zgzPair (bez trybu „bitcoin tylko z zestawienia rynku”, którego archiwum nie ma): (werdykt, powód, noga A, noga B). S = {rodzaj: [[dzień, wartość]]}; bad(rodzaj) = status danych zły."""
    ka, kb, rel = p[1], p[2], p[3]; B = bad if callable(bad) else (lambda k: False)
    la = {'why': 'stare'} if B(ka) else zgz_flow(S.get(ka) or [], td) if ka == 'etf' else zgz_leg(ka, S.get(ka) or [], td, obs)
    lb = {'why': 'stare'} if B(kb) else zgz_leg(kb, S.get(kb) or [], la['end'], obs) if ka in ('etf', 'liq') and 'x' in la else zgz_leg(kb, S.get(kb) or [], td, obs)
    r = zgz_verdict(la, lb, ka, kb, rel)
    return (r[0], r[1], la, lb)


def gd_ext(today, meta, surowce, arch=None, extra=None):
    """Kolumny GD_EXT (v537) z archiwum na dysku (rentownosci.csv, plynnosc.csv) oraz surowce.json i meta.json: wiersz macierzy M1 (rentowność, okno 1M), trzy nogi M2 (rentowność, płynność netto
    Fed, złoto: zmiana za miesiąc kalendarzowy i dzień końca) i werdykty pięciu par (P / K / M / Z:powód) — tylko gdy obie nogi pary są policzone. Tylko wiersze ≤ dzień zapisu. Brak danych = None.
    extra: {rodzaj: [[dzień, wartość]]} dla nóg spoza archiwum (dolar 'dxy', akcje USA 'spy', bitcoin 'btc', przepływy ETF 'etf') — od v538 z gd_nogi (publiczne pliki własnej strony); brak nogi = pary z nią puste."""
    td = today.isoformat(); arch = arch or ARCH
    st = meta.get('statusy') if isinstance(meta, dict) and isinstance(meta.get('statusy'), dict) else {}
    S, obs = {}, None
    rows, _ = read_csv(os.path.join(arch, FILES['rentownosci']['file']), FILES['rentownosci']['cols'])
    u = [r for r in gd_mxa_rows([[r[0], _f(r[1])] for r in rows.values()], True) if r[0] <= td]
    if u:
        S['us10'] = u
    rows, _ = read_csv(os.path.join(arch, FILES['plynnosc']['file']), FILES['plynnosc']['cols'])
    rw = [r for r in rows.values() if r[0] <= td]
    liq = sorted([r[0], _f(r[4])] for r in rw if _gd_valid_day(r[0]) and _f(r[4]) is not None)
    if liq:
        S['liq'] = liq; o = _obs(rw, 1, 'walcl'); obs = (lambda day, o=o: o if o and o <= day else day)
    sc = surowce.get('ceny') if isinstance(surowce, dict) and isinstance(surowce.get('ceny'), dict) else {}
    gold = [r for r in gd_su_rows((sc.get('gold') or {}).get('d') if isinstance(sc.get('gold'), dict) else None) if r[0] <= td]
    if gold:
        S['gold'] = gold

    for k, v in (extra or {}).items():
        if k in ('dxy', 'spy', 'btc', 'etf') and isinstance(v, list) and v:
            S[k] = v

    def bad(k):
        q = st.get(GD_ZGZ_SID.get(k)) if GD_ZGZ_SID.get(k) else None
        return isinstance(q, dict) and q.get('s') in GD_PD_BAD
    leg = {}
    for k in ('us10', 'liq', 'gold'):
        if k in S:
            leg[k] = {'why': 'stare'} if bad(k) else zgz_leg(k, S[k], td, obs)
    ver = []
    for p in GD_ZGZ_PAIRS:
        if p[1] in S and p[2] in S:
            r = zgz_pair(p, S, td, bad, obs); ver.append(r[0] + (':' + r[1] if r[0] == 'Z' else ''))
        else:
            ver.append(None)   # któraś noga bez danych w archiwum (dolar, akcje USA, bitcoin, przepływy ETF) — nie liczymy, puste pole
    m = gd_mxa_ust(td, S.get('us10') or [], st)
    out = list(m)
    for k in ('us10', 'liq', 'gold'):
        L = leg.get(k) or {}
        out += [L.get('x'), L.get('end') if 'x' in L else None]   # dzień końca tylko przy policzonej zmianie
    out += ver
    assert len(out) == len(GD_EXT)
    return out


GD_DXYW = (('EUR', .576), ('JPY', .136), ('GBP', .119), ('CAD', .091), ('SEK', .042), ('CHF', .036))
GD_FX_MAXAGE = 36 * 3600   # s: JS rynkiSrv — plik kursów starszy niż 36 h strona odrzuca (pobiera wprost ze źródła; archiwum tego nie robi → noga dolara pusta)
GD_KC_MAXAGE = 14          # dni: JS KC_MAX_AGE


def _gd_iso(s):
    import re
    return isinstance(s, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', s) is not None


def _gd_ts(s):
    """JS Date.parse dla znacznika ISO z pliku strony → sekundy UTC albo None."""
    try:
        d = datetime.datetime.fromisoformat(s)
        return (d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)).timestamp()
    except (ValueError, TypeError, AttributeError):
        return None


def _gd_day_ts(s):
    return datetime.datetime.fromisoformat(s).replace(tzinfo=datetime.timezone.utc).timestamp()


def gd_dxy(rynki, now):
    """JS zgzInputs (dolar): rynki.json → [[dzień kursu sprzed miesiąca, 100], [dzień ostatniego kursu, 100·(1+zmiana%/100)]] albo None. Zmiana = gDxy('1M'): koszyk 6 walut (wagi DXYW), logarytmy kursów
    za 1 USD; plik ważny jak w JS rynkiSrv (wszystkie 6 odniesień z kursami, baza USD, nie starszy niż 36 h). Dolar nie ma dziennej historii — jak na stronie są to dwa punkty."""
    import math
    if not isinstance(rynki, dict) or not isinstance(rynki.get('fx'), dict):
        return None
    F = rynki['fx']; pat = rynki.get('part_at') if isinstance(rynki.get('part_at'), dict) else {}
    for k in ('now', '1M', '1Q', '1R', '1D', '1T'):
        x = F.get(k)
        if not (isinstance(x, dict) and isinstance(x.get('rates'), dict) and x['rates'] and x.get('base') in (None, 'USD')):
            return None
    t = _gd_ts(pat.get('fx') or rynki.get('at') or '')
    if t is None or not now.timestamp() - t < GD_FX_MAXAGE:
        return None
    nw, th = F['now']['rates'], F['1M']['rates']; lv = lp = 0.0
    for c, w in GD_DXYW:
        a, b = nw.get(c), th.get(c)
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool) and a > 0 and b > 0):
            return None
        lv += w * math.log(a); lp += w * math.log(b)
    x = (math.exp(lv - lp) - 1) * 100
    if not math.isfinite(x) or not (_gd_iso(F['now'].get('date')) and _gd_iso(F['1M'].get('date'))):
        return None
    return [[F['1M']['date'], 100], [F['now']['date'], 100 * (1 + x / 100)]]


def gd_nogi(now, rynki, ceny, krypto, etf):
    """v538: nogi „Zgodności rynków” spoza archiwum — z TYCH SAMYCH publicznych plików strony, z których korzysta przeglądarka (zgzInputs): akcje USA = ceny.json q.SPY.d, dolar = rynki.json (gd_dxy),
    bitcoin = ceny-krypto.json q.BTC.d (plik ważny jak kcOk: ≥ 1 para z zamknięciem nie starszym niż 14 dni), a gdy go brak — etf.json btc_px; przepływy ETF = etf.json assets.btc.day (dni z sekund UTC,
    kolejność pliku jak na stronie). Zwraca {rodzaj: [[dzień, liczba]]} dla gd_ext(extra=); noga bez poprawnych danych jest pominięta (puste werdykty), nigdy zero. Bez żadnych kluczy i dostawców zewnętrznych."""
    import math
    out = {}
    q = ceny.get('q') if isinstance(ceny, dict) and isinstance(ceny.get('q'), dict) else {}
    s = q.get('SPY')
    spy = gd_mxa_rows(s.get('d')) if isinstance(s, dict) else []
    if spy:
        out['spy'] = [list(r) for r in spy]
    dx = gd_dxy(rynki, now)
    if dx:
        out['dxy'] = dx
    ea = etf.get('assets') if isinstance(etf, dict) and isinstance(etf.get('assets'), dict) else {}
    ab = ea.get('btc') if isinstance(ea.get('btc'), dict) else {}
    etf_ok = isinstance(ab.get('day'), list) and len(ab['day']) > 0   # JS etfLoad: plik przyjęty tylko z dniową serią bitcoinowych funduszy
    kq = krypto.get('q') if isinstance(krypto, dict) and _gd_ts(krypto.get('at')) is not None and isinstance(krypto.get('q'), dict) else None
    if kq is not None:
        def kc_rows(a):   # JS kcRows: poprawny dzień i liczba skończona > 0, rosnąco
            return sorted([x for x in a if isinstance(x, list) and len(x) >= 2 and _gd_iso(x[0]) and isinstance(x[1], (int, float)) and not isinstance(x[1], bool) and math.isfinite(x[1]) and x[1] > 0], key=lambda x: x[0]) if isinstance(a, list) else []
        lasts = sorted(r[-1][0] for r in (kc_rows(v.get('d')) for v in kq.values() if isinstance(v, dict)) if r)
        if not lasts or not now.timestamp() - _gd_day_ts(lasts[-1]) < GD_KC_MAXAGE * 86400:
            kq = None
    b = kq.get('BTC') if kq is not None else None
    if isinstance(b, dict) and isinstance(b.get('d'), list):
        btc = gd_mxa_rows(b['d'])
    else:
        btc = gd_mxa_rows(etf.get('btc_px')) if etf_ok else []   # v533 strony: ceny dobowe z pliku ETF, gdy ceny krypto jeszcze niewczytane
    if btc:
        out['btc'] = [list(r) for r in btc]
    if etf_ok:
        fl = []
        for r in ab['day']:
            if isinstance(r, list) and len(r) >= 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in r[:2]):
                try:
                    fl.append([datetime.datetime.fromtimestamp(r[0], datetime.timezone.utc).date().isoformat(), r[1]])
                except (OverflowError, OSError, ValueError):   # JS toISOString rzuca RangeError — try/catch strony gubi wtedy całą nogę
                    fl = []; break
        if fl:
            out['etf'] = fl
    return out


def src_global_dzien(today=None, now=None, arch=None):
    """v536: zrzut stanu GLOBAL z opublikowanych plików strony (cykl.json, meta.json, surowce.json, nastroj.json) i rentownosci.csv → jeden wiersz na dzień (klucz = dzień
    zapisu; drugi przebieg tego samego dnia nadpisuje ten wiersz). Część pliku bez odpowiedzi = puste pola i uwaga; wszystkie bez odpowiedzi = wyjątek."""
    today = today or TODAY; now = now or NOW

    def pob(n):
        try:
            return zd.get_json(f'{SITE}/data/{n}.json?t={int(time.time())}', timeout=60)
        except Exception as e:  # noqa
            NOTES.append(zd.mask(f'{n}: {e}')[:120]); return None
    cy, me, su, na = pob('cykl'), pob('meta'), pob('surowce'), pob('nastroj')   # te same cztery pliki strony co w v536
    ry, ce, kr, et = pob('rynki'), pob('ceny'), pob('ceny-krypto'), pob('etf')   # v538: nogi zgodności spoza archiwum — pliki, z których korzysta przeglądarka
    try:
        extra = gd_nogi(now, ry, ce, kr, et)
    except Exception as e:  # noqa — błąd nóg nie psuje reszty wiersza
        NOTES.append(zd.mask(f'nogi zgodności: {e}')[:120]); extra = {}
    return [gd_row(today, now, cy, me, su, na, _gd_ust(arch), gd_ext(today, me, su, arch, extra))]


def src_tygodnie():
    """v621: data/tygodnie.json ze strony → wiersze [tydzień, od, do, zamknięty 1/0, liczby…]; 404 (pierwsze godziny po wdrożeniu) = brak wierszy i uwaga."""
    try:
        d = zd.get_json(f'{SITE}/data/tygodnie.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku tygodni na stronie (404) — nic do zapisania')
            return []
        raise
    T = d.get('t') if isinstance(d, dict) else None
    if not isinstance(T, list) or not T or not all(isinstance(t, dict) and isinstance(t.get('m'), dict) for t in T):
        raise RuntimeError('plik tygodni bez listy tygodni')
    return [[t['id'], t['od'], t['do'], 1 if t.get('z') else 0, *(t['m'].get(p) for p in zd.TYG_POLA)] for t in T]


def src_swiat_dziennik_pk():
    """v127 (przegląd): data/swiat-dziennik.json ze strony → zamrożone punkty kontrolne licznika „od wdrożenia” każdej wersji reguły
    (kind cp) i sumy poprzednich wersji (kind oos, c = 0) — wiersze [od, wersja, linia, rodzaj, c, k, n, sesje, b0, h1, h2, lo, hi, ocena,
    dzień c, zapisano, b0t, próg]; brak liczby = puste pole. Zbieracz odtwarza z nich punkty i listę prev zgubionego dziennika bez
    przeliczania (_tdw_from_csv). 404 albo dziennik bez punktów i bez poprzednich wersji → brak wierszy i uwaga, nie błąd; plik bez wersji
    albo daty wdrożenia albo inny błąd HTTP → wyjątek (to źródło pada osobno)."""
    try:
        d = zd.get_json(f'{SITE}/data/swiat-dziennik.json?t={int(time.time())}', timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            NOTES.append('brak pliku dziennika świata na stronie (404) — punktów kontrolnych nie zapisano')
            return []
        raise
    if not isinstance(d, dict) or not isinstance(d.get('v'), int) or isinstance(d.get('v'), bool) or not isinstance(d.get('since'), str):
        raise RuntimeError('plik dziennika świata bez wersji albo daty wdrożenia')
    out = []

    def cps(v, since, cp):
        for line, L in (cp.items() if isinstance(cp, dict) else ()):
            for c in (L if isinstance(L, list) else ()):
                if isinstance(c, list) and len(c) == 13:
                    out.append([since, v, line, 'cp', c[0], c[1], c[2], None, c[3], c[4], c[5], c[6], c[7], c[8], c[9], c[10], c[11], c[12]])
    cps(d['v'], d['since'], d.get('cp'))
    for P in zd._tdw_prevs(d):
        v, since, oos = P.get('v'), P.get('since'), P.get('oos')
        if not (isinstance(v, int) and not isinstance(v, bool) and isinstance(since, str)):
            continue
        for line, o in (oos.items() if isinstance(oos, dict) else ()):
            if isinstance(o, list) and len(o) == 3:
                out.append([since, v, line, 'oos', 0, o[0], o[1], o[2]] + [None] * 10)
        cps(v, since, P.get('cp'))
    if not out:
        NOTES.append(f"dziennik świata wersji {d['v']} od {d['since']} jeszcze bez punktów kontrolnych i bez poprzednich wersji — nic do zapisania")
    return out


NOTES = []   # informacje z przebiegu (część źródła bez odpowiedzi itp.) — do indeks.json, nie do kodu wyjścia

SERIA_N = 400   # najwyżej tyle ostatnich punktów jednej serii w seria.json (365 dni + zapas); pełna historia zostaje w CSV


def _f(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def _obs(rows, col, tag):
    """v293 (audyt G2): dzień obserwacji wartości w ostatnim wierszu z liczbą w kolumnie col — z kolumny method ('walcl@D,tga@D'). Seria
    tygodniowa jest przenoszona do przodu na kolejne dni, więc data wiersza nie jest datą danych (strona: „stan 2026-10-06 · sprzed 1 dnia”
    przy obserwacji z 30.09). Brak albo zły zapis, dzień późniejszy niż wiersz — None (strona zostaje przy dacie wiersza)."""
    last = None
    for r in rows:
        if _f(r[col]) is not None and (last is None or r[0] > last[0]):
            last = r
    if last is None:
        return None
    m = dict(x.split('@', 1) for x in str(last[-1]).split(',') if '@' in x)
    d = m.get(tag, '')
    try:
        ok = len(d) == 10 and datetime.date.fromisoformat(d).isoformat() == d
    except ValueError:
        ok = False
    return d if ok and d <= str(last[0])[:10] else None


def seria(arch):
    """archiwum/seria.json — widok archiwum dla strony (wykresy 30/90/365 dni): kilkanaście szeregów [[dzień, wartość]] z plików CSV
    na dysku (także tych sprzed tego przebiegu). Pusta komórka = brak punktu (nigdy zero). Pełna historia i wszystkie kolumny są w CSV."""
    out = {}

    def add(sid, unit, freq, src_name, file):
        out[sid] = {'d': [], 'unit': unit, 'freq': freq, 'src': src_name, 'file': file}

    def put(sid, day, v):
        if v is not None:
            out[sid]['d'].append([day, v])

    rows, _ = read_csv(os.path.join(arch, 'plynnosc.csv'), FILES['plynnosc']['cols'])
    for sid, col in (('plyn.net', 4), ('plyn.walcl', 1), ('plyn.tga', 2), ('plyn.rrp', 3)):
        add(sid, 'mln USD', 'D', 'fred', 'plynnosc.csv')
    for r in rows.values():
        for sid, col in (('plyn.net', 4), ('plyn.walcl', 1), ('plyn.tga', 2), ('plyn.rrp', 3)):
            put(sid, r[0], _f(r[col]))
    for sid, col, tag in (('plyn.walcl', 1, 'walcl'), ('plyn.tga', 2, 'tga')):   # v293 (audyt G2): dzień obserwacji ostatniego punktu (środa) z kolumny method
        o = _obs(rows.values(), col, tag)
        if o:
            out[sid]['obs'] = o
    rows, _ = read_csv(os.path.join(arch, 'rentownosci.csv'), FILES['rentownosci']['cols'])
    add('rent.ust', '%', 'D', 'rent', 'rentownosci.csv'); add('rent.bund', '%', 'D', 'rent', 'rentownosci.csv'); add('rent.spread', 'pp', 'D', 'rent', 'rentownosci.csv')
    for r in rows.values():
        put('rent.ust', r[0], _f(r[1])); put('rent.bund', r[0], _f(r[2])); put('rent.spread', r[0], _f(r[3]))
    rows, _ = read_csv(os.path.join(arch, 'tic.csv'), FILES['tic']['cols'])
    add('tic.in', 'mln USD', 'M', 'tic', 'tic.csv'); add('tic.out', 'mln USD', 'M', 'tic', 'tic.csv')
    for r in rows.values():
        if r[1] == 'Grand Total':   # v168: jak karta TIC i komunikat Skarbu USA (kraje + organizacje międzynarodowe); dotąd 'All Countries' — inne liczby niż na karcie
            put('tic.in' if r[3].startswith('slt1') else 'tic.out', r[0], _f(r[2]))
    rows, _ = read_csv(os.path.join(arch, 'cftc-krypto.csv'), FILES['cftc-krypto']['cols'])
    grp = {'lev_funds': 'lev', 'asset_mgr': 'am', 'dealer': 'dealer'}
    for c in ('btc', 'eth'):
        for g in grp.values():
            add(f'cftc.{c}.{g}', 'kontrakty', 'W', 'cftc', 'cftc-krypto.csv')
    for r in rows.values():
        if r[2] in grp and r[1].lower() in ('btc', 'eth'):
            put(f'cftc.{r[1].lower()}.{grp[r[2]]}', r[0], _f(r[5]))
    rows, _ = read_csv(os.path.join(arch, 'stablecoiny-eth.csv'), FILES['stablecoiny-eth']['cols'])
    add('stab.usdt', 'USDT', 'D', 'stab', 'stablecoiny-eth.csv'); add('stab.usdc', 'USDC', 'D', 'stab', 'stablecoiny-eth.csv')
    for r in rows.values():
        if r[1] in ('USDT', 'USDC'):
            put('stab.' + r[1].lower(), r[0], _f(r[2]))
    rows, _ = read_csv(os.path.join(arch, 'wieloryby.csv'), FILES['wieloryby']['cols'])
    wh = {}
    for r in rows.values():   # suma USD giełdy w dniu; aktywo bez wartości w USD (np. ETH bez kursu) = giełda bez sumy tego dnia (suma częściowa byłaby fałszem)
        k, v = (r[1], r[0]), _f(r[4])
        if k in wh and wh[k] is None:
            continue
        wh[k] = None if v is None else wh.get(k, 0.0) + v
    for (g, day) in sorted(wh):
        sid = 'wh.' + g
        if sid not in out:
            add(sid, 'USD', 'D', 'wh', 'wieloryby.csv')
        put(sid, day, None if wh[(g, day)] is None else round(wh[(g, day)], 2))
    for sid, s in out.items():
        s['d'] = sorted(s['d'])[-SERIA_N:]
        s['n'] = len(s['d']); s['first'] = s['d'][0][0] if s['d'] else None; s['last'] = s['d'][-1][0] if s['d'] else None
    return {'at': NOW.isoformat(), 'credit': CREDIT, 'series': out}



# ------------------------------------------------------------------ v408 (F11Z17): historia pochodnych krypto do testów wstecznych TRENDÓW (dane wejściowe, bez sygnałów) ------
BP_MAKS = [bp.MAKS_PRZEBIEG]   # zapytań o pliki na kontrakt w jednym przebiegu (jednorazowe zasilenie z wiersza poleceń podnosi: narzedzia/backfill_pochodne.py)
BP_PAUZA = [bp.PAUZA]          # s między zapytaniami do tego samego hosta


def _bp_istniejace(nazwa, arch=None):
    spec = FILES[nazwa]
    return list(read_csv(os.path.join(arch or ARCH, spec['file']), spec['cols'])[0].values())


def _bp_zbierz(nazwa, klucze, jeden, fetch, arch, today):
    """Każdy kontrakt (moneta) osobno: błąd jednego nie zabiera wierszy drugiego; wszystkie z błędem i bez żadnego wiersza = błąd źródła (poprzedni plik
    zostaje); z wierszami = zapis pobranych i uwaga w indeksie (ciąg dalszy następnego dnia — zasilenie wznawia się od ostatniego zapisanego dnia)."""
    old = _bp_istniejace(nazwa, arch)
    rows, bledy = [], []
    for k in klucze:
        try:
            rows += jeden(k, old, today, fetch, BP_MAKS[0], BP_PAUZA[0], NOTES)
        except Exception as e:  # noqa
            bledy.append(f'{k}: {e}')
    if bledy and not rows:
        raise RuntimeError('; '.join(bledy))
    if bledy:
        NOTES.append(f'{nazwa}: ' + '; '.join(bledy) + ' — zapisano pobrane wiersze')
    return rows


def src_binance_metrics(today=None, fetch=None, arch=None):
    """Metryki kontraktów wieczystych (otwarte pozycje, stosunki kont i pozycji, kupno/sprzedaż po rynku) — podsumowanie doby UTC; do wczoraj, ale plik doby
    X pojawia się u źródła ok. 07:00 UTC doby X+1, więc o 01:20 UTC najnowszy wiersz to dzień sprzed wczoraj."""
    return _bp_zbierz('binance-metrics', bp.SYMS, bp.nowe_metryki, fetch, arch, today or TODAY)


def src_binance_funding(today=None, fetch=None, arch=None):
    """Stawki finansowania (plik miesięczny, po końcu miesiąca) — suma i ostatnie rozliczenie doby w punktach bazowych."""
    return _bp_zbierz('binance-funding', bp.SYMS, bp.nowe_finansowanie, fetch, arch, today or TODAY)


def src_deribit_dvol(today=None, fetch=None, arch=None):
    """Indeks zmienności opcji BTC i ETH — dzienne świece pełnych dób (otwarcie, maksimum, minimum, zamknięcie)."""
    return _bp_zbierz('deribit-dvol', bp.DVOL_CURS, bp.nowe_dvol, fetch, arch, today or TODAY)


def run(sources, arch=None, prev_index=None):
    """sources: nazwa → funkcja zwracająca wiersze. Zapisuje CSV i indeks.json; zwraca indeks (z listą błędów)."""
    arch = arch or ARCH
    prev = prev_index if isinstance(prev_index, dict) else {}
    pf = prev.get('files') if isinstance(prev.get('files'), dict) else {}
    idx = {'at': NOW.isoformat(), 'credit': CREDIT, 'files': {}, 'errors': [], 'notes': []}
    for name, fn in sources.items():
        spec = FILES[name]
        path = os.path.join(arch, spec['file'])
        old, note = read_csv(path, spec['cols'])
        if note:
            idx['notes'].append(f'{name}: {note}')
        rec = dict(pf.get(name) or {})
        rec.update({'file': spec['file'], 'src': spec['src'], 'cols': spec['cols'], 'key': spec['key']})
        try:
            NOTES.clear()
            rows = fn()
            merged, added, revised = merge(old, rows, spec['cols'], spec['key'])
            if spec.get('cap') and len(merged) > spec['cap']:   # v536: tylko ostatnie `cap` kluczy (kluczem pierwszym jest dzień) — najstarsze wypadają
                merged = {k: merged[k] for k in sorted(merged)[-spec['cap']:]}
            write_csv(path, spec['cols'], merged)
            keys = sorted(merged)
            rec.update({'ok': True, 'at': NOW.isoformat(), 'rows': len(merged), 'first': keys[0][0] if keys else None, 'last': keys[-1][0] if keys else None,
                        'added': added, 'revised': revised, 'revisions_total': int(rec.get('revisions_total') or 0) + revised, 'fetched': len(rows)})
            if NOTES:
                idx['notes'].append(f'{name}: ' + '; '.join(zd.mask(x) for x in NOTES)[:300])
            print(f'{name}: {len(rows)} wierszy pobranych, {added} nowych, {revised} zrewidowanych, razem {len(merged)}')
        except Exception as e:  # noqa — źródło osobno; poprzedni plik zostaje nietknięty
            msg = zd.mask(f'{name}: {e}')[:300]
            rec.update({'ok': False, 'error_at': NOW.isoformat(), 'error': msg, 'rows': len(old)})
            idx['errors'].append(msg); print('BŁĄD', msg)
        idx['files'][name] = rec
    os.makedirs(arch, exist_ok=True)
    try:   # widok dla strony z plików na dysku — także gdy część źródeł zawiodła (stare wiersze zostają)
        sj = seria(arch)
        with open(os.path.join(arch, 'seria.json'), 'w', encoding='utf-8') as f:
            json.dump(sj, f, ensure_ascii=False, separators=(',', ':'))
        idx['seria'] = {k: v['n'] for k, v in sj['series'].items()}
    except Exception as e:  # noqa
        idx['errors'].append(zd.mask(f'seria.json: {e}')[:300])
    with open(os.path.join(arch, 'indeks.json'), 'w', encoding='utf-8') as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    return idx


def main():
    key = os.environ.get('FRED_KEY', '').strip()
    if key:
        zd.SECRETS.append(key)
    prev = None
    try:
        with open(os.path.join(ARCH, 'indeks.json'), encoding='utf-8') as f:
            prev = json.load(f)
    except Exception:
        prev = None
    idx = run({'wieloryby': src_wieloryby, 'stablecoiny-eth': src_stable, 'plynnosc': lambda: src_plynnosc(key), 'tic': src_tic,
               'cftc-krypto': src_cftc, 'rentownosci': src_rentownosci,
               'binance-metrics': src_binance_metrics, 'binance-funding': src_binance_funding, 'deribit-dvol': src_deribit_dvol,
               'krypto-dziennik': src_krypto_dziennik, 'swiat-dziennik': src_swiat_dziennik, 'swiat-dziennik-pk': src_swiat_dziennik_pk,
               'surowce-dziennik': src_surowce_dziennik, 'ng-dziennik': src_ng_dziennik, 'fw-dziennik': src_fw_dziennik, 'global-dzien': src_global_dzien,
               'tygodnie': src_tygodnie}, prev_index=prev)
    summ = os.environ.get('GITHUB_STEP_SUMMARY')
    lines = [f'## Archiwum własne — {NOW.isoformat()}', '', '| plik | wiersze | od | do | nowe | rewizje | stan |', '|---|---|---|---|---|---|---|']
    for n, r in idx['files'].items():
        lines.append(f"| {r['file']} | {r.get('rows', '—')} | {r.get('first') or '—'} | {r.get('last') or '—'} | {r.get('added', '—')} | {r.get('revised', '—')} | {'OK' if r.get('ok') else 'BŁĄD: ' + str(r.get('error'))} |")
    if idx['notes']:
        lines += ['', 'Uwagi: ' + ' · '.join(idx['notes'])]
    if summ:
        with open(summ, 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    sys.exit(1 if idx['errors'] else 0)


if __name__ == '__main__':
    main()

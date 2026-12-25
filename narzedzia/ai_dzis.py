#!/usr/bin/env python3
"""v599: „Dziś na rynkach” — krótki tekst po polsku i angielsku napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont i kluczy)
z liczb ekranu „Dziś” (data/dzis-hist.json strony). Kod zamienia plik na proste fakty; AI tylko układa zdania. Każda liczba w tekście AI musi
być w faktach i przy słowie w dobrą stronę (wzrost / spadek, v652), słowa porad (kup/sprzedaj/polecam…) są zakazane — inaczej tekstu nie ma (lepiej brak niż zmyślenie). Wynik: ai/dzis.json
(strona kopiuje go jako data/ai-dzis.json). Zawsze kod 0; powód braku tekstu w logu."""
import datetime as dt
import json
import os
import re
import urllib.request

PLIK = os.path.join('ai', 'dzis.json')
SITE = 'https://capitalflowai-app.github.io'
URL = 'http://127.0.0.1:8080/v1/chat/completions'
MODEL = 'Qwen3-8B'
TIMEOUT_S = 900
MAX_WIEK_H = 36
MAX_ZN = 900
PROBY = 3             # v652: było 2; kolejna próba dostaje powód odrzucenia poprzedniej
NAZWY = {'swiat': 'Akcje na świecie', 'krypto': 'Bitcoin', 'zloto': 'Złoto'}
NAZWY_F_EN = {'swiat': 'Global stocks', 'krypto': 'Bitcoin', 'zloto': 'Gold'}
NAZWY_EN = {'Akcje na świecie': 'global stocks', 'Złoto': 'gold'}   # v600
SLOWA = {'swiat': ('akcj', 'giełd', 'stock', 'equit'), 'krypto': ('bitcoin',), 'zloto': ('złot', 'gold')}   # v652: po czym poznać, że tekst mówi o rynku
STANY = {'G': ('spokojnie', 'calm'), 'Y': ('ruch większy niż zwykle', 'a bigger move than usual'), 'R': ('bardzo duży ruch', 'a very big move')}
OKRES = {1: ('w ostatniej sesji', 'in the last session'), 3: ('w ostatnich 3 sesjach', 'over the last 3 sessions'), 5: ('w ostatnim tygodniu', 'over the past week'),
         21: ('w ostatnim miesiącu', 'over the past month')}   # v652: te same słowa co karta „Temperatura rynku”
OKRES_KR = {1: ('w ostatniej pełnej dobie', 'in the last full day'), 3: ('w ostatnich 3 dniach', 'over the last 3 days'),
            5: ('w ostatnich 5 dniach', 'over the last 5 days'), 21: ('w ostatnich 3 tygodniach', 'over the past 3 weeks')}   # v687: krypto notowane codziennie
NASTROJ = {'EF': ('Wśród inwestorów w krypto panuje skrajny strach.', 'Crypto investors are in extreme fear.'),
           'EG': ('Wśród inwestorów w krypto panuje skrajna chciwość.', 'Crypto investors are in extreme greed.')}
MIES_EN = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
GORA = re.compile(r'wzr(?:o|ó)s|podroża|zyska|zyskuj|w górę|odrobi|zwiększ|\+(?=\d)|\brose\b|\bris(?:e|en|es|ing)\b|\bgain|\bincreas|\bclimb|\bup\b|\brecover', re.I)
DOL = re.compile(r'spad|obniż|zmniejsz|stracił|traci|potania|w dół|poniżej|niżej|(?<![\w\d])[−-](?=\d)|\bf[ae]ll|\bdrop|\bdeclin|\bdecreas|\blos[te]|\bdown\b|\bbelow\b|\blower\b|\bslid', re.I)
TUZ_PO = re.compile(r'\s*%?\s*(?:(poniżej|niżej|below|lower|w dół|down)|(?:powyżej|wyżej|above|higher|w górę|up))\b', re.I)
ZAKAZ = re.compile(r'\bkup(uj|ujcie|ić|ować|no)?\b|\bsprzedaj|\bsprzedawa|\bpolec|\brekomend|\bwarto (kupić|sprzedać|zainwestować)|\bprognoz|'
                   r'\bbuy\b|\bsell\b|\brecommend|\bforecast|\bshould invest', re.I)
LICZBA = re.compile(r'\d+(?:[.,]\d+)?')
SYSTEM = ('Piszesz krótki opis dnia na rynkach dla zwykłych ludzi, którzy nie znają się na finansach. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania i bez nowych liczb); '
          'nie dawaj porad, nie przewiduj przyszłości, nie pisz „kup” ani „sprzedaj”; nie podawaj nazw firm ani źródeł danych; prosto i spokojnie, bez straszenia. '
          'Fakty są gotowe: połącz je w płynny tekst, nie zmieniaj kierunku (wzrost to wzrost, spadek to spadek) ani okresu, wspomnij o każdym rynku z faktów. '
          'Tekst angielski układaj z sekcji <facts_en> i z nazw z sekcji <nazwy_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–5 zdań, "en": ten sam tekst po angielsku}.')
SCHEMAT = {'type': 'object', 'properties': {'pl': {'type': 'string'}, 'en': {'type': 'string'}}, 'required': ['pl', 'en']}


def liczby(t):
    return {x.replace(',', '.').lstrip('0') or '0' for x in LICZBA.findall(str(t))}


def zl(v, d=1):
    return f'{v:.{d}f}'.replace('.', ',')


def nazwy_wydarzen(index_html):
    """Polskie nazwy wydarzeń kalendarza z tego samego słownika co strona (pierwsze wystąpienie klucza = PL)."""
    n = {}
    for k, v in re.findall(r'"kal37[25]\.e\.([a-z0-9_]+)":"([^"]{1,90})"', index_html):
        n.setdefault(k, v)
    return n


def nazwy_wydarzen_en(index_html):
    """v600: angielskie nazwy wydarzeń (drugie wystąpienie klucza w słowniku strony = EN)."""
    n = {}
    for k, v in re.findall(r'"kal37[25]\.e\.([a-z0-9_]+)":"([^"]{1,90})"', index_html):
        n.setdefault(k, []).append(v)
    return {k: v[1] for k, v in n.items() if len(v) > 1}


def slowniczek(j, ev, ev_en):
    """v600: linie „nazwa PL = nazwa EN” dla nazw użytych w faktach (żeby tekst angielski nie miał polskich skrótów, np. EBC)."""
    s = [f'{pl} = {en}' for pl, en in NAZWY_EN.items()]
    for e in (((j or {}).get('a2') or {}).get('cal') or [])[:5]:
        k = str((e or {}).get('k'))
        if ev.get(k) and ev_en.get(k) and f'{ev[k]} = {ev_en[k]}' not in s:
            s.append(f'{ev[k]} = {ev_en[k]}')
    return s


def okres(h, a, en=False):
    w = (OKRES_KR if a == 'krypto' else {}).get(h) or OKRES.get(h)
    return w[int(en)] if w else (f'over the last {h} days' if en else f'w ostatnich {h} dniach')


def data_en(d):
    """„2026-01-29” → „29 January 2026”."""
    return f'{int(d[8:10])} {MIES_EN[int(d[5:7]) - 1]} {d[:4]}'


def czas_pl(t):
    """„2026-12-17T13:15Z” → („2026-12-17”, „14:15”): czas polski jak na całej stronie (v729); czas letni od ostatniej niedzieli marca do ostatniej niedzieli października, 1:00 UTC. Zła data = None."""
    try:
        d = dt.datetime.strptime(t, '%Y-%m-%dT%H:%MZ')
    except ValueError:
        return None
    a, b = (x - dt.timedelta(days=(x.weekday() + 1) % 7) for x in (dt.datetime(d.year, 3, 31, 1), dt.datetime(d.year, 10, 31, 1)))
    d += dt.timedelta(hours=2 if a <= d < b else 1)
    return d.strftime('%Y-%m-%d'), d.strftime('%H:%M')


def fakty(j, now, ev, en=False, znaki=None):
    """Proste zdania z liczbami (lista) albo None, gdy pliku brak, ma zły kształt albo jest za stary. v652: kierunek słowem (wzrost / spadek), okres tymi samymi słowami co karta;
    ocena „bardzo duży ruch” tylko, gdy opisuje TEN ruch (powód „mv”) — kolor trzymany po dawnych ruchach („ho”) to nie ocena dzisiejszej liczby. en=True: te same fakty po angielsku.
    znaki (słownik, opcjonalny) dostaje liczba → +1 / −1 / 0 (0 = ta sama liczba w dwóch kierunkach, nie sprawdzamy)."""
    i, zn = int(en), {} if znaki is None else znaki

    def znak(t, s):
        for x in liczby(t):
            zn[x] = s if zn.get(x, s) == s else 0
    try:
        at = dt.datetime.fromisoformat(j['at'])
        if j.get('v') != 1 or not 0 <= (now - at).total_seconds() / 3600 <= MAX_WIEK_H:
            return None
        f = []
        for a in NAZWY:
            x, nz = (j.get('a1') or {}).get(a) or {}, (NAZWY_F_EN if en else NAZWY)[a]
            for tryb in ('i', 't'):
                s = x.get(tryb) or {}
                if isinstance(s.get('p'), (int, float)) and isinstance(s.get('h'), int) and s.get('s') in STANY:
                    v = f'{abs(s["p"]):.1f}' if en else zl(abs(s['p']))
                    k = ('up' if en else 'wzrost o') if s['p'] > 0 else ('down' if en else 'spadek o') if s['p'] < 0 else ('changed by' if en else 'zmiana o')
                    oc = f' ({STANY[s["s"]][i]})' if s.get('k', 'mv') == 'mv' and (s['s'] != 'G' or not isinstance(s.get('x'), (int, float)) or s['x'] < 1.5) else ''
                    f.append(f'{nz}: {k} {v}% {okres(s["h"], a, en)}{oc}.')
                    if s['p']:
                        znak(v, 1 if s['p'] > 0 else -1)
                if tryb == 'i' and a == 'krypto' and s.get('k') == 'fg' and s.get('z') in NASTROJ:
                    f.append(NASTROJ[s['z']][i])
            r = ((((j.get('a3') or {}).get('rec') or {}).get('a') or {}).get(a) or {}).get('now') or {}
            if isinstance(r.get('p'), (int, float)) and r['p'] < 0 and isinstance(r.get('pk'), str):
                v = f'{abs(r["p"]):.1f}' if en else zl(abs(r['p']))
                f.append(f'{nz}: {v}% below the highest price of {data_en(r["pk"])}.' if en else
                         f'{nz}: {v}% poniżej najwyższej ceny z dnia {r["pk"][8:10]}.{r["pk"][5:7]}.{r["pk"][:4]}.')
                znak(v, -1)
        for e in ((j.get('a2') or {}).get('cal') or [])[:5]:
            t, nazwa = str(e.get('t', '')), ev.get(str(e.get('k')))
            c = czas_pl(t) if nazwa and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z', t) else None
            if c and t > now.strftime('%Y-%m-%dT%H:%MZ'):   # v731: bez wydarzeń, które już były
                f.append(f'In the calendar: {data_en(c[0])[:-5]} at {c[1]} (Polish time) — {nazwa}.' if en else f'W kalendarzu: {c[0][8:10]}.{c[0][5:7]} o {c[1]} (czas polski) — {nazwa}.')
        return f or None
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None


BTC_CZAS = {'spadły': 'spadł', 'wzrosły': 'wzrósł', 'urosły': 'urósł', 'zyskały': 'zyskał', 'straciły': 'stracił', 'potaniały': 'potaniał', 'podrożały': 'podrożał', 'są': 'jest'}
RX_BTC = re.compile(r'\b([Bb])itcoiny((?: [^\s,.;]+){0,5}?) (' + '|'.join(BTC_CZAS) + r')\b')
RX_BTC_ALE = re.compile(r'(\b[Bb]itcoin [^.;!?]*?, (?:ale|lecz|jednak)(?: (?!akcje|obligacje|ceny|kryptowaluty|indeksy|fundusze)[^\s,.;]+){0,6}?) (' + '|'.join(BTC_CZAS) + r')\b')


def popraw(tekst, jz):
    """v652: drobne, pewne poprawki zapisu. EN: „1,9%” → „1.9%”, „18.12” → „18 December”; PL: „w ostatnich pięciu dni” → „dniach”, v658: „w Tajwanie” → „na Tajwanie”, v662: „bitcoiny spadły” → „bitcoin spadł”."""
    if not isinstance(tekst, str):
        return tekst
    if jz == 'en':
        tekst = re.sub(r'(?<=\d),(?=\d(?!\d))', '.', tekst)
        return re.sub(r'(?<![\d.,])(\d{2})\.(0[1-9]|1[0-2])(?![\d%]|[.,]\d)', lambda m: f'{int(m[1])} {MIES_EN[int(m[2]) - 1]}' if 1 <= int(m[1]) <= 31 else m[0], tekst)
    tekst = re.sub(r'\b([Ww]) Tajwanie\b', lambda m: ('Na' if m[1] == 'W' else 'na') + ' Tajwanie', tekst)
    tekst = re.sub(r'\b([Ww]) ostatnich (\w+) dni\b', r'\1 ostatnich \2 dniach', tekst)
    tekst = re.sub(r'\b([Ww]) tych samych dni\b', r'\1 tych samych dniach', tekst)
    tekst = RX_BTC.sub(lambda m: f'{m[1]}itcoin{m[2]} {BTC_CZAS[m[3]]}', tekst)
    tekst = RX_BTC_ALE.sub(lambda m: f'{m[1]} {BTC_CZAS[m[2]]}', tekst)
    return re.sub(r'\b([Ww]) ostatnich (\w+) sesji\b', r'\1 ostatnich \2 sesjach', tekst)


def kierunek(tekst, znaki, gora=GORA, dol=DOL):
    """v652: liczba ze znanym znakiem musi stać przy słowie w tę samą stronę (najbliższe przed nią w zdaniu, a gdy takiego brak — najbliższe po niej). Powód odrzucenia albo None."""
    for zd in re.split(r'(?<=[.!?;])\s+', str(tekst)):
        sl = sorted([(m.start(), 1) for m in gora.finditer(zd)] + [(m.start(), -1) for m in dol.finditer(zd)])
        for m in LICZBA.finditer(zd):
            s = znaki.get(next(iter(liczby(m[0]))))
            if not s:
                continue
            przed, po = [z for p, z in sl if p < m.start()], [z for p, z in sl if p > m.start()]
            tuz = TUZ_PO.match(zd, m.end())   # „…i jest 31,6% poniżej szczytu”: słowo tuż po liczbie ma pierwszeństwo
            jest = (-1 if tuz[1] else 1) if tuz else przed[-1] if przed else po[0] if po else 0
            if jest != s:
                return f'kierunek przy {m[0]}: {"brak słowa" if not jest else "odwrotny"}'
    return None


DZIEL = re.compile(r'[;()]|,(?!\d)|\s[—–-]\s|\s(?:a|ale|lecz|jednak|natomiast|podczas gdy|and|but|while|whereas|though|although)\s', re.I)   # v686: granica części zdania


def bez_liczby(tekst, znaki, gora=GORA, dol=DOL):
    """v686: słowo kierunku, przy którym nie stoi żadna liczba z faktów w tę samą stronę (22.12.2026: „co oznacza znaczny spadek w porównaniu do tydzień
    wcześniej”, gdy wskaźnik wzrósł z 5 do 12) — takiego twierdzenia nie da się sprawdzić, więc tekst odpada. Powód albo None."""
    for zd in re.split(r'(?<=[.!?;])\s+', str(tekst)):
        sl = sorted([(m.start(), 1) for m in gora.finditer(zd)] + [(m.start(), -1) for m in dol.finditer(zd)])
        lb = [(m.start(), m.end(), znaki[x]) for m in LICZBA.finditer(zd) for x in [next(iter(liczby(m[0])))] if x in znaki]
        razem = lambda a, b: not DZIEL.search(zd[min(a, b):max(a, b)])   # noqa: E731
        ma = set()   # słowa, które mają swoją liczbę (ten sam wybór co w kierunek())
        for p, k, s in lb:
            przed, po = [x for x in sl if x[0] < p], [x for x in sl if x[0] > p]
            x = po[0] if po and TUZ_PO.match(zd, k) else przed[-1] if przed else po[0] if po else None
            if x and s in (0, x[1]):
                ma.add(x)
        for x in sl:
            if not (x in ma or any(y[1] == x[1] and razem(x[0], y[0]) for y in ma) or any(s in (0, x[1]) and razem(x[0], p) for p, _, s in lb)):
                return f'kierunek bez liczby: „{re.match(r"[^ ,.;:!?]+", zd[x[0]:])[0]}”'
    return None


def strony(tekst, znaki, gora=GORA, dol=DOL):
    """v686: obie kontrole kierunku — liczba przy złym słowie i słowo bez liczby. Powód albo None."""
    return kierunek(tekst, znaki, gora, dol) or bez_liczby(tekst, znaki, gora, dol)


def brakujace(tekst, j):
    """v679: wszystkie rynki, których zmiana jest w faktach, a tekst o nich milczy (klucze NAZWY, w kolejności faktów)."""
    out = []
    for a, sl in SLOWA.items():
        x = (j.get('a1') or {}).get(a) or {}
        if any(isinstance((x.get(m) or {}).get('p'), (int, float)) for m in ('i', 't')) and not any(s in str(tekst).lower() for s in sl):
            out.append(a)
    return out


def brak_rynku(tekst, j):
    """v652: rynek, którego zmiana jest w faktach, a tekst o nim milczy. Powód albo None."""
    b = brakujace(tekst, j)
    return f'pominięty rynek: {NAZWY[b[0]]}' if b else None


def uzupelnij(w, j, f, fe):
    """v679: model we wszystkich próbach pominął rynek z faktów (22.12.2026: trzy razy bez Bitcoina po −24% w miesiącu), a poza tym tekst był dobry —
    dopisujemy ten rynek zdaniem złożonym przez kod wprost z linii faktów tego rynku (te same liczby, kierunki i okresy co w faktach; lepsze niż brak
    całego tekstu). f / fe — fakty po polsku / angielsku. → {'pl', 'en'} albo None, gdy dla pominiętego rynku nie ma linii faktów."""
    out = {}
    for k, F, N, i in (('pl', f, NAZWY, ' i '), ('en', fe, NAZWY_F_EN, ' and ')):
        t = str(w.get(k) or '').strip()
        for a in brakujace(t, j):
            pre = N[a] + ': '
            cz = [x[len(pre):].rstrip('.') for x in (F or []) if isinstance(x, str) and x.startswith(pre)]
            if not cz:
                return None
            t += ('' if t.endswith(('.', '!', '?')) else '.') + ' ' + pre + i.join(cz) + '.'
        out[k] = t
    return out


# v701: zdanie o zmianie bez okresu („Na Tajwanie … kupili akcje za około 1,4 mld USD”) — okres dopisuje program z faktów, nie model
MIES_PL_D = ('stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia', 'września', 'października', 'listopada', 'grudnia')
MA_OKRES = {False: re.compile(r'\b(?:dni|dniach|dniami|dób|dob\w*|sesj\w*|tydzień|tygodni\w*|miesi\w*|kwarta\w*|rok|roku|okres\w*|czasie)\b', re.I),
            True: re.compile(r'\b(?:days?|sessions?|weeks?|months?|quarters?|years?|hours?|periods?|same time)\b', re.I)}
RX_FAKT = re.compile(r'([^,:]+), ([^:]+): (.+)', re.S)   # linia faktów: „Tajwan, 5 ostatnich sesji (do 22.12): inwestorzy z zagranicy kupili …”
WLASNE = re.compile(r'(?:Tajwa|Hong|Turc|Indi|Brazyl|Chin|Taiwan|T[uü]rk|Brazil|ETF|USD)')   # zdanie zaczęte nazwą własną — wielka litera zostaje


def okres_faktu(o, en=False):
    """„5 ostatnich sesji (do 22.12)” → „W ciągu 5 ostatnich sesji (do 22 grudnia)”, „tydzień do 11.12” → „W tygodniu do 11 grudnia”; EN: „Over the last 5 sessions
    (to 22 December),”. Nieznany zapis = None."""
    o = o.strip()
    if en:
        return f'Over the {o},' if re.match(r'last \d+ (?:days|sessions)\b', o) else f'In the {o},' if o.startswith('week to ') else None
    o = re.sub(r'\b(\d{2})\.(0[1-9]|1[0-2])\b', lambda m: f'{int(m[1])} {MIES_PL_D[int(m[2]) - 1]}', o)
    if o.startswith('tydzień do '):
        return 'W tygodniu do ' + o[len('tydzień do '):]
    m = re.match(r'(\d+) ostatni(?:ch|e) (dni|sesji|sesje)\b(.*)', o)
    return f'W ciągu {m[1]} ostatnich {"dni" if m[2] == "dni" else "sesji"}{m[3]}' if m else None


def dopisz_okres(tekst, F, en=False):
    """Zdanie z liczbą z faktów, ale bez okresu, dostaje na początku okres z linii faktów, z której jest ta liczba. Ten sam okres w kolejnym zdaniu =
    „W tym samym czasie”. Liczba pasująca do dwóch linii o różnych okresach = decyduje nazwa kraju lub waluty; dalej niejasne = zdanie bez zmian."""
    L = []
    for x in F or []:
        m = RX_FAKT.fullmatch(str(x).strip())
        if m:   # druga część po „;” ma własny okres („…; 22 ostatnie sesje: wypłynęło 4,7 mld USD”)
            cz = m[3].split('; ', 1)
            L.append((m[1], m[2], liczby(cz[0])))
            if len(cz) > 1 and ': ' in cz[1]:
                L.append((m[1], *[f(y) for f, y in zip((str, liczby), cz[1].split(': ', 1))]))
    bez = lambda t: re.sub(r'\s', '', t).lower()   # noqa: E731 — „Hong Kongu” = „Hongkong”
    cz, poprz = re.split(r'(?<=[.!?])(\s+)(?=[A-ZĄĆĘŁŃÓŚŹŻ])', str(tekst)), None
    for i in range(0, len(cz), 2):
        zd, nr = cz[i], liczby(cz[i])
        kand = [] if MA_OKRES[en].search(zd) else [x for x in L if x[2] & nr]
        if len({x[1] for x in kand}) > 1:
            kand = [x for x in kand if bez(x[0])[:5] in bez(zd)]
        o = okres_faktu(kand[0][1], en) if len({x[1] for x in kand}) == 1 else None
        if not o:
            poprz = None
            continue
        pocz = ('Over the same period,' if en else 'W tym samym czasie') if o == poprz else o
        cz[i] = pocz + ' ' + (zd if WLASNE.match(zd) else zd[:1].lower() + zd[1:])
        poprz = o
    return ''.join(cz)


# v756: okres bez dnia końca („W ciągu 5 ostatnich sesji wypłynęło …”) — dzień dopisuje program z faktów (obok w tabeli bywa już nowsza sesja)
RX_OKR = {False: re.compile(r'\b(?:(\d+) ostatni(?:ch|e)|ostatni(?:ch|e) (\d+)) (dni|sesj)\w*', re.I), True: re.compile(r'\blast (\d+) (day|session)s\b', re.I)}
RX_DO = {False: re.compile(r'\(do (\d{2})\.(0[1-9]|1[0-2])\)'), True: re.compile(r'\(to (\d{1,2} [A-Z][a-z]+)\)')}
MA_DZIEN = {False: re.compile(r'\b\d{1,2} (?:' + '|'.join(MIES_PL_D) + r')\b|\b\d{2}\.\d{2}\b', re.I),
            True: re.compile(r'\b\d{1,2} (?:' + '|'.join(MIES_EN) + r')\b|\b(?:' + '|'.join(MIES_EN) + r') \d{1,2}\b')}


def dopisz_date(tekst, F, en=False):
    """„W ciągu 5 ostatnich sesji wypłynęło 351 mln USD” → „W ciągu 5 ostatnich sesji (do 23 grudnia) wypłynęło …”: dzień z linii faktów o tym samym okresie i tej samej
    liczbie. Raz na ciąg zdań o tym samym okresie; zdanie z dniem, bez okresu albo pasujące do dwóch różnych dni = bez zmian."""
    klucz = lambda o: tuple(x.lower() for x in o.groups() if x)   # noqa: E731 — (liczba, „dni” / „sesj”)
    L = []
    for x in F or []:
        m = RX_FAKT.fullmatch(str(x).strip()); d = RX_DO[en].search(m[2]) if m else None
        if not d:
            continue
        dz = d[1] if en else f'{int(d[1])} {MIES_PL_D[int(d[2]) - 1]}'
        for o, w in [(m[2], m[3].split('; ', 1)[0])] + [tuple(y.split(': ', 1)) for y in m[3].split('; ', 1)[1:] if ': ' in y]:
            r = RX_OKR[en].search(o)
            if r:
                L.append((klucz(r), dz, liczby(w)))
    cz, poprz = re.split(r'(?<=[.!?])(\s+)(?=[A-ZĄĆĘŁŃÓŚŹŻ])', str(tekst)), None
    for i in range(0, len(cz), 2):
        zd = cz[i]; r = RX_OKR[en].search(zd)
        dni = {x[1] for x in L if x[0] == klucz(r) and x[2] & liczby(zd)} if r else set()
        if len(dni) != 1:
            poprz = None
            continue
        ten = (klucz(r), *dni)
        if ten != poprz and not MA_DZIEN[en].search(zd):
            cz[i] = f'{zd[:r.end()]} ({"to" if en else "do"} {ten[1]}){zd[r.end():]}'
        poprz = ten
    return ''.join(cz)


def z_okresem(tekst, F, en, kontrola):
    """dopisz_okres i dopisz_date, ale tylko gdy wynik przechodzi te same kontrole co tekst (kontrola(t) → powód albo None); inaczej tekst bez zmian."""
    if not isinstance(tekst, str):
        return tekst
    for krok in (dopisz_okres, dopisz_date):
        t = krok(tekst, F, en)
        if t != tekst and not kontrola(t):
            tekst = t
    return tekst


def sprawdz(tekst, dozwolone):
    """Powód odrzucenia albo None."""
    if not isinstance(tekst, str) or not 40 <= len(tekst.strip()) <= MAX_ZN:
        return 'zła długość'
    if ZAKAZ.search(tekst):
        return 'słowo porady'
    obce = sorted(liczby(tekst) - dozwolone)
    return f'liczby spoza danych: {", ".join(obce[:5])}' if obce else None


def post(cialo, timeout=TIMEOUT_S):
    req = urllib.request.Request(URL, data=json.dumps(cialo).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': 'CapitalFlowAI-ai-dzis/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def zapisz(root, now, j, w):
    os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
    with open(os.path.join(root, PLIK), 'w', encoding='utf-8') as fh:
        json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'day': j.get('day'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': MODEL},
                  fh, ensure_ascii=False)


def main(root='.', now=None, get=get_json, ask=post, log=print, site=SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        j = get(f'{site}/data/dzis-hist.json')
        with open(os.path.join(root, 'index.html'), encoding='utf-8') as fh:
            html = fh.read()
        ev, ev_en = nazwy_wydarzen(html), nazwy_wydarzen_en(html)
        zn = {}
        f = fakty(j, now, ev, znaki=zn)
        if not f:
            log('ai dziś: brak świeżych danych ekranu „Dziś” — bez tekstu'); return 0
        fe = fakty(j, now, {**ev, **ev_en}, en=True) or []
        tekst_f = '\n'.join(f); tekst_en = '\n'.join(fe); slow = '\n'.join(slowniczek(j, ev, ev_en)); dozw = liczby(tekst_f) | liczby(slow)
        for dd, mm in re.findall(r'\b(\d{2})\.(\d{2})\b', tekst_f):   # data „15.12” może paść jako „15 grudnia” / „December 15”
            dozw |= {dd.lstrip('0'), mm.lstrip('0')}
        uwaga, kand = '', None   # v679: kand — pierwszy tekst, któremu brakowało tylko rynku
        for proba in range(1, PROBY + 1):
            odp = ask({'model': MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>\n<nazwy_en>\n{slow}\n</nazwy_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai dziś: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: popraw(w.get(k), k) for k in ('pl', 'en')} if isinstance(w, dict) else {}
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [sprawdz(w.get(k), dozw) or strony(w.get(k), zn) or brak_rynku(w.get(k), j)] if p]
            if zle and kand is None and not any(sprawdz(w.get(k), dozw) or strony(w.get(k), zn) for k in ('pl', 'en')):
                kand = w
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'   # v652: model wie, co było źle
                log(f'ai dziś: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            zapisz(root, now, j, w); log(f'ai dziś: zapisano {PLIK} (próba {proba}; {len(f)} faktów)'); return 0
        w = uzupelnij(kand, j, f, fe) if kand else None   # v679: ostatnia deska — rynek dopisany zdaniem z faktów, potem te same trzy kontrole
        zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [sprawdz(w.get(k), dozw) or strony(w.get(k), zn) or brak_rynku(w.get(k), j)] if p] if w else ['brak']
        if not zle:
            nm = ', '.join(NAZWY[a] for a in brakujace(kand.get('pl'), j) + [a for a in brakujace(kand.get('en'), j) if a not in brakujace(kand.get('pl'), j)])
            zapisz(root, now, j, w); log(f'ai dziś: zapisano {PLIK} — pominięty rynek ({nm}) dopisany zdaniem z faktów'); return 0
        log('ai dziś: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h)')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'ai dziś: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Dziś::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

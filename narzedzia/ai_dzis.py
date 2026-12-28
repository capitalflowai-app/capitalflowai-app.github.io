#!/usr/bin/env python3
"""v599: „Dziś na rynkach” — krótki tekst po polsku i angielsku napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont i kluczy)
z liczb ekranu „Dziś” (data/dzis-hist.json strony). Kod zamienia plik na proste fakty; AI tylko układa zdania. Każda liczba w tekście AI musi
być w faktach i przy słowie w dobrą stronę (wzrost / spadek, v652), słowa porad (kup/sprzedaj/polecam…) są zakazane — inaczej tekstu nie ma (lepiej brak niż zmyślenie).
v773: liczba musi też pasować do swojej jednostki, nazwy, okresu i dnia, a za zdania odrzucone we wszystkich próbach wchodzą gotowe zdania z faktów. Wynik: ai/dzis.json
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
TUZ_PO = re.compile(r'\s*(?:%|(?:mln|mld|bln|million|billion|trillion)\b)?\s*(?:(?:USD|EUR|zł)\b)?\s*(?:(poniżej|niżej|mniej|below|lower|less|w dół|down)|(powyżej|wyżej|więcej|above|higher|more|w górę|up))\b', re.I)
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

# v834: nazwa kraju w mianowniku po „w”, „do”, „z” (28.12.2026: „W Brazylia w ostatnich pięciu dniach…”) → (miejscownik, dopełniacz)
KRAJ_ODM = {'Brazylia': ('Brazylii', 'Brazylii'), 'Turcja': ('Turcji', 'Turcji'), 'Polska': ('Polsce', 'Polski'), 'Indie': ('Indiach', 'Indii'), 'Tajwan': ('Tajwanie', 'Tajwanu'),
            'strefa euro': ('strefie euro', 'strefy euro'), 'Strefa euro': ('strefie euro', 'strefy euro')}
RX_KRAJ_M = re.compile(r'\b([Ww]|[Dd]o|[Zz]) (' + '|'.join(KRAJ_ODM) + r')\b')


def odmien(t):
    return RX_KRAJ_M.sub(lambda m: f'{m[1]} {KRAJ_ODM[m[2]][m[1] not in "Ww"]}', t)


def popraw(tekst, jz):
    """v652: drobne, pewne poprawki zapisu. EN: „1,9%” → „1.9%”, „18.12” → „18 December”; PL: „w ostatnich pięciu dni” → „dniach”, v658: „w Tajwanie” → „na Tajwanie”, v662: „bitcoiny spadły” → „bitcoin spadł”, v777: „w 22 poprzednich sesjach” → „ostatnich”, v834: „W Brazylia” → „W Brazylii”."""
    if not isinstance(tekst, str):
        return tekst
    if jz == 'en':
        tekst = RX_POPRZ[True].sub(lambda m: 'Last' if m[1] == 'P' else 'last', re.sub(r'(?<=\d),(?=\d(?!\d))', '.', tekst))
        return re.sub(r'(?<![\d.,])(\d{2})\.(0[1-9]|1[0-2])(?![\d%]|[.,]\d)', lambda m: f'{int(m[1])} {MIES_EN[int(m[2]) - 1]}' if 1 <= int(m[1]) <= 31 else m[0], tekst)
    tekst = RX_POPRZ[False].sub(lambda m: ('O' if m[1] == 'P' else 'o') + 'statni' + m[2], tekst)
    tekst = odmien(tekst)   # przed „w Tajwanie” → „na Tajwanie”
    tekst = re.sub(r'\b([Ww]) Tajwanie\b', lambda m: ('Na' if m[1] == 'W' else 'na') + ' Tajwanie', tekst)
    tekst = re.sub(r'\b([Ww]) ostatnich (\w+) dni\b', r'\1 ostatnich \2 dniach', tekst)
    tekst = re.sub(r'\b([Ww]) tych samych dni\b', r'\1 tych samych dniach', tekst)
    tekst = RX_BTC.sub(lambda m: f'{m[1]}itcoin{m[2]} {BTC_CZAS[m[3]]}', tekst)
    tekst = RX_BTC_ALE.sub(lambda m: f'{m[1]} {BTC_CZAS[m[2]]}', tekst)
    return re.sub(r'\b([Ww]) ostatnich (\w+) sesji\b', r'\1 ostatnich \2 sesjach', tekst)


def liczby_zd(zd):
    """v773: liczby zdania poza datami, godzinami i liczbą dni albo sesji — „do 20 grudnia” to nie „20 mln USD”."""
    zajete = [x[:2] for en in (False, True) for x in daty(zd, en) + okresy(zd, en)] + [m.span() for m in re.finditer(r'\d{1,2}:\d{2}', zd)]
    return [m for m in LICZBA.finditer(zd) if not any(a <= m.start() < b for a, b in zajete)]


def slowo(zd, sl, a, b):
    """v773: słowo kierunku (miejsce, znak) należące do liczby zd[a:b] albo None: tuż po niej („31,6% poniżej”), najbliższe przed nią w tej samej części zdania, najbliższe po niej w tej części,
    a dopiero potem najbliższe przed nią i po niej w całym zdaniu. Do v772 liczyło się słowo przed liczbą, więc „20 mln napłynęło, a 3,2 mld wypłynęło” odpadało jako odwrotny kierunek."""
    przed, po = [x for x in sl if x[0] < a][::-1], [x for x in sl if x[0] > a]
    tuz = TUZ_PO.match(zd, b)
    if tuz:
        return tuz.start(1 if tuz[1] else 2), (-1 if tuz[1] else 1)
    ta = lambda x: not DZIEL_K.search(zd[min(a, x[0]):max(a, x[0])])   # noqa: E731
    return next(iter([x for x in przed if ta(x)] or [x for x in po if ta(x)] or przed or po), None)


def kierunek(tekst, znaki, gora=GORA, dol=DOL):
    """v652: liczba ze znanym znakiem musi stać przy słowie w tę samą stronę (które słowo do niej należy, mówi slowo()). Powód odrzucenia albo None."""
    for zd in re.split(r'(?<=[.!?;])\s+', str(tekst)):
        sl = slowa(zd, gora, dol)
        for m in liczby_zd(zd):
            s = znaki.get(next(iter(liczby(m[0]))))
            x = slowo(zd, sl, *m.span()) if s else None
            if s and (not x or x[1] != s):
                return f'kierunek przy {m[0]}: {"odwrotny" if x else "brak słowa"}'
    return None


DZIEL = re.compile(r'[;()]|,(?!\d)|\s[—–-]\s|\s(?:a|ale|lecz|jednak|natomiast|podczas gdy|and|but|while|whereas|though|although)\s', re.I)   # v686: granica części zdania
DZIEL_K = re.compile(DZIEL.pattern + r'|\s(?:i|oraz)\s', re.I)   # v773: przy wyborze słowa kierunku także „i”


def bez_liczby(tekst, znaki, gora=GORA, dol=DOL):
    """v686: słowo kierunku, przy którym nie stoi żadna liczba z faktów w tę samą stronę (22.12.2026: „co oznacza znaczny spadek w porównaniu do tydzień
    wcześniej”, gdy wskaźnik wzrósł z 5 do 12) — takiego twierdzenia nie da się sprawdzić, więc tekst odpada. Powód albo None."""
    for zd in re.split(r'(?<=[.!?;])\s+', str(tekst)):
        sl = slowa(zd, gora, dol)
        lb = [(m.start(), m.end(), znaki[x]) for m in liczby_zd(zd) for x in [next(iter(liczby(m[0])))] if x in znaki]
        razem = lambda a, b: not DZIEL.search(zd[min(a, b):max(a, b)])   # noqa: E731
        ma = set()   # słowa, które mają swoją liczbę (ten sam wybór co w kierunek())
        for p, k, s in lb:
            x = slowo(zd, sl, p, k)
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
    """dopisz_okres i dopisz_date, ale tylko gdy wynik przechodzi te same kontrole co tekst (kontrola(t) → powód albo None); inaczej tekst bez zmian. v773: tekst, który i tak odpada z innego powodu,
    też dostaje okres — jego dobre zdania mogą zostać (zloz())."""
    if not isinstance(tekst, str):
        return tekst
    for krok in (dopisz_okres, dopisz_date):
        t = krok(tekst, F, en)
        if t != tekst and (not kontrola(t) or kontrola(tekst)):
            tekst = t
    return tekst


# ===== v773: czy liczba stoi przy swojej jednostce, nazwie, okresie, dniu i kierunku =====
# Do v772 teksty „Dziś”, „Zagranica” i „Krypto” sprawdzały tylko, czy liczba jest w faktach i czy słowo przed nią ma dobry kierunek. „20 mld” zamiast „20 mln”, zamienione monety albo kraje i zły
# okres przechodziły, a dobre zdanie „20 mln napłynęło, a 3,2 mld wypłynęło” odpadało i 25.12.2026 karta krypto nie dostała nowego tekstu.
JEDN = {'%': '%', 'procent': '%', 'percent': '%', 'per cent': '%', 'mln': 'M', 'milion': 'M', 'million': 'M', 'mld': 'B', 'miliard': 'B', 'billion': 'B', 'bln': 'T', 'bilion': 'T', 'trillion': 'T'}
_J = '(' + '|'.join(re.escape(x) for x in JEDN) + ')'
RX_KWOTA = re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*' + _J, re.I)
RX_WSPOLNA = re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)?)(?=\s+(?:i|oraz|and)\s+(?:około\s+|about\s+)?\d+(?:[.,]\d+)?\s*' + _J + ')', re.I)   # „za 457 i 357 mln USD”
SLOWNIE = {'jeden': 1, 'jednej': 1, 'dwa': 2, 'dwie': 2, 'dwóch': 2, 'trzy': 3, 'trzech': 3, 'cztery': 4, 'czterech': 4, 'pięć': 5, 'pięciu': 5, 'sześć': 6, 'sześciu': 6, 'siedem': 7, 'siedmiu': 7,
           'osiem': 8, 'ośmiu': 8, 'dziesięć': 10, 'dziesięciu': 10, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'ten': 10}
_N = r'(\d+|' + '|'.join(SLOWNIE) + ')'
RX_CZAS = {False: re.compile(r'(?:\b' + _N + r'\s+)?(?:(?:ostatni\w*|poprzedni\w*|pełn\w*)\s+)*(?:\b' + _N + r'\s+)?(?:(?:ostatni\w*|pełn\w*)\s+)*\b(sesj\w*|dni|dniach|dniami|dniu|dob(?:a|y|ę|ą|ie|ach)|dób|tydzień|tygodni\w*|miesi[ąę]c\w*|roku?)\b', re.I),
           True: re.compile(r'(?:\b' + _N + r'\s+)?(?:(?:last|past|previous|full|trading)\s+)*(?:\b' + _N + r'\s+)?(?:(?:last|full|trading)\s+)*\b(sessions?|days?|weeks?|months?|years?)\b', re.I)}
RX_POPRZ = {False: re.compile(r'(?<!niż w )(?<!niż )\b([Pp])oprzedni(\w*)(?=\s+(?:' + _N + r'\s+)?(?:pełn\w*\s+)?(?:sesj|dni|dob|dób|tydzie|tygodni|miesi|rok))'),   # v777: wszystkie fakty mówią o ostatnich dniach i sesjach
            True: re.compile(r'(?<!than the )(?<!than in the )(?<!than over the )\b([Pp])(?:revious|rior|receding)(?=\s+(?:' + _N + r'\s+)?(?:full\s+|trading\s+)?(?:sessions?|days?|weeks?|months?|years?)\b)')}
RX_TEN_SAM = re.compile(r'\bt(?:ym|ych|ego) sam\w*|\bsame\b|\bw tym (?:czasie|okresie)\b|\b[wz] tych dni(?:ach)?\b|\b(?:that|this) period\b|\bthose days\b', re.I)   # „w tym samym czasie”, „over the same period”
RX_GRAN = {False: re.compile(r'[;:()]|,(?!\d)|\s[—–-]\s|\s(?:a|ale|lecz|jednak|natomiast|podczas gdy|zaś|choć|chociaż|i|oraz)\s', re.I),
           True: re.compile(r'[;:()]|,(?!\d)|\s[—–-]\s|\s(?:and|but|while|whereas|though|although|yet)\s', re.I)}   # granice części zdania
RX_PAPIER = {'a': re.compile(r'\bakcj\w*|\bstocks?\b|\bequit\w*|\bshares?\b', re.I), 'o': re.compile(r'\bobligacj\w*|\bbonds?\b', re.I)}
RX_SZCZYT = re.compile(r'poniżej|niżej|najwyższ|szczyt|\bbelow\b|\blower than\b|\bhighest\b|\bpeak\b', re.I)
RX_ETF = re.compile(r'\bETF|\bfundusz|\bfunds?\b', re.I)
RX_KALENDARZ = re.compile(r'kalendarz|calendar', re.I)
RX_ZDANIE = re.compile(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9])')
KTO = {'swiat': re.compile(r'\bakcj\w*|\bgiełd\w*|\bindeks\w*|\bstocks?\b|\bequit\w*|\bshares?\b', re.I), 'krypto': re.compile(r'\bbitcoin\w*', re.I), 'zloto': re.compile(r'\bzłot(?:o|a|u|em)\b|\bgold\b', re.I)}


def zdania(t):
    return [z for z in RX_ZDANIE.split(str(t or '').strip()) if z]


def kwoty(zd):
    """Liczby z jednostką: [(początek, koniec, wartość, jednostka)] w kolejności z tekstu."""
    return sorted((m.start(), m.end(), float(m[1].replace(',', '.')), JEDN[m[2].lower()]) for rx in (RX_KWOTA, RX_WSPOLNA) for m in rx.finditer(zd))


def okresy(zd, en=False):
    """Okresy w zdaniu: [(początek, koniec, (rodzaj, ile))]; tydzień = 7 dni, sesje osobno. „W tych samych dniach” i „2026 roku” to nie okres."""
    out = []
    for m in RX_CZAS[en].finditer(zd):
        n = (m[1] or m[2] or '1').lower()
        n, j = int(n) if n.isdigit() else SLOWNIE[n], m[3].lower()
        if n > 400 or RX_TEN_SAM.search(zd[max(0, m.start(3) - 14):m.end()]):
            continue
        r = 's' if j.startswith(('sesj', 'session')) or 'trading' in m[0].lower() else 'm' if j.startswith(('mies', 'month')) else 'r' if j.startswith(('rok', 'year')) else 'd'
        out.append((m.start(), m.end(), (r, n * (7 if j.startswith(('tydz', 'tyg', 'week')) else 1))))
    return out


def daty(zd, en=False):
    """Dni w zdaniu: [(początek, koniec, (dzień, miesiąc))]."""
    if en:
        n = '|'.join(MIES_EN)
        return [(m.start(), m.end(), (int(m[1] or m[4]), MIES_EN.index(m[2] or m[3]) + 1)) for m in re.finditer(rf'\b(\d{{1,2}}) ({n})\b|\b({n}) (\d{{1,2}})\b', zd)]
    n = '|'.join(MIES_PL_D)
    return [(m.start(), m.end(), (int(m[1]), int(m[2]) if m[2] else MIES_PL_D.index(m[3].lower()) + 1)) for m in re.finditer(rf'(?<![\d.,])(\d{{1,2}})(?:\.(0[1-9]|1[0-2])(?!\d|%|\s*(?:mln|mld|bln|million|billion|trillion))|\s+({n})\b)', zd, re.I)]


def nazwy(zd, wzory):
    return sorted((m.start(), m.end(), k) for k, rx in wzory.items() for m in rx.finditer(zd))


def w_czesci(zd, M, a, b, en=False):
    """Miejsca M z tej samej części zdania co liczba zd[a:b]."""
    return [m for m in M if not RX_GRAN[en].search(zd[m[1]:a] if m[1] <= a else zd[b:m[0]])]


def przy(zd, M, a, b, en=False):
    """Które z miejsc M dotyczą liczby zd[a:b]: wszystkie z tej samej części zdania, a gdy tam nic nie ma — najbliższe przed nią, potem najbliższe po niej."""
    return [m[2] for m in w_czesci(zd, M, a, b, en)] or [m[2] for m in M if m[1] <= a][-1:] or [m[2] for m in M if m[0] >= b][:1]


def kolejno(M, N, i):
    """„akcje i obligacje za 457 mln USD i 357 mln USD”: tyle samo nazw co liczb i wszystkie nazwy przed liczbami → i-ta nazwa należy do i-tej liczby; inaczej None."""
    return [M[i][2]] if len(M) > 1 and len(M) == len(N) and M[-1][1] <= N[0][0] else None


def slowa(zd, gora=GORA, dol=DOL):
    return sorted([(m.start(), 1) for m in gora.finditer(zd)] + [(m.start(), -1) for m in dol.finditer(zd)])


def wpisy(F, en=False, kto=None, gora=GORA, dol=DOL):
    """Linie faktów → wpisy o każdej liczbie z jednostką: wartość, jednostka, nazwa, okres, dzień, kierunek (None = stan), papier (akcje / obligacje), numer linii. Linie bez nazwy (nastrój, kalendarz) wpisów nie mają."""
    E = []
    for nr, x in enumerate(F or []):
        gl, _, tr = str(x).partition(': ')
        k = nazwy(gl, kto or KTO)
        if not tr or not k:
            continue
        od, dz = okresy(gl, en), daty(gl, en)
        for cz in tr.split('; '):
            for a, b, v, j in kwoty(cz):
                gr = bool(w_czesci(cz, [m.span() for m in RX_SZCZYT.finditer(cz)], a, b, en))
                stan, s = bool(re.search(r'\b(?:do|to)\s+$', cz[:a], re.I)), slowo(cz, slowa(cz, gora, dol), a, b)
                ok, dc, pa = przy(cz, okresy(cz, en), a, b, en), daty(cz, en), przy(cz, nazwy(cz, RX_PAPIER), a, b, en)
                E.append({'v': v, 'j': j, 'kto': k[0][2], 'szczyt': gr, 'stan': stan, 'okr': None if gr else ok[0] if ok else od[0][2] if od else None, 'do': (dc[0][2] if dc else None) if gr else dz[0][2] if dz else None,
                          'znak': None if stan or not s else s[1], 'co': pa[0] if pa else None, 'etf': bool(RX_ETF.search(gl)), 'nr': nr})
    return E


def zgodnosc(t, E, en=False, kto=None, gora=GORA, dol=DOL, dni_to_sesje=False):
    """Powód odrzucenia tekstu modelu albo None: każda liczba z jednostką musi zgadzać się z jednym wpisem z faktów we wszystkim naraz. dni_to_sesje: „5 dni” i „5 sesji” to ten sam okres."""
    ost, poprz = None, []
    ten = lambda e, o: e in o or dni_to_sesje and any(x[1] == e[1] and {x[0], e[0]} == {'d', 's'} for x in o)   # noqa: E731
    for zd in zdania(t):
        opis = f' w zdaniu „{zd[:110]}”'
        if re.match(r'\d+(?:[.,]\d+)?\s*%', zd):
            return f'zdanie bez podmiotu: „{zd[:110]}”'
        N, K, O, P, S, C = kwoty(zd), nazwy(zd, kto or KTO), okresy(zd, en), nazwy(zd, RX_PAPIER), slowa(zd, gora, dol), daty(zd, en)
        G, X, teraz, czasy = [m.span() for m in RX_SZCZYT.finditer(zd)], [m.span() for m in RX_ETF.finditer(zd)], [], []
        O += [(*m.span(), None) for m in RX_TEN_SAM.finditer(zd)]; O.sort(key=lambda x: x[0])   # None = „w tym samym czasie”: okres poprzedniego zdania, którego to zdanie nie nazywa samo
        sam = {(x['okr'], x['do']) for x in poprz if x['okr'] and not ten(x['okr'], [o[2] for o in O if o[2]])}
        for i, (a, b, v, j) in enumerate(N):
            def zle(e):
                if e['j'] != j:
                    return 1, 'zła jednostka'
                n = kolejno(K, N, i) or przy(zd, K, a, b, en) or ([ost] if ost else [])
                if e['kto'] not in n:
                    return 2, 'liczba przy złej nazwie' if n else 'liczba bez nazwy'
                p = kolejno(P, N, i) or przy(zd, P, a, b, en)
                if e['co'] and p and e['co'] not in p:
                    return 3, 'zamienione akcje i obligacje'
                if e['etf'] and not X and not (poprz and all(x['etf'] for x in poprz)):
                    return 4, 'przepływ bez słowa o funduszach'
                if not e['etf'] and w_czesci(zd, X, a, b, en):
                    return 5, 'liczba przypisana funduszom'
                gr = bool(w_czesci(zd, G, a, b, en))
                if e['szczyt'] != gr or gr and w_czesci(zd, [x for x in O if x[2]], a, b, en):
                    return 6, 'zmiana pomylona z odległością od najwyższej ceny'
                if re.search(r'\b(?:o|by)\s+(?:około\s+|about\s+)?$' if e['stan'] else r'\b(?:do|to)\s+(?:około\s+|about\s+)?$', zd[:a], re.I):
                    return 7, 'stan pomylony ze zmianą'
                if e['okr']:
                    o = kolejno(O, N, i) or przy(zd, O, a, b, en)
                    if None in o and len(sam) == 1:
                        o = [x[0] for x in sam if x[1] == e['do']]
                    if not ten(e['okr'], [x for x in o if x]):
                        return 8, 'zły okres' if any(o) else 'liczba bez jasnego okresu'
                d = przy(zd, C, a, b, en) if e['do'] else []
                if d and e['do'] not in d:
                    return 9, 'zły dzień'
                s = slowo(zd, S, a, b)
                if e['znak'] and (not s or s[1] != e['znak']):
                    return 10, 'odwrotny kierunek' if s else 'brak kierunku'
                return None
            kand = [e for e in E if abs(e['v'] - v) < 1e-9]
            W = [(zle(e), e) for e in kand]
            ok = [e for p, e in W if not p]
            if not ok:
                return f'{max(p for p, _e in W)[1] if W else "liczba z jednostką spoza faktów"}: {zd[a:b]}{opis}'   # powód wpisu, który pasował najdalej
            teraz.append(ok[0]); czasy += [e['okr'] for e in kand if e['okr'] and (e['j'], e['kto'], e['znak']) == tuple(ok[0][x] for x in ('j', 'kto', 'znak'))]
        obcy = next((o for o in O if N and o[2] and not any(ten(c, [o[2]]) for c in czasy)), None)
        if obcy:   # „spadło o 2,8% w ostatnim tygodniu i w ostatnim miesiącu”, gdy fakty mówią tylko o tygodniu
            return f'okres bez swojej liczby: {zd[obcy[0]:obcy[1]].strip()}{opis}'
        zajete = [m[:2] for m in N + O + C] + [m.span() for m in re.finditer(r'\d{1,2}:\d{2}|\b20\d\d\b', zd)]
        luz = [m[0] for m in LICZBA.finditer(zd) if not any(a <= m.start() < b for a, b in zajete)]
        if luz and not RX_KALENDARZ.search(zd):
            return f'liczba bez jednostki: {luz[0]}{opis}'
        ost, poprz = K[-1][2] if K else ost, teraz
    return None


def klucze_linii(E, kto=None):
    """Zdanie → numery linii faktów, z których są jego liczby (ta sama kwota w dwóch liniach: decyduje nazwa w zdaniu)."""
    def k(zd, _poprz=()):
        tu, out = {x[2] for x in nazwy(zd, kto or KTO)}, set()
        for _a, _b, v, j in kwoty(zd):
            c = [e for e in E if abs(e['v'] - v) < 1e-9 and e['j'] == j]
            out |= {e['nr'] for e in ([e for e in c if e['kto'] in tu] or c)}
        return tuple(sorted(out))
    return k


def zloz(t, linie, klucze, zla):
    """Zdania modelu, które przechodzą kontrolę, zostają; za każdy brakujący albo źle opisany fakt wchodzi jego gotowe zdanie. linie: [(klucz, zdanie; '' = temat, bez którego tekst może się obejść)] w kolejności
    faktów; klucze(zdanie, klucze poprzedniego zdania) → krotka kluczy; zla(tekst, klucze) → powód albo None. → (tekst, ile faktów opisał model)."""
    Z, G, nr, k = zdania(t), {}, [], ()
    for i, z in enumerate(Z):
        k = tuple(klucze(z, k)); nr.append(k); G.setdefault(k, []).append(i)
    # zdanie „w tym samym czasie …” sprawdzamy razem z poprzednim — samo nie mówi, o jaki czas chodzi
    ok = {g for g, s in G.items() if g and not zla(' '.join(Z[i] for i in ([s[0] - 1] if s[0] and RX_TEN_SAM.search(Z[s[0]]) else []) + s), g)}
    while True:
        out, byly = [], set()   # (zdanie, jego numer w tekście modelu albo None)
        for k, l in linie:
            moje = [g for g in G if g in ok and k in g]
            for g in moje:
                if g not in byly:
                    out += [(Z[i], i) for i in G[g]]; byly.add(g)
            if l and not moje:
                out.append((l, None))
        # „w tym samym czasie” musi stać tuż po tym samym zdaniu co u modelu; inaczej nie wiadomo, o jaki czas chodzi
        zle = {nr[i] for p, (z, i) in enumerate(out) if i is not None and RX_TEN_SAM.search(z) and (not p or out[p - 1][1] != i - 1)}
        if not zle:
            return ' '.join(z for z, _i in out), sum(bool(l) and any(k in g for g in ok) for k, l in linie)
        ok -= zle


def naprawa(kand, linie, klucze, zla, calosc):
    """Żadna próba nie przeszła w całości: osobno po polsku i po angielsku bierzemy najlepszą — dobry tekst bez zmian albo złożony przez zloz(). linie, klucze, zla: język (en) → to, czego chce zloz();
    calosc(tekst, en) = ta sama pełna kontrola co przy próbie. → ({'pl', 'en'}, opis) albo (None, powód), gdy w którymś języku nie zostało żadne zdanie modelu."""
    w, opis = {}, []
    for jz in ('pl', 'en'):
        en, naj, powod = jz == 'en', None, 'żadne zdanie modelu nie przeszło'
        for t in [x.get(jz) for x in kand if isinstance(x, dict) and isinstance(x.get(jz), str)]:
            if not calosc(t, en):
                naj = (99, t)
                break
            s, ile = zloz(t, linie(en), klucze(en), zla(en))
            p = calosc(s, en) if ile else None
            powod = p or powod
            if ile and not p and (naj is None or ile > naj[0]):
                naj = (ile, s)
        if not naj:
            return None, f'{jz}: {powod}'
        w[jz] = naj[1]
        opis.append(f'{jz}: ' + ('cały tekst modelu' if naj[0] == 99 else f'model opisał {naj[0]} z {sum(bool(l) for _k, l in linie(en))} faktów'))
    return w, '; '.join(opis)


# v773: gotowe zdania o rynkach — wchodzą do tekstu, gdy model we wszystkich próbach któryś rynek pominął albo opisał źle
CZAS = {'swiat': ('wzrosły', 'spadły', 'są', 'are'), 'krypto': ('wzrósł', 'spadł', 'jest', 'is'), 'zloto': ('wzrosło', 'spadło', 'jest', 'is')}
RX_NASTROJ = re.compile(r'strach|chciw|skrajn|\bfear|\bgreed|\bextrem', re.I)


def gotowe(F, en=False):
    """Linie faktów → [(rynek, 'nastroj' albo 'kal', gotowe zdanie)] w kolejności faktów. „Złoto: spadek o 2,0% w ostatnim tygodniu.” + „Złoto: wzrost o 0,3% …” → „Złoto spadło o 2,0% w ostatnim tygodniu,
    ale wzrosło o 0,3% …”. Kalendarz ma puste zdanie: jest nieobowiązkowy, zostaje tylko dobre zdanie modelu."""
    out = []
    for a, (gora, dol, jest, jest_en) in CZAS.items():
        pre = (NAZWY_F_EN if en else NAZWY)[a]
        cz = [x[len(pre) + 2:].rstrip('.') for x in F or [] if x.startswith(pre + ': ')]
        t, poprz = '', None
        for c in cz:
            m = re.match(r'(up|down) (.+)' if en else r'(wzrost|spadek) o (.+)', c)
            if m:
                w = m[1] in ('up', 'wzrost')
                sl = ('rose ' if w else 'fell ') if en else (gora if w else dol) + ' o '
                t += (' ' + sl if poprz is None else (' and ' if en else ' i o ') if poprz == w else (', but ' if en else ', ale ') + sl) + m[2]
                poprz = w
            elif re.match(r'[\d.,]+% (?:below|poniżej)', c):
                t += (f', and {jest_en} now {c}' if en else f', a obecnie {jest} {c}') if t else f' {jest_en if en else jest} {c}'
            else:   # zmiana o 0,0%: bez kierunku, więc w dawnym zapisie z dwukropkiem
                t = ''
                break
        if cz:
            out.append((a, pre + (t or ': ' + (' and ' if en else ' i ').join(cz)) + '.'))
        n = [x for x in F or [] if a == 'krypto' and x in {v[int(en)] for v in NASTROJ.values()}]
        if n:
            out.append(('nastroj', n[0]))
    return out + [('kal', '')]


def klucze_rynkow(zd, poprz=()):
    """Zdanie → o czym jest: rynki (bez nazwy, ale z liczbą = ostatni rynek poprzedniego zdania), 'nastroj', 'kal'."""
    if RX_KALENDARZ.search(zd) or re.search(r'\d{1,2}:\d{2}', zd):
        return ('kal',)
    k = [a for a in NAZWY if KTO[a].search(zd)] or ([x for x in poprz if x in NAZWY][-1:] if kwoty(zd) else [])
    return tuple(k + ['nastroj'] * bool(RX_NASTROJ.search(zd)))


def wydarzenia(t, F, en=False):
    """v773: wydarzenie z kalendarza musi mieć w tekście swój dzień i swoją godzinę. Powód albo None."""
    W = []
    for x in F or []:
        d, g, n = daty(x, en), re.search(r'\d{1,2}:\d{2}', x), x.partition(' — ')[2]
        if d and g and n:
            W.append((d[0][2], g[0], {s[:5] for s in re.findall(r'\w{3,}', n.lower())}))
    for zd in zdania(t):
        C, G, m, V = daty(zd, en), [(x.start(), x.end(), x[0]) for x in re.finditer(r'\d{1,2}:\d{2}', zd)], zd.lower(), []
        if C and any(g[2] not in {y for x, y, _s in W if x in {c[2] for c in C}} for g in G):
            return f'godzina nie z tego dnia: „{zd[:110]}”'
        for i, (d, g, s) in enumerate(W):
            s = s - {y for q, x in enumerate(W) if q != i for y in x[2]}   # słowa, po których poznać tylko to wydarzenie
            p = sorted((m.find(y), m.find(y) + len(y)) for y in s)
            if p and p[0][0] >= 0:
                V.append((p[0][0], p[-1][1], d, g))
        V.sort()
        for i, (a, b, d, g) in enumerate(V):   # tyle samo dni (godzin) co wydarzeń: i-ty dzień należy do i-tego wydarzenia; inaczej — z tej samej części zdania albo ostatni przed wydarzeniem
            dni, godz = ([M[i][2]] if len(M) == len(V) else [x[2] for x in w_czesci(zd, M, a, b, en)] or [x[2] for x in M if x[1] <= a][-1:] for M in (C, G))
            if dni and d not in dni or godz and g not in godz:
                return f'zły termin wydarzenia: „{zd[:110]}”'
    return None


def ocena(t, F, E, zn, dozw, en=False, j=None, min_zn=40):
    """v773: wszystkie kontrole tekstu modelu; j (plik strony) = także „czy jest każdy rynek”. Powód albo None."""
    p = sprawdz(t, dozw, min_zn) or zgodnosc(t, E, en) or strony(t, zn)
    if not p:
        w = ' '.join(F or []).lower()
        p = next((f'nastrój spoza faktów: {x}' for x in RX_NASTROJ.findall(t) if x.lower() not in w), None)
    return p or wydarzenia(t, F, en) or (brak_rynku(t, j) if j is not None else None)


def sprawdz(tekst, dozwolone, min_zn=40):
    """Powód odrzucenia albo None."""
    if not isinstance(tekst, str) or not min_zn <= len(tekst.strip()) <= MAX_ZN:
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


def zapisz_tekst(root, plik, now, w):
    """v773: wspólny zapis tekstu dla pozostałych skryptów AI."""
    os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
    with open(os.path.join(root, plik), 'w', encoding='utf-8') as fh:
        json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': MODEL}, fh, ensure_ascii=False)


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
        uwaga, kand, FF, E = '', [], {False: f, True: fe}, {False: wpisy(f), True: wpisy(fe, True)}   # v773: kand — teksty wszystkich prób
        pelna = lambda t, en: ocena(t, FF[en], E[en], zn, dozw, en, j)   # noqa: E731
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
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [pelna(w.get(k), k == 'en')] if p]
            kand.append(w)
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'   # v652: model wie, co było źle
                log(f'ai dziś: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            zapisz(root, now, j, w); log(f'ai dziś: zapisano {PLIK} (próba {proba}; {len(f)} faktów)'); return 0
        w, opis = naprawa(kand, lambda en: gotowe(FF[en], en), lambda en: klucze_rynkow, lambda en: lambda t, _k: ocena(t, FF[en], E[en], zn, dozw, en, min_zn=1), pelna)
        if w:   # v679, v773: ostatnia deska — dobre zdania modelu i gotowe zdania z faktów, potem ta sama pełna kontrola
            zapisz(root, now, j, w); log(f'ai dziś: zapisano {PLIK} — brakujące zdania z faktów ({opis})'); return 0
        log(f'ai dziś: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h); {opis}')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'ai dziś: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Dziś::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

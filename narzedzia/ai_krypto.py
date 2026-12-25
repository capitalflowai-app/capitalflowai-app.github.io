#!/usr/bin/env python3
"""v682: „Krypto w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy i e-maili)
z liczb zakładki CRYPTO: ceny bitcoina i etheru (data/ceny-krypto.json), przepływy funduszy ETF (data/etf.json), wartość stablecoinów i nastrój
inwestorów (data/krypto.json). Kod zamienia pliki na proste fakty, AI tylko układa zdania; te same zabezpieczenia co v599/v601
(narzedzia/ai_dzis.py): każda liczba z faktów i przy swojej monecie, okresie i kierunku (v773), zakaz słów porad, każdy temat z faktów w tekście, trzy próby,
potem gotowe zdania z faktów za te odrzucone, inaczej brak tekstu. Wynik: ai/krypto.json (strona kopiuje go jako data/ai-krypto.json). Zawsze kod 0."""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_dzis as D   # noqa: E402 — wspólne: model, sprawdzanie liczb i słów, zapytanie do modelu
import ai_obce as O   # noqa: E402 — kwoty (kw) i słowa napływu / odpływu

PLIK = os.path.join('ai', 'krypto.json')
DNI_CENA = 7          # zmiana ceny w dniach kalendarzowych
SESJE_W, SESJE_M = 5, 22
MAX_ZN = 860         # znaków tekstu modelu (strona pokazuje do 1200, a kod dopisuje jeszcze zdania o gotówce na giełdach i o nastroju)
MAX_WIEK_GOT = 4     # dni — v697: starszy stan gotówki na giełdach = bez zdania
MAX_WIEK_D = {'cena': 3, 'etf': 6, 'stab': 3, 'fng': 3}   # dni od ostatniego odczytu; starszy temat pominięty (ETF: weekend i święta)
NASTROJ = {'Extreme Fear': ('skrajny strach', 'extreme fear'), 'Fear': ('strach', 'fear'), 'Neutral': ('nastrój neutralny', 'neutral'),
           'Greed': ('chciwość', 'greed'), 'Extreme Greed': ('skrajna chciwość', 'extreme greed')}
TEMATY = {'btc': ('bitcoin',), 'eth': ('ether', 'eth', 'eter'), 'etf': ('etf',), 'stab': ('stablecoin',),   # v683: „eter” — polska pisownia
          'fng': ('nastr', 'strach', 'chciw', 'mood', 'fear', 'greed', 'sentiment')}
PREF = {'btc': ('Bitcoin, ',), 'eth': ('Ether, ',), 'etf': ('Fundusze ETF', 'Bitcoin ETFs', 'Ether ETFs'), 'stab': ('Stablecoin',),
        'fng': ('Wskaźnik nastroju', 'The crypto investor mood')}   # v683: początek linii faktów danego tematu (PL i EN)
NAZWY_T = {'btc': 'cena bitcoina', 'eth': 'cena etheru', 'etf': 'fundusze ETF', 'stab': 'stablecoiny', 'fng': 'nastrój inwestorów'}
SYSTEM = ('Piszesz krótki opis rynku kryptowalut dla zwykłych ludzi, traderów i inwestorów. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania, bez sumowania '
          'i bez nowych liczb); fakty są gotowe — połącz je w płynny tekst, wspomnij o każdym fakcie i nie zmieniaj kierunku (wzrost to wzrost, spadek to spadek, '
          'napłynęło to napłynęło, wypłynęło to wypłynęło) ani okresu; nie dawaj porad, nie przewiduj przyszłości, nie pisz „kup” ani „sprzedaj”; '
          'nie oceniaj wielkości zmian („znaczny”, „lekki”) i nie pisz o wzroście ani spadku bez liczby z faktów; '
          'nie podawaj nazw firm, giełd ani źródeł danych; prosto i spokojnie, bez straszenia. '
          'Nie pisz o nastroju, strachu ani chciwości inwestorów — zdanie o nastroju dopisuje program. '
          'Tekst angielski układaj z sekcji <facts_en> i z nazw z sekcji <nazwy_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–6 zdań, "en": ten sam tekst po angielsku}.')
NAZWY_EN = ['bitcoin = bitcoin', 'ether = ether', 'fundusze ETF = ETFs', 'stablecoiny = stablecoins', 'cyfrowe dolary = digital dollars',
            'mln USD = million USD', 'mld USD = billion USD']
OSOBY = re.compile(r'\bosób\b|\bosoby\b|\bosoba\b|\bludzi\b|\bpeople\b|\bpersons?\b', re.I)   # v684: wskaźnik nastroju to punkty
GORA = re.compile(D.GORA.pattern + '|' + O.GORA.pattern, re.I)
DOL = re.compile(D.DOL.pattern + '|' + O.DOL.pattern, re.I)


# v689: przyimek przy funduszach musi zgadzać się z czasownikiem w tej samej części zdania (bez innego czasownika przepływu po drodze)
_BEZ = r'(?:(?!wypłyn|odpłyn|napłyn|wpłyn|przypłyn)[^.;])*?'
RX_Z_IN = re.compile(r'\b([Zz])( funduszy\b' + _BEZ + r'(?:napłyn|wpłyn|przypłyn))')
RX_DO_OUT = re.compile(r'\b([Dd])o( funduszy\b' + _BEZ + r'(?:wypłyn|odpłyn))')
RX_FROM_IN = re.compile(r'\bFrom (?:the )?((?:[Bb]itcoin|[Ee]ther(?:eum)?) ETFs),? ((?:about )?\d[\d.,]* (?:million|billion) USD) flowed in(?:to(?: the funds| them)?)?\b')
RX_INTO_OUT = re.compile(r'\b(?:Into|To) (?:the )?((?:[Bb]itcoin|[Ee]ther(?:eum)?) ETFs),? ((?:about )?\d[\d.,]* (?:million|billion) USD) flowed out(?: of(?: the funds| them)?)?\b')
RX_EN_ZLE = re.compile(r'\bfrom (?:the )?(?:(?:bitcoin|ether(?:eum)?) )?(?:ETFs|funds)\b(?:(?!\bflowed\b)[^.;])*\bflowed in|\binto (?:the )?(?:(?:bitcoin|ether(?:eum)?) )?(?:ETFs|funds)\b,?(?:(?!\bflowed\b|\band\b|\bwhile\b|\bbut\b)[^.;])*\bflowed out', re.I)


def popraw_przyimek(t, k):
    """v689: „Z funduszy … napłynęło” → „Do funduszy … napłynęło” (i odwrotnie); „From Ether ETFs, 121 million USD flowed into the funds” → „121 million USD flowed into Ether ETFs”."""
    if not isinstance(t, str):
        return t
    if k == 'en':
        return RX_INTO_OUT.sub(r'\2 flowed out of \1', RX_FROM_IN.sub(r'\2 flowed into \1', t))
    t = RX_Z_IN.sub(lambda m: ('Do' if m[1] == 'Z' else 'do') + m[2], t)
    return RX_DO_OUT.sub(lambda m: ('Z' if m[1] == 'D' else 'z') + m[2], t)


def przyimek(t):
    """v689: przyimek przy funduszach sprzeczny z czasownikiem (po poprawkach). Powód albo None."""
    return 'przyimek sprzeczny z kierunkiem przy funduszach' if RX_Z_IN.search(t) or RX_DO_OUT.search(t) or RX_EN_ZLE.search(t) else None


def pkt(v, en=False):
    """v686: liczba punktów wskaźnika z poprawną odmianą: „1 punkt”, „3 punkty”, „12 punktów”; „1 point”, „12 points”."""
    n = int(round(v))
    if en:
        return f'{n} point{"" if n == 1 else "s"}'
    return f'{n} ' + ('punkt' if n == 1 else 'punkty' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'punktów')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def _dzien(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _swiezy(d, dzis, k):
    return d is not None and 0 <= (dzis - d).days <= MAX_WIEK_D[k]


def zmiana_ceny(d, dzis, dni=DNI_CENA):
    """[[dzień, zamknięcie], …] → (ostatni dzień, zmiana w %) z dnia dokładnie `dni` wcześniej; brak, zero albo stary wiersz = None."""
    if not isinstance(d, list) or not d or not isinstance(d[-1], list) or len(d[-1]) < 2:
        return None
    ost, v = _dzien(d[-1][0]), d[-1][1]
    if not _swiezy(ost, dzis, 'cena') or not _num(v) or v <= 0:
        return None
    cel = (ost - dt.timedelta(days=dni)).isoformat()
    p = next((r[1] for r in d if isinstance(r, list) and len(r) > 1 and str(r[0])[:10] == cel), None)
    return (ost, (v / p - 1) * 100) if _num(p) and p > 0 else None


def fakty(pliki, now, en=False, znaki=None, tematy=None):
    """pliki: {'ceny': ceny-krypto.json, 'etf': etf.json, 'krypto': krypto.json} → lista prostych zdań z liczbami albo None.
    znaki (opcjonalny słownik): liczba → +1 / −1 / 0 (ta sama liczba w dwóch kierunkach albo także bez kierunku); tematy (lista): klucze TEMATY w faktach."""
    dzis, f, zn, bez = now.date(), [], {} if znaki is None else znaki, set()
    tm = [] if tematy is None else tematy

    def d_(d):
        return f'{d.day} {D.MIES_EN[d.month - 1]}' if en else O.dm(d)

    def znak(tekst, s):
        for x in D.liczby(tekst):
            zn[x] = s if zn.get(x, s) == s else 0

    def proc(p):
        if round(abs(p), 1) == 0:
            return None
        t = (f'{abs(p):.1f}%' if en else f'{D.zl(abs(p))}%')
        znak(t, 1 if p > 0 else -1)
        return f'{"rose" if p > 0 else "fell"} {t}' if en else f'{"wzrosła" if p > 0 else "spadła"} o {t}'

    def plyn(v):
        if not _num(v) or round(abs(v)) == 0:
            return None
        k = O.kw(v, en)
        znak(k, 1 if v > 0 else -1)
        return (f'{k} flowed {"into" if v > 0 else "out of"} the funds' if en else f'{"napłynęło" if v > 0 else "wypłynęło"} {k}')
    c = pliki.get('ceny') if isinstance(pliki.get('ceny'), dict) else {}
    q = c.get('q') if isinstance(c.get('q'), dict) else {}
    for k, sym, pl, ang in (('btc', 'BTC', 'Bitcoin', 'Bitcoin'), ('eth', 'ETH', 'Ether', 'Ether')):
        z = zmiana_ceny((q.get(sym) or {}).get('d') if isinstance(q.get(sym), dict) else None, dzis)
        t = proc(z[1]) if z else None
        if t:
            f.append(f'{ang}, last {DNI_CENA} days (to {d_(z[0])}): the price {t}.' if en else f'{pl}, {DNI_CENA} ostatnich dni (do {d_(z[0])}): cena {t}.')
            tm.append(k)
    a = (pliki.get('etf') or {}).get('assets') if isinstance(pliki.get('etf'), dict) else None
    a = a if isinstance(a, dict) else {}
    for k, pl, ang, z_m in (('btc', 'bitcoina', 'Bitcoin', True), ('eth', 'ether', 'Ether', False)):
        x = a.get(k) if isinstance(a.get(k), dict) else {}
        ost = _dzien(x.get('asof'))
        if not _swiezy(ost, dzis, 'etf'):
            continue
        w = plyn(x.get('w'))
        m = plyn(x.get('m')) if z_m and x.get('m_n') == SESJE_M else None
        if w:
            if en:
                f.append(f'{ang} ETFs, last {SESJE_W} sessions (to {d_(ost)}): {w}' + (f'; last {SESJE_M} sessions: {m}' if m else '') + '.')
            else:
                f.append(f'Fundusze ETF na {pl}, {SESJE_W} ostatnich sesji (do {d_(ost)}): {w}' + (f'; {SESJE_M} ostatnie sesje: {m}' if m else '') + '.')
            if 'etf' not in tm:
                tm.append('etf')
    kr = pliki.get('krypto') if isinstance(pliki.get('krypto'), dict) else {}
    s = kr.get('stabh') if isinstance(kr.get('stabh'), dict) else {}
    s = s.get('pelne') if isinstance(s.get('pelne'), dict) else {}   # v691: zmiana i wartość z pełnych dób — te same liczby co karty strony (v315)
    d7, cur = (s.get('d') or {}).get('7') if isinstance(s.get('d'), dict) else None, s.get('cur')
    if _swiezy(_dzien(s.get('do')), dzis, 'stab') and _num(d7) and _num(cur) and cur > 0 and round(abs(d7) / 1e6) > 0:
        ost, kd, kc = _dzien(s.get('do')), O.kw(d7 / 1e6, en), O.kw(cur / 1e6, en)
        znak(kd, 1 if d7 > 0 else -1); bez |= D.liczby(kc)
        f.append(f'Stablecoins (digital dollars), last 7 days (to {d_(ost)}): their total value {"rose" if d7 > 0 else "fell"} by {kd} to {kc}.' if en else
                 f'Stablecoiny (cyfrowe dolary), 7 ostatnich dni (do {d_(ost)}): ich łączna wartość {"wzrosła" if d7 > 0 else "spadła"} o {kd} do {kc}.')
        tm.append('stab')
    g = (kr.get('fng') or {}).get('d') if isinstance(kr.get('fng'), dict) else None
    r = g[-1] if isinstance(g, list) and g and isinstance(g[-1], list) and len(g[-1]) > 2 else None
    ost = _dzien(r[0]) if r else None
    if r and _swiezy(ost, dzis, 'fng') and _num(r[1]) and 0 <= r[1] <= 100 and r[2] in NASTROJ:
        cel = (ost - dt.timedelta(days=7)).isoformat()
        p = next((x[1] for x in g if isinstance(x, list) and len(x) > 1 and str(x[0])[:10] == cel and _num(x[1])), None)
        nz = NASTROJ[r[2]][1 if en else 0]
        tyd = (f'; a week earlier it was {pkt(p, en)}' if en else f', a tydzień wcześniej {pkt(p)}') if p is not None else ''
        f.append(f'The crypto investor mood index stood at {pkt(r[1], en)} out of 100 on {d_(ost)} ({nz}){tyd}.' if en else   # v778: pełne zdanie (dopisuje je kod, model go nie dostaje)
                 f'Wskaźnik nastroju inwestorów w krypto wynosił {ost.day} {D.MIES_PL_D[ost.month - 1]} {pkt(r[1])} na 100 ({nz}){tyd}.')   # v684: punkty wskaźnika, nie ludzie
        tm.append('fng')
    for x in bez | D.liczby(' '.join(str(n) for n in (DNI_CENA, SESJE_W, SESJE_M))):
        if x in zn:
            zn[x] = 0   # ta sama liczba także bez kierunku (wartość, liczba dni) — kierunku przy niej nie sprawdzamy
    return f or None


def gotowka(gx, dzis, en=False):
    """v697: gotowe zdanie o USDT i USDC na trzech dużych giełdach (gieldy.json → btc.st, mln USD) — te same liczby co karta strony; brak, stare albo niepełne = ''."""
    b = gx.get('btc') if isinstance(gx, dict) else None
    s = b.get('st') if isinstance(b, dict) else None
    r = s.get('razem') if isinstance(s, dict) else None
    d = _dzien(s.get('dzien')) if isinstance(s, dict) else None
    if d is None or not 0 <= (dzis - d).days <= MAX_WIEK_GOT or not isinstance(r, dict) or not all(_num(r.get(k)) for k in ('m', 'z30', 'z90')) or r['m'] <= 0:
        return ''

    a, b = (0 if round(abs(r[k])) == 0 else 1 if r[k] > 0 else -1 for k in ('z30', 'z90'))   # kierunek; zero po zaokrągleniu = bez zmian

    def zm(v, k, ten_sam=False):
        """v778: „ubyło 1,4 mld USD”; ten sam kierunek drugi raz — bez powtórzonego czasownika."""
        if k == 0:
            return 'it did not change' if en else 'nic się nie zmieniło'
        return (f'by {O.kw(v, True)}' if ten_sam else f'it {"rose" if k > 0 else "fell"} by {O.kw(v, True)}') if en else O.kw(v) if ten_sam else f'{"przybyło" if k > 0 else "ubyło"} {O.kw(v)}'
    if en:
        return (f'Three large exchanges held {O.kw(r["m"], True)} in cash (USDT and USDC) on {d.day} {D.MIES_EN[d.month - 1]}. '
                + ('It did not change over 30 and 90 days.' if a == b == 0 else f'Over 30 days {zm(r["z30"], a)}, and over 90 days {zm(r["z90"], b, a == b)}.'))
    return (f'Na trzech dużych giełdach było {d.day} {D.MIES_PL_D[d.month - 1]} {O.kw(r["m"])} gotówki (USDT i USDC). '
            + ('W ciągu 30 i 90 dni nic się nie zmieniło.' if a == b == 0 else f'W ciągu 30 dni {zm(r["z30"], a)}, a w ciągu 90 dni {zm(r["z90"], b, a == b)}.'))


# v773: po czym poznać monetę i gotowe zdania z faktów
MONETY = {'btc': re.compile(r'\bbitcoin\w*|\bBTC\b', re.I), 'eth': re.compile(r'\bether\w*|\beter(?!n)\w*|\bETH\b', re.I), 'stab': re.compile(r'\bstablecoin\w*|\bcyfrow\w+ dolar\w*|\bdigital dollars?\b', re.I)}


def gotowe(F, en=False):
    """Linie faktów → [(numer linii, gotowe zdanie)]: „Bitcoin, 7 ostatnich dni (do 24.12): cena wzrosła o 9,7%.” → „W ciągu 7 ostatnich dni (do 24 grudnia) cena bitcoina wzrosła o 9,7%.”."""
    out = []
    for i, x in enumerate(F or []):
        m = D.RX_FAKT.fullmatch(x)
        o = D.okres_faktu(m[2], en) if m else None
        if not o:
            out.append((i, x)); continue
        n, t = m[1], m[3]
        if n.startswith('Stablecoin'):
            t = t.replace('their total value', 'the total value of stablecoins (digital dollars)').replace('ich łączna wartość', 'łączna wartość stablecoinów, czyli cyfrowych dolarów,')
        elif en:
            t = t.replace('the price', f'the price of {n.lower()}').replace('the funds', n[0].lower() + n[1:], 1).replace('; last ', ', and over the last ').replace(' sessions: ', ' sessions, ')
        elif n.startswith('Fundusze ETF'):
            f, a, b = 'funduszy' + n[8:], *(t.split('; ', 1) + [''])[:2]
            t = (f'do {f} ' if a.startswith('napłyn') else f'z {f} ') + a
            if b:
                o2, b = b.split(': ', 1)
                t += f', a {D.okres_faktu(o2).lower()} {b.replace(" ", " do nich " if b.startswith("napłyn") else " z nich ", 1)}'
        else:
            t = t.replace('cena', f'cena {n.lower()}' + ('a' if n == 'Bitcoin' else 'u'), 1)
        out.append((i, f'{o} {t}'))
    return out


def sprawdz(tekst, dozwolone, min_zn=40):
    """Jak ai_dzis.sprawdz, ale do MAX_ZN znaków (więcej tematów niż w „Dziś”). Powód odrzucenia albo None."""
    if not isinstance(tekst, str) or not min_zn <= len(tekst.strip()) <= MAX_ZN:
        return 'zła długość'
    if D.ZAKAZ.search(tekst):
        return 'słowo porady'
    if OSOBY.search(tekst):
        return 'wskaźnik nastroju to punkty na 100, nie liczba osób'
    obce = sorted(D.liczby(tekst) - dozwolone)
    return f'liczby spoza danych: {", ".join(obce[:5])}' if obce else None


def pominiety(tekst, tm):
    """Temat z faktów, o którym tekst milczy. Powód albo None."""
    t = str(tekst).lower()
    b = [k for k in tm if not any(s in t for s in TEMATY[k])]
    return f'pominięty temat: {NAZWY_T[b[0]]}' if b else None


def ocena(t, dozw, zn, tm, E=None, en=False, min_zn=40):
    """v686: wszystkie kontrole tekstu modelu. Powód odrzucenia albo None. O nastroju model nie pisze (nie dostaje tych liczb) — zdanie dopisuje kod."""
    p = sprawdz(t, dozw, min_zn)
    if not p and any(s in t.lower() for s in TEMATY['fng']):
        p = 'nastrój inwestorów opisuje program, nie model'
    return p or (D.zgodnosc(t, E, en, MONETY, GORA, DOL) if E is not None else None) or D.strony(t, zn, GORA, DOL) or przyimek(t) or pominiety(t, tm)


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        pliki = {}
        for k, n in (('ceny', 'ceny-krypto'), ('etf', 'etf'), ('krypto', 'krypto')):
            try:
                pliki[k] = get(f'{site}/data/{n}.json')
            except Exception as e:   # noqa: BLE001 — brak jednego pliku = mniej faktów, nie brak tekstu
                log(f'ai krypto: {n}.json nieczytelny ({type(e).__name__}) — bez tego tematu')
        try:   # v697: osobno — bez tego pliku tekst powstaje jak dotąd, tylko bez zdania o gotówce
            gx = get(f'{site}/data/gieldy.json')
        except Exception:   # noqa: BLE001
            gx = None
        zn, tm = {}, []
        f = fakty(pliki, now, znaki=zn, tematy=tm)
        if not f or len(f) < 3:
            log('ai krypto: za mało świeżych danych (potrzebne co najmniej 3 fakty) — bez tekstu'); return 0
        fe, kand = fakty(pliki, now, en=True) or [], []
        nas = {k: ' '.join(x for x in F if x.startswith(PREF['fng'])) for k, F in (('pl', f), ('en', fe))}   # v686: gotowe zdanie o nastroju
        nas = {k: (gotowka(gx, now.date(), k == 'en') + ' ' + nas[k]).strip() for k in nas}   # v697: przed nim gotówka na giełdach
        f, fe, tm = [x for x in f if not x.startswith(PREF['fng'])], [x for x in fe if not x.startswith(PREF['fng'])], [x for x in tm if x != 'fng']
        razem = lambda w: {k: (w[k].strip() + ' ' + nas[k]).strip() for k in ('pl', 'en')}   # noqa: E731
        tekst_f, tekst_en, slow, uwaga = '\n'.join(f), '\n'.join(fe), '\n'.join(NAZWY_EN), ''
        dozw = D.liczby(tekst_f) | D.liczby(tekst_en)
        for dd, mm in re.findall(r'\b(\d{2})\.(\d{2})\b', tekst_f):
            dozw |= {dd.lstrip('0'), mm.lstrip('0')}
        FF = {False: f, True: fe}
        E = {en: D.wpisy(FF[en], en, MONETY, GORA, DOL) for en in FF}
        pelna = lambda t, en: ocena(t, dozw, zn, tm, E[en], en)   # noqa: E731
        for proba in range(1, D.PROBY + 1):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>\n<nazwy_en>\n{slow}\n</nazwy_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai krypto: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: popraw_przyimek(D.popraw(w.get(k), k), k) for k in ('pl', 'en')} if isinstance(w, dict) else {}
            w = {k: D.z_okresem(v, FF[k == 'en'], k == 'en', lambda t: ocena(t, dozw, zn, [], E[k == 'en'], k == 'en')) for k, v in w.items()}   # v701: okres przy każdej zmianie
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [pelna(w.get(k), k == 'en')] if p]
            kand.append(w)
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'
                log(f'ai krypto: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            D.zapisz_tekst(root, PLIK, now, razem(w))
            log(f'ai krypto: zapisano {PLIK} (próba {proba}; {len(f)} faktów; gotówka na giełdach: {"jest" if gotowka(gx, now.date()) else "brak"})'); return 0
        w, opis = D.naprawa(kand, lambda en: gotowe(FF[en], en), lambda en: D.klucze_linii(E[en], MONETY), lambda en: lambda t, _k: ocena(t, dozw, zn, [], E[en], en, 1), pelna)
        if w:
            D.zapisz_tekst(root, PLIK, now, razem(w)); log(f'ai krypto: zapisano {PLIK} — brakujące zdania z faktów ({opis})'); return 0
        log(f'ai krypto: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h); {opis}')
    except Exception as e:   # noqa: BLE001
        log(f'ai krypto: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Krypto::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

#!/usr/bin/env python3
"""v769: „Pieniądz i dług USA w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy i e-maili) z liczb panelu
„dane urzędowe”: rezerwy banków w Fed (data/rezerwy-fed.json), obligacje u głównych dealerów (data/dealerzy.json), kto kupuje dług na aukcjach (data/aukcje-kto.json) i zakupy
zagranicy w kwartale (data/usa-kto.json). Kod zamienia pliki na proste fakty, AI tylko układa zdania. Kontrola jest ostra, bo podobnych kwot jest kilka: każda liczba musi pasować
do tematu zdania ORAZ do swojego słowa (tydzień / rok, fundusze / zagranica, akcje / dług), każde słowo kierunku do prawdziwej zmiany; oceny, przyczyny i zdania bez liczby odpadają.
Trzy próby, potem gotowe zdania z faktów za te odrzucone (v773), inaczej brak tekstu. Wynik: ai/usa.json (strona kopiuje go jako data/ai-usa.json). Zawsze kod 0."""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_dzis as D   # noqa: E402 — wspólne: model, zakaz słów porad, zapytanie do modelu

PLIK = os.path.join('ai', 'usa.json')
MAX_ZN = 900          # znaków tekstu modelu (strona pokazuje do 1200)
MAX_DNI = {'r': 16, 'd': 23, 'a': 60, 'k': 180}   # wiek danych (dni), po którym temat wypada z tekstu
TEMAT = {'r': re.compile(r'\brezerw|\breserve|\bbank\w* centraln|\bcentral bank', re.I), 'd': re.compile(r'\bdealer', re.I), 'a': re.compile(r'\baukcj|\bauction', re.I), 'k': re.compile(r'\bkwarta|\bquarter', re.I)}
TYDZ = re.compile(r'\btydzie[nń]|\btygod|\bweek', re.I)
ROK = re.compile(r'\brok(?:u|iem)?\b|\broczn|\byear', re.I)
T4 = re.compile(r'\b(?:4|czterech|cztery|four)[\s-]+(?:tygod|week)', re.I)
FUN = re.compile(r'\bfundusz|\bfunds?\b', re.I)
ZAG = re.compile(r'\bzagran|\bforeign', re.I)
AKC = re.compile(r'\bakcj|\bstock|\bequit|\bshares\b', re.I)
DLU = re.compile(r'\bdług|\bobligac|\bskarbow|\bTreasur|\bbonds?\b|\bdebt', re.I)
GORA = re.compile(D.GORA.pattern + r'|\bprzyby|\bgrew\b|\bkupi(?!ć)|\bbought\b|\bpurchased\b', re.I)
DOL = re.compile(D.DOL.pattern + r'|\buby|\bshr[au]nk|\bsprzeda(?!ż)|\bsold\b', re.I)
OCENA = re.compile(r'ponieważ|dlatego|dzięki|oznacza|świadcz|sugeru|wskazuj|prawdopodob|najwię|najmni|najwyż|najniż|rekord|\bbecause\b|\bdue to\b|\bmeans?\b|\bsuggest|\bindicat|\blikely\b|\bhighest\b|\blowest\b|\blargest\b|\bbiggest\b|\brecord\b', re.I)
RX_LICZBA = re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(bln|mld|mln|trillion|billion|million|%|percent\b)?', re.I)
JEDN = {'bln': 'T', 'trillion': 'T', 'mld': 'B', 'billion': 'B', 'mln': 'M', 'million': 'M', '%': '%', 'percent': '%'}
MIES_PL_M = ('styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec', 'lipiec', 'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień')
RZYM = ('I', 'II', 'III', 'IV')
RX_MIES = (re.compile(r'\b(stycz|lut[yeą]|marz?[ec]|kwie[ct]|maj[ua]?\b|czerw|lip[ic]|sierp|wrze[śs]|październik|listopad|grud)', re.I),
           re.compile(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b'))
RX_KW = re.compile(r'\b(IV|I{1,3}|pierwsz|drug|trzeci|czwart|first|second|third|fourth|Q[1-4])\w*\s+(?:kwarta|quarter)', re.I)
RX_LICZBA_JEDN = re.compile(r'\d+(?:[.,]\d+)?\s*(?:bln|mld|mln|trillion|billion|million|%)')
KW_SLOWA = {'i': ('i', 'pierwsz'), 'ii': ('ii', 'drug'), 'iii': ('iii', 'trzeci'), 'iv': ('iv', 'czwart'), 'first': ('first', 'q1'), 'second': ('second', 'q2'), 'third': ('third', 'q3'), 'fourth': ('fourth', 'q4')}
SYSTEM = ('Piszesz krótki opis dla zwykłych ludzi, którzy nie znają się na finansach: ile dolarów mają banki w banku centralnym USA i kto kupuje dług USA. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania, bez sumowania i bez nowych liczb). '
          'O każdym fakcie napisz jedno albo dwa zdania, w kolejności z faktów, i nie mieszaj dwóch faktów w jednym zdaniu. Okres („w ciągu tygodnia”, „w ciągu roku”) i nazwę kupującego pisz PRZED liczbą. '
          'Nie zmieniaj kierunku (wzrosły to wzrosły, spadły to spadły, kupiła to kupiła). Nie dodawaj ocen, przyczyn, wniosków, porównań, porad ani przewidywań; nie podawaj źródeł danych; każde zdanie ma zawierać liczbę. '
          'Tekst angielski układaj z sekcji <facts_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 4–6 zdań, "en": ten sam tekst po angielsku}.')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def _dzien(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def kw(mln, en=False):
    """mln USD → (tekst bez znaku, wartość z tekstu, jednostka): od biliona 2 miejsca, niżej mld z jednym."""
    a = abs(mln)
    s, j = (f'{a / 1e6:.2f}', 'T') if round(a / 1e6, 2) >= 1 else (f'{a / 1e3:.1f}', 'B')
    slowo = {'T': ('bln', 'trillion'), 'B': ('mld', 'billion')}[j][int(en)]
    return f'{s if en else s.replace(".", ",")} {slowo} USD', float(s), j


def _wstecz(R, dni, tol):
    """Wiersz sprzed `dni` dni (±tol) względem ostatniego albo None."""
    k = _dzien(R[-1][0])
    c = [(abs((k - _dzien(r[0])).days - dni), r) for r in R[:-1] if _dzien(r[0])]
    c = min(c, key=lambda x: x[0], default=None)
    return c[1] if c and c[0] <= tol else None


def _wiersze(j, n):
    R = j.get('d') if isinstance(j, dict) else None
    ok = isinstance(R, list) and len(R) >= 2 and all(isinstance(r, list) and len(r) == n and _dzien(r[0]) for r in R)
    return R if ok else None


def dane(P, now):
    """Pliki strony → [(temat, zdanie PL, zdanie EN, liczby)], liczby = [(wartość, jednostka, znak +1/−1/0, None = stan albo udział; wzór słowa albo None)]. Temat bez świeżych, pełnych danych wypada."""
    dzis, F = now.date(), []
    swiezy = lambda k, d: d is not None and 0 <= (dzis - d).days <= MAX_DNI[k]   # noqa: E731
    dzien = lambda d: (f'{d.day} {D.MIES_PL_D[d.month - 1]}', f'{d.day} {D.MIES_EN[d.month - 1]}')   # noqa: E731

    def zmiana(v, okres_pl, okres_en, wzor, zas=('wzrosły', 'spadły', 'rose', 'fell')):
        if v is None or not _num(v) or round(abs(v) / 1e3, 1) == 0:
            return None
        zn = 1 if v > 0 else -1
        p, e = kw(v), kw(v, True)
        return f'{okres_pl} {zas[0] if zn > 0 else zas[1]} o {p[0]}', f'{okres_en} they {zas[2] if zn > 0 else zas[3]} by {e[0]}', (p[1], p[2], zn, wzor)

    def stan(k, R, wstep, wstep_en, okresy):
        d = _dzien(R[-1][0])
        if not swiezy(k, d) or not _num(R[-1][1]) or R[-1][1] <= 0:
            return
        p, e = kw(R[-1][1]), kw(R[-1][1], True)
        Z = [z for dni, tol, a, b, w in okresy for x in [_wstecz(R, dni, tol)] if x and _num(x[1]) for z in [zmiana(R[-1][1] - x[1], a, b, w)] if z]
        if Z:
            F.append((k, f'{wstep} (stan na {dzien(d)[0]}): {p[0]}; ' + ', a '.join(z[0] for z in Z) + '.', f'{wstep_en} (as of {dzien(d)[1]}): {e[0]}; ' + ', and '.join(z[1] for z in Z) + '.',
                      [(p[1], p[2], None, None)] + [z[2] for z in Z]))
    R = _wiersze(P.get('rezerwy-fed'), 4)
    if R:
        stan('r', R, 'Rezerwy banków, czyli dolary banków na kontach w banku centralnym USA', 'Bank reserves, the dollars that banks keep at the US central bank',
             ((7, 1, 'w ciągu tygodnia', 'over the week', TYDZ), (364, 10, 'w ciągu roku', 'over the year', ROK)))
    R = _wiersze(P.get('dealerzy'), 4)
    if R:
        stan('d', R, 'Obligacje skarbowe USA u głównych dealerów, czyli dużych banków i brokerów pośredniczących w sprzedaży długu', 'US Treasuries held by primary dealers, the large banks and brokers that resell the debt',
             ((28, 4, 'w ciągu 4 tygodni', 'over 4 weeks', T4), (364, 10, 'w ciągu roku', 'over the year', ROK)))
    A = P.get('aukcje-kto')
    O, d = (A.get('obl'), _dzien(A.get('asof'))) if isinstance(A, dict) else (None, None)
    if swiezy('a', d) and isinstance(O, list):
        m = f'{d.year}-{d.month:02d}'
        O = [r for r in O if isinstance(r, list) and len(r) == 9 and re.fullmatch(r'\d{4}-\d{2}', str(r[0])) and all(_num(x) for x in r[1:]) and (r[0] < m or (r[0] == m and d.day >= 24))][-3:]   # tylko pełne miesiące, jak na karcie aukcji
        s = sum(r[1] for r in O)
        if len(O) == 3 and s > 0:
            f, z = round(100 * sum(r[6] for r in O) / s, 1), round(100 * sum(r[7] for r in O) / s, 1)
            i, k = int(O[0][0][5:]) - 1, int(O[-1][0][5:]) - 1
            F.append(('a', f'Aukcje obligacji skarbowych USA ({MIES_PL_M[i]}–{MIES_PL_M[k]}): fundusze inwestycyjne wzięły {D.zl(f)}% sprzedanych papierów, a zagranica {D.zl(z)}%.',
                      f'US Treasury auctions ({D.MIES_EN[i]}–{D.MIES_EN[k]}): investment funds took {f:.1f}% of the bonds sold, and foreign buyers {z:.1f}%.', [(f, '%', None, FUN), (z, '%', None, ZAG)]))
    U = P.get('usa-kto')
    R = U.get('d') if isinstance(U, dict) else None
    d = _dzien(U.get('asof')) if isinstance(U, dict) else None
    try:
        a, o = R[-1][1][U['ak'].index('zagranica')], R[-1][2][U['ob'].index('zagranica')]
        ok = R[-1][0] == U['asof'] and swiezy('k', d) and _num(a) and _num(o) and min(abs(a), abs(o)) >= 1000
    except (TypeError, KeyError, IndexError, ValueError):
        ok = False
    if ok:
        q, L = (d.month - 1) // 3, []
        for v, pl, en, wz in ((a, 'akcje USA', 'US stocks', AKC), (o, 'dług skarbowy USA', 'US Treasuries', DLU)):
            p, e, zn = kw(v), kw(v, True), 1 if v > 0 else -1
            L.append((f'{"kupiła" if zn > 0 else "sprzedała"} netto {pl} za {p[0]}', f'{"bought" if zn > 0 else "sold"} a net {en} worth {e[0]}'.replace('a net ', 'net '), (p[1], p[2], zn, wz)))
        F.append(('k', f'W {RZYM[q]} kwartale {d.year} zagranica {L[0][0]} i {L[1][0]}.', f'In the {("first", "second", "third", "fourth")[q]} quarter of {d.year}, foreign investors {L[0][1]} and {L[1][1]}.', [x[2] for x in L]))
    return F


OBCE = {'r': (AKC, DLU, ZAG), 'd': (AKC, ZAG), 'a': (AKC,), 'k': (FUN,)}   # v773: słowa, których w zdaniu o tym temacie być nie może („dealerzy trzymają akcje”, „w kwartale fundusze kupiły”)


def ocena(t, F, en=False, tematy=None, stany=('r', 'd'), min_zn=80, obce=None):
    """Powód odrzucenia tekstu modelu albo None. v773: tematy, stany (tematy, w których stan nie może mieć słowa kierunku) i obce (temat → zakazane słowa) — także dla innych tekstów z tą samą kontrolą."""
    obce, tematy = (OBCE if tematy is None else obce or {}), tematy or TEMAT
    if not isinstance(t, str) or not min_zn <= len(t.strip()) <= MAX_ZN:
        return 'zła długość'
    m = D.ZAKAZ.search(t) or OCENA.search(t)
    if m:
        return f'porada, ocena albo przyczyna („{m[0]}”)'
    caly = ' '.join(e if en else p for _k, p, e, _L in F)
    for rx, co in ((RX_MIES[int(en)], 'miesiąc'), (RX_KW, 'kwartał')):
        dobre = {x.lower()[:3] for x in rx.findall(caly)} | ({x[:3] for x in KW_SLOWA.get(next(iter({y.lower() for y in RX_KW.findall(caly)}), ''), ())} if co == 'kwartał' else set())
        zle = [x for x in rx.findall(t) if x.lower()[:3] not in dobre]
        if zle:
            return f'{co} spoza faktów: {zle[0]}'
    T = {k: L for k, _p, _e, L in F}
    luzne = {k: set(re.findall(r'\d+', re.sub(RX_LICZBA_JEDN, ' ', (e if en else p)))) for k, p, e, _L in F}   # dni, lata i „4 tygodnie” z faktu
    temat, byly, kto = None, set(), False
    for zd in re.split(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])', t.strip()):
        W = [k for k, rx in tematy.items() if rx.search(zd)]
        if len(W) > 1:
            return f'dwa tematy w jednym zdaniu: „{zd[:60]}”'
        temat = W[0] if W else temat
        if temat not in T:
            return f'zdanie bez tematu z faktów: „{zd[:60]}”'
        m = next((m for rx in obce.get(temat, ()) for m in [rx.search(zd)] if m), None)
        if m:
            return f'słowo „{m[0]}” w zdaniu o innym temacie: „{zd[:60]}”'
        if not re.search(r'\d', zd):
            return f'zdanie bez liczby: „{zd[:60]}”'
        kto = kto or temat == 'k' and bool(ZAG.search(zd))
        M = list(RX_LICZBA.finditer(zd))
        Z = [x for x in M if x[2]]
        slowa = D.slowa(zd, GORA, DOL)
        wz = sorted((m.start(), m.end(), n) for n, y in enumerate(T[temat]) if y[3] is not None for m in y[3].finditer(zd))   # v773: „tydzień” / „rok”, „akcje” / „dług” w zdaniu
        for x in M:
            if not x[2] and x[1] not in luzne[temat]:
                return f'liczba bez jednostki albo spoza faktów: {x[1]}'
        for i, x in enumerate(Z):
            v, j = float(x[1].replace(',', '.')), JEDN[x[2].lower()]
            pas = [n for n, y in enumerate(T[temat]) if abs(y[0] - v) < 1e-9 and y[1] == j]
            if not pas:
                return f'liczba spoza faktów tego tematu: {x[0]}'
            powod, a, b = None, x.start(), x.end()
            for n in pas:
                znak = T[temat][n][2]
                if T[temat][n][3] is not None and set(D.kolejno(wz, [y.span() for y in Z], i) or D.przy(zd, wz, a, b, en)) != {n}:
                    powod = f'liczba przy złym słowie: {x[0]}'; continue
                s = D.slowo(zd, slowa, a, b)
                if znak is not None and (not s or s[1] != znak):
                    powod = f'zły albo brak kierunku przy {x[0]}'; continue
                if znak is None and temat in stany and (any((Z[i - 1].end() if i else 0) <= y[0] < a for y in slowa) or D.TUZ_PO.match(zd, b)):
                    powod = f'kierunek przy stanie: {x[0]}'; continue
                powod = None; byly.add((temat, n)); break
            if powod:
                return powod
    if obce is OBCE and 'k' in T and not kto and any(k == 'k' for k, _n in byly):
        return 'zakupy w kwartale bez słowa, kto kupował'
    brak = [k for k in T for n in range(len(T[k])) if (k, n) not in byly]
    return f'pominięte liczby tematu: {next(" ".join((e if en else p).split()[:4]).rstrip(",(:") for k, p, e, _L in F if k == brak[0])}' if brak else None


def popraw(t, en=False):
    """Pewne poprawki zapisu: po angielsku kropka dziesiętna i „US” zamiast „U.S.” w środku zdania (kropka udawałaby koniec zdania)."""
    if not en or not isinstance(t, str):
        return D.odmien(t) if isinstance(t, str) else t   # v834
    return re.sub(r'(?<=\d),(?=\d{1,2}(?:%| trillion| billion))', '.', re.sub(r'\bU\.S\.(?=\s+(?:[a-z]|Treasur))', 'US', t))


def gotowe(x, en=False):
    """v773: linia faktów → zwykłe zdanie: „Rezerwy banków, czyli … (stan na 16 grudnia): 2,92 bln USD; …” → „Rezerwy banków, czyli …, to 2,92 bln USD (stan na 16 grudnia); …”."""
    x = re.sub(r' \((stan na|as of) ([^)]+)\): ([^;]+);', r', amount to \3 (\1 \2);' if en else r', to \3 (\1 \2);', x)
    return re.sub(r'^US Treasury auctions \(([^)]+)\): ', r'At US Treasury auctions (\1), ', x) if en else re.sub(r'^Aukcje obligacji skarbowych USA \(([^)]+)\): ', r'Na aukcjach obligacji skarbowych USA (\1) ', x)


def klucze(F, tematy):
    """v773: zdanie → tematy, o których mówi: po słowie, bez niego po liczbach, a na końcu te same co w poprzednim zdaniu."""
    def k(zd, poprz=()):
        N = {(v, j) for _a, _b, v, j in D.kwoty(zd)}
        return tuple(x for x, rx in tematy.items() if rx.search(zd)) or tuple(x for x, _p, _e, L in F if N and N <= {y[:2] for y in L}) or poprz
    return k


def pisz(nazwa, plik, pliki, dane_f, ocena_f, system, root, now, get, ask, log, site, razem, tematy=None):
    """Wspólna droga tekstu AI: pliki strony → fakty → najwyżej D.PROBY prób → zapis; za tematy odrzucone we wszystkich próbach gotowe zdania z faktów. Każdy błąd = brak tekstu, kod 0."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        P = {}
        for n in pliki:
            try:
                P[n] = get(f'{site}/data/{n}.json')
            except Exception as e:   # noqa: BLE001 — brak jednego pliku = tekst bez tego tematu
                log(f'{nazwa}: {n} — brak pliku ({type(e).__name__})')
        F = dane_f(P, now)
        if len(F) < 2:
            log(f'{nazwa}: za mało świeżych danych (potrzebne co najmniej 2 z {razem} tematów) — bez tekstu'); return 0
        tekst_f, tekst_en, uwaga, kand = '\n'.join('- ' + x[1] for x in F), '\n'.join('- ' + x[2] for x in F), '', []
        for proba in range(1, D.PROBY + 1):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': system},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'{nazwa}: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: popraw(w.get(k), k == 'en') for k in ('pl', 'en')} if isinstance(w, dict) else {}
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [ocena_f(w.get(k), F, k == 'en')] if p]
            kand.append(w)
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'
                log(f'{nazwa}: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            D.zapisz_tekst(root, plik, now, w); log(f'{nazwa}: zapisano {plik} (próba {proba}; tematy: {len(F)})'); return 0
        w, opis = D.naprawa(kand, lambda en: [(x[0], gotowe(x[2] if en else x[1], en)) for x in F], lambda en: klucze(F, tematy or TEMAT),
                            lambda en: lambda t, k: ocena_f(t, [x for x in F if x[0] in k], en, min_zn=1), lambda t, en: ocena_f(t, F, en))
        if w:
            D.zapisz_tekst(root, plik, now, w); log(f'{nazwa}: zapisano {plik} — brakujące zdania z faktów ({opis})'); return 0
        log(f'{nazwa}: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h); {opis}')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'{nazwa}: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    return pisz('ai usa', PLIK, ('rezerwy-fed', 'dealerzy', 'aukcje-kto', 'usa-kto'), dane, ocena, SYSTEM, root, now, get, ask, log, site, 4)


def log_actions(tytul):
    def f(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print(f'::notice title={tytul}::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    return f


if __name__ == '__main__':
    raise SystemExit(main(log=log_actions('AI USA')))

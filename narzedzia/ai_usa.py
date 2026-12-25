#!/usr/bin/env python3
"""v769: „Pieniądz i dług USA w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy i e-maili) z liczb panelu
„dane urzędowe”: rezerwy banków w Fed (data/rezerwy-fed.json), obligacje u głównych dealerów (data/dealerzy.json), kto kupuje dług na aukcjach (data/aukcje-kto.json) i zakupy
zagranicy w kwartale (data/usa-kto.json). Kod zamienia pliki na proste fakty, AI tylko układa zdania. Kontrola jest ostra, bo podobnych kwot jest kilka: każda liczba musi pasować
do tematu zdania ORAZ do swojego słowa (tydzień / rok, fundusze / zagranica, akcje / dług), każde słowo kierunku do prawdziwej zmiany; oceny, przyczyny i zdania bez liczby odpadają.
Trzy próby, inaczej brak tekstu. Wynik: ai/usa.json (strona kopiuje go jako data/ai-usa.json). Zawsze kod 0."""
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
TEMAT = {'r': re.compile(r'\brezerw|\breserve', re.I), 'd': re.compile(r'\bdealer', re.I), 'a': re.compile(r'\baukcj|\bauction', re.I), 'k': re.compile(r'\bkwarta|\bquarter', re.I)}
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


def ocena(t, F, en=False):
    """Powód odrzucenia tekstu modelu albo None."""
    if not isinstance(t, str) or not 80 <= len(t.strip()) <= MAX_ZN:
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
    temat, byly = None, set()
    for zd in re.split(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])', t.strip()):
        W = [k for k, rx in TEMAT.items() if rx.search(zd)]
        if len(W) > 1:
            return f'dwa tematy w jednym zdaniu: „{zd[:60]}”'
        temat = W[0] if W else temat
        if temat not in T:
            return f'zdanie bez tematu z faktów: „{zd[:60]}”'
        if not re.search(r'\d', zd):
            return f'zdanie bez liczby: „{zd[:60]}”'
        M = list(RX_LICZBA.finditer(zd))
        Z = [x for x in M if x[2]]
        for x in M:
            if not x[2] and x[1] not in luzne[temat]:
                return f'liczba bez jednostki albo spoza faktów: {x[1]}'
        for i, x in enumerate(Z):
            v, j = float(x[1].replace(',', '.')), JEDN[x[2].lower()]
            przed = zd[Z[i - 1].end() if i else 0:x.start()]
            po = zd[x.end():Z[i + 1].start() if i + 1 < len(Z) else len(zd)]
            pas = [n for n, y in enumerate(T[temat]) if abs(y[0] - v) < 1e-9 and y[1] == j]
            if not pas:
                return f'liczba spoza faktów tego tematu: {x[0]}'
            kier = [1 if g else -1 for _s, g in sorted([(g.start(), True) for g in GORA.finditer(przed)] + [(g.start(), False) for g in DOL.finditer(przed)])]
            powod = None
            for n in pas:
                _v, _j, znak, wz = T[temat][n]
                if wz is not None:
                    inne = [y[3] for q, y in enumerate(T[temat]) if q != n and y[3] is not None]
                    gdzie = przed if any(w.search(przed) for w in [wz] + inne) else po
                    if not wz.search(gdzie) or any(w.search(gdzie) for w in inne):
                        powod = f'liczba przy złym słowie: {x[0]}'; continue
                if znak is not None and (not kier and not any(g for g in _kier_zd(zd[:x.start()])) or (kier or _kier_zd(zd[:x.start()]))[-1] != znak):
                    powod = f'zły albo brak kierunku przy {x[0]}'; continue
                if znak is None and kier and temat in ('r', 'd'):
                    powod = f'kierunek przy stanie: {x[0]}'; continue
                powod = None; byly.add((temat, n)); break
            if powod:
                return powod
    brak = [k for k in T for n in range(len(T[k])) if (k, n) not in byly]
    return f'pominięte liczby tematu: {TEMAT[brak[0]].pattern.split("|")[int(en)]}' if brak else None


def _kier_zd(s):
    return [z for _p, z in sorted([(g.start(), 1) for g in GORA.finditer(s)] + [(g.start(), -1) for g in DOL.finditer(s)])]


def popraw(t, en=False):
    """Pewna poprawka zapisu: po angielsku kropka dziesiętna."""
    return re.sub(r'(?<=\d),(?=\d{1,2}(?:%| trillion| billion))', '.', t) if en and isinstance(t, str) else t


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        P = {}
        for n in ('rezerwy-fed', 'dealerzy', 'aukcje-kto', 'usa-kto'):
            try:
                P[n] = get(f'{site}/data/{n}.json')
            except Exception as e:   # noqa: BLE001 — brak jednego pliku = tekst bez tego tematu
                log(f'ai usa: {n} — brak pliku ({type(e).__name__})')
        F = dane(P, now)
        if len(F) < 2:
            log('ai usa: za mało świeżych danych (potrzebne co najmniej 2 z 4 tematów) — bez tekstu'); return 0
        tekst_f, tekst_en, uwaga = '\n'.join('- ' + x[1] for x in F), '\n'.join('- ' + x[2] for x in F), ''
        for proba in range(1, D.PROBY + 1):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai usa: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: popraw(w.get(k), k == 'en') for k in ('pl', 'en')} if isinstance(w, dict) else {}
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [ocena(w.get(k), F, k == 'en')] if p]
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'
                log(f'ai usa: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
            with open(os.path.join(root, PLIK), 'w', encoding='utf-8') as fh:
                json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': D.MODEL}, fh, ensure_ascii=False)
            log(f'ai usa: zapisano {PLIK} (próba {proba}; tematy: {len(F)})'); return 0
        log('ai usa: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h)')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'ai usa: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI USA::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

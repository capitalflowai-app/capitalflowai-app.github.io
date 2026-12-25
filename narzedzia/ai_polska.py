#!/usr/bin/env python3
"""v771: „Polska w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy i e-maili) z liczb karty „Polska”: giełda i fundusze
(data/polska-rynek.json), zagranica w obligacjach skarbowych i obligacje oszczędnościowe (data/polska-dlug.json), wypłaty z Unii (data/polska-kapital.json). Fakty liczy kod tak samo jak kafle
karty; AI tylko układa zdania. Kontrola jest ta sama co w ai_usa.py (liczba musi pasować do tematu zdania, do swojego słowa i do kierunku), a do tego waluta zdania: Unia płaci w euro, reszta
jest w złotych. Trzy próby; za tematy odrzucone we wszystkich próbach wchodzą zdania z faktów (dlatego fakty są zwykłymi zdaniami). Wynik: ai/polska.json (strona kopiuje go jako data/ai-polska.json). Zawsze kod 0."""
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_dzis as D   # noqa: E402 — wspólne: model, zakaz słów porad, zapytanie do modelu
import ai_usa as U    # noqa: E402 — wspólna kontrola tekstu i pętla prób

PLIK = os.path.join('ai', 'polska.json')
MAX_DNI = {'g': 7, 'z': 100, 'o': 75, 'f': 75, 'e': 10}   # wiek danych (dni), po którym temat wypada z tekstu
TEMAT = {'g': re.compile(r'\bWIG\b|\bgiełd', re.I), 'z': re.compile(r'\bzagran|\bforeign', re.I), 'o': re.compile(r'\boszczędnościow|\bsavings bond', re.I),
         'f': re.compile(r'\bfundusz\w* inwest|\binvestment fund', re.I), 'e': re.compile(r'\bUni(?:a|i|ą|ę)\b|\bEuropean Union|\bUE\b|\bEU\b')}
MIES = re.compile(r'\bmiesi[ąę]c|\bmonth', re.I)
ZLOTY = re.compile(r'\bzł\b|\bzłot|\bPLN\b|\bzlot', re.I)
EURO = re.compile(r'\beuro\b|\bEUR\b', re.I)
DOLAR = re.compile(r'\bdolar|\bdollar|\bUSD\b|\$', re.I)
AKC, OBL, FUN, ZAG = (re.compile(r'\bakcj\w*|\bstocks?\b|\bshares?\b|\bequit\w*', re.I), re.compile(r'\bobligacj\w*|\bbonds?\b', re.I), re.compile(r'\bfundusz\w*|\bfunds?\b', re.I),
                      re.compile(r'\bzagran\w*|\bforeign\w*', re.I))
INNY = re.compile(r'\b[ms]?WIG-?\d+\w*|\bDAX\b|\bS&P\b|\bNasdaq\b|\bNikkei\b|\bFTSE\b|\bCAC\b|\bDow Jones\b', re.I)   # inny indeks niż WIG
OBCE = {'g': (OBL, FUN, ZAG, INNY), 'z': (AKC, FUN, re.compile(r'\boszczędn\w*|\bsavings\b', re.I)), 'o': (AKC, FUN, ZAG), 'f': (AKC, OBL, ZAG), 'e': (AKC, OBL, ZAG)}   # słowa, których w zdaniu o tym temacie być nie może
PRZY = ('styczniu', 'lutym', 'marcu', 'kwietniu', 'maju', 'czerwcu', 'lipcu', 'sierpniu', 'wrześniu', 'październiku', 'listopadzie', 'grudniu')
SYSTEM = ('Piszesz krótki opis dla zwykłych ludzi, którzy nie znają się na finansach: co się dzieje z pieniędzmi w Polsce. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę i walutę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania, bez sumowania i bez nowych liczb). '
          'O każdym fakcie napisz jedno zdanie, w kolejności z faktów, i nie mieszaj dwóch faktów w jednym zdaniu. Okres („w ciągu miesiąca”, „w ciągu roku”) pisz PRZED liczbą. '
          'Nie zmieniaj kierunku (wzrósł to wzrósł, spadł to spadł). Nie dodawaj ocen, przyczyn, wniosków, porównań, porad ani przewidywań; nie podawaj źródeł danych; każde zdanie ma zawierać liczbę. '
          'Tekst angielski układaj z sekcji <facts_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–5 zdań, "en": ten sam tekst po angielsku}.')


def kwota(mln, wal, n=1):
    """mln → (tekst PL, tekst EN, liczba z tekstu, 'B'): miliardy z n miejscami, jak na kaflu."""
    s = f'{abs(mln) / 1e3:.{n}f}'
    return s.replace('.', ',') + (' mld zł' if wal == 'PLN' else ' mld euro'), f'{s} billion {wal}', float(s), 'B'


def _miesiac(R):
    """Punkt odniesienia „w miesiącu” jak na kaflu indeksu: 21 sesji wcześniej, najwyżej 45 dni."""
    return R[-22] if len(R) > 21 and (U._dzien(R[-1][0]) - U._dzien(R[-22][0])).days <= 45 else None


def _rok(R):
    """„W roku” jak na kaflu: ostatnia sesja najpóźniej 365 dni wcześniej, najwyżej tydzień starsza."""
    k = U._dzien(R[-1][0]) - dt.timedelta(365)
    c = [r for r in R if U._dzien(r[0]) <= k]
    return c[-1] if c and U._dzien(c[-1][0]) >= k - dt.timedelta(7) else None


def dane(P, now):
    """Pliki strony → [(temat, zdanie PL, zdanie EN, liczby)] jak w ai_usa.dane. Temat bez świeżych, pełnych danych wypada."""
    dzis, F = now.date(), []

    def swiezy(k, d):
        return d is not None and 0 <= (dzis - d).days <= MAX_DNI[k]

    def koniec(ym):
        m = re.fullmatch(r'(\d{4})-(\d{2})', str(ym or ''))
        return dt.date(int(m[1]) + int(m[2]) // 12, int(m[2]) % 12 + 1, 1) - dt.timedelta(1) if m else None

    def seria(o, *k):
        for x in k:
            o = o.get(x) if isinstance(o, dict) else None
        return o
    # giełda: zmiana indeksu WIG w miesiącu i w roku
    R = seria(P.get('polska-rynek'), 'gpw', 'idx', 'WIG', 'd')
    if isinstance(R, list) and len(R) > 20 and all(isinstance(r, list) and len(r) >= 2 and U._dzien(r[0]) and U._num(r[1]) and r[1] > 0 for r in R) and swiezy('g', U._dzien(R[-1][0])):
        Z = []
        for x, a, b, w in ((_miesiac(R), 'w ciągu miesiąca', 'over a month', MIES), (_rok(R), 'w ciągu roku', 'over a year', U.ROK)):
            v = round((R[-1][1] / x[1] - 1) * 100, 1) if x else None
            if v:
                zn = 1 if v > 0 else -1
                ru, en = ('wzrósł ', 'rose ') if zn > 0 else ('spadł ', 'fell ')
                if Z and Z[0][2][2] == zn:   # ten sam kierunek — jeden czasownik wystarczy
                    ru = en = ''
                Z.append((f'{a} {ru}o {D.zl(abs(v))}%', f'{en}{abs(v):.1f}% {b}', (abs(v), '%', zn, w)))
        if Z:
            F.append(('g', 'Indeks WIG giełdy w Warszawie ' + ', a '.join(z[0] for z in Z) + '.', 'The WIG index of the Warsaw stock exchange ' + ' and '.join(z[1] for z in Z) + '.', [z[2] for z in Z]))
    # zagranica w obligacjach skarbowych: stan i zmiana roczna (mln zł)
    B = seria(P.get('polska-dlug'), 'pos')
    S, d = seria(B, 's', 'zagr'), koniec(seria(B, 'asof'))
    if isinstance(S, list) and len(S) >= 13 and U._num(S[-1]) and S[-1] > 0 and swiezy('z', d):
        p, L = kwota(S[-1], 'PLN'), [(0, 'B', None, None)]
        L[0] = (p[2], 'B', None, None)
        pl, en = f'Inwestorzy zagraniczni mieli na koniec {D.MIES_PL_D[d.month - 1]} polskie obligacje skarbowe za {p[0]}', f'At the end of {D.MIES_EN[d.month - 1]}, foreign investors held Polish government bonds worth {p[1]}'
        if U._num(S[-13]) and round(abs(S[-1] - S[-13]) / 1e3, 1) > 0:
            z = S[-1] - S[-13]
            q = kwota(z, 'PLN')
            pl += f', a w ciągu roku ich wartość {"wzrosła" if z > 0 else "spadła"} o {q[0]}'; en += f', and over a year this value {"rose" if z > 0 else "fell"} by {q[1]}'
            L.append((q[2], 'B', 1 if z > 0 else -1, U.ROK))
        F.append(('z', pl + '.', en + '.', L))
    # obligacje oszczędnościowe: sprzedaż bez zamiany w miesiącu (mln zł)
    B = seria(P.get('polska-dlug'), 'det')
    b, z, d = seria(B, 'b'), seria(B, 'z'), koniec(seria(B, 'asof'))
    if isinstance(b, list) and isinstance(z, list) and b and len(b) == len(z) and U._num(b[-1]) and U._num(z[-1]) and b[-1] - z[-1] >= 100 and swiezy('o', d):
        p = kwota(b[-1] - z[-1], 'PLN')
        F.append(('o', f'W {PRZY[d.month - 1]} na obligacje oszczędnościowe wpłacono {p[0]} nowych pieniędzy.', f'In {D.MIES_EN[d.month - 1]}, {p[1]} of new money went into savings bonds.', [(p[2], 'B', None, None)]))
    # fundusze inwestycyjne: wpłaty minus wypłaty w miesiącu (mld zł)
    R, d = seria(P.get('polska-rynek'), 'fundusze', 'm'), U._dzien(seria(P.get('polska-rynek'), 'fundusze', 'asof'))
    if isinstance(R, list) and R and isinstance(R[-1], list) and len(R[-1]) == 5 and U._num(R[-1][4]) and abs(R[-1][4]) >= 0.005 and swiezy('f', d):
        v = R[-1][4]
        p, m = kwota(v * 1e3, 'PLN', 2), d.month - 1
        F.append(('f', f'{"Do" if v > 0 else "Z"} funduszy inwestycyjnych {"wpłynęło" if v > 0 else "odpłynęło"} w {PRZY[m]} netto {p[0]}.',
                  f'Investment funds {"received a net" if v > 0 else "lost a net"} {p[1]} in {D.MIES_EN[m]}.', [(p[2], 'B', None, None)]))
    # wypłaty z Unii w tym roku (mln euro)
    B = seria(P.get('polska-kapital'), 'ue')
    y, t, d = seria(B, 'yr'), seria(B, 'total'), U._dzien(seria(B, 'asof'))
    p0 = seria(B, 'ydr', str(y - 1)) if isinstance(y, int) else None
    if U._num(t) and U._num(p0) and t - p0 >= 100 and d and d.year == y and swiezy('e', d):
        p = kwota(t - p0, 'EUR')
        F.append(('e', f'Unia Europejska wypłaciła Polsce w {y} roku {p[0]}.', f'The European Union paid Poland {p[1]} in {y}.', [(p[2], 'B', None, None)]))
    return F


def waluta(t):
    """Zdanie z kwotą w złej walucie albo bez waluty → powód, inaczej None."""
    temat = None
    for zd in D.zdania(t):
        temat = next((k for k, rx in TEMAT.items() if rx.search(zd)), temat)
        if DOLAR.search(zd):
            return f'dolary w tekście o Polsce: „{zd[:60]}”'
        if re.search(r'\bmld\b|\bbillion\b', zd):
            dobra, zla = (EURO, ZLOTY) if temat == 'e' else (ZLOTY, EURO)
            if not dobra.search(zd) or zla.search(zd):
                return f'zła waluta: „{zd[:60]}”'
    return None


PLUS = re.compile(r'\bwpłyn|\bnapłyn|\bprzyby|\bzysk|\bwpłac|\breceiv|\binflow|\btook in|\bgain', re.I)
MINUS = r'\bodpłyn|\bwypłyn|\bubył|\bstrac|\bwycof|\bzabra|\bspad|\bzmal|\blost\b|\boutflow|\bflowed out|\bwithdr|\bfell\b|\bdropp?'
ZLE = {'f': re.compile(MINUS + r'|\bwypłac', re.I), 'o': re.compile(MINUS + r'|\bwypłac|\bwykup|\bredeem', re.I),
       'e': re.compile(MINUS + r'|\bwpłac|\bPolska (?:za|wy)płac|\bPoland paid|\bpaid (?:in)?to the (?:EU|European)|\bfrom Poland', re.I)}   # e: to Unia płaci Polsce, nie odwrotnie


def tematami(t, F, en=False):
    """Zdanie po zdaniu: miesiąc z faktu TEGO tematu, nazwa rzeczy (obligacje) i kierunek pieniędzy (fakt „Z funduszy … odpłynęło” = minus)."""
    minus, temat, rx = {x[0] for x in F if x[0] == 'f' and x[1].startswith('Z ')}, None, U.RX_MIES[int(en)]
    M = {x[0]: {m.lower()[:3] for m in rx.findall(x[2 if en else 1])} for x in F}
    nazwane = set()
    for zd in D.zdania(t):
        temat = next((k for k, w in TEMAT.items() if w.search(zd)), temat)
        zly = next((m for m in rx.findall(zd) if m.lower()[:3] not in M.get(temat, ())), None)
        if zly:
            return f'miesiąc z innego tematu ({zly}): „{zd[:60]}”'
        zle = (PLUS if temat in minus else ZLE[temat]).search(zd) if temat in ZLE else None
        if zle:
            return f'zły kierunek: „{zle[0]}” w zdaniu „{zd[:60]}”'
        if OBL.search(zd):
            nazwane.add(temat)
    brak = [k for k in ('z', 'o') if k in M and k not in nazwane and any(TEMAT[k].search(zd) for zd in D.zdania(t))]
    return f'zdanie bez słowa „obligacje”: temat {brak[0]}' if brak else None


def ocena(t, F, en=False, min_zn=80):
    return U.ocena(t, F, en, TEMAT, ('z',), min_zn, OBCE) or waluta(t) or tematami(t, F, en)


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    return U.pisz('ai polska', PLIK, ('polska-rynek', 'polska-dlug', 'polska-kapital'), dane, ocena, SYSTEM, root, now, get, ask, log, site, 5, TEMAT)


if __name__ == '__main__':
    raise SystemExit(main(log=U.log_actions('AI Polska')))

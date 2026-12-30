#!/usr/bin/env python3
"""v620 (plan 18.12.2026, D3 i D4): kontrola skoków — każdy szereg z historią w plikach data/*.json sprawdzany sam, także w plikach dodanych później.
Szereg = lista wierszy [dzień albo miesiąc albo epoka, liczba, …] albo tabele równoległe ({'d'|'m'|'q': [dni], 'x': [liczby]}) z co najmniej SK_MIN punktami.
Poziom (wszystkie liczby dodatnie): zmiana = |ln(v1 / v0)|; przepływ (różne znaki): zmiana = |v|. Punkt z ostatnich SK_OGON punktów jest „skokiem”, gdy zmiana przekracza
SK_POZIOM (poziom) albo SK_PRZEPLYW (przepływ) razy największą zmianę z wcześniejszej historii szeregu, a dla poziomu także SK_MIN_LN. Taki ruch to zwykle zła jednostka,
przesunięta kolumna albo zmiana formatu u wydawcy — nie rynek. Wynik: tylko informacja dla kontroli (ℹ️/⚠️), nigdy zmiana danych. Bez sieci, biblioteka standardowa."""
import datetime, math, re

SK_MIN = 60          # punktów historii przed sprawdzanym punktem
SK_OGON = 3          # sprawdzane ostatnie punkty szeregu
SK_POZIOM = 2.5      # razy największa wcześniejsza zmiana dzienna (miesięczna) poziomu
SK_PRZEPLYW = 5.0    # razy największy wcześniejszy przepływ
SK_MIN_LN = math.log(1.15)   # poziom: ruch poniżej 15% nigdy nie jest skokiem (spokojne szeregi, np. kurs trzymany przez bank centralny)
_DZIEN = re.compile(r'^\d{4}(-\d{2}(-\d{2})?|-?Q\d|-W\d{2})$')


def _data(x):
    if isinstance(x, str) and _DZIEN.match(x[:10]):
        return x[:10]
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        s = x / 1000 if x > 1e11 else x
        if 9.4e8 < s < 4.1e9:   # 2000–2100
            return datetime.datetime.fromtimestamp(s, datetime.timezone.utc).strftime('%Y-%m-%d')
    return None


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


SK_MIN2, SK_OGON2 = 8, 24   # v670: druga kontrola (zero, skok z powrotem) — także krótkie szeregi miesięczne; sprawdzane ostatnie 24 punkty (zero: 6)
SK_WROT, SK_WROT_LN = 0.002, 0.05   # v670: powrót do tej samej liczby (0,2%) po ruchu ponad 5%


def szeregi(o, p='', mn=SK_MIN):
    """Wszystkie szeregi w pliku: (ścieżka, [(dzień, liczba), …] rosnąco)."""
    if isinstance(o, dict):
        for dk in ('d', 'm', 'q', 't', 'dni', 'dates'):
            D = o.get(dk)
            if isinstance(D, list) and len(D) > mn and _data(D[0]) and _data(D[-1]):
                for k, v in o.items():
                    if k != dk and isinstance(v, list) and len(v) == len(D):
                        s = [(_data(a), b) for a, b in zip(D, v) if _data(a) and _num(b)]
                        if len(s) > mn:
                            yield f'{p}/{k}', sorted(s)
        for k, v in o.items():
            yield from szeregi(v, f'{p}/{k}', mn)
    elif isinstance(o, list) and len(o) > mn and all(isinstance(r, list) and len(r) > 1 for r in (o[0], o[-1])) and _data(o[0][0]) and _data(o[-1][0]):
        W = [r for r in o if isinstance(r, list) and len(r) > 1 and _data(r[0])]
        for i in range(1, max(len(r) for r in W)):
            s = [(_data(r[0]), r[i]) for r in W if len(r) > i and _num(r[i])]
            if len(s) > mn:
                yield f'{p}[{i}]', sorted(s)
    elif isinstance(o, list) and len(o) <= 400:
        for i, v in enumerate(o):
            if isinstance(v, (dict, list)):
                yield from szeregi(v, f'{p}/{i}', mn)


def skoki(s, ogon=SK_OGON, poziom=SK_POZIOM, przeplyw=SK_PRZEPLYW):
    """[(dzień, poprzednia, wartość, ile razy więcej niż największa wcześniejsza zmiana)] wśród ostatnich `ogon` punktów."""
    v = [x for _, x in s]
    out, poz = [], all(x > 0 for x in v)
    if len(set(v)) < 10:   # stany, stopy i kody — nie szereg rynkowy
        return out
    zm = [abs(math.log(b / a)) for a, b in zip(v, v[1:])] if poz else [abs(x) for x in v[1:]]
    for i in range(max(SK_MIN, len(zm) - ogon), len(zm)):
        mx = max(zm[:i])
        if mx > 0 and zm[i] > mx * (poziom if poz else przeplyw) and (not poz or zm[i] > SK_MIN_LN):
            out.append((s[i + 1][0], v[i], v[i + 1], round(zm[i] / mx, 1)))
    return out


def usterki(s):
    """v670: [(rodzaj, dzień, poprzednia, wartość)] — błędy zapisu u wydawcy widoczne bez długiej historii:
    'zero'   — szereg stale dodatni i spokojny (najmniejsza > 30% największej) nagle ma zero wśród ostatnich 6 punktów: brak odczytu zapisany jako 0,
    'powrót' — jeden punkt skacze o ponad 5% i 4× więcej niż zwykle, a następny wraca do tej samej liczby: literówka.
    Małe liczby całkowite (dni, liczba spółek, odczyty zaokrąglone) pominięte — tam 0 i ±1 są zwykłe."""
    v, out = [x for _, x in s], []
    maly = lambda x: abs(x) < 100 and float(x).is_integer()
    z0 = next((i for i, x in enumerate(v) if x == 0), None)
    if z0 is not None and z0 >= SK_MIN2 - 2 and z0 >= len(v) - 6 and min(v[:z0]) > .3 * max(v[:z0]) > 0 and not maly(v[z0 - 1]):
        out.append(('zero', s[z0][0], v[z0 - 1], 0))
    zm = [abs(b - a) / abs(a) if a else 0 for a, b in zip(v, v[1:])]
    for i in range(max(1, len(v) - SK_OGON2), len(v) - 1):
        a, b, c = v[i - 1:i + 2]
        if a and not maly(a) and abs(c - a) <= SK_WROT * abs(a) and zm[i - 1] > SK_WROT_LN:
            r = sorted(x for j, x in enumerate(zm) if j not in (i - 1, i))
            if r and zm[i - 1] > 4 * r[int(.98 * (len(r) - 1))]:
                out.append(('powrót', s[i][0], a, b))
    return out


SK_BEZ_USTEREK = ('klimat/po/', 'interwencje/hk/s')   # v675: opady dzień po dniu — jeden deszczowy dzień między suchymi to pogoda, nie błąd zapisu; v843: saldo banków w Hongkongu rośnie na jedną noc, gdy pożyczają w urzędzie walutowym (28.12.2026: 54 208 → 89 516 → 54 208, zgodnie z tabelą urzędu)

SK_BEZ_SKOKOW = re.compile(r'^ucits-przeplywy/seria/g/\w+/rows\[[23]\]$')   # v754: kolumny opisujące odczyt (część wartości grupy z danymi, liczba funduszy), nie rynek: rano, zanim podadzą wszyscy wydawcy, zawsze niższe


def sprawdz_usterki(czyt, pliki):
    """v670: → [{'p': plik i ścieżka, 'r': rodzaj, 'd', 'a', 'b'}] dla wszystkich szeregów z co najmniej SK_MIN2 punktami."""
    w = []
    for f in pliki:
        j = czyt(f)
        if isinstance(j, (dict, list)):
            w += [{'p': f + p, 'r': r, 'd': d, 'a': a, 'b': b} for p, s in szeregi(j, '', SK_MIN2 - 1) if not (f + p).startswith(SK_BEZ_USTEREK) and not SK_BEZ_SKOKOW.match(f + p) for r, d, a, b in usterki(s)]
    return w


def sprawdz(czyt, pliki):
    """→ {'n': liczba szeregów, 'pl': liczba plików, 'w': [{'p': plik i ścieżka, 'd', 'a', 'b', 'x'}]} — czyt(nazwa) → plik albo None."""
    n, pl, w = 0, 0, []
    for f in pliki:
        j = czyt(f)
        if not isinstance(j, (dict, list)):
            continue
        k = 0
        for p, s in szeregi(j):
            if SK_BEZ_SKOKOW.match(f + p):
                continue
            k += 1
            w += [{'p': f + p, 'd': d, 'a': a, 'b': b, 'x': x} for d, a, b, x in skoki(s)]
        n += k; pl += bool(k)
    return {'n': n, 'pl': pl, 'w': sorted(w, key=lambda r: -r['x'])}

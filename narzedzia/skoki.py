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


def szeregi(o, p=''):
    """Wszystkie szeregi w pliku: (ścieżka, [(dzień, liczba), …] rosnąco)."""
    if isinstance(o, dict):
        for dk in ('d', 'm', 'q', 't', 'dni', 'dates'):
            D = o.get(dk)
            if isinstance(D, list) and len(D) > SK_MIN and _data(D[0]) and _data(D[-1]):
                for k, v in o.items():
                    if k != dk and isinstance(v, list) and len(v) == len(D):
                        s = [(_data(a), b) for a, b in zip(D, v) if _data(a) and _num(b)]
                        if len(s) > SK_MIN:
                            yield f'{p}/{k}', sorted(s)
        for k, v in o.items():
            yield from szeregi(v, f'{p}/{k}')
    elif isinstance(o, list) and len(o) > SK_MIN and all(isinstance(r, list) and len(r) > 1 for r in (o[0], o[-1])) and _data(o[0][0]) and _data(o[-1][0]):
        W = [r for r in o if isinstance(r, list) and len(r) > 1 and _data(r[0])]
        for i in range(1, max(len(r) for r in W)):
            s = [(_data(r[0]), r[i]) for r in W if len(r) > i and _num(r[i])]
            if len(s) > SK_MIN:
                yield f'{p}[{i}]', sorted(s)
    elif isinstance(o, list) and len(o) <= 400:
        for i, v in enumerate(o):
            if isinstance(v, (dict, list)):
                yield from szeregi(v, f'{p}/{i}')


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


def sprawdz(czyt, pliki):
    """→ {'n': liczba szeregów, 'pl': liczba plików, 'w': [{'p': plik i ścieżka, 'd', 'a', 'b', 'x'}]} — czyt(nazwa) → plik albo None."""
    n, pl, w = 0, 0, []
    for f in pliki:
        j = czyt(f)
        if not isinstance(j, (dict, list)):
            continue
        k = 0
        for p, s in szeregi(j):
            k += 1
            w += [{'p': f + p, 'd': d, 'a': a, 'b': b, 'x': x} for d, a, b, x in skoki(s)]
        n += k; pl += bool(k)
    return {'n': n, 'pl': pl, 'w': sorted(w, key=lambda r: -r['x'])}

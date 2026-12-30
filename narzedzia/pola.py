#!/usr/bin/env python3
"""v630 (plan 18.12.2026, D3): kontrola pól, które nagle pustoszeją. 16–18.12.2026 zmiana tygodniowa pozycji w kontraktach była pusta dla wszystkich 30 rynków naraz (wydawca zmienił
rytm raportów), a żaden test ani kontrola tego nie zauważyły: plik był świeży, liczby w zakresach, brakowało tylko jednej kolumny. Tu każda grupa podobnych wpisów (rynki, fundusze,
kraje, giełdy) ma zapamiętane, jaka część wpisów zwykle ma dane pole. Spadek o co najmniej PO_SPADEK punktów trwający ponad PO_CZEKA_H = uwaga. Przerwy, które same mijają (weekend,
święto), kontrola zapamiętuje i następnym razem czeka PO_RAZY razy dłużej niż najdłuższa z nich. Tak samo liczba wpisów w grupie (gdy zniknie ponad połowa rynków albo krajów).
Wynik: tylko informacja — danych nie zmienia. Pamięć: kontrola/pola.json. Bez sieci, biblioteka standardowa."""
import collections, datetime, json, os, re

PO_MIN = 5         # wpisów w grupie — mniejsza grupa nie jest sprawdzana
PO_SPADEK = 50     # punktów procentowych (liczba wpisów: procent dotychczasowej liczby)
PO_CZEKA_H = 24    # h — krócej trwający spadek jeszcze nie jest uwagą
PO_RAZY = 1.5      # razy najdłuższa przerwa, która kiedyś minęła sama
PO_OPADA = 2       # punkty na dobę — tak wolno maleje zapamiętany poziom po małych spadkach (duży spadek rozłożony na kilka dni też wyjdzie)
PO_NORMA_D = 45    # dni — po tylu dniach niski poziom staje się nową normą
PO_NIEMA_D = 30    # dni — pole niewidziane dłużej wypada z pamięci
PO_POMIN = ('meta',)   # dziennik przebiegu: listy awarii i błędów z natury się zmieniają
PO_BEZ = ('src', 'brak')      # v831: podpis źródła przy wpisie to nie liczba — znika, gdy po źródle zapasowym wraca główne (prąd 27.12.2026); v843: „brak” = nasz licznik „sesja jeszcze nie przyszła” (indeksy), więc znika, gdy dane przyszły
PO_LICZNIK = ('n', 'od', 'ost')   # v838: licznik nieudanych prób obok „ok” (obce/br/ser) — znika, gdy źródło wraca, więc jego brak to dobra wiadomość
_DATA = re.compile(r'^\d{4}(-\d{2}(-\d{2})?|-?Q\d|-W\d{2})?$')


def _podobne(L):
    """Czy słowniki mają podobną budowę: pola obecne w co najmniej 60% z nich to co najmniej połowa pól typowego wpisu."""
    if len(L) < PO_MIN:
        return False
    n = collections.Counter(k for x in L for k in x)
    m = sorted(len(x) for x in L)[len(L) // 2]
    return m > 0 and sum(c >= 0.6 * len(L) for c in n.values()) >= 0.5 * m


def pola(o):
    """Plik → ({pole: [ile wpisów grupy, ile z nich ma coś w tym polu]}, {grupa: liczba wpisów}, {grupy, także zagnieżdżone}). Ścieżka grupy kończy się na „/*”; pola o nazwie będącej datą pominięte."""
    W, P, G = collections.Counter(), collections.Counter(), {}

    def idz(x, p, w):
        if isinstance(x, dict):
            W[p] += 1
            D = {k: v for k, v in x.items() if isinstance(v, dict)}
            gr = _podobne(list(D.values()))
            if gr and not w:
                G[p + '/*'] = len(D)
            for k, v in x.items():
                if isinstance(v, dict) and _DATA.match(str(k)) and not gr:
                    continue   # osobny wpis każdego dnia — ścieżka zmieniałaby się codziennie
                if isinstance(v, dict) and v:
                    idz(v, p + ('/*' if gr else '/' + str(k)), w or gr)
                elif w and not (gr and isinstance(v, dict)) and not _DATA.match(str(k)):
                    P[(p, str(k))] += v is not None and v != '' and v != [] and v != {}
                if isinstance(v, list):
                    idz(v, p + '/' + str(k), w)
        elif isinstance(x, list) and len(x) >= PO_MIN and all(isinstance(v, dict) for v in x) and _podobne(x):
            for v in x:
                idz(v, p + '/*', True)
    idz(o, '', False)
    return {f'{p}/{k}': [W[p], n] for (p, k), n in P.items() if W[p] >= PO_MIN}, G, {p for p, n in W.items() if n >= PO_MIN and p.endswith('/*')}


def teraz(czyt, pliki):
    """→ {'f': [pliki odczytane], 'p': {pole: procent wpisów z danymi}, 'g': {grupa: liczba wpisów}, 'w': {grupy}} — czyt(nazwa) → plik albo None."""
    F, P, G, W = [], {}, {}, set()
    for f in pliki:
        j = None if f in PO_POMIN else czyt(f)
        if not isinstance(j, (dict, list)):
            continue
        p, g, gr = pola(j)
        F.append(f)
        P.update({f + k: round(100 * n / w) for k, (w, n) in p.items()})
        G.update({f + k: n for k, n in g.items()})
        W |= {f + k for k in gr}
    return {'f': F, 'p': P, 'g': G, 'w': sorted(W)}   # lista: raport kontroli jest zapisywany jako JSON


def _godz(a, b):
    return (datetime.datetime.fromisoformat(b) - datetime.datetime.fromisoformat(a)).total_seconds() / 3600


def _krok(w, u, at, nowy_dzien, lb):
    """Zapis pola w = {'w': zwykle, 'od': początek spadku, 'mx': najdłuższa przerwa, która minęła sama} i nowa wartość u → (nowy zapis, godziny spadku do zgłoszenia albo None)."""
    z, r = w['w'], {k: w[k] for k in ('w', 'od', 'mx') if k in w}
    if z > 0 and (u <= z * (1 - PO_SPADEK / 100) if lb else z - u >= PO_SPADEK):
        r.setdefault('od', at)
        h = _godz(r['od'], at)
        if h > PO_NORMA_D * 24:
            return {'w': u}, None
        return r, (h if h >= max(PO_CZEKA_H, PO_RAZY * r.get('mx', 0)) else None)
    if 'od' in r:
        h = round(_godz(r.pop('od'), at))
        if h > r.get('mx', 0):
            r['mx'] = h
    r['w'] = u if u >= z else max(u, round(z * (1 - PO_OPADA / 100)) if lb else z - PO_OPADA) if nowy_dzien else z
    return r, None


def _licznik(k, X):
    """Czy pole jest licznikiem awarii: n / od / ost w grupie, która ma też pola „ok” i „ost”."""
    g, f = k.rsplit('/', 1)
    return f in PO_LICZNIK and g + '/ok' in X and g + '/ost' in X


def porownaj(t, stan, at):
    """Nowy odczyt i pamięć → (lista {'p', 'bylo', 'jest', 'od', 'g': czy liczba wpisów}, nowa pamięć). Pierwszy odczyt albo zły plik pamięci = tylko zapis."""
    dobry = isinstance(stan, dict) and stan.get('v') == 1 and isinstance(stan.get('at'), str) and all(isinstance(stan.get(k), dict) for k in ('p', 'g'))
    nd = dobry and stan['at'][:10] != at[:10]
    out, N, gr = [], {'v': 1, 'at': at}, set(t['w'])
    for c, lb in (('p', False), ('g', True)):
        S = stan[c] if dobry else {}
        M = {}
        X = set(S) | set(t[c])
        for k in sorted(X):
            if c == 'p' and (k.rsplit('/', 1)[-1] in PO_BEZ or _licznik(k, X)):
                continue
            w = S.get(k)
            if not (isinstance(w, dict) and isinstance(w.get('w'), (int, float)) and all(isinstance(w.get(x, ''), str) for x in ('od', 'nie'))):
                w = None
            u = t[c].get(k)
            if u is None and c == 'p' and k.rsplit('/', 1)[0] in gr:
                u = 0   # grupa jest, pola nie ma w żadnym wpisie
            if u is None:
                if w:   # plik nieodczytany albo grupa ma inną budowę — nie wiadomo, więc bez uwagi
                    nie = w.get('nie') or at[:10]
                    if _godz(nie, at[:10]) <= PO_NIEMA_D * 24:
                        M[k] = dict(w, nie=nie)
                continue
            if w is None:
                M[k] = {'w': u}
                continue
            M[k], h = _krok(w, u, at, nd, lb)
            if h is not None:
                out.append({'p': k, 'bylo': w['w'], 'jest': u, 'od': M[k]['od'], 'g': lb})
        N[c] = M
    return out, N


def opis(L, ile=6):
    """Lista spadków → najwyżej jedna uwaga; pola jednej grupy z tym samym początkiem razem."""
    G = {}
    for x in L:
        g, f = (x['p'], None) if x['g'] else x['p'].rsplit('/', 1)
        G.setdefault((g, x['od'][:10], x['g']), []).append((f, x))
    T = []
    for (g, od, lb), X in sorted(G.items(), key=lambda a: (-len(a[1]), a[0])):
        x = X[0][1]
        T.append(f'{g}: wpisów {x["jest"]} zamiast {x["bylo"]} (od {od})' if lb
                 else f'{g}: {", ".join(f for f, _ in X[:5])}{" …" if len(X) > 5 else ""} — dane ma {x["jest"]}% wpisów, zwykle {x["bylo"]}% (od {od})')
    return [f'pola, które nagle opustoszały ({len(T)}) — plik jest świeży, ale brakuje części liczb (zmiana u wydawcy albo błąd odczytu): '
            + '; '.join(T[:ile]) + ('; …' if len(T) > ile else '')] if T else []


def sprawdz(t, sciezka, at):
    """Porównuje odczyt z pamięcią w pliku, zapisuje nową pamięć → lista uwag (0 albo 1)."""
    try:
        with open(sciezka, encoding='utf-8') as f:
            stan = json.load(f)
    except (OSError, ValueError):
        stan = None
    L, N = porownaj(t, stan, at)
    with open(sciezka + '.tmp', 'w', encoding='utf-8') as f:   # jedno pole = jedna linia (małe różnice w repozytorium)
        f.write('{"v": 1, "at": ' + json.dumps(N['at']) + ',\n' + ',\n'.join(
            f'"{c}": {{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}' for k, v in N[c].items()) + '\n}' for c in ('p', 'g')) + '}\n')
    os.replace(sciezka + '.tmp', sciezka)
    return opis(L)

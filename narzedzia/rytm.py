#!/usr/bin/env python3
"""v575: rytm danych — wykrywa źródła, które odpowiadają bez błędu, ale przestały dopisywać dane (13.12.2026: pozycje w Londynie stały od 3.11 bez ostrzeżenia).
Pobiera pliki danych strony (spis: data/manifest.json), w każdym znajduje szeregi z datami i z samych danych uczy się, jak często przybywa nowa data.
Pamięć: kontrola/rytm.json — dla każdej grupy szeregów ostatnia data, dzień jej pierwszego zobaczenia i wiek poprzedniej daty w chwili przyjścia nowszej (uczenie).
Próg na początku: 2,5 zwykłego odstępu albo 1,5 najdłuższego + 10 dni; po NAUKA_MIN nowych datach — z zapamiętanych opóźnień wydawcy.
Wynik czyta kontrola.py (rytm_uwagi). Kod wyjścia zawsze 0; przy kłopocie z pobraniem pliku jego grupy zostają bez zmian."""
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import urllib.request

ADRES = 'https://capitalflowai-app.github.io/data/'
PLIK = os.path.join('kontrola', 'rytm.json')
N_MIN = 8          # krótszy szereg nie mówi nic o rytmie
KROKI = 26         # tyle ostatnich odstępów
RODZENSTWO = 10    # od tylu gałęzi obok siebie (np. kraje) liczy się cała rodzina, nie pojedynczy kraj
NAUKA_MIN, NAUKA_MAX = 3, 20
BRAK_OD, BRAK_DO = 2, 14   # dni: grupa zniknęła z pliku — uwaga od / zapomnij po
BRAK_N = 12        # znikanie liczy się tylko dla dłuższych szeregów (listy zdarzeń bywają puste)
LIMIT_S = 100
WZORY = ((re.compile(r'^(\d{4})-(\d{2})-(\d{2})$'), lambda m: (int(m[1]), int(m[2]), int(m[3]))), (re.compile(r'^(\d{4})-(\d{2})$'), lambda m: (int(m[1]), int(m[2]), 1)),
         (re.compile(r'^(\d{4})-?Q([1-4])$'), lambda m: (int(m[1]), 3 * int(m[2]) - 2, 1)))
POLA = ('d', 'date', 'data', 'm', 't', 'dzien')


def data(x):
    """'2026-12-08' | '2026-11' | '2026-Q3' → date (początek okresu); inne = None."""
    if isinstance(x, str) and len(x) <= 10:
        for w, f in WZORY:
            m = w.match(x)
            if m:
                try:
                    return dt.date(*f(m))
                except ValueError:
                    return None
    return None


def szeregi(x, sc=()):
    """Wszystkie szeregi z datami w pliku → (ścieżka, [daty rosnąco]). Szereg = co najmniej N_MIN różnych dat po kolei: klucze słownika, lista dat,
    lista list z datą na początku albo lista obiektów z polem daty."""
    if isinstance(x, dict):
        d = [data(k) for k in x] if len(x) >= N_MIN else []
        if d and all(d):
            yield sc, sorted(d)
            return
        for k, v in x.items():
            yield from szeregi(v, sc + (str(k),))
    elif isinstance(x, list):
        if len(x) >= N_MIN:
            for f in (lambda e: e, lambda e: e[0] if isinstance(e, list) and e else None, *(lambda e, p=p: e.get(p) if isinstance(e, dict) else None for p in POLA)):
                d = [data(f(e)) for e in x]
                if all(d):
                    if len(set(d)) == len(d) and d in (sorted(d), sorted(d, reverse=True)):
                        yield sc, sorted(d)
                    return
        if len(x) < 60:
            for v in x:
                yield from szeregi(v, sc + ('#',))


def grupy(nazwa, j):
    """Plik danych → {grupa: {d: najnowsza data, k: zwykły odstęp, m: najdłuższy odstęp, n: długość}}; grupę reprezentuje jej najświeższy szereg."""
    zn, rodz = [], {}
    for sc, d in szeregi(j):
        k = (nazwa,) + sc
        o = [(b - a).days for a, b in zip(d, d[1:])][-KROKI:]
        zn.append((k, (d[-1], -statistics.median(o), max(o), len(d))))
        rodz.setdefault(k[:2], set()).add(k[:3])
    out = {}
    for k, v in zn:
        g = k[:3] if len(rodz[k[:2]]) < RODZENSTWO else k[:2]
        if g not in out or v > out[g]:
            out[g] = v
    return {'/'.join(g): {'d': v[0].isoformat(), 'k': -v[1], 'm': v[2], 'n': v[3]} for g, v in out.items()}


def prog(g):
    """Po ilu dniach od ostatniej daty grupa „stoi”: z zapamiętanych opóźnień, a zanim się nauczy — z odstępów w szeregu."""
    w = [x for x in (g.get('w') or []) if isinstance(x, (int, float)) and x >= 0]   # v590: ujemne (daty w przyszłości) to nie opóźnienie
    if len(w) >= NAUKA_MIN:
        return 1.5 * max(w) + g['m'] + 2
    return max(2.5 * max(g['k'], 1), 1.5 * g['m']) + 10 + g['k']


def aktualizuj(pam, plik, nowe, dzis):
    """Pamięć po odczycie jednego pliku (zmienia pam): nowa data = nauka; cofnięta albo brakująca = zapis dnia, od którego tak jest."""
    for g, v in nowe.items():
        p = pam.get(g)
        s = {**v, 'od': dzis.isoformat()}
        if p:
            s['w'] = list(p.get('w') or [])
            if v['d'] == p['d']:
                s['od'] = p['od']
            elif v['d'] > p['d']:
                op = (dzis - dt.date.fromisoformat(p['d'])).days
                if op >= 0:   # v590: poprzednia data w przyszłości (prognoza) — bez nauki
                    s['w'] = (s['w'] + [op])[-NAUKA_MAX:]
            if v['d'] < p['d']:   # data się cofnęła: zostaje dawna najnowsza, żeby błąd było widać
                s = {**p, 'cofka': p.get('cofka') or dzis.isoformat()}
                if (dzis - dt.date.fromisoformat(s['cofka'])).days > BRAK_DO:
                    s = {**v, 'od': dzis.isoformat(), 'w': p.get('w') or []}
            if not s.get('w'):
                s.pop('w', None)
        pam[g] = s
    for g in [g for g in pam if g.split('/')[0] == plik and g not in nowe]:
        if g.count('/') > 1 and '/'.join(g.split('/')[:2]) in nowe:   # v749: 25.12.2026 — 9 → 10 krajów w stopy/wprost; dane są, zmienił się tylko sposób grupowania
            del pam[g]
            continue
        p = pam[g]
        p['brak'] = p.get('brak') or dzis.isoformat()
        if (dzis - dt.date.fromisoformat(p['brak'])).days > BRAK_DO:
            del pam[g]


def wynik(pam, dzis):
    """Grupy z kłopotem → [{g, co: stoi|brak|cofka, d, dni, zwykle}], najdłużej stojące względem swojego progu najpierw."""
    out = []
    for g, p in pam.items():
        wiek = (dzis - dt.date.fromisoformat(p['d'])).days
        if p.get('brak'):
            if p['n'] >= BRAK_N and (dzis - dt.date.fromisoformat(p['brak'])).days >= BRAK_OD:
                out.append((9.0, {'g': g, 'co': 'brak', 'd': p['d'], 'dni': wiek}))
        elif p.get('cofka'):
            out.append((8.0, {'g': g, 'co': 'cofka', 'd': p['d'], 'dni': wiek}))
        elif wiek >= 0 and wiek > prog(p):   # v590: najnowsza data w przyszłości — nie stoi
            out.append((wiek / prog(p), {'g': g, 'co': 'stoi', 'd': p['d'], 'dni': wiek, 'zwykle': round(p['k'])}))
    return [x for _, x in sorted(out, key=lambda y: (-y[0], y[1]['g']))]


# v706: pojedynczy kraj (pozycja) w tyle za resztą swojej grupy. Grupy powyżej celowo liczą rodzinę krajów razem, więc 23.12.2026 stopa Indii stała od 9 tygodni,
# a inflacja Holandii od 2 miesięcy bez śladu w kontroli. Liczy się grupa co najmniej RODZENSTWO pozycji, każda z własną datą.
TYL_POLA = ('asof', 'date', 'd', 'm', 'day', 'data')
TYL_POMIN = ('meta', 'manifest')      # stany źródeł mają własną kontrolę świeżości
TYL_POMIN_GAL = ('st', 'statusy')
TYL_DNI, TYL_WSP = 20, 0.6            # w tyle: o ponad max(25, 20 + 0,6 × wiek środkowej daty) dni za środkową datą grupy
TYL_NOWE = 14                         # tyle dni uwaga jest w raporcie; potem wraca, gdy zaległość urośnie dwa razy


def data_pozycji(v):
    """Data jednego wiersza (kraju): najnowsza z pól TYL_POLA; miesiąc i kwartał liczą się od końca okresu."""
    out = []
    for k in TYL_POLA if isinstance(v, dict) else ():
        x = v.get(k); d = data(x)
        if d:
            n = 3 if 'Q' in x else 1 if len(x) == 7 else 0
            if n:
                m = d.month - 1 + n
                d = dt.date(d.year + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1)
            out.append(d)
    return max(out) if out else None


def w_tyle(nazwa, j, dzis):
    """{'plik/ścieżka/pozycja': {'d': data pozycji, 's': środkowa data grupy}} — tylko pozycje wyraźnie za resztą grupy."""
    out = {}

    def idz(o, sc):
        if isinstance(o, dict):
            g = {str(k): data_pozycji(v) for k, v in o.items()}
            for k, v in o.items():
                if str(k) not in TYL_POMIN_GAL:
                    idz(v, sc + (str(k),))
        elif isinstance(o, list) and o and all(isinstance(v, dict) for v in o) and len(o) < 400:
            pole = next((p for p in ('id', 'k', 'a', 'c', 'n', 'sym') if len({str(v.get(p)) for v in o}) == len(o) and all(isinstance(v.get(p), str) for v in o)), None)
            if not pole:
                return   # szereg w czasie, a nie lista krajów
            g = {v[pole]: data_pozycji(v) for v in o}
        else:
            return
        g = {k: d for k, d in g.items() if d and d <= dzis + dt.timedelta(days=40)}
        if len(g) < RODZENSTWO:
            return
        s = sorted(g.values(), reverse=True)[len(g) // 2]
        for k, d in g.items():
            if (s - d).days > max(25, TYL_DNI + TYL_WSP * (dzis - s).days):
                out['/'.join(sc + (k,))] = {'d': d.isoformat(), 's': s.isoformat()}

    if nazwa not in TYL_POMIN:
        idz(j, (nazwa,))
    return out


def tyl_aktualizuj(pam, plik, nowe, dzis):
    """Pamięć pozycji w tyle: 'od' = dzień zauważenia, 'z' = zaległość (dni) w chwili ostatniego zgłoszenia. Pozycja, która dogoniła resztę, znika."""
    for g in [g for g in pam if g.split('/')[0] == plik and g not in nowe]:
        del pam[g]
    for g, v in nowe.items():
        z = (dt.date.fromisoformat(v['s']) - dt.date.fromisoformat(v['d'])).days; p = pam.get(g)
        pam[g] = {**v, 'od': p['od'], 'z': p['z']} if p and z < 2 * p['z'] else {**v, 'od': dzis.isoformat(), 'z': z}


def tyl_wynik(pam, dzis):
    """Pozycje do uwagi w raporcie: zauważone (albo zgłoszone ponownie) najwyżej TYL_NOWE dni temu, najdłużej stojące najpierw."""
    L = [{'g': g, 'd': p['d'], 's': p['s']} for g, p in pam.items() if (dzis - dt.date.fromisoformat(p['od'])).days <= TYL_NOWE]
    return sorted(L, key=lambda x: (x['d'], x['g']))


def pobierz(nazwa):
    q = urllib.request.Request(ADRES + nazwa + '.json?rytm=' + str(int(time.time())), headers={'User-Agent': 'CapitalFlowAI-rytm/1.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(q, timeout=30) as r:
        return json.loads(r.read())


def main(dzis=None, get=pobierz, root='.'):
    dzis = dzis or dt.datetime.now(dt.timezone.utc).date()
    cel = os.path.join(root, PLIK)
    try:
        with open(cel, encoding='utf-8') as f:
            stare = json.load(f)
        pam = stare['grupy']; tyl = stare['tyl'] if isinstance(stare.get('tyl'), dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        pam, tyl = {}, {}
    start, ile, zle = time.monotonic(), 0, 0
    try:
        nazwy = sorted(get('manifest')['f'])
    except Exception as e:   # noqa: BLE001
        print(f'rytm: brak spisu plików ({type(e).__name__}) — pamięć bez zmian')
        return 0
    for n in nazwy:
        if time.monotonic() - start > LIMIT_S:
            print('rytm: koniec czasu — reszta plików następnym razem')
            break
        try:
            try:
                j = get(n)
            except OSError:   # chwilowy błąd sieci — jedna powtórka
                time.sleep(1)
                j = get(n)
            nowe = grupy(n, j)
            zal = w_tyle(n, j, dzis)
            aktualizuj(pam, n, nowe, dzis)
            tyl_aktualizuj(tyl, n, zal, dzis)
            ile += 1
        except Exception as e:   # noqa: BLE001 — jeden zły plik nie zatrzymuje reszty
            zle += 1
            print(f'rytm: {n}: {type(e).__name__}')
    if not ile:
        return 0
    k = wynik(pam, dzis)
    with open(cel + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'at': dzis.isoformat(), 'plikow': ile, 'zle': zle, 'klopoty': k, 'grupy': pam, 'tyl': tyl, 'tyl_nowe': tyl_wynik(tyl, dzis)}, f, ensure_ascii=False, sort_keys=True, indent=0)
    os.replace(cel + '.tmp', cel)
    print(f'rytm: plików {ile}, grup {len(pam)}, z kłopotem {len(k)}')
    for x in k:
        print('  ', x)
    print(f'rytm: pozycji w tyle za resztą grupy {len(tyl)}:', ', '.join(f'{g} {p["d"]}' for g, p in sorted(tyl.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main())

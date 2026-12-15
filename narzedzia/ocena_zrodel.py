#!/usr/bin/env python3
"""v589: ocena źródeł (etap 3 planu samodzielności) — historia awarii każdej części danych z ostatnich OKNO_DNI dni.
Pamięć awarii strony (data/meta.json → 'awarie') trzyma serię tylko 48 h po naprawie; kontrola uruchamia ten program 4 razy na dobę i dopisuje
każdą serię do kontrola/ocena-zrodel.json. Seria: [od, koniec, n, trwa] — koniec = pierwszy udany przebieg po awarii (do) albo ostatni nieudany
(seria trwa albo część zniknęła z przebiegów). Ranking: łączny czas awarii w oknie, liczba serii, najdłuższa seria. Miarę etapu 3 (awarie dłuższe
niż tydzień, cel: najwyżej 5 w dwa miesiące) czyta kontrola.py (ocena_uwagi). Kod wyjścia zawsze 0; przy kłopocie z pobraniem pamięć bez zmian."""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

ADRES = 'https://capitalflowai-app.github.io/data/meta.json'
PLIK = os.path.join('kontrola', 'ocena-zrodel.json')
OKNO_DNI = 60
DLUGA_H = 7 * 24     # h — awaria dłuższa niż tydzień (miara etapu 3)
MAX_SERII = 100      # na część
RANKING = 15


def t(x):
    try:
        v = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
    except ValueError:
        return None
    return v if v.tzinfo else None


def godz(s):
    a, b = t(s[0]), t(s[1])
    return max(0.0, (b - a).total_seconds() / 3600) if a and b else 0.0


def serie_z_meta(aw):
    """{część: {od: [od, koniec, n, trwa]}} z wpisów pamięci awarii (bieżąca seria i poprzednia 'prev'); źródła zakończone pominięte."""
    out = {}
    for k, w in (aw.items() if isinstance(aw, dict) else ()):
        if not (isinstance(k, str) and isinstance(w, dict)) or w.get('zakonczone') is True:
            continue
        od, ost, n, do = w.get('od'), w.get('ost'), w.get('n'), w.get('do')
        if t(od) and t(ost) and isinstance(n, int) and not isinstance(n, bool) and n >= 1:
            koniec = ost if (do is None or w.get('zn') is True or not t(do)) else do
            out.setdefault(k, {})[od] = [od, koniec, n, do is None]
        p = w.get('prev')
        if isinstance(p, list) and len(p) == 3 and t(p[0]) and t(p[1]) and isinstance(p[2], int):
            out.setdefault(k, {}).setdefault(p[0], [p[0], p[1], p[2], False])
    return out


def aktualizuj(pam, aw, now):
    """Dopisuje serie z pamięci awarii; seria oznaczona jako trwająca, której część zniknęła z pamięci — zamknięta; starsze niż okno — usunięte."""
    nowe = serie_z_meta(aw)
    gr = now - dt.timedelta(days=OKNO_DNI)
    for k in set(pam) | set(nowe):
        st = {s[0]: s for s in pam.get(k, []) if isinstance(s, list) and len(s) == 4 and t(s[0]) and t(s[1])}
        for od, s in nowe.get(k, {}).items():
            if od in st:
                a = st[od]
                st[od] = [od, max(a[1], s[1], key=lambda x: t(x)), max(a[2], s[2]), s[3]]
            else:
                st[od] = s
        for od, s in st.items():
            if od not in nowe.get(k, {}):
                s[3] = False   # seria zniknęła z pamięci strony albo zaczęła się nowa — ta jest zamknięta
        L = sorted((s for s in st.values() if t(s[1]) >= gr), key=lambda s: t(s[0]))[-MAX_SERII:]
        if L:
            pam[k] = L
        else:
            pam.pop(k, None)
    return pam


def ranking(pam, now):
    """Części od najdłużej niedziałającej w oknie: [część, godzin awarii w oknie, serii, najdłuższa seria w h, trwa]."""
    gr = now - dt.timedelta(days=OKNO_DNI)
    R = []
    for k, L in pam.items():
        h = sum(godz([max(s[0], gr.isoformat(), key=lambda x: t(x)), s[1]]) for s in L)
        R.append([k, round(h, 1), len(L), round(max(godz(s) for s in L), 1), any(s[3] for s in L)])
    return sorted(R, key=lambda r: (-r[1], -r[2], r[0]))


def dlugie(pam):
    """Awarie dłuższe niż tydzień w oknie: [[część, dni, trwa]] od najdłuższej."""
    return sorted(([k, round(godz(s) / 24, 1), s[3]] for k, L in pam.items() for s in L if godz(s) >= DLUGA_H), key=lambda r: (-r[1], r[0]))


def pobierz():
    q = urllib.request.Request(ADRES + '?ocena=' + str(int(time.time())), headers={'User-Agent': 'CapitalFlowAI-ocena/1.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(q, timeout=30) as r:
        return json.loads(r.read())


def main(now=None, get=pobierz, root='.'):
    cel = os.path.join(root, PLIK)
    try:
        with open(cel, encoding='utf-8') as f:
            pam = json.load(f)['serie']
        pam = pam if isinstance(pam, dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        pam = {}
    try:
        m = get()
        aw = m['awarie']
        now = now or t(m.get('at')) or dt.datetime.now(dt.timezone.utc)
    except Exception as e:   # noqa: BLE001 — brak pliku strony: pamięć bez zmian
        print(f'ocena: brak pamięci awarii ({type(e).__name__}) — bez zmian')
        return 0
    aktualizuj(pam, aw, now)
    D = dlugie(pam)
    with open(cel + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'at': now.isoformat(), 'okno_dni': OKNO_DNI, 'dlugie': D, 'ranking': ranking(pam, now)[:RANKING], 'serie': pam},
                  f, ensure_ascii=False, sort_keys=True, indent=0)
    os.replace(cel + '.tmp', cel)
    print(f'ocena: części z awarią w {OKNO_DNI} dniach: {len(pam)}, awarii dłuższych niż tydzień: {len(D)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

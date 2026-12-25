#!/usr/bin/env python3
"""v779: te same testy co „python3 -m unittest test_zbieraj_dane.py”, tylko naraz: każda klasa w osobnym, czystym procesie, tyle klas jednocześnie, ile rdzeni ma maszyna.
Powód: 25.12.2026 testy zajmowały 7–11 min z każdego przebiegu „Strona i dane”, więc dane odświeżały się co 15–20 min zamiast co 10 min (v168).
Użycie (w katalogu strony): testy_naraz.py [--obok <plik> <polecenie> <argumenty…>]
  --obok: drugie polecenie (testy strony) biegnie w tym samym czasie; jego teksty = <plik>.log, kod wyjścia = <plik>.rc — ocenia go następny krok przepływu.
  TESTY_NARAZ: ile procesów naraz (bez niej: liczba rdzeni). TESTY_MODUL: moduł testów (bez niej: test_zbieraj_dane).
Kod wyjścia: 0 = przeszły wszystkie testy; 1 = porażka, brak testów albo przerwany proces; 3 = test próbował połączyć się z siecią (narzedzia/bez_sieci).
W strona.yml każdy kod inny niż 0 oznacza tylko „rozstrzyga dawny, kolejny przebieg” — ten program sam nie zatrzyma odświeżania danych.
Na Macu jest wolniejszy (formatowanie dat w procesie potomnym); na serwerze (Linux) nie."""
import gc
import importlib
import os
import signal
import sys
import tempfile
import time
import traceback
import unittest

DOBRZE = 10     # kod procesu, w którym przeszły wszystkie testy klasy; zero znaczyłoby także „ktoś zakończył proces w środku testu”
LIMIT_S = 900   # jeden proces (klasa testów albo polecenie obok); zawieszony = porażka z nazwą, a nie cisza do końca limitu zadania
DLUGIE = ('NoweGrupyV373', 'UsaV97', 'TestV437SektoryKrypto', 'WersjeV571', 'NaprawaAiV572', 'TrendyDailyWorldV127')   # najdłuższe najpierw (czasy z 25.12.2026) — kolejność nie zmienia wyniku


def w_potomku(praca, wy):
    """Proces potomny: teksty do pliku wy, wynik = kod wyjścia. Nigdy nie wraca do pętli rodzica."""
    kod = 1
    try:
        os.dup2(wy.fileno(), 1)
        os.dup2(wy.fileno(), 2)
        signal.alarm(LIMIT_S)
        kod = praca()
    except BaseException:
        traceback.print_exc()
    finally:
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        finally:
            os._exit(kod)


def klasa(testy, ile):
    r = unittest.TextTestRunner(stream=sys.stderr).run(testy)
    if r.testsRun != ile:
        print(f'uruchomionych {r.testsRun} z {ile} testów', file=sys.stderr)
    siec = getattr(sys.modules.get('sitecustomize'), '_koniec', None)
    if siec:
        sys.stdout.flush()
        siec()   # były próby połączenia = wypisuje je i kończy proces kodem 3
    return DOBRZE if r.wasSuccessful() and r.testsRun == ile else 1


def main(argv, env=os.environ):
    t0 = time.monotonic()
    naraz = max(1, int(env.get('TESTY_NARAZ') or os.cpu_count() or 2))
    biegnie, zle, czasy, kod = {}, [], [], 0

    def uruchom(nazwa, praca, wy, ile=0):
        sys.stdout.flush()
        sys.stderr.flush()
        pid = os.fork()
        if not pid:
            w_potomku(praca, wy)
        biegnie[pid] = (nazwa, wy, time.monotonic(), ile)

    obok = None
    if argv[:1] == ['--obok']:
        obok, polecenie = argv[1], argv[2:]
        uruchom('obok', lambda: os.execvp(polecenie[0], polecenie), open(obok + '.log', 'wb', buffering=0))
    kolejka = []
    try:
        sys.path.insert(0, os.getcwd())
        modul = importlib.import_module(env.get('TESTY_MODUL') or 'test_zbieraj_dane')
        kolejka = [(next(iter(s)).__class__.__name__, s, s.countTestCases()) for s in unittest.defaultTestLoader.loadTestsFromModule(modul) if s.countTestCases()]
    except BaseException:
        traceback.print_exc()
    if not kolejka:
        kod = 1
    klas, razem, przeszlo = len(kolejka), sum(x[2] for x in kolejka), 0
    kolejka.sort(key=lambda x: (DLUGIE.index(x[0]) if x[0] in DLUGIE else len(DLUGIE), -x[2]))
    gc.freeze()   # procesy potomne dzielą pamięć wczytanego modułu zamiast ją kopiować
    while kolejka or biegnie:
        while kolejka and len(biegnie) < naraz:
            nazwa, testy, ile = kolejka.pop(0)
            uruchom(nazwa, lambda: klasa(testy, ile), tempfile.TemporaryFile(), ile)
        pid, stan = os.wait()
        if pid not in biegnie:
            continue
        nazwa, wy, od, ile = biegnie.pop(pid)
        k = os.waitstatus_to_exitcode(stan)
        if nazwa == 'obok':
            with open(obok + '.rc', 'w', encoding='utf-8') as f:
                f.write(str(k if k >= 0 else 128 - k))
        else:
            czasy.append((time.monotonic() - od, nazwa))
            if k != DOBRZE:
                zle.append(nazwa)
                kod = 3 if 3 in (k, kod) else 1
                wy.seek(0)
                print(f'===== {nazwa}: ' + (f'kod {k}' if k >= 0 else f'przerwana sygnałem {-k}' + (f' (dłużej niż {LIMIT_S} s)' if -k == signal.SIGALRM else '')))
                print(wy.read().decode('utf-8', 'replace'), flush=True)
            else:
                przeszlo += ile
        wy.close()
    print(f'Testy: {przeszlo} z {razem} w klasach, które przeszły; klas {klas}, z porażką {len(zle)}' + (': ' + ', '.join(sorted(zle)) if zle else '')
          + f' · procesów naraz {naraz} · {time.monotonic() - t0:.0f} s · najdłuższe: ' + ', '.join(f'{n} {s:.0f} s' for s, n in sorted(czasy, reverse=True)[:5]))
    return kod


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

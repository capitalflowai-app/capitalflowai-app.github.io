#!/usr/bin/env python3
"""v786: czy przebieg „Strona i dane” może pominąć testy kodu. Kod 0 = pomiń; każdy inny wynik (także brak tego pliku albo błąd) = testy biegną.
Ten sam kod dawał przy każdym odświeżeniu danych ten sam wynik, a testy zajmowały ok. 4 z 7 minut przebiegu. Pomijamy tylko wtedy, gdy:
  1. przebieg uruchomił harmonogram albo zegar zapasowy — po wysłaniu kodu testy biegną zawsze;
  2. kod to dokładnie wersja, która przeszła testy i jest na żywo (kontrola/wersje.json: dobra albo kandydat z działającą stroną) — odcisk bez wyników automatów;
  3. to nie pora sprawdzianu: na początku czterech godzin doby testy biegną mimo to, bo potrafią paść od samej daty albo zmiany środowiska
     (taki wynik nie zatrzymuje danych — trafia do kontroli, v585; do następnego sprawdzianu pamięta go meta.json).
Użycie: testy_pomin.py <zdarzenie GitHuba>. Python 3.12, biblioteka standardowa."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wersje

ZDARZENIA = ('schedule', 'workflow_dispatch')
GODZINY, OKNO_MIN = (4, 10, 16, 22), 25   # UTC; przebiegi ruszają co ok. 10 min, więc w oknie są zwykle dwa


def pomin(zdarzenie, now, cwd='.'):
    if zdarzenie not in ZDARZENIA or (now.hour in GODZINY and now.minute < OKNO_MIN):
        return False
    w, stan = wersje.odcisk('HEAD', cwd), wersje.wczytaj(cwd)
    d, k = stan.get('dobra') or {}, stan.get('kandydat') or {}
    return bool(w) and (d.get('odcisk') == w or (k.get('odcisk') == w and bool(k.get('strona_at'))))


if __name__ == '__main__':
    tak = len(sys.argv) == 2 and pomin(sys.argv[1], dt.datetime.now(dt.timezone.utc))
    print('Testy: ten kod już je przeszedł i działa na żywo — pominięte' if tak else 'Testy: biegną')
    sys.exit(0 if tak else 1)

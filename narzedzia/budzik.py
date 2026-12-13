#!/usr/bin/env python3
"""v574: budzik strażnika wersji i napraw źródeł — ostatnie zadanie każdego przebiegu „Strona i dane”.
Powód: przebiegi strony uruchamia zwykle zegar zapasowy tokenem przebiegu, a po takich GitHub nie wysyła zdarzenia workflow_run; harmonogram GitHuba bywa
pomijany. Bez budzika strażnik wersji (wersje.yml) działał tylko po wysłaniu kodu przez człowieka — nie po naprawie opublikowanej przez AI.
Zasada: gdy zadanie nie trwa i od startu jego ostatniego przebiegu minęło co najmniej tyle minut, uruchom je zdarzeniem workflow_dispatch.
Błąd jednego zadania nie blokuje drugiego; kod wyjścia zawsze 0. W logu tylko rodzaj błędu. Wyłącznik: zmienna repozytorium BUDZIK_OFF=1."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zegar   # noqa: E402

ZADANIA = (('wersje.yml', 8), ('naprawa-ai.yml', 345))   # minuty od startu poprzedniego przebiegu
TRWA_H = 3   # przebieg „w toku” dłużej niż tyle godzin = zgubiony, nie blokuje


def decyzja(runs, now, co_min):
    """Przebiegi zadania (API) → True, gdy trzeba je uruchomić."""
    for r in runs:
        t = zegar.czas(r.get('created_at'))
        if t is None:
            continue
        wiek = now - t
        if wiek < dt.timedelta(minutes=co_min) or (r.get('status') != 'completed' and wiek < dt.timedelta(hours=TRWA_H)):
            return False
    return True


def main(env=None, now=None):
    env = os.environ if env is None else env
    token = (env.get('GH_TOKEN') or '').strip()
    if (env.get('BUDZIK_OFF') or '').strip() == '1' or not token:
        print('budzik: wyłączony albo brak GH_TOKEN')
        return 0
    for wf, co in ZADANIA:
        try:
            if decyzja(zegar.przebiegi_wf(wf, token, 5), now or dt.datetime.now(dt.timezone.utc), co):
                print(f'budzik: {wf} — uruchamiam (HTTP {zegar.uruchom(wf, token)})')
            else:
                print(f'budzik: {wf} — nic (niedawno był albo trwa)')
        except Exception as e:   # noqa: BLE001 — bez treści wyjątku (mogłaby zawierać nagłówki)
            print(f'budzik: {wf} — błąd {type(e).__name__}; następna próba po kolejnym przebiegu')
    return 0


if __name__ == '__main__':
    sys.exit(main())

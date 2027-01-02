#!/usr/bin/env python3
"""v574: budzik strażnika wersji i napraw źródeł — ostatnie zadanie każdego przebiegu „Strona i dane”.
Powód: przebiegi strony uruchamia zwykle zegar zapasowy tokenem przebiegu, a po takich GitHub nie wysyła zdarzenia workflow_run; harmonogram GitHuba bywa
pomijany. Bez budzika strażnik wersji (wersje.yml) działał tylko po wysłaniu kodu przez człowieka — nie po naprawie opublikowanej przez AI.
Zasada: gdy zadanie nie trwa i od startu jego ostatniego przebiegu minęło co najmniej tyle minut, uruchom je zdarzeniem workflow_dispatch.
Błąd jednego zadania nie blokuje drugiego; kod wyjścia zawsze 0. W logu tylko rodzaj błędu. Wyłącznik: zmienna repozytorium BUDZIK_OFF=1.
v678: tekst AI „Dziś w kilku zdaniach” — harmonogram GitHuba (05:40 UTC) startował 19–21.12.2026 z opóźnieniem 5–8 h, więc rano strona pokazywała
tekst sprzed dwóch sesji. Budzik porównuje dzień tekstu AI (data/ai-dzis.json) z ostatnią zamkniętą sesją ekranu „Dziś” (data/dzis-hist.json; dzień
bieżący nigdy nie wchodzi, więc sesja jest pełna) i, gdy tekst jest starszy, uruchamia raport-ai.yml w trybie „dzis” (tylko teksty dnia, bez raportu
tygodniowego). Między AI_OD_H a AI_DO_H UTC, nie częściej niż co AI_CO_MIN min, najwyżej AI_MAX_DOBA przebiegów na dobę."""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zegar   # noqa: E402

ZADANIA = (('wersje.yml', 8), ('naprawa-ai.yml', 345), ('social.yml', 14), ('wiadomosci.yml', 55), ('proba.yml', 115))   # minuty od startu poprzedniego przebiegu
TRWA_H = 3   # przebieg „w toku” dłużej niż tyle godzin = zgubiony, nie blokuje
SITE = 'https://capitalflowai-app.github.io'
AI_WF = 'raport-ai.yml'
AI_OD_H, AI_DO_H = 6, 21   # godziny UTC: od harmonogramu 05:40 z zapasem do wieczora (tekst o nowej sesji i tak przyjdzie rano)
AI_CO_MIN = 120            # minut od startu poprzedniego przebiegu AI (każdy pobiera model 5 GB)
AI_MAX_DOBA = 3            # przebiegów AI na dobę UTC (wszystkie zdarzenia) — powyżej nie budzimy; brak tekstu = karta ukryta, nie stara
DZIEN = re.compile(r'^\d{4}-\d{2}-\d{2}$')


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


def ai_decyzja(dzien_ai, dzien_rynku, runs, now):
    """v678: dzień tekstu AI, dzień ostatniej sesji ekranu „Dziś”, przebiegi raport-ai.yml (API), chwila → ('nic'|'uruchom', powód)."""
    if not (isinstance(dzien_rynku, str) and DZIEN.match(dzien_rynku)):
        return ('nic', 'brak dnia ekranu „Dziś”')
    if isinstance(dzien_ai, str) and DZIEN.match(dzien_ai) and dzien_ai >= dzien_rynku:
        return ('nic', 'tekst AI aktualny')
    if not AI_OD_H <= now.hour < AI_DO_H:
        return ('nic', 'poza godzinami budzenia')
    T = [(zegar.czas(r.get('created_at')), r) for r in runs if isinstance(r, dict)]
    T = [(t, r) for t, r in T if t is not None]
    if any(r.get('status') in zegar.AKTYWNE and now - t < dt.timedelta(hours=TRWA_H) for t, r in T):
        return ('nic', 'AI czeka albo pracuje')
    if any(now - t < dt.timedelta(minutes=AI_CO_MIN) for t, _ in T):
        return ('nic', 'niedawno był')
    if sum(1 for t, _ in T if t >= now.replace(hour=0, minute=0, second=0, microsecond=0)) >= AI_MAX_DOBA:
        return ('nic', 'limit przebiegów na dobę')
    return ('uruchom', f'tekst AI o dniu {dzien_ai if isinstance(dzien_ai, str) else "—"}, ostatnia sesja {dzien_rynku}')


def _dzien(url):
    """Pole 'day' żywego pliku strony; brak pliku albo pola = None."""
    req = urllib.request.Request(f'{url}?t={int(time.time())}', headers={'User-Agent': 'CapitalFlowAI-budzik', 'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return j.get('day') if isinstance(j, dict) else None


def uruchom_dzis(token):
    st, _ = zegar._api(f'/repos/{zegar.REPO}/actions/workflows/{AI_WF}/dispatches', token, {'ref': 'main', 'inputs': {'tryb': 'dzis'}})
    return st


def ai_czesc(token, now, dzien=_dzien, przebiegi=None, wyslij=None):
    """v678: jedna decyzja o tekście AI na przebieg strony; błąd = wpis w logu (tylko rodzaj), następna próba po kolejnym przebiegu."""
    try:
        d = ai_decyzja(dzien(f'{SITE}/data/ai-dzis.json'), dzien(f'{SITE}/data/dzis-hist.json'),
                       (przebiegi or zegar.przebiegi_wf)(AI_WF, token, 10), now)
        if d[0] == 'uruchom':
            print(f'budzik: tekst AI „Dziś” — {d[1]} — uruchamiam (HTTP {(wyslij or uruchom_dzis)(token)})')
        else:
            print(f'budzik: tekst AI „Dziś” — nic ({d[1]})')
    except Exception as e:   # noqa: BLE001 — bez treści wyjątku (mogłaby zawierać nagłówki)
        print(f'budzik: tekst AI „Dziś” — błąd {type(e).__name__}; następna próba po kolejnym przebiegu')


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
    ai_czesc(token, now or dt.datetime.now(dt.timezone.utc))   # v678
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""v613 (plan 18.12.2026, krok W3): powiadomienie wyszukiwarek o adresach strony przez otwarty protokół IndexNow (bez konta, bez kosztów).
Jedno powiadomienie trafia do wszystkich wyszukiwarek protokołu (m.in. Bing — a przez niego DuckDuckGo, Yahoo, Ecosia — oraz Yandex, Seznam, Naver).
Raz na dobę (pierwszy przebieg po 05:00 UTC) czyta opublikowaną mapę strony i wysyła listę jej adresów. Wysyłane są wyłącznie publiczne adresy strony
i publiczny klucz (plik <klucz>.txt w katalogu głównym strony — tak działa protokół; to nie jest sekret). Błąd nigdy nie psuje publikacji (kod 0)."""
import datetime, json, os, re, sys, urllib.request

SITE = 'https://capitalflowai-app.github.io'
KLUCZ = 'a7ffdb9f74e4bbadf8f98d0c877097a1'
API = 'https://api.indexnow.org/indexnow'
UA = 'CapitalFlowAI-site/1.0'
ZMIENIONE_DNI = 4   # v619: powiadamiamy tylko o stronach zmienionych w tylu dniach (zamrożone tygodnie archiwum się nie zmieniają)


def pora(now=None, wymus=False):
    """Czy wysyłać teraz: ręczne uruchomienie albo pierwszy przebieg harmonogramu po 05:00 UTC (minuty 0–16)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return wymus or (now.hour == 5 and now.minute < 17)


def adresy(xml, od=None):
    """Adresy z mapy strony — tylko własnej domeny, bez powtórzeń, najwyżej 10 000 (limit protokołu); v619: z `od` (RRRR-MM-DD) bez adresów niezmienionych od tego dnia."""
    out = []
    for u, lm in re.findall(r'<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]*)</lastmod>)?', xml or ''):
        if od and lm and lm[:10] < od:
            continue
        u = u.strip().replace('&amp;', '&')
        if (u == SITE + '/' or u.startswith(SITE + '/')) and u not in out:
            out.append(u)
    return out[:10000]


def tresc(lista):
    return json.dumps({'host': SITE.split('://', 1)[1], 'key': KLUCZ, 'keyLocation': f'{SITE}/{KLUCZ}.txt', 'urlList': lista}).encode()


def main():
    if os.environ.get('INDEXNOW_OFF') == '1':
        print('IndexNow: wyłączone zmienną repozytorium'); return 0
    if not pora(wymus=os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch'):
        print('IndexNow: nie ta pora (raz na dobę po 05:00 UTC)'); return 0
    try:
        req = urllib.request.Request(f'{SITE}/sitemap.xml', headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            lista = adresy(r.read().decode('utf-8', 'replace'), (datetime.datetime.now(datetime.timezone.utc).date() - datetime.timedelta(days=ZMIENIONE_DNI)).isoformat())
        if not lista:
            print('IndexNow: pusta mapa strony — bez wysyłki'); return 0
        req = urllib.request.Request(API, data=tresc(lista), method='POST', headers={'Content-Type': 'application/json; charset=utf-8', 'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f'IndexNow: wysłano {len(lista)} adresów, odpowiedź HTTP {r.status}')
    except Exception as e:   # 4xx/5xx/sieć — tylko informacja
        print(f'IndexNow: nieudane ({str(e)[:160]}) — bez wpływu na stronę')
    return 0


if __name__ == '__main__':
    sys.exit(main())

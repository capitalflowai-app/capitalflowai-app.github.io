#!/usr/bin/env python3
"""v599: „Dziś na rynkach” — krótki tekst po polsku i angielsku napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont i kluczy)
z liczb ekranu „Dziś” (data/dzis-hist.json strony). Kod zamienia plik na proste fakty; AI tylko układa zdania. Każda liczba w tekście AI musi
być w faktach, słowa porad (kup/sprzedaj/polecam…) są zakazane — inaczej tekstu nie ma (lepiej brak niż zmyślenie). Wynik: ai/dzis.json
(strona kopiuje go jako data/ai-dzis.json). Zawsze kod 0; powód braku tekstu w logu."""
import datetime as dt
import json
import os
import re
import urllib.request

PLIK = os.path.join('ai', 'dzis.json')
SITE = 'https://capitalflowai-app.github.io'
URL = 'http://127.0.0.1:8080/v1/chat/completions'
MODEL = 'Qwen3-8B'
TIMEOUT_S = 900
MAX_WIEK_H = 36
MAX_ZN = 900
NAZWY = {'swiat': ('Akcje na świecie', 'sesjach'), 'krypto': ('Bitcoin', 'dniach'), 'zloto': ('Złoto', 'sesjach')}
NAZWY_EN = {'Akcje na świecie': 'global stocks', 'Złoto': 'gold'}   # v600
STANY = {'G': 'spokojnie', 'Y': 'ruch większy niż zwykle', 'R': 'bardzo duży ruch'}
ZAKAZ = re.compile(r'\bkup(uj|ujcie|ić|ować|no)?\b|\bsprzedaj|\bsprzedawa|\bpolec|\brekomend|\bwarto (kupić|sprzedać|zainwestować)|\bprognoz|'
                   r'\bbuy\b|\bsell\b|\brecommend|\bforecast|\bshould invest', re.I)
LICZBA = re.compile(r'\d+(?:[.,]\d+)?')
SYSTEM = ('Piszesz krótki opis dnia na rynkach dla zwykłych ludzi, którzy nie znają się na finansach. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania i bez nowych liczb); '
          'nie dawaj porad, nie przewiduj przyszłości, nie pisz „kup” ani „sprzedaj”; nie podawaj nazw firm ani źródeł danych; prosto i spokojnie, bez straszenia. '
          'W tekście angielskim używaj angielskich nazw z sekcji <nazwy_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–5 zdań, "en": ten sam tekst po angielsku}.')
SCHEMAT = {'type': 'object', 'properties': {'pl': {'type': 'string'}, 'en': {'type': 'string'}}, 'required': ['pl', 'en']}


def liczby(t):
    return {x.replace(',', '.').lstrip('0') or '0' for x in LICZBA.findall(str(t))}


def zl(v, d=1):
    return f'{v:.{d}f}'.replace('.', ',')


def nazwy_wydarzen(index_html):
    """Polskie nazwy wydarzeń kalendarza z tego samego słownika co strona (pierwsze wystąpienie klucza = PL)."""
    n = {}
    for k, v in re.findall(r'"kal37[25]\.e\.([a-z0-9_]+)":"([^"]{1,90})"', index_html):
        n.setdefault(k, v)
    return n


def nazwy_wydarzen_en(index_html):
    """v600: angielskie nazwy wydarzeń (drugie wystąpienie klucza w słowniku strony = EN)."""
    n = {}
    for k, v in re.findall(r'"kal37[25]\.e\.([a-z0-9_]+)":"([^"]{1,90})"', index_html):
        n.setdefault(k, []).append(v)
    return {k: v[1] for k, v in n.items() if len(v) > 1}


def slowniczek(j, ev, ev_en):
    """v600: linie „nazwa PL = nazwa EN” dla nazw użytych w faktach (żeby tekst angielski nie miał polskich skrótów, np. EBC)."""
    s = [f'{pl} = {en}' for pl, en in NAZWY_EN.items()]
    for e in (((j or {}).get('a2') or {}).get('cal') or [])[:5]:
        k = str((e or {}).get('k'))
        if ev.get(k) and ev_en.get(k) and f'{ev[k]} = {ev_en[k]}' not in s:
            s.append(f'{ev[k]} = {ev_en[k]}')
    return s


def fakty(j, now, ev):
    """Proste zdania z liczbami (lista) albo None, gdy pliku brak, ma zły kształt albo jest za stary."""
    try:
        at = dt.datetime.fromisoformat(j['at'])
        if j.get('v') != 1 or not 0 <= (now - at).total_seconds() / 3600 <= MAX_WIEK_H:
            return None
        f = []
        for a, (nz, jed) in NAZWY.items():
            x = (j.get('a1') or {}).get(a) or {}
            for tryb in ('i', 't'):
                s = x.get(tryb) or {}
                if isinstance(s.get('p'), (int, float)) and isinstance(s.get('h'), int) and s.get('s') in STANY:
                    f.append(f'{nz}: zmiana w ostatnich {s["h"]} {jed}: {"+" if s["p"] > 0 else ""}{zl(s["p"])}% ({STANY[s["s"]]}).')
            r = ((((j.get('a3') or {}).get('rec') or {}).get('a') or {}).get(a) or {}).get('now') or {}
            if isinstance(r.get('p'), (int, float)) and r['p'] < 0 and isinstance(r.get('pk'), str):
                f.append(f'{nz}: {zl(abs(r["p"]))}% poniżej najwyższej ceny z dnia {r["pk"][8:10]}.{r["pk"][5:7]}.{r["pk"][:4]}.')
        for e in ((j.get('a2') or {}).get('cal') or [])[:5]:
            t, nazwa = str(e.get('t', '')), ev.get(str(e.get('k')))
            if nazwa and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z', t):
                f.append(f'W kalendarzu: {t[8:10]}.{t[5:7]} o {t[11:16]} (czas UTC) — {nazwa}.')
        return f or None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def sprawdz(tekst, dozwolone):
    """Powód odrzucenia albo None."""
    if not isinstance(tekst, str) or not 40 <= len(tekst.strip()) <= MAX_ZN:
        return 'zła długość'
    if ZAKAZ.search(tekst):
        return 'słowo porady'
    obce = sorted(liczby(tekst) - dozwolone)
    return f'liczby spoza danych: {", ".join(obce[:5])}' if obce else None


def post(cialo, timeout=TIMEOUT_S):
    req = urllib.request.Request(URL, data=json.dumps(cialo).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': 'CapitalFlowAI-ai-dzis/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def main(root='.', now=None, get=get_json, ask=post, log=print, site=SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        j = get(f'{site}/data/dzis-hist.json')
        with open(os.path.join(root, 'index.html'), encoding='utf-8') as fh:
            html = fh.read()
        ev, ev_en = nazwy_wydarzen(html), nazwy_wydarzen_en(html)
        f = fakty(j, now, ev)
        if not f:
            log('ai dziś: brak świeżych danych ekranu „Dziś” — bez tekstu'); return 0
        tekst_f = '\n'.join(f); slow = '\n'.join(slowniczek(j, ev, ev_en)); dozw = liczby(tekst_f) | liczby(slow)
        for dd, mm in re.findall(r'\b(\d{2})\.(\d{2})\b', tekst_f):   # data „15.12” może paść jako „15 grudnia” / „December 15”
            dozw |= {dd.lstrip('0'), mm.lstrip('0')}
        for proba in (1, 2):
            odp = ask({'model': MODEL, 'max_tokens': 900, 'temperature': 0.2 if proba == 1 else 0.0,
                       'response_format': {'type': 'json_object', 'schema': SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<nazwy_en>\n{slow}\n</nazwy_en>'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai dziś: próba {proba} — odpowiedź nie jest JSON'); continue
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [sprawdz(w.get(k), dozw)] if p]
            if zle:
                log(f'ai dziś: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
            with open(os.path.join(root, PLIK), 'w', encoding='utf-8') as fh:
                json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'day': j.get('day'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': MODEL},
                          fh, ensure_ascii=False)
            log(f'ai dziś: zapisano {PLIK} (próba {proba}; {len(f)} faktów)'); return 0
        log('ai dziś: obie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h)')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'ai dziś: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Dziś::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

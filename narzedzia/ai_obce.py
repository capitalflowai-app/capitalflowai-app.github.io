#!/usr/bin/env python3
"""v601: „Zagranica na giełdach w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy
i e-maili) z liczb panelu „Inwestorzy zagraniczni” (data/obce.json strony: Indie, Tajwan, Hongkong, Brazylia, Turcja). Kod zamienia plik na proste
fakty, AI tylko układa zdania; te same zabezpieczenia co v599 (narzedzia/ai_dzis.py): każda liczba z faktów, zakaz słów porad, dwie próby, inaczej
brak tekstu. Wynik: ai/obce.json (strona kopiuje go jako data/ai-obce.json). Zawsze kod 0."""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_dzis as D   # noqa: E402 — wspólne: model, sprawdzanie liczb i słów, zapytanie do modelu

PLIK = os.path.join('ai', 'obce.json')
N = 5                 # dni/sesji w sumie
MAX_WIEK_D = {'in': 10, 'tw': 10, 'hk': 10, 'br': 21, 'tr': 21}   # dni od ostatniego wiersza; starszy rynek pominięty
SYSTEM = ('Piszesz krótki opis dla zwykłych ludzi: co inwestorzy z zagranicy robili ostatnio na giełdach kilku krajów. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania, bez sumowania '
          'i bez nowych liczb); plus oznacza, że kupili więcej niż sprzedali, minus — że sprzedali więcej; nie dawaj porad, nie przewiduj przyszłości, '
          'nie pisz „kup” ani „sprzedaj” w trybie rozkazującym; nie podawaj nazw instytucji ani źródeł danych; prosto i spokojnie. '
          'W tekście angielskim używaj angielskich nazw z sekcji <nazwy_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–5 zdań, "en": ten sam tekst po angielsku}.')
NAZWY_EN = ['Indie = India', 'Tajwan = Taiwan', 'Hongkong = Hong Kong', 'Chiny kontynentalne = mainland China', 'Brazylia = Brazil', 'Turcja = Türkiye',
            'akcje = stocks', 'obligacje = bonds', 'obligacje skarbowe = government bonds', 'mln USD = million USD', 'mld USD = billion USD']


def kw(v):
    """Kwota w mln USD → tekst ze znakiem: od 1000 mln w mld z jednym miejscem po przecinku, niżej w całych mln."""
    z = '+' if v > 0 else ('−' if v < 0 else '')
    a = abs(v)
    return f'{z}{D.zl(a / 1000)} mld USD' if a >= 1000 else f'{z}{a:.0f} mln USD'


def suma(d, i, n=N):
    """Suma kolumny i z ostatnich n wierszy; brak liczby w oknie = None (brak to nie zero)."""
    w = d[-n:] if isinstance(d, list) and len(d) >= n else None
    if not w or not all(isinstance(r, list) and len(r) > i and isinstance(r[i], (int, float)) and not isinstance(r[i], bool) for r in w):
        return None
    return sum(r[i] for r in w)


def dzien(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def dm(d):
    return f'{d.day:02d}.{d.month:02d}'


def fakty(j, now):
    """Lista prostych zdań z liczbami albo None (zły plik / nic świeżego)."""
    if not isinstance(j, dict):
        return None
    f, dzis = [], now.date()
    for k in ('in', 'tw', 'hk', 'br', 'tr'):
        x = j.get(k)
        d = x.get('d') if isinstance(x, dict) else None
        if not (isinstance(d, list) and d and isinstance(d[-1], list)) or x.get('przerwa'):
            continue
        ost = dzien(d[-1][0])
        if not ost or not 0 <= (dzis - ost).days <= MAX_WIEK_D[k]:
            continue
        if k == 'in':
            a, o = suma(d, 1), suma(d, 2)
            if a is not None and o is not None:
                f.append(f'Indie, inwestorzy z zagranicy, {N} ostatnich dni raportów (do {dm(ost)}): akcje {kw(a)}, obligacje {kw(o)}.')
        elif k == 'tw':
            s = suma(d, 5)
            if s is not None:
                f.append(f'Tajwan, inwestorzy z zagranicy na giełdzie, {N} ostatnich sesji (do {dm(ost)}): około {kw(s)} (po kursie dnia).')
        elif k == 'hk':
            s = suma(d, 5)
            if s is not None:
                f.append(f'Hongkong, inwestorzy z Chin kontynentalnych na giełdzie w Hongkongu, {N} ostatnich sesji (do {dm(ost)}): około {kw(s)} (po kursie dnia).')
        elif k == 'br':
            s = suma(d, 1)
            if s is not None:
                f.append(f'Brazylia, dolary wpływające (plus) albo wypływające (minus) przez rynek finansowy, {N} ostatnich dni (do {dm(ost)}): {kw(s)}.')
        elif k == 'tr':
            r = d[-1]
            if all(isinstance(r[i], (int, float)) and not isinstance(r[i], bool) for i in (1, 2, 3) if len(r) > 3) and len(r) > 3:
                f.append(f'Turcja, inwestorzy z zagranicy, tydzień do {dm(ost)}: razem {kw(r[1])}, w tym akcje {kw(r[2])} i obligacje skarbowe {kw(r[3])}.')
    return f or None


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        f = fakty(get(f'{site}/data/obce.json'), now)
        if not f or len(f) < 2:
            log('ai zagranica: za mało świeżych danych (potrzebne co najmniej 2 rynki) — bez tekstu'); return 0
        tekst_f, slow = '\n'.join(f), '\n'.join(NAZWY_EN)
        dozw = D.liczby(tekst_f)
        for dd, mm in re.findall(r'\b(\d{2})\.(\d{2})\b', tekst_f):
            dozw |= {dd.lstrip('0'), mm.lstrip('0')}
        dozw |= {str(N)}
        for proba in (1, 2):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.2 if proba == 1 else 0.0,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<nazwy_en>\n{slow}\n</nazwy_en>'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai zagranica: próba {proba} — odpowiedź nie jest JSON'); continue
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [D.sprawdz(w.get(k), dozw)] if p]
            if zle:
                log(f'ai zagranica: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
            with open(os.path.join(root, PLIK), 'w', encoding='utf-8') as fh:
                json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': D.MODEL}, fh, ensure_ascii=False)
            log(f'ai zagranica: zapisano {PLIK} (próba {proba}; {len(f)} rynków)'); return 0
        log('ai zagranica: obie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h)')
    except Exception as e:   # noqa: BLE001
        log(f'ai zagranica: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Zagranica::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

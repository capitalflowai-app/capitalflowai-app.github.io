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
          'i bez nowych liczb); fakty są gotowe — połącz je w płynny tekst i nie zmieniaj kierunku (kupili to kupili, sprzedali to sprzedali); nie dawaj porad, nie przewiduj przyszłości, '
          'nie pisz „kup” ani „sprzedaj” w trybie rozkazującym; nie podawaj nazw instytucji ani źródeł danych; prosto i spokojnie. '
          'Tekst angielski układaj z sekcji <facts_en> i z nazw z sekcji <nazwy_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 3–5 zdań, "en": ten sam tekst po angielsku}.')
NAZWY_EN = ['Indie = India', 'Tajwan = Taiwan', 'Hongkong = Hong Kong', 'Chiny kontynentalne = mainland China', 'Brazylia = Brazil', 'Turcja = Türkiye',
            'akcje = stocks', 'obligacje = bonds', 'obligacje skarbowe = government bonds', 'mln USD = million USD', 'mld USD = billion USD']


GORA = re.compile(r'kupi|kupow|napłyn|wpłyn|przypłyn|przyby|\+(?=\d)|\bbought\b|\bbuy|\bpurchas|\binflow|\bflowed in|\bcame in|\bentered|\bnet buyers', re.I)
DOL = re.compile(r'sprzeda|wypłyn|odpłyn|wycof|uby(?:ł|w)|(?<![\w\d])[−-](?=\d)|\bsold\b|\bsell|\boutflow|\bflowed out|\bwithdr|\bleav|\bleft\b|\bout of\b|\bnet sellers', re.I)


def kw(v, en=False):
    """Kwota w mln USD → tekst bez znaku (v652: kierunek mówi słowo): od 1000 mln w mld z jednym miejscem po przecinku, niżej w całych mln."""
    a = abs(v)
    if en:
        return f'{a / 1000:.1f} billion USD' if a >= 1000 else f'{a:.0f} million USD'
    return f'{D.zl(a / 1000)} mld USD' if a >= 1000 else f'{a:.0f} mln USD'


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


def fakty(j, now, en=False, znaki=None):
    """Lista prostych zdań z liczbami albo None (zły plik / nic świeżego). v652: kierunek słowem (kupili / sprzedali, napłynęło / wypłynęło); en=True — te same fakty po angielsku;
    znaki (opcjonalny słownik): liczba → +1 / −1 / 0 (ta sama liczba w dwóch kierunkach)."""
    if not isinstance(j, dict):
        return None
    f, dzis, zn = [], now.date(), {} if znaki is None else znaki

    def d_(d):
        return f'{d.day} {D.MIES_EN[d.month - 1]}' if en else dm(d)

    def ruch(v, pl, ang, ok=''):
        """„kupili akcje za 1,5 mld USD”; zero po zaokrągleniu = None."""
        if round(abs(v)) == 0:
            return None
        k = kw(v, en)
        for x in D.liczby(k):
            s = 1 if v > 0 else -1; zn[x] = s if zn.get(x, s) == s else 0
        return f'{"bought" if v > 0 else "sold"} {ok and "about "}{k} of {ang}' if en else f'{"kupili" if v > 0 else "sprzedali"} {pl} za {ok and "około "}{k}'

    def plyn(v):
        if round(abs(v)) == 0:
            return None
        ruch(v, '', '')
        return (f'{kw(v, en)} flowed {"into" if v > 0 else "out of"} the country' if en else f'{"napłynęło do kraju" if v > 0 else "wypłynęło z kraju"} {kw(v)}')

    def dodaj(pocz, *cz):
        cz = [c for c in cz if c]
        if cz:
            f.append(pocz + ' ' + (' and ' if en else ' i ').join(cz) + '.')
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
                dodaj(f'India, last {N} days (to {d_(ost)}): foreign investors' if en else f'Indie, {N} ostatnich dni (do {d_(ost)}): inwestorzy z zagranicy',
                      ruch(a, 'akcje', 'stocks'), ruch(o, 'obligacje', 'bonds'))
        elif k == 'tw':
            s = suma(d, 5)
            if s is not None:
                dodaj(f'Taiwan, last {N} sessions (to {d_(ost)}): foreign investors' if en else f'Tajwan, {N} ostatnich sesji (do {d_(ost)}): inwestorzy z zagranicy', ruch(s, 'akcje', 'stocks', 1))
        elif k == 'hk':
            s = suma(d, 5)
            if s is not None:
                dodaj(f'Hong Kong, last {N} sessions (to {d_(ost)}): investors from mainland China' if en else
                      f'Hongkong, {N} ostatnich sesji (do {d_(ost)}): inwestorzy z Chin kontynentalnych', ruch(s, 'akcje', 'stocks', 1))
        elif k == 'br':
            s = suma(d, 5)   # v710: saldo łączne (finanse i handel); sama część finansowa po skróceniu przez model brzmiała jak całość
            if s is not None:
                dodaj(f'Brazil, last {N} days (to {d_(ost)}): through the currency market, trade included,' if en else f'Brazylia, {N} ostatnich dni (do {d_(ost)}): przez rynek walutowy, razem z handlem,', plyn(s))
        elif k == 'tr':
            r = d[-1]
            if len(r) > 3 and all(isinstance(r[i], (int, float)) and not isinstance(r[i], bool) for i in (1, 2, 3)):
                dodaj(f'Türkiye, week to {d_(ost)}: foreign investors' if en else f'Turcja, tydzień do {d_(ost)}: inwestorzy z zagranicy',
                      ruch(r[2], 'akcje', 'stocks'), ruch(r[3], 'obligacje skarbowe', 'government bonds'))
    return f or None


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        j, zn = get(f'{site}/data/obce.json'), {}
        f = fakty(j, now, znaki=zn)
        if not f or len(f) < 2:
            log('ai zagranica: za mało świeżych danych (potrzebne co najmniej 2 rynki) — bez tekstu'); return 0
        fe = fakty(j, now, en=True) or []
        tekst_f, tekst_en, slow, uwaga = '\n'.join(f), '\n'.join(fe), '\n'.join(NAZWY_EN), ''
        dozw = D.liczby(tekst_f)
        for dd, mm in re.findall(r'\b(\d{2})\.(\d{2})\b', tekst_f):
            dozw |= {dd.lstrip('0'), mm.lstrip('0')}
        dozw |= {str(N)}
        ocena = lambda t: D.sprawdz(t, dozw) or D.strony(t, zn, GORA, DOL)   # noqa: E731
        for proba in range(1, D.PROBY + 1):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>\n<nazwy_en>\n{slow}\n</nazwy_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai zagranica: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: D.popraw(w.get(k), k) for k in ('pl', 'en')} if isinstance(w, dict) else {}
            w = {k: D.z_okresem(v, fe if k == 'en' else f, k == 'en', ocena) for k, v in w.items()}   # v701: okres przy każdym kraju
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [ocena(w.get(k))] if p]
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'   # v652
                log(f'ai zagranica: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            os.makedirs(os.path.join(root, 'ai'), exist_ok=True)
            with open(os.path.join(root, PLIK), 'w', encoding='utf-8') as fh:
                json.dump({'v': 1, 'at': now.isoformat(timespec='seconds'), 'pl': w['pl'].strip(), 'en': w['en'].strip(), 'model': D.MODEL}, fh, ensure_ascii=False)
            log(f'ai zagranica: zapisano {PLIK} (próba {proba}; {len(f)} rynków)'); return 0
        log('ai zagranica: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h)')
    except Exception as e:   # noqa: BLE001
        log(f'ai zagranica: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Zagranica::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

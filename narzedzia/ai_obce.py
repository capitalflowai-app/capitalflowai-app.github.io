#!/usr/bin/env python3
"""v601: „Zagranica na giełdach w kilku zdaniach” — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy
i e-maili) z liczb panelu „Inwestorzy zagraniczni” (data/obce.json strony: Indie, Tajwan, Hongkong, Brazylia, Turcja). Kod zamienia plik na proste
fakty, AI tylko układa zdania; te same zabezpieczenia co v599 (narzedzia/ai_dzis.py): każda liczba z faktów i przy swoim kraju, okresie i kierunku (v773), zakaz słów porad, trzy próby,
potem gotowe zdania z faktów za te odrzucone, inaczej brak tekstu. Wynik: ai/obce.json (strona kopiuje go jako data/ai-obce.json). Zawsze kod 0."""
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


GORA = re.compile(r'kupi|kupow|napłyn|wpłyn|przypłyn|przyby|trafi[łl]|wpłac|\+(?=\d)|\bbought\b|\bbuy|\bpurchas|\binflow|\bflow(?:ed|s|ing)? in|\bcame in|\bentered|\bnet buyers|\breceiv|\battract', re.I)
DOL = re.compile(r'sprzeda|wypłyn|odpłyn|wycof|wypłac|uby(?:ł|w)|(?<![\w\d])[−-](?=\d)|\bsold\b|\bsell|\boutflow|\bflow(?:ed|s|ing)? out|\bwithdr|\bleav|\bleft\b|\bout of\b|\bnet sellers', re.I)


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


# v773: po czym poznać kraj, gotowe zdania i pełna kontrola
KRAJE = {'in': re.compile(r'\bIndi(?:e|i|ach|om|ami|a|an)\b|\bindyjsk\w*'), 'tw': re.compile(r'\bTajwa\w*|\btajwańsk\w*|\bTaiwan\w*', re.I), 'hk': re.compile(r'\bHong ?Kong\w*|\bhongko\w*', re.I),
         'br': re.compile(r'\bBrazyl\w*|\bBrazil\w*', re.I), 'tr': re.compile(r'\bTurc\w*|\bturec\w*|\bT[üu]rk\w*', re.I)}
NAZWA_K = {'in': 'Indie', 'tw': 'Tajwan', 'hk': 'Hongkong', 'br': 'Brazylia', 'tr': 'Turcja'}
GDZIE = {'Indie': 'w Indiach', 'Tajwan': 'na Tajwanie', 'Hongkong': 'w Hongkongu', 'Brazylia': 'w Brazylii', 'Turcja': 'w Turcji'}
RX_INWEST = re.compile(r'\binwestor|\binvestor|\bforeigners\b', re.I)
RX_CHINY = re.compile(r'\bChin\b|\bChińcz|\bchińsc|\bChina\b|\bChinese\b|\bmainland\b', re.I)


def gotowe(F, en=False):
    """Linie faktów → [(numer linii, gotowe zdanie)]: „Indie, 5 ostatnich dni (do 24.12): inwestorzy …” → „W ciągu 5 ostatnich dni (do 24 grudnia) w Indiach inwestorzy …”."""
    out = []
    for i, x in enumerate(F or []):
        m = D.RX_FAKT.fullmatch(x)
        o = D.okres_faktu(m[2], en) if m else None
        t = re.sub(r'\b(kupili|sprzedali|bought|sold) (.+?) (i|and) \1 ', r'\1 \2 \3 ', m[3]) if m else ''   # „kupili akcje … i kupili obligacje” → jeden czasownik
        out.append((i, f'{o} in {m[1]}, {t}' if o and en else f'{o} {GDZIE[m[1]]} {t}' if o and m[1] in GDZIE else x))
    return out


def ocena(t, E, zn, dozw, en=False, min_zn=40, komplet=True):
    """v773: wszystkie kontrole tekstu modelu; komplet = każdy kraj z faktów ma swoją liczbę. Powód albo None."""
    p = D.sprawdz(t, dozw, min_zn) or D.zgodnosc(t, E, en, KRAJE, GORA, DOL, True) or D.strony(t, zn, GORA, DOL)
    if p:
        return p
    byly = set()
    for zd in D.zdania(t):
        N, M, I, C = D.kwoty(zd), D.nazwy(zd, KRAJE), [m.span() for m in RX_INWEST.finditer(zd)], [m.span() for m in RX_CHINY.finditer(zd)]
        kr = {k for _a, _b, k in M}
        for a, b, v, j in N:
            e = next((e for e in E if abs(e['v'] - v) < 1e-9 and e['j'] == j and (e['kto'] in kr or not kr)), None)
            if not e:
                continue
            byly.add(e['kto'])
            kto, chiny = D.w_czesci(zd, I, a, b, en), D.w_czesci(zd, C, a, b, en)
            if e['kto'] == 'br' and (kto or D.w_czesci(zd, [m.span() for rx in D.RX_PAPIER.values() for m in rx.finditer(zd)], a, b, en)):
                return f'przepływ przez rynek walutowy opisany jako zakupy inwestorów: {zd[a:b]} w zdaniu „{zd[:110]}”'
            if e['kto'] == 'hk' and not C or e['kto'] != 'hk' and chiny:
                return f'zły inwestor (Chiny / zagranica): {zd[a:b]} w zdaniu „{zd[:110]}”'
    brak = [e['kto'] for e in E if e['kto'] not in byly] if komplet else []
    return f'pominięty kraj: {NAZWA_K[brak[0]]}' if brak else None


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
        FF, kand = {False: f, True: fe}, []
        E = {en: D.wpisy(FF[en], en, KRAJE, GORA, DOL) for en in FF}
        pelna = lambda t, en: ocena(t, E[en], zn, dozw, en)   # noqa: E731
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
            w = {k: D.z_okresem(v, FF[k == 'en'], k == 'en', lambda t: pelna(t, k == 'en')) for k, v in w.items()}   # v701: okres przy każdym kraju
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [pelna(w.get(k), k == 'en')] if p]
            kand.append(w)
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'   # v652
                log(f'ai zagranica: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            D.zapisz_tekst(root, PLIK, now, w); log(f'ai zagranica: zapisano {PLIK} (próba {proba}; {len(f)} rynków)'); return 0
        w, opis = D.naprawa(kand, lambda en: gotowe(FF[en], en), lambda en: D.klucze_linii(E[en], KRAJE), lambda en: lambda t, _k: ocena(t, E[en], zn, dozw, en, 1, False), pelna)
        if w:
            D.zapisz_tekst(root, PLIK, now, w); log(f'ai zagranica: zapisano {PLIK} — brakujące zdania z faktów ({opis})'); return 0
        log(f'ai zagranica: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h); {opis}')
    except Exception as e:   # noqa: BLE001
        log(f'ai zagranica: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Zagranica::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

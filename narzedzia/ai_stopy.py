#!/usr/bin/env python3
"""v730: „W kilku zdaniach” o stopach procentowych i inflacji — krótki tekst PL/EN napisany przez otwarty model AI na serwerze GitHuba (bez opłat, kont, kluczy i e-maili)
z liczb karty banków centralnych: data/stopy.json i data/inflacja.json. Kod zamienia pliki na proste fakty o Polsce, USA i strefie euro, AI tylko układa zdania.
Kontrole ostrzejsze niż w innych tekstach, bo te same wielkości ma kilka krajów: każda liczba musi pasować do kraju ORAZ do tematu (stopa / inflacja), każde słowo
kierunku do prawdziwej zmiany, miesiąc do faktów; porównania między krajami, oceny i zdania bez liczby odpadają. Liczby banków i terminów decyzji tu nie ma — podaje je „W skrócie” tuż pod tym tekstem.
Trzy próby, potem gotowe zdania z faktów za te odrzucone (v773), inaczej brak tekstu. Wynik: ai/stopy.json (strona kopiuje go jako data/ai-stopy.json). Zawsze kod 0."""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_dzis as D   # noqa: E402 — wspólne: model, zakaz słów porad, zapytanie do modelu

PLIK = os.path.join('ai', 'stopy.json')
MAX_ZN = 900          # znaków tekstu modelu (strona pokazuje do 1200)
MAX_DNI_STOPY = 14    # dni od ostatniego dnia danych o stopie kraju
MAX_MIES_INFL = 3     # miesiące od końca okresu inflacji
KRAJE = {'PL': ('Polska', 'Poland'), 'US': ('USA', 'United States'), 'XM': ('Strefa euro', 'Euro area')}
MIES_PL = ('styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec', 'lipiec', 'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień')
RX_MIES = (re.compile(r'\b(stycz|lut[yeą]|marz?[ec]|kwie[ct]|maj[ua]?\b|czerw|lip[ic]|sierp|wrze[śs]|październik|listopad|grud)', re.I),
           re.compile(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b'))
RX_KRAJ = re.compile(r'(?P<PL>\bPols\w+|\bpolsk\w+|\bPoland\b|\bPolish\b)|(?P<US>\bUSA\b|\bStan\w+ Zjednoczon\w+|\bUnited States\b|\bU\.?S\.?(?!\w))|(?P<XM>\bstref\w+ euro\b|\beuro area\b|\beuro ?zone\b)', re.I)
RX_TEMAT = re.compile(r'(?P<i>\binflacj\w+|\binflation\b)|(?P<s>\bstop(?:a|y|ę|ą|ie|om|ami|ach)?\b|\b(?:interest )?rates?\b)', re.I)
RX_LICZBA = re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(%|pkt|punkt|percentage point|pp\b)?', re.I)
GORA = re.compile(D.GORA.pattern + r'|wyższ|podni[oó]s|podwyż|\bhigher\b|\brais|\bhik', re.I)
DOL = re.compile(D.DOL.pattern + r'|niższ|\bcuts?\b|\breduc', re.I)
RX_ROK = re.compile(r'rok (?:wcześniej|temu)|przed rokiem|rok(?:iem|u) wcześniej|a year (?:earlier|ago|before)|the year before|year earlier', re.I)
RX_POROWN = re.compile(r'\bniż\b(?! rok)|\bthan\b(?! (?:a|the|one) year)|\bnatomiast w porównaniu\b|\bnajwyż|\bnajniż|\bhighest\b|\blowest\b', re.I)
RX_BEZ_ZM = re.compile(r'nie zmieni|bez zmian|unchanged|not chang|no change', re.I)
SYSTEM = ('Piszesz krótki opis stóp procentowych i inflacji dla zwykłych ludzi, którzy nie znają się na finansach. '
          'ZASADY: używaj WYŁĄCZNIE faktów z sekcji <fakty>; każdą liczbę przepisz dokładnie tak, jak jest w faktach (bez zaokrąglania i bez nowych liczb). '
          'Pisz o każdym kraju osobno, w kolejności z faktów: najpierw nazwa kraju, potem stopa procentowa i jej zmiana w ciągu roku, potem inflacja i inflacja rok wcześniej. '
          'Nie porównuj krajów ze sobą, nie dodawaj ocen, przyczyn, wniosków, porad ani przewidywań; nie podawaj nazw banków ani źródeł danych; każde zdanie ma zawierać liczbę. '
          'Układ zdań o kraju (litery zastąp liczbami z faktów): „W [kraju] stopa procentowa banku centralnego wynosi A%, a w ciągu roku wzrosła/spadła o B pkt proc. '
          'Inflacja wyniosła tam C% (miesiąc), a rok wcześniej D%.” '
          'Po angielsku: „In [country], the central bank interest rate is A%, and over the year it rose/fell by B percentage points. Inflation was C% (month), compared with D% a year earlier.” '
          'Tekst angielski układaj z sekcji <facts_en>. '
          'Odpowiedz JSON: {"pl": tekst po polsku 6 zdań, "en": ten sam tekst po angielsku}.')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')


def _dzien(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def lb(v, en=False):
    """Liczba bez zbędnych zer: 4,125 · 2,5 · 4."""
    s = f'{abs(v):.3f}'.rstrip('0').rstrip('.')
    return ('−' if v < 0 and s != '0' else '') + (s if en else s.replace('.', ','))


def dane(st, inf, now):
    """→ {kraj: {'s': stopa, 'd': zmiana w rok w pkt proc., 'i': inflacja, 'p': inflacja rok wcześniej, 'm': miesiąc}} — tylko kraje z kompletem świeżych liczb."""
    out, dzis = {}, now.date()
    R = (st or {}).get('rows') if isinstance(st, dict) else None
    C = (inf or {}).get('c') if isinstance(inf, dict) else None
    for k in KRAJE:
        r = R.get(k) if isinstance(R, dict) else None
        s = (C.get(k) or {}).get('s') if isinstance(C, dict) and isinstance(C.get(k), dict) else None
        s = {x[0]: x[1] for x in s if isinstance(x, list) and len(x) == 2 and re.fullmatch(r'\d{4}-\d{2}', str(x[0])) and _num(x[1])} if isinstance(s, list) else {}
        d = _dzien(r.get('date')) if isinstance(r, dict) else None
        if not s or d is None or not 0 <= (dzis - d).days <= MAX_DNI_STOPY or not _num(r.get('rate')) or not _num(r.get('d12')):
            continue
        m = max(s)
        wiek = dzis.year * 12 + dzis.month - int(m[:4]) * 12 - int(m[5:7])
        p = s.get(f'{int(m[:4]) - 1}{m[4:]}')
        if not 0 <= wiek <= MAX_MIES_INFL or p is None or s[m] <= 0 or p <= 0 or r['rate'] < 0:
            continue   # ujemne wartości zdarzają się rzadko, a łatwo je przekręcić — wtedy bez tego kraju
        out[k] = {'s': round(r['rate'], 3), 'd': round(r['d12'], 3), 'i': round(s[m], 1), 'p': round(p, 1), 'm': m}
    return out


def fakty(K, en=False):
    i, f = int(en), []
    for k, x in K.items():
        m = f'{D.MIES_EN[int(x["m"][5:7]) - 1] if en else MIES_PL[int(x["m"][5:7]) - 1]} {x["m"][:4]}'
        z = abs(x['d'])
        if en:
            zm = f'over the year it {"rose" if x["d"] > 0 else "fell"} by {lb(z, True)} percentage points' if z else 'over the year it did not change'
            f.append(f'{KRAJE[k][i]}: the central bank interest rate is {lb(x["s"], True)}%; {zm}; inflation was {x["i"]:.1f}% ({m}), compared with {x["p"]:.1f}% a year earlier.')
        else:
            zm = f'w ciągu roku {"wzrosła" if x["d"] > 0 else "spadła"} o {lb(z)} pkt proc.' if z else 'w ciągu roku się nie zmieniła'
            f.append(f'{KRAJE[k][i]}: stopa procentowa banku centralnego wynosi {lb(x["s"])}%; {zm}; inflacja wyniosła {D.zl(x["i"])}% ({m}), a rok wcześniej {D.zl(x["p"])}%.')
    return f


def popraw(t, en=False):
    """Pewne poprawki zapisu: „inflation rate” / „stopa inflacji” to inflacja, nie stopa banku; po angielsku kropka dziesiętna."""
    if not isinstance(t, str):
        return t
    if en:
        t = re.sub(r'\binflation rate\b', 'inflation', t)
        return re.sub(r'(?<=\d),(?=\d{1,3}(?:%| percentage| pp))', '.', t)
    return re.sub(r'\b([Ss])topa inflacji\b', lambda m: 'Inflacja' if m[1] == 'S' else 'inflacja', D.odmien(t))   # v834


def ocena(t, K, en=False, min_zn=40):
    """Powód odrzucenia tekstu modelu albo None."""
    if not isinstance(t, str) or not min_zn <= len(t.strip()) <= MAX_ZN:
        return 'zła długość'
    if D.ZAKAZ.search(t):
        return 'słowo porady'
    m = RX_POROWN.search(t)
    if m:
        return f'porównanie między krajami albo ocena („{m[0]}”)'
    for zd in re.split(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])', t.strip()):
        if not re.search(r'\d', zd) and not RX_BEZ_ZM.search(zd):
            return f'zdanie bez liczby: „{zd[:60]}”'
    obcy = next((t[a:b].strip() for a, b, o in D.okresy(t, en) if o not in (('r', 1), ('m', 12))), None)
    if obcy:   # v773: jedyny okres w faktach to rok
        return f'okres spoza faktów: {obcy}'
    lata = {x['m'][:4] for x in K.values()} | {str(int(x['m'][:4]) - 1) for x in K.values()}
    dobre = {y.lower() for f in fakty(K, en) for y in RX_MIES[int(en)].findall(f)}
    zle = [y for y in RX_MIES[int(en)].findall(t) if y.lower() not in dobre]
    if zle:
        return f'miesiąc spoza faktów: {zle[0]}'
    zdarz = sorted([(m.start(), 'k', m.lastgroup, m) for m in RX_KRAJ.finditer(t)] + [(m.start(), 't', m.lastgroup, m) for m in RX_TEMAT.finditer(t)]
                   + [(m.start(), 'l', None, m) for m in RX_LICZBA.finditer(t)] + [(m.start(), 'z', 1, m) for m in GORA.finditer(t)] + [(m.start(), 'z', -1, m) for m in DOL.finditer(t)],
                   key=lambda x: x[0])
    kraj = temat = None
    gr = [0] + [m.end() for m in re.finditer(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])', t)] + [len(t) + 1]   # granice zdań
    byly, pop = set(), 0   # byly: (kraj, pole) podane w tekście; pop: koniec poprzedniej liczby
    for p, co, w, m in zdarz:
        if co == 'k':
            kraj = w.upper()
        elif co == 't':
            temat = w
        elif co == 'l' and m[1] in lata and not m[2]:
            pop = m.end()
        else:
            if kraj not in K or temat is None:
                return f'„{m[0].strip()}” bez kraju albo tematu'
            x = K[kraj]
            if co == 'z':
                zn = x['d'] if temat == 's' else x['i'] - x['p']
                if (zn > 0) - (zn < 0) != w:
                    return f'zły kierunek przy {KRAJE[kraj][0]}, {"stopa" if temat == "s" else "inflacja"}: „{m[0]}”'
                continue
            v, pkt = float(m[1].replace(',', '.')), bool(m[2]) and m[2] != '%'
            if not m[2]:
                return f'liczba bez jednostki: {m[1]}'
            pola = [y for y in (('d',) if pkt else ('s',) if temat == 's' else ('i', 'p')) if abs(abs(x[y]) - v) < 1e-6]
            if not pola:
                return f'liczba {m[1]} nie pasuje: {KRAJE[kraj][0]}, {"stopa" if temat == "s" else "inflacja"}'
            if pola[0] == 's' and re.search(r'\b(?:o|by)\s+(?:około\s+|about\s+)?$', t[:p]) or pola[0] == 'd' and re.search(r'\b(?:wynosi\w*|jest|to|is|was|at|equals)\s+$', t[:p]):
                return f'stopa i jej zmiana zamienione: {m[0].strip()}'   # v773
            if pola[0] == 'd':
                zd = t[max(y for y in gr if y <= p):min(y for y in gr if y > p)]
                if not D.okresy(zd, en):
                    return f'zmiana bez okresu: „{zd[:60]}”'
            if temat == 'i' and x['i'] != x['p']:
                przed = re.split(r'[.!?;]\s', t[pop:p])[-1]   # tekst od poprzedniej liczby, tylko z tego zdania
                dawna = bool(RX_ROK.search(przed) or RX_ROK.match(t[m.end():].lstrip()) or re.search(r'\b(?:z|ze|from)\s+$', przed))
                if dawna != (pola[0] == 'p'):
                    return f'inflacja dziś i rok wcześniej zamienione: {m[1]}'
            byly |= {(kraj, y) for y in pola}
            pop = m.end()
    brak = [k for k in K for y in ('s', 'i') if (k, y) not in byly]
    return f'pominięte: {KRAJE[brak[0]][0]}' if brak else None


GDZIE = {'PL': ('W Polsce', 'In Poland'), 'US': ('W USA', 'In the United States'), 'XM': ('W strefie euro', 'In the euro area')}


def gotowe(K, en=False):
    """v773: linie faktów → [(kraj, dwa zwykłe zdania)]: „W Polsce stopa procentowa banku centralnego wynosi 3,75% i w ciągu roku spadła o 0,25 pkt proc. Inflacja wyniosła …”."""
    out = []
    for k, x in zip(K, fakty(K, en)):
        a, b, c = x.split(': ', 1)[1].split('; ')
        out.append((k, (f'{GDZIE[k][1]}, {a}, and {b}. ' if en else f'{GDZIE[k][0]} {a} i {b.rstrip(".")}. ') + c[0].upper() + c[1:]))
    return out


def klucze(zd, poprz=()):
    """v773: zdanie → kraje, o których mówi; bez nazwy kraju — te same co w poprzednim zdaniu."""
    return tuple(dict.fromkeys(m.lastgroup.upper() for m in RX_KRAJ.finditer(zd))) or poprz


def main(root='.', now=None, get=D.get_json, ask=D.post, log=print, site=D.SITE):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        st, inf = get(f'{site}/data/stopy.json'), get(f'{site}/data/inflacja.json')
        K = dane(st, inf, now)
        if len(K) < 2:
            log('ai stopy: za mało świeżych danych (potrzebne co najmniej 2 z 3 krajów) — bez tekstu'); return 0
        tekst_f, tekst_en, uwaga, kand = '\n'.join(fakty(K)), '\n'.join(fakty(K, True)), '', []
        for proba in range(1, D.PROBY + 1):
            odp = ask({'model': D.MODEL, 'max_tokens': 900, 'temperature': 0.0 if proba == 2 else 0.2,
                       'response_format': {'type': 'json_object', 'schema': D.SCHEMAT},
                       'messages': [{'role': 'system', 'content': SYSTEM},
                                    {'role': 'user', 'content': f'/no_think\n<fakty>\n{tekst_f}\n</fakty>\n<facts_en>\n{tekst_en}\n</facts_en>{uwaga}'}]})
            tresc = re.sub(r'<think>.*?</think>', '', str(((odp.get('choices') or [{}])[0].get('message') or {}).get('content') or ''), flags=re.S).strip()
            try:
                w = json.loads(tresc)
            except ValueError:
                log(f'ai stopy: próba {proba} — odpowiedź nie jest JSON'); continue
            w = {k: popraw(w.get(k), k == 'en') for k in ('pl', 'en')} if isinstance(w, dict) else {}
            zle = [f'{k}: {p}' for k in ('pl', 'en') for p in [ocena(w.get(k), K, k == 'en')] if p]
            kand.append(w)
            if zle:
                uwaga = f'\n<uwaga>Poprzedni tekst odrzucony ({"; ".join(zle)}). Popraw to i napisz od nowa.</uwaga>'
                log(f'ai stopy: próba {proba} odrzucona — {"; ".join(zle)}'); continue
            D.zapisz_tekst(root, PLIK, now, w); log(f'ai stopy: zapisano {PLIK} (próba {proba}; kraje: {", ".join(K)})'); return 0
        zla = lambda en: lambda t, k: ocena(t, {x: K[x] for x in k if x in K}, en, 1)   # noqa: E731
        w, opis = D.naprawa(kand, lambda en: gotowe(K, en), lambda en: klucze, zla, lambda t, en: ocena(t, K, en))
        if w:
            D.zapisz_tekst(root, PLIK, now, w); log(f'ai stopy: zapisano {PLIK} — brakujące zdania z faktów ({opis})'); return 0
        log(f'ai stopy: wszystkie próby odrzucone — bez nowego tekstu (strona ukryje stary po 36 h); {opis}')
    except Exception as e:   # noqa: BLE001 — nic tu nie psuje przebiegu
        log(f'ai stopy: błąd ({type(e).__name__}: {str(e)[:160]}) — bez tekstu')
    return 0


if __name__ == '__main__':
    def _log(x):
        print(x)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::notice title=AI Stopy::' + re.sub(r'[\r\n%]+', ' ', str(x))[:400])
    raise SystemExit(main(log=_log))

#!/usr/bin/env python3
"""v793: zasady bezpieczeństwa opublikowanej strony — zamiast „wolno każdy skrypt wpisany w stronę” dokładna lista skrótów naszych skryptów.
Dzięki temu cudzy kod, który trafiłby do strony np. z zepsutego pliku wydawcy, nie uruchomi się w przeglądarce czytelnika.

Użycie: csp.py zapisz <index.html>   — podmienia zasady w opublikowanej kopii (plik zapisywany w całości albo wcale)
        csp.py sprawdz <index.html>  — czy skróty w zasadach zgadzają się ze skryptami strony
Kod 0 = dobrze, 1 = odmowa albo dawne zasady (plik bez zmian, strona działa), 2 = złe użycie, 3 = skróty nie pasują (strona by nie działała — nie publikować). Skrypty liczone są dwoma sposobami (czytnik HTML i wyrażenie); różnica = odmowa."""
import base64, hashlib, os, re, sys
from html.parser import HTMLParser

META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">')
DANE = re.compile(r'^(?:application|text)/(?:[a-z0-9.+-]*json|plain)$', re.I)      # bloki danych (np. ld+json) nie są skryptami
SKROT = re.compile(r"^'sha256-[A-Za-z0-9+/]{43}='$")


class _Skrypty(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False); self.w, self.b, self.atr = [], None, []

    def handle_starttag(self, tag, attrs):
        self.atr += [a for a, _v in attrs if a.lower().startswith('on')]
        if tag == 'script':
            a = dict(attrs); self.b = None if 'src' in a or DANE.match(a.get('type') or '') else []

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_data(self, d):
        if self.b is not None: self.b.append(d)

    def handle_endtag(self, tag):
        if tag == 'script' and self.b is not None: self.w.append(''.join(self.b)); self.b = None


def skrypty(h):
    """Treść skryptów wpisanych w stronę, dokładnie taka, jaką liczy przeglądarka. ValueError = strona w układzie, którego nie potwierdzają oba sposoby."""
    if '\r' in h or '\0' in h: raise ValueError('znaki końca wiersza spoza układu strony')
    p = _Skrypty(); p.feed(h); p.close()
    if p.b is not None: raise ValueError('niezamknięty skrypt')
    if p.atr: raise ValueError(f'zdarzenia wpisane w znaczniki ({len(p.atr)}) — przestałyby działać')
    r = []
    for m in re.finditer(r'<!--.*?-->|<script\b([^>]*)>(.*?)</script\s*>', h, re.S | re.I):      # komentarz HTML pominięty, jak w przeglądarce
        a = m[1]
        if a is not None and not re.search(r'\ssrc\s*=', a) and not DANE.match((re.search(r'\stype="([^"]*)"', a) or [0, ''])[1]): r.append(m[2])
    if r != p.w or not r: raise ValueError(f'skrypty policzone dwoma sposobami się różnią ({len(p.w)} i {len(r)})')
    if any('<!--' in t for t in r): raise ValueError('skrypt z komentarzem HTML')
    return r


def skroty(h):
    return ["'sha256-" + base64.b64encode(hashlib.sha256(t.encode('utf-8')).digest()).decode() + "'" for t in dict.fromkeys(skrypty(h))]


def zasada(h):
    m = META.findall(h)
    if len(m) != 1: raise ValueError(f'zasady bezpieczeństwa: {len(m)} zamiast 1')
    s = [x.split() for x in m[0].split(';') if x.split() and x.split()[0] == 'script-src']
    if len(s) != 1: raise ValueError('script-src: brak albo podwójne')
    return m[0], s[0][1:]


def zmien(h):
    c, s = zasada(h)
    if s != ["'self'", "'unsafe-inline'"]: raise ValueError('script-src inne niż w źródle strony')
    n = h.replace(c, c.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' " + ' '.join(skroty(h))), 1)
    b = bledy(n)
    if b: raise ValueError(b)
    return n


def bledy(h):
    """'' = zasady pasują do strony; inaczej powód."""
    _c, s = zasada(h); q = skroty(h)
    if "'unsafe-inline'" in s: return 'strona dopuszcza każdy wpisany skrypt'
    if s[0] != "'self'" or any(not SKROT.match(x) for x in s[1:]): return 'script-src: nieznany wpis'
    if sorted(s[1:]) != sorted(q): return f'skróty niezgodne ze skryptami ({len(set(q) - set(s))} skryptów zablokowanych)'
    return ''


def main(a):
    if len(a) != 2 or a[0] not in ('zapisz', 'sprawdz'): print(__doc__); return 2
    try:
        with open(a[1], encoding='utf-8', newline='') as f: h = f.read()
        if a[0] == 'sprawdz':
            b = bledy(h); print(b or f'zasady zgodne ze skryptami ({len(skroty(h))})'); return (3 if 'sha256-' in zasada(h)[0] else 1) if b else 0
        n = zmien(h)
        with open(a[1] + '.tmp', 'w', encoding='utf-8', newline='') as f: f.write(n)
        os.replace(a[1] + '.tmp', a[1]); print(f'zasady zapisane: {len(skroty(n))} skryptów strony'); return 0
    except (OSError, ValueError) as e:
        print(f'odmowa: {e}'); return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

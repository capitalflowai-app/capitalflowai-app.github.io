"""Uklada gotowy post na kazdy portal: krotki fakt, co znaczy dla pieniedzy, data, hashtagi i polecenie pozostalych kanalow."""
import html, re

import sens

STRONA = 'capitalflowai-app.github.io'
NIE_PORADA = 'Not investment advice · To nie porada inwestycyjna'
LIMIT_X = 280


def waga_x(t):
    """Dlugosc wedlug X: link to 23, emoji i czesc znakow licza sie podwojnie."""
    n = len(re.findall(r'(?:https?://)?(?:[a-z0-9-]+\.)+(?:io|com|me|gg)\b(?:/\S*)?', t))
    t = re.sub(r'(?:https?://)?(?:[a-z0-9-]+\.)+(?:io|com|me|gg)\b(?:/\S*)?', '', t)
    t = re.sub(r'[\U0001F1E6-\U0001F1FF]{2}', '\U0001F600', t)  # flaga to jedno emoji
    return 23 * n + sum(1 if ord(c) <= 4351 or 8192 <= ord(c) <= 8205 or 8208 <= ord(c) <= 8223 or 8242 <= ord(c) <= 8247 else 2 for c in t)


def data(dane):
    m = re.search(r'\d\d\.\d\d\.\d{4}|\d\d\.\d{4}|Q\d \d{4}', dane)
    if not m:
        raise ValueError('tekst bez daty')
    return m[0]


def sam_czas(dane):
    """Z opisu danych zostaje tylko data (czasem z godzina). Nazw zrodel nie pokazujemy (Peter, 30.12.2026)."""
    m = re.search(r'\d\d\.\d\d\.\d{4}(?:, \d\d:\d\d(?: UTC)?)?|\d\d\.\d{4}|Q\d \d{4}', dane)
    if not m:
        raise ValueError('tekst bez daty')
    return m[0]


def koniec(portal, dane, hasz):
    dane = sam_czas(dane)
    if portal == 'telegram':  # krotko: adresy sa schowane pod nazwami
        return f'📅 {dane}\n{NIE_PORADA}\n\n{" ".join(hasz)}\n\n{sens.INNE[portal]}'
    return f'📅 {dane}\n{STRONA}\n{NIE_PORADA}\n\n{sens.INNE[portal]}\n{" ".join(hasz)}'


def _dlugi(n, x, portal, ile):
    en, pl = x.get('sens') or sens.SENS[n]
    return f'🇬🇧 {x["en"]}\n💡 {en}\n\n🇵🇱 {x["pl"]}\n💡 {pl}\n\n{koniec(portal, x["dane"], sens.HASZ[n][:ile])}'


def telegram(n, x):
    return _dlugi(n, x, 'telegram', 5)


LINKI = {'CapitalFlowAI': 'https://' + STRONA, 'Instagram': 'https://www.instagram.com/capitalflowia/', 'X': 'https://x.com/capitalflowia', 'Discord': 'https://' + sens.DISCORD}


def _pierwsze(w):
    """Dzieli wiersz po pierwszym zdaniu. Skroty (r., mld., U.S.) nie koncza zdania."""
    for m in re.finditer(r'[.!?](?=\s+[^a-ząćęłńóśźż\s])', w):
        if not re.search(r'(?:\b(?:\w|mld|mln|tys|proc|np|vs|ws|św|im|dr|prof|ok|min|godz|St|No|Inc|Mr|Dr|Sen|Gov))\.$', w[:m.end()]):
            return w[:m.end()], w[m.end():]
    return w, ''


def html_telegram(t):
    """Wyglad na Telegramie: pierwsze zdanie pogrubione, zastrzezenie pochylone, nazwy na koncu sa linkami. Widoczny tekst zostaje bez zmian."""
    st = sens.INNE['telegram']
    t, ma = (t[:-len(st)], True) if t.endswith(st) else (t, False)
    t = html.escape(t, quote=False).replace(NIE_PORADA, f'<i>{NIE_PORADA}</i>')
    t = re.sub(r'(\A🇬🇧 |\n\n🇵🇱 )(.+)', lambda m: '{}<b>{}</b>{}'.format(m[1], *_pierwsze(m[2])), t)
    link = lambda m: f'<a href="{LINKI[m[0]]}">{m[0]}</a>'
    return t + (re.sub('|'.join(LINKI), link, st) if ma else '')


def linki_discord(t):
    """Na Discordzie link dziala tylko z https:// na poczatku, a znaki formatowania trzeba oslonic."""
    t = re.sub(r'([*_~`|\\])', r'\\\1', t)
    return re.sub(r'(?<![\w/.])((?:[a-z0-9-]+\.)+(?:io|com|me)(?:/[a-z0-9]+)?)', r'https://\1', t)


def discord(n, x):
    return linki_discord(_dlugi(n, x, 'discord', 5))


def instagram(n, x):
    return _dlugi(n, x, 'instagram', 5)


def x(n, x):
    """Najpierw pelny tekst z dwoma hashtagami. Gdy za dlugi: jeden hashtag, potem bez zdania po znaku |."""
    pelne, krotkie = ([x[k].replace('|', '') for k in ('xen', 'xpl')], [x[k].split('|')[0] for k in ('xen', 'xpl')])
    for en, pl in (pelne, krotkie):
        for ile in (2, 1):
            t = f'🇬🇧 {en}\n🇵🇱 {pl}\n\n{data(x["dane"])} · {NIE_PORADA}\n{" ".join(sens.HASZ[n][:ile])}'
            if waga_x(t) <= LIMIT_X:
                return t
    raise ValueError(f'tekst na X jest za dlugi: {waga_x(t)}')


PORTALE = {'telegram': telegram, 'x': x, 'instagram': instagram, 'discord': discord}

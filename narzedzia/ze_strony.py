"""Wiadomosci z dolu strony Global („Wiadomości, które ruszają rynki”) jako posty z wlasnym zdjeciem (decyzja Petera z 31.12.2026).

Uzycie: ze_strony.py [katalog]   pokazuje wybrane wiadomosci i rysuje pierwsza (niczego nie wysyla)
Teksty, zdjecia i zmiany cen robi co godzine automat strony; tu tylko wybieramy najwazniejsze i ukladamy karte. Zasady: co najmniej 4 redakcje, wyrazny ruch cen, wlasne
zdjecie, nie starsze niz 14 godzin, nic drastycznego i nic o tym samym, o czym portal juz pisal.
"""
import base64, datetime as dt, json, re, subprocess, sys

ADRES = 'https://capitalflowai-app.github.io/'
WIEK, REDAKCJE = 14, 4
RYNKOWE = {'fed', 'banki', 'inflacja', 'gieldy', 'chipy', 'ropa', 'cla', 'krypto', 'zloto', 'waluty', 'gospodarka', 'surowce', 'chiny', 'miedz', 'gaz', 'dlug', 'bank'}  # reszta (polityka, wojny) tylko przy ruchu cen duzo wiekszym niz zwykle
ZLE = re.compile(r"box office|\bfilm|\bmovie|\bkill|\bdead\b|\bdeath|\bdies\b|\bdied\b|assassin|massacre|\bbodies|\brape|suicide|funeral|celebrit|football|\bmatch\b|horoscope", re.I)
WAZNE_CLA = re.compile(r'\bUS\b|U\.S\.|Trump|China|\bEU\b|Europe|copper|steel|alumini?um|\boil\b|chip|\bcars?\b|\bauto', re.I)  # cla miedzy mniejszymi krajami nie tlumacza ruchu cen obok
SKROTY = {'NATO', 'OPEC', 'BRICS', 'ASEAN', 'SWIFT', 'NAFTA', 'USMCA', 'TSMC', 'MSCI', 'ESMA', 'MICA'}
UP, DN = re.compile(r'\b(rise|rises|rising|gain|gains|jump|jumps|surge|surges|soar|soars|climb|climbs|rally|rallies|higher|up)\b', re.I), re.compile(r'\b(fall|falls|falling|drop|drops|slip|slips|slide|slides|plunge|plunges|tumble|tumbles|lower|down|losses|worst|sink|sinks)\b', re.I)
RYNEK = {'ropa': r'\boil\b|crude|brent', 'zloto': r'\bgold\b', 'spx': r'stocks|shares|wall street', 'btc': r'bitcoin|crypto', 'chipy': r'chip|nvidia', 'miedz': r'copper', 'gaz': r'natural gas'}
POPRAWKI = {'US stocks': 'Akcje w USA', 'Iraq': 'Irak', 'Houthi': 'Huti', 'Houthis': 'Huti'}  # nazwy, ktore zostaja po angielsku w polskim tekscie
HASZ = {'fed': 'Fed InterestRates Dollar StopyProcentowe Finanse', 'banki': 'CentralBanks InterestRates Economy StopyProcentowe Finanse', 'inflacja': 'Inflation Economy Money Inflacja Finanse', 'gieldy': 'StockMarket Stocks Investing Gielda Inwestowanie',
        'chipy': 'AI Semiconductors StockMarket Gielda SztucznaInteligencja', 'ropa': 'Oil Energy Commodities Ropa Surowce', 'ormuz': 'Oil Geopolitics Energy Ropa Rynki', 'cla': 'Tariffs Trade Economy Cla Gospodarka', 'krypto': 'Bitcoin Crypto Blockchain Kryptowaluty Finanse',
        'zloto': 'Gold Commodities Investing Zloto Surowce', 'konflikt': 'Geopolitics Markets WorldNews Rynki Geopolityka', 'ukraina': 'Ukraine Geopolitics Markets Ukraina Rynki', 'chiny': 'China Economy Markets Chiny Gospodarka'}
INNY = 'Markets Economy WorldNews Rynki Gospodarka'


def pobierz(sciezka):
    r = subprocess.run(['curl', '-sSf', '--max-time', '40', ADRES + sciezka], capture_output=True)
    if r.returncode or not r.stdout:
        raise ValueError(f'nie pobrano {sciezka.split("?")[0]}')
    return r.stdout


def rdzenie(t):
    return {w[:5] for w in re.findall(r'[a-z0-9]{4,}', t.lower())} - {'after', 'amid', 'with', 'from', 'over', 'says', 'more', 'than', 'news', 'stron'}


def podobne(a, b):
    a, b = rdzenie(a), rdzenie(b)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= .5


def sprzeczne(w, W=()):
    """Tytul mowi „rosnie”, a cena od tego czasu spada (albo odwrotnie). Ceny, ktorej wiadomosc nie ma, szukamy w sasiednich z tych samych godzin (W)."""
    czas = lambda x: dt.datetime.fromisoformat(x['t0'].replace('Z', '+00:00')).timestamp()
    for t in w['en_tytul'].split(','):  # kazda czesc tytulu osobno: „stocks down, oil drops”
        k = bool(UP.search(t)) - bool(DN.search(t))
        for m, z in RYNEK.items():
            if k and re.search(z, t, re.I):
                r = w['r'].get(m) or next((x['r'][m] for x in sorted(W, key=lambda x: abs(czas(x) - czas(w))) if m in x['r'] and abs(czas(x) - czas(w)) <= 3 * 3600), None)
                pr = re.search(r'(\d+(?:\.\d+)?)(?:-\d+(?:\.\d+)?)?%', t)  # „ropa drozeje o 5%”, a od pierwszych doniesien jest inna liczba: czytelnik widzi dwie rozne
                if r and (r['zm'] * k < -.2 or pr and abs(abs(r['zm']) - float(pr[1])) > 1):
                    return True
    return False


def dobre(j, teraz):
    """Wiadomosci nadajace sie na post, od najwazniejszej."""
    czas = lambda x: dt.datetime.fromisoformat(x.replace('Z', '+00:00'))
    if (teraz - czas(j['ceny'])).total_seconds() > 3 * 3600 or (teraz - czas(j['at'])).total_seconds() > 6 * 3600:
        raise ValueError('stare dane z sekcji wiadomosci')
    r = []
    for w in j['w']:
        if not w.get('r') or w['temat'] not in j['tem']:
            continue
        wiek, sila, t = (teraz - czas(w['t0'])).total_seconds() / 3600, max(x['sila'] for x in w['r'].values()), w['en_tytul']
        if (0 <= wiek <= WIEK and w['red'] >= REDAKCJE and sila >= (1 if w['temat'] in RYNKOWE else 2) and str(w.get('foto')).startswith('a-') and not ZLE.search(t + ' ' + w['en'])
                and not {x for x in re.findall(r'\b[A-Z]{4,}\b', t)} - SKROTY and max(len(t), len(w['pl_tytul'])) <= 95 and not sprzeczne(w, j['w']) and (w['temat'] != 'cla' or WAZNE_CLA.search(t))):
            r.append((2 * sila + min(w['red'], 30) / 15 + (w['temat'] in RYNKOWE) - wiek / 6, w))
    return [w for _, w in sorted(r, key=lambda x: -x[0])]


def nazwa(w):
    return f'{w["t0"][:10]}-strona-{w["temat"]}-{w["id"]}-' + re.sub(r'[^a-z0-9]+', '-', w['en_tytul'].lower())[:44].strip('-')


def wybierz(byly, tematy=(), teraz=None, j=None):
    """byly: nazwy wiadomosci, ktore ten portal juz mial; tematy: tematy z ostatnich godzin. Zwraca (nazwa, tresc) albo None."""
    j = j or json.loads(pobierz(f'data/ai-wiad.json?t={int(dt.datetime.now().timestamp())}'))
    for w in dobre(j, teraz or dt.datetime.now(dt.timezone.utc)):
        if w['temat'] in tematy or any(w['id'] in b or podobne(w['en_tytul'], re.sub(r'^[\d-]+(strona-\w+-\w+-)?', '', b).replace('-', ' ')) for b in byly):
            continue
        return nazwa(w), tresc(w, j)


def tresc(w, j):
    pl = lambda t: re.sub('|'.join(rf'\b{x}\b' for x in POPRAWKI), lambda m: POPRAWKI[m[0]], t)
    ry = [(*reversed(j['ryn'][k]), v['zm']) for k, v in sorted(w['r'].items(), key=lambda x: (-x[1]['sila'], -abs(x[1].get('s') or 0))) if k in j['ryn']][:3]  # (en, pl, zmiana)
    if not ry:
        raise ValueError('brak cen')
    c = dt.datetime.fromisoformat(j['ceny'].replace('Z', '+00:00'))
    h = max(1, round(max(x['h'] for x in w['r'].values())))
    d = {'strona': 1, 'data': str(c.date()), 'czas_cen': f'{c:%H:%M} UTC', 'godzin': h, 'rynki': ry, 'foto': f'img/wiad/{w["foto"]}.webp', 'hasztagi': HASZ.get(w['temat'], INNY).split(), 'dzial': 'nowina'}
    for i, (x, ty, zd, po) in enumerate((('en', w['en_tytul'], w['en'], j['tem'][w['temat']][3]), ('pl', pl(w['pl_tytul']), pl(w['pl']), j['tem'][w['temat']][2]))):
        ceny = ', '.join(f'{r[i]} {liczba(r[2], x)}' for r in ry[:2])
        d[x] = {'tytul': ty.rstrip('.'), 'zdanie': zd, 'dlaczego': po, 'tekst': f'{ty.rstrip(".")}.\n📊 {("Since the first reports", "Od pierwszych doniesień")[i]}: {ceny}\n💡 {po}'}
    return d


def liczba(v, jezyk):
    a = f'{abs(v):.1f}'
    return ('+' if v > 0 else '−') * (a != '0.0') + (a.replace('.', ',') if jezyk == 'pl' else a) + '%'


def karty(d, plik):
    import grafiki_telegram as g, tematy as t, uklad
    ob = 'data:image/webp;base64,' + base64.b64encode(pobierz(d['foto'])).decode()
    dz = dt.date.fromisoformat(d['data'])
    for wys, cale in ((430, 2), (350, 2), (350, 1), (400, 0), (340, 0), (280, 0)):  # gdy brakuje miejsca: samo pierwsze zdanie, potem bez zdania (tytul mowi to samo); zdjecie ma zostac duze, z gora kadru (tam sa twarze)
        r = []
        for i, (x, f) in enumerate((('en', t.de), ('pl', t.dp))):
            k = ''.join(f'<div><div style="font-size:26px;color:#a1a1a6;white-space:nowrap">{g.esc(y[i])}</div><div style="font-size:46px;font-weight:700;letter-spacing:-1px;color:{g.GR if y[2] > 0 else g.RD}">{liczba(y[2], x)}</div></div>' for y in d['rynki'])
            s = (f'<div style="flex:none;height:{wys}px;border-radius:22px;background:url({ob}) center 18%/cover"></div>'
                 + (f'<div style="font-size:32px;line-height:1.34;margin-top:20px">{g.esc(d[x]["zdanie"] if cale == 2 else uklad._pierwsze(d[x]["zdanie"])[0])}</div>' if cale else '') +
                 f'<div style="margin-top:20px"><div style="font-size:24px;color:#8e8e93;margin-bottom:6px">{(f"Prices since the first reports ({d['godzin']} h)", f"Ceny od pierwszych doniesień ({d['godzin']} godz.)")[i]}</div><div style="display:grid;grid-template-columns:repeat({len(d["rynki"])},1fr);column-gap:20px">{k}</div></div>')
            r.append(g.karta(x, f(dz), d[x]['tytul'], '', s, ('Photo: illustration of the topic. A price change does not prove its cause. Data: GDELT Project', 'Zdjęcie: ilustracja tematu. Zmiana ceny nie dowodzi przyczyny. Dane: GDELT Project')[i], sens_=g.esc(d[x]['dlaczego'])))
        try:
            return g.zapisz(*r, plik)
        except ValueError as e:
            blad = e
    raise blad


if __name__ == '__main__':
    import pathlib, nowina
    j, t = json.loads(pobierz('data/ai-wiad.json')), dt.datetime.now(dt.timezone.utc)
    print('tematy:', ' '.join(j['tem']), '| bez hashtagow:', ' '.join(set(j['tem']) - set(HASZ)))
    for w in dobre(j, t):
        print(w['temat'], w['red'], w['en_tytul'])
    n, d = wybierz([], j=j)
    for p in ('telegram', 'x'):
        print(f'--- {p}\n{nowina.tekst(d, p)}')
    if sys.argv[1:]:
        karty(d, pathlib.Path(sys.argv[1]) / n)
        print(pathlib.Path(sys.argv[1]) / n)

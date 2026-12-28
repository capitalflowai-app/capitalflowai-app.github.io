#!/usr/bin/env python3
"""Tematy postow z danych zywej strony: dwie grafiki (EN, PL) i krotkie teksty. Uzywa go social.py, a uklad tekstu na kazdy portal robi uklad.py.

Uzycie do podgladu: tematy.py <folder wyjsciowy> [temat ...]
Kazdy temat zwraca: odcisk danych (nowy odcisk = nowy post), teksty i grafiki. Brak lub stare dane = blad i nie ma posta.
"""
import datetime as dt, json, pathlib, re, subprocess, sys, tempfile, time, zoneinfo

import grafiki_telegram as g
import uklad

TU = pathlib.Path(__file__).resolve().parent
URL = 'https://capitalflowai-app.github.io/data/'
MIN = '−'
TERAZ = dt.datetime.now(dt.timezone.utc)
ME = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
MP = 'sty lut mar kwi maj cze lip sie wrz paź lis gru'.split()
MEP = 'January February March April May June July August September October November December'.split()
MPP = 'styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad grudzień'.split()
_pam = {}


def J(n):
    if n not in _pam:
        r = subprocess.run(['curl', '-sSf', '--max-time', '40', f'{URL}{n}.json?t={int(time.time())}'], capture_output=True)
        if r.returncode:
            raise ValueError(f'nie pobrano {n}')
        _pam[n] = json.loads(r.stdout)
    return _pam[n]


D = dt.date.fromisoformat
e = lambda v, d=1: f'{abs(v):,.{d}f}'
p = lambda v, d=1: e(v, d).replace(',', '\u00a0').replace('.', ',')
zn = lambda v, d=1: '+' if round(v, d) > 0 else MIN if round(v, d) < 0 else ''
de = lambda d: f'{ME[d.month-1]} {d.day}, {d.year}'
dp = lambda d: f'{d.day} {MP[d.month-1]} {d.year}'
ke = lambda d: f'{ME[d.month-1]} {d.day}'
kp = lambda d: f'{d.day} {MP[d.month-1]}'
dd = lambda d: f'{d:%d.%m.%Y}'


def swieze(d, dni):
    if TERAZ.date() - d > dt.timedelta(days=dni):
        raise ValueError(f'stare dane z {d}')
    return d


def tekst(en, pl, dane, xen, xpl):
    """en, pl: fakt w jednym lub dwoch krotkich zdaniach. xen, xpl: jeszcze krocej, na X; czesc po | wypada, gdy nie miesci sie w limicie."""
    return {'en': en, 'pl': pl, 'dane': dane, 'xen': xen, 'xpl': xpl}


TEMATY = {}


def temat(nazwa, godz, grupa):
    """godz: najkrotsza przerwa miedzy dwoma postami na ten temat"""
    def w(f):
        TEMATY[nazwa] = {'f': f, 'godz': godz, 'grupa': grupa}
        return f
    return w


def dwie(plik, en, pl):
    g.zapisz(g.karta('en', *en, temat=plik.name), g.karta('pl', *pl, temat=plik.name), plik)


# --- swiat ---
IX = {'GSPC': ('us', 'US (S&P 500)', 'USA (S&P 500)'), 'GDAXI': ('de', 'Germany', 'Niemcy'), 'FTSE': ('gb', 'United Kingdom', 'Wielka Brytania'), 'FCHI': ('fr', 'France', 'Francja'),
      'WIG20': ('pl', 'Poland (WIG20)', 'Polska (WIG20)'), 'N225': ('jp', 'Japan', 'Japonia'), 'HSI': ('hk', 'Hong Kong', 'Hongkong'), 'SSEC': ('cn', 'China', 'Chiny'),
      'BSESN': ('in', 'India', 'Indie'), 'KS11': ('kr', 'South Korea', 'Korea Płd.'), 'BVSP': ('br', 'Brazil', 'Brazylia'), 'AXJO': ('au', 'Australia', 'Australia')}


@temat('gieldy', 44, 'akcje')
def gieldy(plik):
    ix = J('indeksy')['ix']
    w = []
    for k, (f, en, pl) in IX.items():
        d = ix.get(k, {}).get('d') or []
        if len(d) > 9 and TERAZ.date() - D(d[-1][0]) <= dt.timedelta(days=6):
            w.append([f, en, pl, d, D(d[-1][0])])
    if len(w) < 9:
        raise ValueError('za malo gield')
    # wspolny dzien startu dla wszystkich: ostatnie zamkniecie nie pozniej niz tydzien przed najnowsza sesja
    od = max(x[4] for x in w) - dt.timedelta(days=7)
    w = [(f, en, pl, (d[-1][1] / [v for q, v in d if D(q) <= od][-1] - 1) * 100, dz) for f, en, pl, d, dz in w if dz > od]
    if len(w) < 9 or any(abs(x[3]) > 25 for x in w):
        raise ValueError('za malo gield albo dziwna zmiana')
    w.sort(key=lambda x: -x[3])
    a, z, dz = w[0], w[-1], max(x[4] for x in w)
    if plik:
        dwie(plik, (de(dz), 'Stock markets in one week', f'Change since {ke(od)}, in local currency, to the last close on each market.', g.slupki([(x[0], x[1], x[3], f'{zn(x[3])}{e(x[3])}%') for x in w])),
             (dp(dz), 'Giełdy świata przez tydzień', f'Zmiana od {kp(od)}, w lokalnej walucie, do ostatniego zamknięcia każdej giełdy.', g.slupki([(x[0], x[2], x[3], f'{zn(x[3])}{p(x[3])}%') for x in w])))
    return [[x[0], round(x[3], 1)] for x in w], tekst(f'World stock markets since {ke(od)}. Strongest: {a[1]} {zn(a[3])}{e(a[3])}%. Weakest: {z[1]} {zn(z[3])}{e(z[3])}%.',
        f'Giełdy świata od {kp(od)}. Najmocniejsza: {a[2]} {zn(a[3])}{p(a[3])}%. Najsłabsza: {z[2]} {zn(z[3])}{p(z[3])}%.', dd(dz),
        f'{len(w)} stock markets in a week. Best: {a[1]} {zn(a[3])}{e(a[3])}%. Worst: {z[1]} {zn(z[3])}{e(z[3])}%.| One weak market is not the world.', f'{len(w)} giełd przez tydzień. Najlepsza: {a[2]} {zn(a[3])}{p(a[3])}%. Najsłabsza: {z[2]} {zn(z[3])}{p(z[3])}%.| Jedna słaba giełda to nie świat.')


FX = {'EUR': ('eu', 'Euro', 'Euro'), 'GBP': ('gb', 'British pound', 'Funt brytyjski'), 'JPY': ('jp', 'Japanese yen', 'Jen japoński'), 'CHF': ('ch', 'Swiss franc', 'Frank szwajcarski'), 'CNY': ('cn', 'Chinese yuan', 'Juan chiński'),
      'PLN': ('pl', 'Polish zloty', 'Złoty'), 'INR': ('in', 'Indian rupee', 'Rupia indyjska'), 'KRW': ('kr', 'Korean won', 'Won koreański'), 'MXN': ('mx', 'Mexican peso', 'Peso meksykańskie'), 'BRL': ('br', 'Brazilian real', 'Real brazylijski')}


@temat('waluty', 68, 'waluty')
def waluty(plik):
    x = J('rynki')['fx']
    dz, od = swieze(D(x['now']['date']), 5), D(x['1M']['date'])
    # waluta wobec dolara: kurs to liczba jednostek za 1 USD, wiec wyzszy kurs = slabsza waluta
    w = sorted(((f, en, pl, (x['1M']['rates'][k] / x['now']['rates'][k] - 1) * 100) for k, (f, en, pl) in FX.items()), key=lambda q: -q[3])
    if any(abs(q[3]) > 25 for q in w):
        raise ValueError('dziwna zmiana kursu')
    slabe = sum(q[3] < 0 for q in w)
    if plik:
        dwie(plik, (de(dz), 'Currencies against the dollar', f'Change since {ke(od)}. Below zero: the currency lost value against the dollar.', g.slupki([(q[0], q[1], q[3], f'{zn(q[3])}{e(q[3])}%') for q in w])),
             (dp(dz), 'Waluty wobec dolara', f'Zmiana od {kp(od)}. Poniżej zera: waluta straciła do dolara.', g.slupki([(q[0], q[2], q[3], f'{zn(q[3])}{p(q[3])}%') for q in w])))
    eu = next(q for q in w if q[0] == 'eu')[3]
    zl = next(q for q in w if q[0] == 'pl')[3]
    return [[q[0], round(q[3], 1)] for q in w], tekst(f'{slabe} of {len(w)} currencies lost value against the dollar since {ke(od)}. Euro: {zn(eu)}{e(eu)}%, Polish zloty: {zn(zl)}{e(zl)}%.',
        f'Od {kp(od)} do dolara straciło {slabe} z {len(w)} walut. Euro: {zn(eu)}{p(eu)}%, złoty: {zn(zl)}{p(zl)}%.', dd(dz),
        f'A month against the dollar: euro {zn(eu)}{e(eu)}%, zloty {zn(zl)}{e(zl)}%.| A weak currency makes imports dearer.', f'Miesiąc wobec dolara: euro {zn(eu)}{p(eu)}%, złoty {zn(zl)}{p(zl)}%.| Słaba waluta to droższy import.')


@temat('obligacje', 68, 'obligacje')
def obligacje(plik):
    s = J('rynki')['ust'][-253:]
    dz, od, n, r = swieze(D(s[-1][0]), 6), D(s[0][0]), s[-1][1], s[0][1]
    sr = D(s[len(s) // 2][0])
    if plik:
        v = [q[1] for q in s]
        dwie(plik, (de(dz), 'What the US pays to borrow for 10 years', 'Yield on 10-year US government bonds, past 12 months.', g.linia(v, lambda q, m=False: f'{q:.2f}%' if m else f'{q:.1f}%', (f'{ME[od.month-1]} {od.year}', f'{ME[sr.month-1]} {sr.year}', ke(dz)))),
             (dp(dz), 'Ile USA płacą za dług na 10 lat', 'Rentowność 10-letnich obligacji rządu USA, ostatnie 12 miesięcy.', g.linia(v, lambda q, m=False: (f'{q:.2f}%' if m else f'{q:.1f}%').replace('.', ','), (f'{MP[od.month-1]} {od.year}', f'{MP[sr.month-1]} {sr.year}', kp(dz)))))
    return [s[-1]], tekst(f'The US pays {n:.2f}% a year to borrow for 10 years. A year ago it was {r:.2f}%.',
        f'USA płacą {p(n, 2)}% rocznie za dług na 10 lat. Rok temu było {p(r, 2)}%.', dd(dz),
        f'US 10-year borrowing cost: {n:.2f}%, a year ago {r:.2f}%.| It moves loan prices worldwide.', f'Koszt 10-letniego długu USA: {p(n, 2)}%, rok temu {p(r, 2)}%.| Wpływa na kredyty na całym świecie.')


KRAJE = [('US', 'us', 'United States', 'USA'), ('XM', 'eu', 'Euro area', 'Strefa euro'), ('GB', 'gb', 'United Kingdom', 'Wielka Brytania'), ('JP', 'jp', 'Japan', 'Japonia'), ('CH', 'ch', 'Switzerland', 'Szwajcaria'),
         ('CN', 'cn', 'China', 'Chiny'), ('IN', 'in', 'India', 'Indie'), ('PL', 'pl', 'Poland', 'Polska'), ('BR', 'br', 'Brazil', 'Brazylia'), ('TR', 'tr', 'Türkiye', 'Turcja')]


@temat('stopy', 20, 'stopy')
def stopy(plik):
    s = J('stopy')
    dz = swieze(D(s['asof']), 7)
    w = [(f, en, pl, s['rows'][k]['rate'], s['rows'][k]['d12']) for k, f, en, pl in KRAJE]
    st = lambda v: f'{v:g}' if '.' in f'{v:g}' else f'{v:.1f}'
    if plik:
        r = lambda j, c: [(q[0], q[j], c(st(q[3])) + '%', c(f'{zn(q[4], 2)}{e(q[4], 2)}') if q[4] else '0', (q[4] > 0) - (q[4] < 0)) for q in w]
        dwie(plik, (de(dz), 'Interest rates around the world', 'Central bank rates. Change in percentage points.', g.tabela(('Now', '12 months'), r(1, str)), 'Data: BIS. US: middle of the Fed’s range.'),
             (dp(dz), 'Stopy procentowe na świecie', 'Stopy banków centralnych. Zmiana w punktach procentowych.', g.tabela(('Teraz', '12 miesięcy'), r(2, lambda t: t.replace('.', ','))), 'Dane: BIS. USA: środek przedziału Fed.'))
    up, dn = sum(q[4] > 0 for q in w), sum(q[4] < 0 for q in w)
    us, pl_ = w[0], next(q for q in w if q[0] == 'pl')
    return [[q[0], q[3]] for q in w], tekst(f'Interest rates: US {st(us[3])}%, Poland {st(pl_[3])}%. In 12 months rates went up at {up} of these {len(w)} central banks and down at {dn}.',
        f'Stopy procentowe: USA {st(us[3]).replace(".", ",")}%, Polska {st(pl_[3]).replace(".", ",")}%. Przez 12 miesięcy wzrosły w {up} z {len(w)} pokazanych miejsc, a spadły w {dn}.', f'BIS, {dd(dz)}',
        f'Interest rates: US {st(us[3])}%, Poland {st(pl_[3])}%.| High rates mean better deposits and dearer loans.', f'Stopy: USA {st(us[3]).replace(".", ",")}%, Polska {st(pl_[3]).replace(".", ",")}%.| Wysokie to lepsze lokaty i droższe kredyty.')


INFL = [('US', 'us', 'United States', 'USA'), ('XM', 'eu', 'Euro area', 'Strefa euro'), ('GB', 'gb', 'United Kingdom', 'Wielka Brytania'), ('DE', 'de', 'Germany', 'Niemcy'), ('FR', 'fr', 'France', 'Francja'),
        ('PL', 'pl', 'Poland', 'Polska'), ('JP', 'jp', 'Japan', 'Japonia'), ('CN', 'cn', 'China', 'Chiny'), ('IN', 'in', 'India', 'Indie'), ('BR', 'br', 'Brazil', 'Brazylia')]


@temat('inflacja', 140, 'stopy')
def inflacja(plik):
    c = J('inflacja')['c']
    ms = [c[k]['m'] for k, *_ in INFL if k in c]
    m = max((q for q in ms if ms.count(q) >= 7), default=None)  # najnowszy miesiac, ktory ma juz wiekszosc krajow
    if not m:
        raise ValueError('za malo krajow z tego samego miesiaca')
    r, mi = map(int, m.split('-'))
    swieze(dt.date(r, mi, 28), 62)
    w = sorted(((f, en, pl, c[k]['v']) for k, f, en, pl in INFL if k in c and c[k]['m'] == m), key=lambda q: -q[3])
    if plik:
        dwie(plik, (f'{MEP[mi-1]} {r}', 'How fast prices are rising', 'Inflation: consumer prices compared with a year earlier.', g.slupki([(q[0], q[1], q[3], f'{MIN if q[3] < 0 else ""}{e(q[3])}%') for q in w], g.BL)),
             (f'{MPP[mi-1]} {r}', 'Jak szybko rosną ceny', 'Inflacja: ceny w sklepach i usługach w porównaniu z tym samym miesiącem rok temu.', g.slupki([(q[0], q[2], q[3], f'{MIN if q[3] < 0 else ""}{p(q[3])}%') for q in w], g.BL)))
    q = {x[0]: x[3] for x in w}
    ile = ', '.join(f'{en}: {e(q[f])}%' for f, en in (('us', 'US'), ('eu', 'Euro area'), ('pl', 'Poland')) if f in q)
    ilp = ', '.join(f'{pl}: {p(q[f])}%' for f, pl in (('us', 'USA'), ('eu', 'strefa euro'), ('pl', 'Polska')) if f in q)
    return [m, len(w)], tekst(f'Prices in {MEP[mi-1]} compared with a year earlier. {ile}.', f'Ceny, {MPP[mi-1]} {r}, w porównaniu z tym samym miesiącem rok wcześniej. {ilp}.', f'{mi:02d}.{r}',
        f'Inflation. {ile}.| Savings that earn less than this lose value.', f'Inflacja. {ilp}.| Oszczędności, które dają mniej, tracą na wartości.')


@temat('rezerwy', 140, 'waluty')
def rezerwy(plik):
    r = J('rezerwy')
    FL = dict(CHN='cn', JPN='jp', CHE='ch', IND='in', TWN='tw', SAU='sa', KOR='kr', BRA='br')
    w = [(FL[k], r['countries'][k]) for k in r['order'] if k in FL]
    if len(w) < 6:
        raise ValueError('za malo krajow')
    ra, ma = map(int, r['asof_max'].split('-'))
    swieze(dt.date(ra, ma, 28), 75)
    if plik:
        t = lambda j, f, k: [(a, q[j], k(f(q['total'], 0)), f'{zn(q["d12m"])}{f(q["d12m"])}', (q['d12m'] > 0) - (q['d12m'] < 0)) for a, q in w]
        dwie(plik, (f'{MEP[ma-1]} {ra}', 'Central bank reserves', 'Selected countries, with gold, $ billion. Latest month available.', g.tabela(('$ billion', '12 months'), t('en', e, str)), 'Data: IMF'),
             (f'{MPP[ma-1]} {ra}', 'Rezerwy banków centralnych', 'Wybrane kraje, razem ze złotem, mld USD. Ostatni dostępny miesiąc.', g.tabela(('mld USD', '12 miesięcy'), t('pl', p, str)), 'Dane: IMF'))
    a, b = w[0][1], max((q for _, q in w), key=lambda q: abs(q['d12m']))
    return [[k, q['asof'], q['total']] for k, q in w], tekst(f'{a["en"]} holds ${e(a["total"], 0)}B in reserves. The biggest change in 12 months: {b["en"]}, {zn(b["d12m"])}${e(b["d12m"])}B.',
        f'{a["pl"]}: {p(a["total"], 0)} mld USD rezerw. Największa zmiana przez 12 miesięcy: {b["pl"]}, {zn(b["d12m"])}{p(b["d12m"])} mld USD.', f'IMF, {ma:02d}.{ra}',
        f'Biggest reserves here: {a["en"]}, ${e(a["total"], 0)}B. Biggest change in a year: {b["en"]}.| They protect a currency.', f'Największe rezerwy: {a["pl"]}, {p(a["total"], 0)} mld $. Największa zmiana w rok: {b["pl"]}.| Chronią walutę.')


# --- przeplywy ---
SEK = {'XLK': ('Technology', 'Technologia'), 'XLF': ('Finance', 'Finanse'), 'XLE': ('Energy', 'Energia'), 'XLV': ('Health care', 'Ochrona zdrowia'), 'XLI': ('Industry', 'Przemysł'), 'XLY': ('Consumer goods', 'Dobra konsumenckie'),
       'XLP': ('Everyday goods', 'Dobra codzienne'), 'XLU': ('Utilities', 'Prąd, gaz, woda'), 'XLB': ('Materials', 'Surowce i chemia'), 'XLRE': ('Real estate', 'Nieruchomości'), 'XLC': ('Communication', 'Media i internet')}


def _przeplyw(plik, w, dz, od, ten, tpl, sen, spl, oen, opl, xen, xpl):
    w.sort(key=lambda q: -q[3])
    if plik:
        dwie(plik, (de(dz), ten, sen, g.slupki([(q[0], q[1], q[3], f'{zn(q[3], 0)}${e(q[3], 0)}M' if round(q[3]) else '$0') for q in w])),
             (dp(dz), tpl, spl, g.slupki([(q[0], q[2], q[3], f'{zn(q[3], 0)}{p(q[3], 0)} mln' if round(q[3]) else '0') for q in w])))
    a, z = w[0], w[-1]
    return [str(dz)] + [[q[1], round(q[3])] for q in w], tekst(f'{oen} from {ke(od)} to {ke(dz)}. Most money in: {a[1]}, {zn(a[3], 0)}${e(a[3], 0)}M. Most money out: {z[1]}, {zn(z[3], 0)}${e(z[3], 0)}M.',
        f'{opl} od {kp(od)} do {kp(dz)}. Największy napływ: {a[2]}, {zn(a[3], 0)}{p(a[3], 0)} mln USD. Największy odpływ: {z[2]}, {zn(z[3], 0)}{p(z[3], 0)} mln USD.', dd(dz),
        f'{xen} Most money in: {a[1]} ({zn(a[3], 0)}${e(a[3], 0)}M). Out: {z[1]} ({zn(z[3], 0)}${e(z[3], 0)}M).', f'{xpl} Najwięcej wpłynęło: {a[2]} ({zn(a[3], 0)}{p(a[3], 0)} mln $). Odpłynęło: {z[2]} ({zn(z[3], 0)}{p(z[3], 0)} mln $).')


@temat('sektory', 44, 'przeplywy')
def sektory(plik):
    f = J('fundusze-przeplywy')['f']
    if len({(f[k]['d'], f[k]['w0']) for k in SEK}) != 1:
        raise ValueError('rozne daty funduszy')
    dz, od = swieze(D(f['XLK']['d']), 6), D(f['XLK']['w0'])
    w = [(None, en, pl, f[k]['w']) for k, (en, pl) in SEK.items()]
    if not max(q[3] for q in w) > 0 > min(q[3] for q in w):
        raise ValueError('brak naplywu albo odplywu')
    return _przeplyw(plik, w, dz, od, 'Where money goes on Wall Street', 'Gdzie płyną pieniądze na Wall Street', 'Net flow over 5 sessions, one large fund for each sector.', 'Przepływ netto przez 5 sesji, po jednym dużym funduszu na sektor.', 'US sector funds,', 'Fundusze sektorów w USA,', 'Wall Street, 5 sessions.', 'Wall Street, 5 sesji.')


REG = {'can': ('ca', 'Canada', 'Kanada'), 'lat': (None, 'Latin America', 'Ameryka Łacińska'), 'eur': ('eu', 'Europe', 'Europa'), 'mea': (None, 'Middle East', 'Bliski Wschód'), 'afr': ('za', 'South Africa', 'RPA'), 'ind': ('in', 'India', 'Indie'),
       'chn': ('cn', 'China', 'Chiny'), 'jpn': ('jp', 'Japan', 'Japonia'), 'asean': (None, 'South-East Asia', 'Azja Płd.-Wsch.'), 'oce': ('au', 'Australia', 'Australia')}


@temat('regiony', 44, 'przeplywy')
def regiony(plik):
    r = J('fundusze-przeplywy')['mapa']['r']
    if any(r[k]['1T'][3] for k in REG) or len({tuple(r[k]['1T'][1:3]) for k in REG}) != 1:
        raise ValueError('niepelne dane regionow')
    od, dz = (D(q) for q in r['eur']['1T'][1:3])
    swieze(dz, 6)
    w = [(None, en, pl, r[k]['1T'][0]) for k, (_, en, pl) in REG.items()]
    if not max(q[3] for q in w) > 0 > min(q[3] for q in w):
        raise ValueError('brak naplywu albo odplywu')
    return _przeplyw(plik, w, dz, od, 'Which regions attract money', 'Które regiony przyciągają pieniądze', 'Net flow over 5 sessions, selected stock funds listed in the US.', 'Przepływ netto przez 5 sesji, wybrane fundusze akcji z giełd w USA.', 'Selected stock funds,', 'Wybrane fundusze akcji,', 'Stock funds, 5 sessions.', 'Fundusze akcji, 5 sesji.')


@temat('gotowka', 20, 'przeplywy')
def gotowka(plik):
    m = J('ici')['mm']
    s, z = m['w'], m['d4w'][0] / 1000
    dz, od, n = swieze(D(s[-1][0]), 16), D(m['d4w_od']), s[-1][1] / 1e6
    if not round(z):
        raise ValueError('brak zmiany')
    a, b = D(s[0][0]), D(s[len(s) // 2][0])
    if plik:
        v = [q[1] / 1e6 for q in s]
        dwie(plik, (de(dz), 'Cash waiting on the sidelines', 'Money in US money market funds, trillions of dollars.', g.linia(v, lambda q, k=False: f'${q:.2f}T' if k else f'{q:.1f}', (ke(a), ke(b), ke(dz))), 'Data: ICI'),
             (dp(dz), 'Gotówka, która czeka', 'Pieniądze w funduszach rynku pieniężnego w USA, biliony dolarów.', g.linia(v, lambda q, k=False: f'{p(q, 2)} bln USD' if k else p(q), (kp(a), kp(b), kp(dz))), 'Dane: ICI'))
    return [str(dz), s[-1][1]], tekst(f'${n:.2f} trillion sits in US money market funds, {"up" if z > 0 else "down"} ${abs(z):.0f}B since {ke(od)}. It is cash that investors parked for a short time.',
        f'W funduszach rynku pieniężnego w USA leży {p(n, 2)} bln USD, o {abs(z):.0f} mld {"więcej" if z > 0 else "mniej"} niż {kp(od)}. To gotówka odłożona przez inwestorów na krótki czas.', f'ICI, {dd(dz)}',
        f'${n:.2f} trillion in cash waits in US money market funds, {"up" if z > 0 else "down"} ${abs(z):.0f}B since {ke(od)}.| It earns interest.', f'{p(n, 2)} bln USD gotówki czeka w funduszach w USA, o {abs(z):.0f} mld {"więcej" if z > 0 else "mniej"} niż {kp(od)}.| Zarabia odsetki.')


@temat('zagranica-usa', 20, 'przeplywy')
def zagranica_usa(plik):
    t = J('tic')
    s = t['world']['in']
    r, m = map(int, t['asof'].split('-'))
    swieze(dt.date(r, m, 28), 80)
    if s[-1][0] != t['asof'] or not s[-1][1]:
        raise ValueError('niezgodna data')
    v, n, y = [q[1] / 1000 for q in s], s[-1][1] / 1000, sum(q[1] for q in s[-12:]) / 1000
    a, b = (tuple(map(int, q[0].split('-'))) for q in (s[0], s[len(s) // 2]))
    if plik:
        dwie(plik, (f'{MEP[m-1]} {r}', 'Foreign money in US securities', 'Net purchases of long-term US securities by foreigners, $ billion a month.', g.kolumny(v, lambda q, k=False: f'{zn(q)}{e(q)}' if k else f'{zn(q, 0)}{e(q, 0)}', (f'{ME[a[1]-1]} {a[0]}', f'{ME[b[1]-1]} {b[0]}', f'{ME[m-1]} {r}'))),
             (f'{MPP[m-1]} {r}', 'Pieniądze z zagranicy w USA', 'Zakupy netto długoterminowych papierów USA przez zagranicę, mld USD miesięcznie.', g.kolumny(v, lambda q, k=False: f'{zn(q)}{p(q)}' if k else f'{zn(q, 0)}{p(q, 0)}', (f'{MP[a[1]-1]} {a[0]}', f'{MP[b[1]-1]} {b[0]}', f'{MP[m-1]} {r}'))))
    return [t['asof'], s[-1][1]], tekst(f'In {MEP[m-1]}, foreigners {"bought" if n > 0 else "sold"} a net ${e(n)}B of long-term US securities. Over 12 months: {zn(y)}${e(y)}B.',
        f'{MPP[m-1].capitalize()}: zagranica {"kupiła" if n > 0 else "sprzedała"} netto długoterminowe papiery USA za {p(n)} mld USD. Przez 12 miesięcy: {zn(y)}{p(y)} mld USD.', f'{m:02d}.{r}',
        f'Foreigners {"bought" if n > 0 else "sold"} a net ${e(n)}B of long-term US securities in {MEP[m-1]}.| Such flows move the dollar.', f'{MPP[m-1].capitalize()}: zagranica {"kupiła" if n > 0 else "sprzedała"} netto papiery USA za {p(n)} mld USD.| To wpływa na dolara.')


# --- krypto ---
@temat('etf-krypto', 20, 'krypto')
def etf_krypto(plik):
    A = J('etf')['assets']
    if len({(A[k]['asof'], A[k]['m_n']) for k in A}) != 1:
        raise ValueError('rozne daty ETF-ow')
    dz, n = swieze(D(A['btc']['asof']), 5), A['btc']['m_n']
    w = [(k, A[k]['d1'], A[k]['m'] / 1000) for k in ('btc', 'eth', 'xrp', 'sol')]
    s, sd = sum(q[2] for q in w), sum(q[1] for q in w)
    d = lambda v: 0 if abs(v) >= 20 else 1
    N = dict(btc='Bitcoin', eth='Ether', xrp='XRP', sol='Solana')
    if plik:
        dwie(plik, (de(dz), 'US crypto ETFs: money in and out', 'Net flow in one day, $ million.', g.slupki([(None, N[k], v, f'{zn(v, d(v))}{e(v, d(v))}') for k, v, _ in w])),
             (dp(dz), 'ETF-y na krypto w USA: bilans dnia', 'Przepływ netto w jeden dzień, mln USD.', g.slupki([(None, N[k], v, f'{zn(v, d(v))}{p(v, d(v))}') for k, v, _ in w])))
    return [str(dz)], tekst(f'US crypto ETFs on {ke(dz)}: {zn(sd, 0)}${e(sd, 0)}M in one day. Over {n} sessions: {zn(s, 2)}${e(s, 2)}B.', f'ETF-y na krypto w USA, {kp(dz)}: {zn(sd, 0)}{p(sd, 0)} mln USD w jeden dzień. Bilans z {n} sesji: {zn(s, 2)}{p(s, 2)} mld USD.', dd(dz),
        f'US crypto ETFs: {zn(sd, 0)}${e(sd, 0)}M on {ke(dz)}, {zn(s, 2)}${e(s, 2)}B over {n} sessions.| Big flows can move prices.', f'ETF-y na krypto w USA: {zn(sd, 0)}{p(sd, 0)} mln $ ({kp(dz)}), {zn(s, 2)}{p(s, 2)} mld $ przez {n} sesji.| To może ruszyć cenami.')


@temat('strach', 44, 'krypto')
def strach(plik):
    s = J('strach-hist')
    dz, v = swieze(D(s['asof']), 3), s['fg'][-91:]
    if None in v or not 0 <= v[-1] <= 100:
        raise ValueError('luka w danych')
    od, sr = dz - dt.timedelta(days=90), dz - dt.timedelta(days=45)
    if plik:
        f = lambda q, k=False: f'{q:.0f}'
        dwie(plik, (de(dz), 'Fear or greed in crypto?', 'Mood index over 90 days. 0 means extreme fear, 100 means extreme greed.', g.linia(v, f, (ke(od), ke(sr), ke(dz))), 'Data: Alternative.me'),
             (dp(dz), 'Strach czy chciwość w krypto?', 'Wskaźnik nastroju z 90 dni. 0 to skrajny strach, 100 to skrajna chciwość.', g.linia(v, f, (kp(od), kp(sr), kp(dz))), 'Dane: Alternative.me'))
    return [str(dz)], tekst(f'The crypto mood index is at {v[-1]} out of 100. A month ago: {v[-31]}. The lower the number, the more fear.', f'Wskaźnik nastroju w krypto: {v[-1]} na 100. Miesiąc temu: {v[-31]}. Im niżej, tym więcej strachu.', f'Alternative.me, {dd(dz)}',
        f'Crypto mood: {v[-1]}/100, a month ago {v[-31]}.| Panic selling is a classic way to lose money.', f'Nastroje w krypto: {v[-1]}/100, miesiąc temu {v[-31]}.| Sprzedaż w panice to klasyczny sposób na stratę.')


@temat('btc-gieldy', 68, 'krypto')
def btc_gieldy(plik):
    b = J('gieldy')['btc']
    dz, v, r = swieze(D(b['dzien']), 3), b['suma']['v'], b['razem']
    if len(v) < 60 or v[-1] != r['btc'] or None in v:
        raise ValueError('niezgodne dane')
    od, n, z = D(b['suma']['od']), len(b['w']), r['z30']
    sr = od + dt.timedelta(days=len(v) // 2)
    if plik:
        w = [q / 1000 for q in v]
        dwie(plik, (de(dz), 'Bitcoin held on big exchanges', f'{n} large exchanges together, thousands of BTC.', g.linia(w, lambda q, k=False: f'{e(q, 0)}k' if k else e(q, 0), (ke(od), ke(sr), ke(dz)))),
             (dp(dz), 'Ile bitcoinów leży na giełdach', f'Razem {n} dużych giełd, tysiące BTC.', g.linia(w, lambda q, k=False: f'{p(q, 0)} tys.' if k else p(q, 0), (kp(od), kp(sr), kp(dz)))))
    return [str(dz)], tekst(f'{n} large exchanges hold {e(r["btc"], 0)} BTC. Change in 30 days: {zn(z, 0)}{e(z, 0)}.', f'Na {n} dużych giełdach leży {p(r["btc"], 0)} BTC. Zmiana przez 30 dni: {zn(z, 0)}{p(z, 0)}.', dd(dz),
        f'{e(r["btc"], 0)} BTC sit on {n} big exchanges, {zn(z, 0)}{e(z, 0)} in 30 days.| Coins there are easy to sell fast.', f'{p(r["btc"], 0)} BTC leży na {n} dużych giełdach, {zn(z, 0)}{p(z, 0)} przez 30 dni.| Tam łatwo je szybko sprzedać.')


# --- grafiki z wczesniejszych skryptow ---
def _uruchom(*a):
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, timeout=170, cwd=TU)
    if r.returncode:
        raise ValueError(f'{pathlib.Path(a[0]).name}: {(r.stderr or r.stdout).strip().splitlines()[-1][:160]}')


def _przenies(z, nazwa, plik):
    for k in ('', '-pl'):
        q = z / f'{nazwa}{k}.png'
        if not q.exists():
            raise ValueError(f'nie powstala grafika {q.name}')
        plik.with_name(f'{plik.name}{k}.png').write_bytes(q.read_bytes())


def _rynek(plik, ig, nazwa):
    plik.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        t = pathlib.Path(t)
        (t / 'h').mkdir()
        for n in ('tic', 'etf', 'cofer'):
            (t / f'{n}.json').write_text(json.dumps(J(n)))
        _uruchom('grafiki_rynki.py', t, t, t / 'h', ig)
        _uruchom('wersja_pl.py', t / 'h', t)
        _przenies(t, nazwa, plik)


@temat('rezerwy-walut', 20, 'waluty')
def rezerwy_walut(plik):
    c = J('cofer')
    r, (y, q) = c['rows'], c['asof'].split('-Q')
    u = r['USD']
    if plik:
        _rynek(plik, 'ig1', 'ig1-reserve-currencies')
    return [c['asof'], u['sh']], tekst(f'The dollar makes up {e(u["sh"], 2)}% of the world’s currency reserves, the euro {e(r["EUR"]["sh"], 2)}%. The dollar’s change in a quarter: {zn(u["d1"], 2)}{e(u["d1"], 2)} percentage points.',
        f'Dolar to {p(u["sh"], 2)}% rezerw walutowych świata, a euro {p(r["EUR"]["sh"], 2)}%. Zmiana udziału dolara w kwartał: {zn(u["d1"], 2)}{p(u["d1"], 2)} pkt proc.', f'Q{q} {y}',
        f'The dollar is {e(u["sh"], 1)}% of world currency reserves, the euro {e(r["EUR"]["sh"], 1)}%.| Its swings touch loans everywhere.', f'Dolar to {p(u["sh"], 1)}% rezerw walutowych świata, euro {p(r["EUR"]["sh"], 1)}%.| Jego wahania czuć w kredytach wszędzie.')


@temat('dlug-usa', 20, 'obligacje')
def dlug_usa(plik):
    h = J('tic')['holders']
    a, (y, m) = h['top'][0], map(int, h['asof'].split('-'))
    if a[0] != 'Japan':
        raise ValueError('zmienil sie lider listy')
    if plik:
        _rynek(plik, 'ig2', 'ig2-treasury-holders')
    return [h['asof'], h['total']], tekst(f'Foreign holders own ${e(h["total"], 0)}B of US government debt. Japan is first with ${e(a[1], 0)}B, {zn(a[3], 0)}${e(a[3], 0)}B in a year.',
        f'Zagranica ma {p(h["total"], 0)} mld USD długu rządu USA. Pierwsza jest Japonia: {p(a[1], 0)} mld USD, {zn(a[3], 0)}{p(a[3], 0)} mld USD w rok.', f'{m:02d}.{y}',
        f'Foreigners hold ${e(h["total"], 0)}B of US debt, Japan the most: ${e(a[1], 0)}B.| If they sell, loans can get dearer.', f'Zagranica ma {p(h["total"], 0)} mld USD długu USA, najwięcej Japonia: {p(a[1], 0)} mld.| Gdy sprzedaje, kredyty mogą drożeć.')


@temat('etf-btc', 68, 'krypto')
def etf_btc(plik):
    b = J('etf')['assets']['btc']
    dz, n = swieze(D(b['asof']), 5), b['m_n']
    s, ile = b['m'] / 1000, sum(v > 0 for _, v in b['day'][-n:])
    if plik:
        _rynek(plik, 'ig3', 'ig3-bitcoin-etf-flows')
    return [str(dz)], tekst(f'US bitcoin ETFs over {n} sessions: {zn(s)}${e(s)}B. Money came in on {ile} of {n} days.', f'ETF-y na bitcoina w USA, bilans z {n} sesji: {zn(s)}{p(s)} mld USD. Pieniądze napłynęły w {ile} z {n} dni.', dd(dz),
        f'US bitcoin ETFs: {zn(s)}${e(s)}B in {n} sessions. Money came in on {ile} days.| Inflows mean these funds buy bitcoin.', f'ETF-y na bitcoina w USA: {zn(s)}{p(s)} mld $ w {n} sesji, napływ w {ile} dni.| Napływ oznacza zakupy bitcoina.')


def _krypto(plik, k, nazwa):
    """Grafika z wykresow strony. Zwraca liczby z tej grafiki."""
    plik.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        t = pathlib.Path(t)
        (t / 'h').mkdir()
        _uruchom('pobierz_at.py', t)
        _uruchom('wykres_krypto.py', t / 'at.json', t, t / 'h', k)
        x = json.loads((t / 'krypto.json').read_text())
        if k not in x:
            raise ValueError('nie ma teraz takiego ukladu na wykresie')
        _uruchom('wersja_pl.py', t / 'h', t)
        _przenies(t, nazwa, plik)
    return x[k], dt.datetime.fromtimestamp(x['czas'], dt.timezone.utc)


# te grafiki powstaja razem z liczbami, wiec bez pliku nie znamy jeszcze odcisku
@temat('btc-strefy', 44, 'krypto')
def btc_strefy(plik):
    if not plik:
        return None, None
    x, cz = _krypto(plik, 'k2', 'k2-bitcoin-zones')
    c, w = x['c'], [q['p'] for q in sorted(x['z'], key=lambda q: abs(q['p'] - x['c']))[:3]]
    a, b = ', '.join(f'${e(q, 0)}' for q in w), ', '.join(p(q, 0) for q in w)
    return [round(q, -2) for q in w], tekst(f'Bitcoin is at ${e(c, 0)}. The nearest zones where several chart tools agree: {a}.', f'Bitcoin kosztuje {p(c, 0)} USD. Najbliższe strefy, na które wskazuje kilka narzędzi naraz: {b} USD.', f'Binance Vision, CC BY-NC-SA 4.0, {cz:%d.%m.%Y, %H:%M} UTC',
        f'Bitcoin: ${e(c, 0)}. Several chart tools point to {a}.| A description, not a forecast.', f'Bitcoin: {p(c, 0)} $. Kilka narzędzi wskazuje: {b} $.| To opis, nie prognoza.')


@temat('btc-likwidacje', 44, 'krypto')
def btc_likwidacje(plik):
    if not plik:
        return None, None
    x, cz = _krypto(plik, 'k3', 'k3-bitcoin-liquidations')
    M = lambda v: v / 1e6
    if M(x['al']) < 1 or M(x['sh']) < 1:
        raise ValueError('za malo pozycji')
    A, B, K = x['nl'][0] // 1000, x['ns'][0] // 1000, x['kr'] // 1000
    return [round(M(x['al']), -1), round(M(x['sh']), -1), A, B], tekst(
        f'Big bitcoin traders on one exchange, Hyperliquid. The largest group of bets on a rise would be wiped out at ${A:.0f}–{A+K:.0f}k, of bets on a fall at ${B:.0f}–{B+K:.0f}k.',
        f'Duzi gracze na bitcoinie, jedna giełda: Hyperliquid. Najwięcej pozycji na wzrost przepadłoby przy {A:.0f}–{A+K:.0f} tys. USD, a na spadek przy {B:.0f}–{B+K:.0f} tys. USD.', f'Hyperliquid, {cz:%d.%m.%Y, %H:%M} UTC',
        f'Bitcoin on Hyperliquid: big bets on a rise are hit hardest at ${A:.0f}–{A+K:.0f}k, on a fall at ${B:.0f}–{B+K:.0f}k.', f'Bitcoin na Hyperliquid: gra na wzrost przepada najmocniej przy {A:.0f}–{A+K:.0f} tys. $, na spadek przy {B:.0f}–{B+K:.0f} tys. $.')


@temat('btc-zakres', 336, 'krypto')
def btc_zakres(plik):
    if not plik:
        return None, None
    x, cz = _krypto(plik, 'k1', 'k1-bitcoin-range')
    d = dt.datetime.fromtimestamp(x['dzien'] / 1000, dt.timezone.utc).date()
    if TERAZ.date() - d > dt.timedelta(days=45):
        raise ValueError('to wydarzenie jest juz stare')
    return [str(d), x['up']], tekst(f'Bitcoin closed {"above" if x["up"] else "below"} its 2026 range on {ke(d)}, at ${e(x["zamk"], 0)}. Now it is at ${e(x["c"], 0)}.',
        f'{kp(d)} bitcoin zamknął dzień {"powyżej" if x["up"] else "poniżej"} zakresu z 2026 roku, na poziomie {p(x["zamk"], 0)} USD. Teraz kosztuje {p(x["c"], 0)} USD.', f'Binance Vision, CC BY-NC-SA 4.0, {cz:%d.%m.%Y, %H:%M} UTC',
        f'Bitcoin left its 2026 range on {ke(d)}, at ${e(x["zamk"], 0)}. Now: ${e(x["c"], 0)}.| A chart shows the past, not the future.', f'Bitcoin wyszedł z zakresu {kp(d)} przy {p(x["zamk"], 0)} $. Teraz: {p(x["c"], 0)} $.| Wykres opisuje przeszłość.')


# --- kalendarz ---
WYD = {'fomc_min': ('us', 'Fed meeting minutes', 'Protokół z posiedzenia Fed'), 'fomc': ('us', 'Fed rate decision', 'Decyzja Fed o stopach'), 'us_praca': ('us', 'US jobs report', 'Zatrudnienie w USA'), 'us_cpi': ('us', 'US inflation', 'Inflacja w USA'),
       'us_pkb': ('us', 'US economic growth (GDP)', 'Wzrost gospodarki USA (PKB)'), 'eu_cpi_flash': ('eu', 'Euro area inflation', 'Inflacja w strefie euro'), 'eu_pkb_flash': ('eu', 'Euro area growth (GDP)', 'Wzrost w strefie euro (PKB)'),
       'pl_stopy': ('pl', 'Poland: rate decision', 'Polska: decyzja o stopach'), 'jp_stopy': ('jp', 'Japan: rate decision', 'Japonia: decyzja o stopach'), 'uk_stopy': ('gb', 'UK: rate decision', 'Wielka Brytania: decyzja o stopach'), 'eu_stopy': ('eu', 'ECB rate decision', 'Decyzja EBC o stopach')}


@temat('kalendarz', 140, 'kalendarz')
def kalendarz(plik):
    pl_czas = zoneinfo.ZoneInfo('Europe/Warsaw')
    z = {(dt.datetime.fromisoformat(x['t'].replace('Z', '+00:00')), x['k']) for n in ('kalendarz', 'kalendarz2') for gr in J(n)['e'].values() for x in gr if x['k'] in WYD}
    z = [(t.astimezone(pl_czas), k) for t, k in sorted(z) if TERAZ < t < TERAZ + dt.timedelta(days=32)][:9]
    if len(z) < 3:
        raise ValueError('za malo terminow')
    dz = TERAZ.astimezone(pl_czas).date()
    if plik:
        dwie(plik, (de(dz), 'Dates that can move markets', 'Polish time. Hours may still change.', g.lista([(f'{t:%d.%m, %H:%M}', WYD[k][0], WYD[k][1]) for t, k in z])),
             (dp(dz), 'Daty, które mogą ruszyć rynkiem', 'Czas polski. Godziny mogą się jeszcze zmienić.', g.lista([(f'{t:%d.%m, %H:%M}', WYD[k][0], WYD[k][2]) for t, k in z])))
    t, k = z[0]
    return [[str(t), k] for t, k in z], tekst(f'Next: {WYD[k][1]}, {ke(t)} at {t:%H:%M} Polish time.', f'Najbliżej: {WYD[k][2][0].lower() + WYD[k][2][1:] if WYD[k][2].split()[0] not in ("Polska:", "Japonia:", "Wielka") else WYD[k][2]}, {kp(t)} o {t:%H:%M}.', dd(dz),
        f'Next date for your calendar: {WYD[k][1]}, {ke(t)}, {t:%H:%M} Polish time.| Prices can jump then.', f'Najbliższa ważna data: {WYD[k][2][0].lower() + WYD[k][2][1:] if WYD[k][2].split()[0] not in ("Polska:", "Japonia:", "Wielka") else WYD[k][2]}, {kp(t)}, {t:%H:%M}.| Ceny mogą wtedy skoczyć.')


# --- portale polecaja sie nawzajem ---
@temat('kanaly', 330, 'kanaly')
def kanaly(plik):
    en, pl = (('Instagram', 'One chart a day, explained simply'), ('X', 'Short facts, a few times a day'), ('Telegram', 'Everything first, plus world news')), (('Instagram', 'Jeden wykres dziennie, prosto wyjaśniony'), ('X', 'Krótkie fakty, kilka razy dziennie'), ('Telegram', 'Wszystko najwcześniej i wiadomości ze świata'))
    dz = TERAZ.astimezone(zoneinfo.ZoneInfo('Europe/Warsaw')).date()
    r = lambda w: ''.join(f'<div style="border:2px solid #2c2c2e;border-radius:26px;padding:26px 34px"><div style="font-size:42px;font-weight:700">{g.esc(a)} <span style="color:#0A84FF">@capitalflowia</span></div><div style="font-size:32px;color:#c7c7cc;margin-top:8px">{g.esc(b)}</div></div>' for a, b in w)
    if plik:
        dwie(plik, (de(dz), 'Where money goes, in pictures', 'Follow the channel you like best. The name is the same everywhere.', r(en)),
             (dp(dz), 'Dokąd płyną pieniądze, w obrazkach', 'Obserwuj tam, gdzie Ci wygodnie. Nazwa jest wszędzie ta sama.', r(pl)))
    return [str(dz)], tekst('CapitalFlowAI shows where the world’s money goes. Find us on Instagram, X and Telegram.', 'CapitalFlowAI pokazuje, dokąd płyną pieniądze na świecie. Jesteśmy na Instagramie, X i Telegramie.', dd(dz),
        'Where does the world’s money go? See it in pictures.| Also on Instagram and Telegram: @capitalflowia', 'Dokąd płyną pieniądze? Zobacz w obrazkach.| Też na Instagramie i Telegramie: @capitalflowia')


if __name__ == '__main__':
    cel = pathlib.Path(sys.argv[1]).resolve()
    zle = 0
    for n in sys.argv[2:] or TEMATY:
        t0 = time.time()
        try:
            _, x = TEMATY[n]['f'](cel / n)
            w = {k: f(n, x) for k, f in uklad.PORTALE.items()}
            (cel / f'{n}.txt').write_text('\n\n'.join(f'=== {k} ===\n{v}' for k, v in w.items()) + '\n', encoding='utf8')
            print(f'OK {n}: X {uklad.waga_x(w["x"])} z 280, {time.time()-t0:.0f} s', flush=True)
        except Exception as x:
            zle += 1
            print(f'BLAD {n}: {type(x).__name__} {x}', flush=True)
    sys.exit(1 if zle else 0)

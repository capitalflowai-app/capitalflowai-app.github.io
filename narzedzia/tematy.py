#!/usr/bin/env python3
"""Tematy postow z danych zywej strony: dwie grafiki (EN, PL) i krotkie teksty. Uzywa go social.py, a uklad tekstu na kazdy portal robi uklad.py.

Uzycie do podgladu: tematy.py <folder wyjsciowy> [temat ...]
Kazdy temat zwraca: odcisk danych (nowy odcisk = nowy post), teksty i grafiki. Brak lub stare dane = blad i nie ma posta.
"""
import datetime as dt, json, pathlib, re, subprocess, sys, tempfile, time, zoneinfo

import grafiki_telegram as g
import formacje, sens, uklad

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


@temat('btc-wykres', 44, 'krypto')
def btc_wykres(plik):
    return formacje.temat('BTC', plik)


@temat('eth-wykres', 44, 'krypto')
def eth_wykres(plik):
    return formacje.temat('ETH', plik)


@temat('sol-wykres', 68, 'krypto')
def sol_wykres(plik):
    return formacje.temat('SOL', plik)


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


# --- surowce i wielkie fundusze ---
def _wykres(plik, d, dz, ten, tpl, sen, spl, fen, fpl, zr=''):
    """Linia z danych [[data, wartosc]]."""
    a, b, v = D(d[0][0]), D(d[len(d) // 2][0]), [q[1] for q in d]
    rok = a.year != dz.year and (dz - a).days > 300
    x, y = (lambda q: f'{ME[q.month-1]} {q.year}' if rok else ke(q)), (lambda q: f'{MP[q.month-1]} {q.year}' if rok else kp(q))
    dwie(plik, (de(dz), ten, sen, g.linia(v, fen, (x(a), x(b), ke(dz))), zr and 'Data: ' + zr), (dp(dz), tpl, spl, g.linia(v, fpl, (y(a), y(b), kp(dz))), zr and 'Dane: ' + zr))


def _dawniej(d, dz, dni):
    """Wartosc sprzed podanej liczby dni (ostatnia znana tego dnia)."""
    w = [v for q, v in d if D(q) <= dz - dt.timedelta(days=dni)]
    if not w or None in (w[-1], d[-1][1]):
        raise ValueError('za krotka historia')
    return w[-1]


@temat('ropa', 44, 'surowce')
def ropa(plik):
    s = J('energia')['s']
    d, w = s['brent']['d'], s['wti']['d']
    dz = swieze(D(d[-1][0]), 10)
    n, r = d[-1][1], _dawniej(d, dz, 30)
    z = (n / r - 1) * 100
    if plik:
        _wykres(plik, d, dz, 'What a barrel of oil costs', 'Ile kosztuje baryłka ropy', 'Brent crude, the price most of the world looks at, US dollars.', 'Ropa Brent, na którą patrzy większość świata, w dolarach.',
                lambda q, k=False: f'${q:.2f}' if k else f'{q:.0f}', lambda q, k=False: f'{p(q, 2)} USD' if k else p(q, 0), 'EIA')
    return [d[-1]], tekst(f'Brent oil costs ${n:.2f} a barrel, {zn(z)}{e(z)}% in a month. US oil (WTI): ${w[-1][1]:.2f}.', f'Ropa Brent kosztuje {p(n, 2)} USD za baryłkę, {zn(z)}{p(z)}% przez miesiąc. Ropa z USA (WTI): {p(w[-1][1], 2)} USD.', f'EIA, {dd(dz)}',
        f'Brent oil: ${n:.2f} a barrel, {zn(z)}{e(z)}% in a month.| Dearer oil means dearer fuel and transport.', f'Ropa Brent: {p(n, 2)} $ za baryłkę, {zn(z)}{p(z)}% w miesiąc.| Droższa ropa to droższe paliwo i transport.')


def _zaklady(plik, w, dz, ten, tpl, xen, xpl, ken, kpl):
    """w: [(flaga, en, pl, pozycja netto jako % wszystkich otwartych kontraktow)]"""
    w.sort(key=lambda q: -q[3])
    a, z = w[0], w[-1]
    if len(w) < 4 or any(abs(q[3]) > 90 for q in w):
        raise ValueError('niepelne albo dziwne dane')
    if plik:
        dwie(plik, (de(dz), ten, 'Bets on a rise minus bets on a fall, as % of all open contracts. Below zero: more bets on a fall.', g.slupki([(q[0], q[1], q[3], f'{zn(q[3])}{e(q[3])}%') for q in w]), 'Data: CFTC'),
             (dp(dz), tpl, 'Zakłady na wzrost minus zakłady na spadek, jako % wszystkich kontraktów. Poniżej zera: więcej gra na spadek.', g.slupki([(q[0], q[2], q[3], f'{zn(q[3])}{p(q[3])}%') for q in w]), 'Dane: CFTC'))
    return [str(dz)], tekst(f'{xen} Highest: {a[1]}, {zn(a[3])}{e(a[3])}% of open contracts. Lowest: {z[1]}, {zn(z[3])}{e(z[3])}%.', f'{xpl} Najwyżej: {a[2]}, {zn(a[3])}{p(a[3])}% otwartych kontraktów. Najniżej: {z[2]}, {zn(z[3])}{p(z[3])}%.', f'CFTC, {dd(dz)}',
        f'{ken} Highest: {a[1]} {zn(a[3])}{e(a[3])}%, lowest: {z[1]} {zn(z[3])}{e(z[3])}%.', f'{kpl} Najwyżej: {a[2]} {zn(a[3])}{p(a[3])}%, najniżej: {z[2]} {zn(z[3])}{p(z[3])}%.')


@temat('zaklady-surowce', 68, 'surowce')
def zaklady_surowce(plik):
    s = J('surowce')
    dz, m = swieze(D(s['asof']), 12), s['markets']
    N = {'gold': ('Gold', 'Złoto'), 'silver': ('Silver', 'Srebro'), 'copper': ('Copper', 'Miedź'), 'wti': ('US oil', 'Ropa z USA')}
    return _zaklady(plik, [(None, *N[k], m[k]['groups']['mm']['net'] / m[k]['oi'] * 100) for k in N if m[k]['asof'] == s['asof']], dz, 'What big funds bet on: metals and oil', 'Na co stawiają duże fundusze: metale i ropa',
                    'Net bets of big funds on metals and oil.', 'Zakłady dużych funduszy: metale i ropa.', 'Net bets of big funds.', 'Zakłady dużych funduszy.')


@temat('zaklady-waluty', 68, 'waluty')
def zaklady_waluty(plik):
    s = J('cftc')
    dz, m = swieze(D(s['asof']), 12), s['markets']
    N = {'eur': ('eu', 'Euro', 'Euro'), 'jpy': ('jp', 'Japanese yen', 'Jen japoński'), 'gbp': ('gb', 'British pound', 'Funt brytyjski'), 'chf': ('ch', 'Swiss franc', 'Frank szwajcarski'), 'cad': ('ca', 'Canadian dollar', 'Dolar kanadyjski'),
         'aud': ('au', 'Australian dollar', 'Dolar australijski'), 'mxn': ('mx', 'Mexican peso', 'Peso meksykańskie'), 'brl': ('br', 'Brazilian real', 'Real brazylijski')}
    return _zaklady(plik, [(*N[k], m[k]['groups']['lev_funds']['net'] / m[k]['oi'] * 100) for k in N if m[k]['asof'] == s['asof']], dz, 'Which currencies hedge funds bet on', 'Na jakie waluty stawiają fundusze hedgingowe',
                    'Net bets of hedge funds against the dollar.', 'Zakłady funduszy hedgingowych wobec dolara.', 'Hedge funds’ net bets.', 'Zakłady funduszy.')


@temat('indeks-dolara', 68, 'waluty')
def indeks_dolara(plik):
    d = J('fred')['series']['DTWEXBGS']['d']
    dz = swieze(D(d[-1][0]), 13)
    n, r = d[-1][1], _dawniej(d, dz, 60)
    z = (n / r - 1) * 100
    if plik:
        _wykres(plik, d, dz, 'How strong is the dollar?', 'Jak silny jest dolar?', 'The Fed’s index against the currencies of 26 trading partners. Higher means a stronger dollar.', 'Indeks Fed wobec walut 26 partnerów handlowych USA. Wyżej znaczy: silniejszy dolar.',
                lambda q, k=False: f'{q:.1f}' if k else f'{q:.0f}', lambda q, k=False: p(q) if k else p(q, 0), 'Federal Reserve')
    return [d[-1]], tekst(f'The dollar has {"gained" if z > 0 else "lost"} {e(z)}% against a basket of 26 currencies in 60 days. The index stands at {n:.1f}.', f'Przez 60 dni dolar {"zyskał" if z > 0 else "stracił"} {p(z)}% wobec koszyka 26 walut. Indeks: {p(n)}.', f'Federal Reserve, {dd(dz)}',
        f'The dollar {"gained" if z > 0 else "lost"} {e(z)}% against 26 currencies in 60 days.| It moves prices of imports and fuel.', f'Dolar {"zyskał" if z > 0 else "stracił"} {p(z)}% wobec 26 walut przez 60 dni.| To zmienia ceny importu i paliwa.')


@temat('fed-bilans', 68, 'obligacje')
def fed_bilans(plik):
    d = [[a, b / 1e6] for a, b in J('fred')['series']['WALCL']['d']]
    dz = swieze(D(d[-1][0]), 17)
    n, z = d[-1][1], (d[-1][1] - _dawniej(d, dz, 364)) * 1000
    if plik:
        _wykres(plik, d, dz, 'How much the US central bank owns', 'Ile aktywów ma bank centralny USA', 'Fed assets, mostly US government debt, trillions of dollars.', 'Aktywa Fed, głównie dług rządu USA, biliony dolarów.',
                lambda q, k=False: f'${q:.2f}T' if k else f'{q:.2f}', lambda q, k=False: f'{p(q, 2)} bln USD' if k else p(q, 2), 'Federal Reserve')
    return [d[-1][0]], tekst(f'The Fed, the US central bank, owns assets worth ${n:.2f} trillion. In a year: {zn(z, 0)}${e(z, 0)}B.', f'Fed, bank centralny USA, ma aktywa warte {p(n, 2)} bln USD. Przez rok: {zn(z, 0)}{p(z, 0)} mld USD.', f'Federal Reserve, {dd(dz)}',
        f'The Fed owns ${n:.2f} trillion of assets, {zn(z, 0)}${e(z, 0)}B in a year.| When it buys, markets get more money.', f'Fed ma aktywa za {p(n, 2)} bln $, {zn(z, 0)}{p(z, 0)} mld $ w rok.| Gdy kupuje, na rynki trafia więcej pieniędzy.')


# --- krypto: stablecoiny i firmy ---
@temat('stable', 44, 'krypto')
def stable(plik):
    s = J('stable-emitenci')
    d = [[a, b / 1e9] for a, b in s['hist']['tot']]
    dz = swieze(D(d[-1][0]), 3)
    n, z, r = d[-1][1], d[-1][1] - _dawniej(d, dz, 30), s['emit']['rows']
    u = sum(q[2] for q in r if q[0] in ('USDT', 'USDC')) / s['emit']['total'] * 100
    if not 50 < u < 100:
        raise ValueError('dziwny udzial')
    if plik:
        _wykres(plik, d, dz, 'Digital dollars: how many are there?', 'Cyfrowe dolary: ile ich jest?', 'Stablecoins, coins meant to keep a fixed price, usually $1. Total value, $ billion.', 'Stablecoiny, czyli monety o stałej cenie, zwykle 1 dolar. Łączna wartość, mld USD.',
                lambda q, k=False: f'${q:.1f}B' if k else f'{q:.0f}', lambda q, k=False: f'{p(q)} mld USD' if k else p(q, 0), 'DefiLlama')
    return [d[-1][0]], tekst(f'Stablecoins are worth ${n:.1f}B in total, {zn(z)}${e(z)}B in 30 days. USDT and USDC make up {u:.0f}% of them.', f'Stablecoiny są warte razem {p(n)} mld USD, {zn(z)}{p(z)} mld przez 30 dni. USDT i USDC to {u:.0f}% tej kwoty.', f'DefiLlama, {dd(dz)}',
        f'Stablecoins: ${n:.1f}B in total, {zn(z)}${e(z)}B in 30 days.| It is cash waiting inside crypto.', f'Stablecoiny: razem {p(n)} mld $, {zn(z)}{p(z)} mld przez 30 dni.| To gotówka czekająca w krypto.')


@temat('firmy-btc', 68, 'krypto')
def firmy_btc(plik):
    b = J('krypto-firmy')['btc']
    dz, w = swieze(D(b['dzien']), 4), [(None, *[q[0] if len(q[0]) <= 19 else ' '.join(q[0].split()[:2])[:19]] * 2, q[3]) for q in b['top'][:8]]
    a = w[0]
    u = a[3] / b['total'] * 100
    if len(w) < 6 or not 0 < u < 100:
        raise ValueError('niepelne dane')
    if plik:
        dwie(plik, (de(dz), 'Which companies hold the most bitcoin?', 'Listed companies, number of BTC they report.', g.slupki([(None, q[1], q[3], e(q[3], 0)) for q in w], g.BL), 'Data: CoinGecko'),
             (dp(dz), 'Które firmy mają najwięcej bitcoinów?', 'Spółki z giełdy, liczba BTC, którą same podają.', g.slupki([(None, q[1], q[3], p(q[3], 0)) for q in w], g.BL), 'Dane: CoinGecko'))
    return [round(b['total'], -3), b['n']], tekst(f'{b["n"]} listed companies hold {e(b["total"], 0)} BTC. {a[1]} alone has {e(a[3], 0)}, which is {u:.0f}% of that.', f'{b["n"]} spółek z giełdy ma {p(b["total"], 0)} BTC. Sama firma {a[1]} ma {p(a[3], 0)}, czyli {u:.0f}% tej liczby.', f'CoinGecko, {dd(dz)}',
        f'{b["n"]} listed companies hold {e(b["total"], 0)} BTC. {a[1]} alone: {u:.0f}% of it.| Such stocks often move with bitcoin.', f'{b["n"]} spółek ma {p(b["total"], 0)} BTC. Sama {a[1]}: {u:.0f}% tego.| Takie akcje często chodzą za bitcoinem.')


# --- pieniadze w domu ---
DOM = [('XM', 'eu', 'Euro area', 'Strefa euro'), ('PL', 'pl', 'Poland', 'Polska'), ('DE', 'de', 'Germany', 'Niemcy'), ('FR', 'fr', 'France', 'Francja'), ('ES', 'es', 'Spain', 'Hiszpania'), ('IT', 'it', 'Italy', 'Włochy'),
       ('NL', 'nl', 'Netherlands', 'Holandia'), ('CZ', 'cz', 'Czechia', 'Czechy'), ('HU', 'hu', 'Hungary', 'Węgry'), ('RO', 'ro', 'Romania', 'Rumunia'), ('SE', 'se', 'Sweden', 'Szwecja')]


def _mies(t, dni):
    """'2026-10' -> (rok, miesiac), z kontrola, czy nie za stary."""
    r, m = map(int, t.split('-'))
    swieze(dt.date(r, m, 28), dni)
    return r, m


def _domowe(dni=80):
    k = J('kredyty-lokaty')['k']
    r, m = _mies(k['XM'][0], dni)
    w = [(f, en, pl, k[c]) for c, f, en, pl in DOM if c in k and k[c][0] == k['XM'][0] and None not in k[c][1:6]]
    if len(w) < 7 or w[1][0] != 'pl':
        raise ValueError('za malo krajow')
    return w, r, m


@temat('kredyty', 140, 'stopy')
def kredyty(plik):
    w, r, m = _domowe()
    eu, po = w[0][3], w[1][3]
    s = sorted(w, key=lambda q: -q[3][1])
    if plik:
        dwie(plik, (f'{MEP[m-1]} {r}', 'What a new home loan costs', 'Average yearly rate on new home loans in local currency.', g.slupki([(q[0], q[1], q[3][1], f'{q[3][1]:.2f}%') for q in s], g.BL), 'Data: European Central Bank'),
             (f'{MPP[m-1]} {r}', 'Ile kosztuje nowy kredyt na dom', 'Średnie oprocentowanie nowych kredytów na dom w skali roku, w walucie kraju.', g.slupki([(q[0], q[2], q[3][1], f'{p(q[3][1], 2)}%') for q in s], g.BL), 'Dane: Europejski Bank Centralny'))
    return [r, m, po[1]], tekst(f'A new home loan costs on average {po[1]:.2f}% a year in Poland and {eu[1]:.2f}% in the euro area. A year earlier: {po[2]:.2f}% and {eu[2]:.2f}%.',
        f'Nowy kredyt na dom kosztuje średnio {p(po[1], 2)}% rocznie w Polsce i {p(eu[1], 2)}% w strefie euro. Rok wcześniej: {p(po[2], 2)}% i {p(eu[2], 2)}%.', f'EBC, {m:02d}.{r}',
        f'New home loans: Poland {po[1]:.2f}%, euro area {eu[1]:.2f}% a year.| Over 25 years even 1 point changes a lot.', f'Nowe kredyty na dom: Polska {p(po[1], 2)}%, strefa euro {p(eu[1], 2)}%.| Przez 25 lat nawet 1 punkt zmienia wiele.')


@temat('lokaty', 140, 'stopy')
def lokaty(plik):
    w, r, m = _domowe()
    s = sorted(((q[0], q[1], q[2], q[3][3] - q[3][5], q[3]) for q in w), key=lambda q: -q[3])
    po = next(q for q in s if q[0] == 'pl')
    ile = sum(q[3] < 0 for q in s)
    if plik:
        dwie(plik, (f'{MEP[m-1]} {r}', 'What is left of a deposit after inflation', 'Average rate on new deposits up to a year, minus inflation, percentage points, before tax.', g.slupki([(q[0], q[1], q[3], f'{zn(q[3])}{e(q[3])}') for q in s]), 'Data: European Central Bank, Eurostat'),
             (f'{MPP[m-1]} {r}', 'Co zostaje z lokaty po inflacji', 'Średnie oprocentowanie nowych lokat do roku minus inflacja, w punktach procentowych, przed podatkiem.', g.slupki([(q[0], q[2], q[3], f'{zn(q[3])}{p(q[3])}') for q in s]), 'Dane: Europejski Bank Centralny, Eurostat'))
    return [r, m, round(po[3], 2)], tekst(f'New deposits in Poland pay {po[4][3]:.2f}% a year on average, while prices rise {e(po[4][5])}%. Deposits lose to inflation in {ile} of {len(s)} places shown.',
        f'Nowe lokaty w Polsce dają średnio {p(po[4][3], 2)}% rocznie, a ceny rosną o {p(po[4][5])}%. Lokaty przegrywają z inflacją w {ile} z {len(s)} pokazanych miejsc.', f'EBC, Eurostat, {m:02d}.{r}',
        f'Deposits in Poland pay {po[4][3]:.2f}%, prices rise {e(po[4][5])}%.| What counts is what stays after inflation.', f'Lokaty w Polsce dają {p(po[4][3], 2)}%, a ceny rosną o {p(po[4][5])}%.| Liczy się to, co zostaje po inflacji.')


GOSP = [('US', 'us', 'United States', 'USA'), ('XM', 'eu', 'Euro area', 'Strefa euro'), ('PL', 'pl', 'Poland', 'Polska'), ('DE', 'de', 'Germany', 'Niemcy'), ('GB', 'gb', 'United Kingdom', 'Wielka Brytania'), ('FR', 'fr', 'France', 'Francja'),
        ('ES', 'es', 'Spain', 'Hiszpania'), ('IT', 'it', 'Italy', 'Włochy'), ('JP', 'jp', 'Japan', 'Japonia'), ('CA', 'ca', 'Canada', 'Kanada')]


def _kw(t):
    """'2026-Q3' -> (numer do porownan, 'Q3 2026', '3. kwartal 2026')"""
    r, q = int(t[:4]), int(t[-1])
    return r * 4 + q, f'Q{q} {r}', f'{q}. kwartał {r}'


def _kw_swiezy(t, dni):
    r, q = int(t[:4]), int(t[-1])
    return swieze(dt.date(r, q * 3, 28), dni)


@temat('mieszkania', 140, 'gospodarka')
def mieszkania(plik):
    k = J('mieszkania')['k']
    w = [(f, en, pl, k[c]['n'], k[c]['q']) for c, f, en, pl in GOSP + [('AU', 'au', 'Australia', 'Australia')] if c in k]
    q0, q1 = min(q[4] for q in w), max(q[4] for q in w)
    _kw_swiezy(q0, 215)
    if len(w) < 9 or _kw(q1)[0] - _kw(q0)[0] > 1:
        raise ValueError('kraje z roznych okresow')
    w.sort(key=lambda q: -q[3])
    a, z, po = w[0], w[-1], next(q for q in w if q[0] == 'pl')
    okr = (_kw(q1)[1], _kw(q1)[2]) if q0 == q1 else (f'{_kw(q0)[1][:2]} or {_kw(q1)[1]}', f'{q0[-1]}. lub {_kw(q1)[2]}')
    if plik:
        dwie(plik, (_kw(q1)[1], 'Home prices in a year', f'Change compared with a year earlier, {okr[0]}, latest data for each country.', g.slupki([(q[0], q[1], q[3], f'{zn(q[3])}{e(q[3])}%') for q in w]), 'Data: OECD, CC BY 4.0'),
             (_kw(q1)[1], 'Ceny mieszkań przez rok', f'Zmiana w porównaniu z rokiem wcześniej, {okr[1]}, najnowsze dane każdego kraju.', g.slupki([(q[0], q[2], q[3], f'{zn(q[3])}{p(q[3])}%') for q in w]), 'Dane: OECD, CC BY 4.0'))
    return [[q[0], q[3]] for q in w], tekst(f'Home prices in a year. Fastest: {a[1]}, {zn(a[3])}{e(a[3])}%. Slowest: {z[1]}, {zn(z[3])}{e(z[3])}%. Poland: {zn(po[3])}{e(po[3])}%.',
        f'Ceny mieszkań przez rok. Najszybciej: {a[2]}, {zn(a[3])}{p(a[3])}%. Najwolniej: {z[2]}, {zn(z[3])}{p(z[3])}%. Polska: {zn(po[3])}{p(po[3])}%.', f'OECD, CC BY 4.0, {_kw(q1)[1]}',
        f'Home prices in a year: {a[1]} {zn(a[3])}{e(a[3])}%, {z[1]} {zn(z[3])}{e(z[3])}%.| They do not always rise.', f'Ceny mieszkań w rok: {a[2]} {zn(a[3])}{p(a[3])}%, {z[2]} {zn(z[3])}{p(z[3])}%.| Nie zawsze rosną.')


@temat('bezrobocie', 140, 'gospodarka')
def bezrobocie(plik):
    b = J('gospodarki')['bezr']
    os_ = max(b[c][-1][0] for c, *_ in GOSP if c in b)
    r, m = _mies(os_, 75)
    n = lambda t: int(t[:4]) * 12 + int(t[5:7])
    w = sorted(((f, en, pl, b[c][-1][1]) for c, f, en, pl in GOSP if c in b and n(os_) - n(b[c][-1][0]) <= 3), key=lambda q: q[3])
    q = {x[0]: x[3] for x in w}
    if len(w) < 8 or 'pl' not in q or 'us' not in q:
        raise ValueError('za malo krajow')
    if plik:
        dwie(plik, (f'{MEP[m-1]} {r}', 'How many people look for work', 'Unemployment rate, latest month available for each country.', g.slupki([(x[0], x[1], x[3], f'{e(x[3])}%') for x in w], g.BL), 'Data: OECD, Eurostat'),
             (f'{MPP[m-1]} {r}', 'Ile osób szuka pracy', 'Stopa bezrobocia, ostatni dostępny miesiąc w każdym kraju.', g.slupki([(x[0], x[2], x[3], f'{p(x[3])}%') for x in w], g.BL), 'Dane: OECD, Eurostat'))
    a, z = w[0], w[-1]
    return [[x[0], round(x[3], 1)] for x in w], tekst(f'Unemployment: US {e(q["us"])}%, Poland {e(q["pl"])}%. Lowest here: {a[1]}, {e(a[3])}%. Highest: {z[1]}, {e(z[3])}%.', f'Bezrobocie: USA {p(q["us"])}%, Polska {p(q["pl"])}%. Najniższe z pokazanych: {a[2]}, {p(a[3])}%. Najwyższe: {z[2]}, {p(z[3])}%.', f'OECD, Eurostat, {m:02d}.{r}',
        f'Unemployment: US {e(q["us"])}%, Poland {e(q["pl"])}%, {z[1]} {e(z[3])}%.| When it is low, wages usually rise faster.', f'Bezrobocie: USA {p(q["us"])}%, Polska {p(q["pl"])}%, {z[2]} {p(z[3])}%.| Gdy jest niskie, płace zwykle rosną szybciej.')


@temat('pkb', 140, 'gospodarka')
def pkb(plik):
    b = J('gospodarki')['pkb']
    os_ = max(b[c]['y'][-1][0] for c, *_ in GOSP if c in b)
    _kw_swiezy(os_, 130)
    w = sorted(((f, en, pl, b[c]['y'][-1][1]) for c, f, en, pl in GOSP + [('CN', 'cn', 'China', 'Chiny')] if c in b and b[c]['y'][-1][0] == os_), key=lambda q: -q[3])
    q = {x[0]: x[3] for x in w}
    if len(w) < 8 or 'pl' not in q or 'us' not in q:
        raise ValueError('za malo krajow')
    if plik:
        dwie(plik, (_kw(os_)[1], 'How fast economies grow', 'GDP, the value of everything a country makes, compared with a year earlier.', g.slupki([(x[0], x[1], x[3], f'{zn(x[3])}{e(x[3])}%') for x in w]), 'Data: OECD, Eurostat'),
             (_kw(os_)[1], 'Jak szybko rosną gospodarki', 'PKB, czyli wartość wszystkiego, co kraj wytwarza, w porównaniu z rokiem wcześniej.', g.slupki([(x[0], x[2], x[3], f'{zn(x[3])}{p(x[3])}%') for x in w]), 'Dane: OECD, Eurostat'))
    a, z = w[0], w[-1]
    return [os_, len(w)], tekst(f'Economies in a year. Fastest here: {a[1]}, {zn(a[3])}{e(a[3])}%. Slowest: {z[1]}, {zn(z[3])}{e(z[3])}%. US {zn(q["us"])}{e(q["us"])}%, Poland {zn(q["pl"])}{e(q["pl"])}%.',
        f'Gospodarki przez rok. Najszybciej: {a[2]}, {zn(a[3])}{p(a[3])}%. Najwolniej: {z[2]}, {zn(z[3])}{p(z[3])}%. USA {zn(q["us"])}{p(q["us"])}%, Polska {zn(q["pl"])}{p(q["pl"])}%.', f'OECD, Eurostat, {_kw(os_)[1]}',
        f'Growth in a year: US {zn(q["us"])}{e(q["us"])}%, Poland {zn(q["pl"])}{e(q["pl"])}%, {z[1]} {zn(z[3])}{e(z[3])}%.| Growth helps jobs and profits.', f'Wzrost przez rok: USA {zn(q["us"])}{p(q["us"])}%, Polska {zn(q["pl"])}{p(q["pl"])}%, {z[2]} {zn(z[3])}{p(z[3])}%.| Wzrost pomaga płacom i zyskom.')


@temat('dlug-panstw', 140, 'obligacje')
def dlug_panstw(plik):
    s = J('dlug-panstw')
    k, r, dz = s['k'], s['rok'], swieze(D(s['asof']), 230)
    w = sorted(((f, en, pl, k[c][1]) for c, f, en, pl in GOSP + [('CN', 'cn', 'China', 'Chiny')] if c in k), key=lambda q: -q[3])
    if len(w) < 9 or r != dz.year:
        raise ValueError('niezgodny rok')
    q = {x[0]: x[3] for x in w}
    if plik:
        dwie(plik, (str(r), 'How much governments owe', f'Public debt as % of a year’s economic output, IMF estimate for {r}.', g.slupki([(x[0], x[1], x[3], f'{e(x[3], 0)}%') for x in w], g.BL), 'Data: IMF'),
             (str(r), 'Ile dłużne są państwa', f'Dług publiczny jako % rocznego PKB, szacunek MFW na {r} rok.', g.slupki([(x[0], x[2], x[3], f'{p(x[3], 0)}%') for x in w], g.BL), 'Dane: MFW'))
    return [str(dz), q['us']], tekst(f'Public debt in {r}, IMF estimate: US {e(q["us"], 0)}% of yearly output, Poland {e(q["pl"], 0)}%, Germany {e(q["de"], 0)}%. Highest here: {w[0][1]}, {e(w[0][3], 0)}%.',
        f'Dług publiczny w {r} roku, szacunek MFW: USA {p(q["us"], 0)}% PKB, Polska {p(q["pl"], 0)}%, Niemcy {p(q["de"], 0)}%. Najwyższy z pokazanych: {w[0][2]}, {p(w[0][3], 0)}%.', f'IMF, {dz:%m.%Y}',
        f'Public debt, % of GDP: US {e(q["us"], 0)}, Poland {e(q["pl"], 0)}, Germany {e(q["de"], 0)}.| More debt means more tax spent on interest.', f'Dług państwa, % PKB: USA {p(q["us"], 0)}, Polska {p(q["pl"], 0)}, Niemcy {p(q["de"], 0)}.| Większy dług to więcej podatków na odsetki.')


@temat('oszczednosci', 140, 'gospodarka')
def oszczednosci(plik):
    k = J('oszczednosci')['ks']
    os_ = k['EU'][0]
    _kw_swiezy(os_, 215)
    N = [('EU', 'eu', 'European Union', 'Unia Europejska'), *[x for x in DOM if x[0] != 'XM'], ('PT', 'pt', 'Portugal', 'Portugalia')]
    w = sorted(((f, en, pl, k[c][1]) for c, f, en, pl in N if c in k and k[c][0] == os_), key=lambda q: -q[3])
    q = {x[0]: x[3] for x in w}
    if len(w) < 8 or 'pl' not in q:
        raise ValueError('za malo krajow')
    a = w[0]
    if plik:
        dwie(plik, (_kw(os_)[1], 'Who saves the most in Europe?', 'What part of their income households put aside.', g.slupki([(x[0], x[1], x[3], f'{MIN if x[3] < 0 else ""}{e(x[3])}%') for x in w], g.BL), 'Data: Eurostat'),
             (_kw(os_)[1], 'Kto w Europie oszczędza najwięcej?', 'Jaką część dochodu odkładają gospodarstwa domowe.', g.slupki([(x[0], x[2], x[3], f'{MIN if x[3] < 0 else ""}{p(x[3])}%') for x in w], g.BL), 'Dane: Eurostat'))
    return [os_, q['pl']], tekst(f'Households in Poland put aside {e(q["pl"])}% of their income, in the whole EU {e(q["eu"])}%. The most here: {a[1]}, {e(a[3])}%.', f'Polacy odkładają {p(q["pl"])}% dochodu, a cała Unia średnio {p(q["eu"])}%. Najwięcej z pokazanych: {a[2]}, {p(a[3])}%.', f'Eurostat, {_kw(os_)[1]}',
        f'Share of income saved: Poland {e(q["pl"])}%, EU {e(q["eu"])}%, {a[1]} {e(a[3])}%.| Savings give you time in a crisis.', f'Ile dochodu odkładają: Polska {p(q["pl"])}%, UE {p(q["eu"])}%, {a[2]} {p(a[3])}%.| Oszczędności dają czas w kryzysie.')


@temat('place', 140, 'gospodarka')
def place(plik):
    s = J('place')
    k, os_ = s['k'], s['k']['EU'][0]
    _kw_swiezy(os_, 130 + 60)
    N = [('EU', 'eu', 'European Union', 'Unia Europejska'), *[x for x in DOM if x[0] != 'XM']]
    w = [(f, en, pl, k[c][3], k[c]) for c, f, en, pl in N if c in k and k[c][0] == os_ and None not in k[c]]
    if s['us'][0] == os_:
        w.append(('us', 'United States', 'USA', s['us'][3], s['us']))
    w.sort(key=lambda q: -q[3])
    po = next(q for q in w if q[0] == 'pl')
    if len(w) < 8:
        raise ValueError('za malo krajow')
    ile = sum(q[3] < 0 for q in w)
    if plik:
        dwie(plik, (_kw(os_)[1], 'Do wages keep up with prices?', 'Wage growth in a year minus price growth, percentage points.', g.slupki([(q[0], q[1], q[3], f'{zn(q[3])}{e(q[3])}') for q in w]), 'Data: Eurostat, US BLS'),
             (_kw(os_)[1], 'Czy płace nadążają za cenami?', 'Wzrost płac przez rok minus wzrost cen, w punktach procentowych.', g.slupki([(q[0], q[2], q[3], f'{zn(q[3])}{p(q[3])}') for q in w]), 'Dane: Eurostat, BLS (USA)'))
    return [os_, po[3]], tekst(f'Wages in Poland rose {e(po[4][1])}% in a year and prices {e(po[4][2])}%. In {ile} of {len(w)} places shown prices rose faster than wages.', f'Płace w Polsce wzrosły przez rok o {p(po[4][1])}%, a ceny o {p(po[4][2])}%. W {ile} z {len(w)} pokazanych miejsc ceny rosły szybciej niż płace.', f'Eurostat, BLS, {_kw(os_)[1]}',
        f'Poland in a year: wages {zn(po[4][1])}{e(po[4][1])}%, prices {zn(po[4][2])}{e(po[4][2])}%.| A raise below inflation is really a cut.', f'Polska przez rok: płace {zn(po[4][1])}{p(po[4][1])}%, ceny {zn(po[4][2])}{p(po[4][2])}%.| Podwyżka niższa niż inflacja to w praktyce obniżka.')


# --- karty na zmiane: co dwa dni inny kraj i inne slowo ---
def _kolej(n):
    return TERAZ.astimezone(zoneinfo.ZoneInfo('Europe/Warsaw')).date().toordinal() // 2 % n


KRAJ = [('US', 'us', 'United States', 'USA'), ('PL', 'pl', 'Poland', 'Polska'), ('DE', 'de', 'Germany', 'Niemcy'), ('JP', 'jp', 'Japan', 'Japonia'), ('GB', 'gb', 'United Kingdom', 'Wielka Brytania'), ('FR', 'fr', 'France', 'Francja'),
        ('CH', 'ch', 'Switzerland', 'Szwajcaria'), ('TR', 'tr', 'Türkiye', 'Turcja'), ('IT', 'it', 'Italy', 'Włochy'), ('KR', 'kr', 'South Korea', 'Korea Płd.'), ('CZ', 'cz', 'Czechia', 'Czechy'), ('ES', 'es', 'Spain', 'Hiszpania'),
        ('CA', 'ca', 'Canada', 'Kanada'), ('AU', 'au', 'Australia', 'Australia'), ('SE', 'se', 'Sweden', 'Szwecja'), ('NO', 'no', 'Norway', 'Norwegia'), ('MX', 'mx', 'Mexico', 'Meksyk')]


@temat('kraj', 44, 'gospodarka')
def kraj(plik):
    c, fl, en, pl = KRAJ[_kolej(len(KRAJ))]
    s, i, go, dl, mi = J('stopy'), J('inflacja')['c'][c], J('gospodarki'), J('dlug-panstw'), J('mieszkania')['k'][c]
    dz, st = swieze(D(s['asof']), 7), s['rows']['XM' if c in ('DE', 'FR', 'IT', 'ES') else c]['rate']
    (bm, b), (gk, gv) = go['bezr'][c][-1], go['pkb'][c]['y'][-1]
    im, bmm = _mies(i['m'], 100), _mies(bm, 160)
    _kw_swiezy(gk, 190), _kw_swiezy(mi['q'], 215)
    ze = lambda v, f, z=False: (zn(v) if z else MIN if round(v, 1) < 0 else '') + f(v) + '%'
    sf = lambda f: (f'{st:g}' if f is e else f'{st:g}'.replace('.', ',')) + '%'
    W = [(('Interest rate', 'Stopa procentowa'), (sf(e), sf(p)), (ke(dz), kp(dz))), (('Inflation', 'Inflacja'), (ze(i['v'], e), ze(i['v'], p)), (f'{MEP[im[1]-1]} {im[0]}', f'{MPP[im[1]-1]} {im[0]}')),
         (('Unemployment', 'Bezrobocie'), (ze(b, e), ze(b, p)), (f'{MEP[bmm[1]-1]} {bmm[0]}', f'{MPP[bmm[1]-1]} {bmm[0]}')), (('Economy in a year', 'Gospodarka przez rok'), (ze(gv, e, True), ze(gv, p, True)), _kw(gk)[1:]),
         (('Home prices in a year', 'Ceny mieszkań przez rok'), (ze(mi['n'], e, True), ze(mi['n'], p, True)), _kw(mi['q'])[1:]), (('Public debt, % of GDP', 'Dług państwa, % PKB'), (f'{e(dl["k"][c][1], 0)}%', f'{p(dl["k"][c][1], 0)}%'), (f'{dl["rok"]}, IMF estimate', f'{dl["rok"]}, szacunek MFW'))]
    if plik:
        f = lambda j: g.fakty([(a[j], v[j], k[j]) for a, v, k in W])
        g.zapisz(g.karta('en', de(dz), f'{en} in 6 numbers', '', f(0), 'Data: BIS, IMF, OECD (CC BY 4.0), Eurostat', (fl,), plik.name), g.karta('pl', dp(dz), f'{pl} w 6 liczbach', '', f(1), 'Dane: BIS, MFW, OECD (CC BY 4.0), Eurostat', (fl,), plik.name), plik)
    v = {a[0]: x for a, x, _ in W}
    return [c, [x[1] for x in W]], tekst(f'{en} in 6 numbers. Interest rate {v["Interest rate"][0]}, inflation {v["Inflation"][0]}, unemployment {v["Unemployment"][0]}.', f'{pl} w 6 liczbach. Stopa procentowa {v["Interest rate"][1]}, inflacja {v["Inflation"][1]}, bezrobocie {v["Unemployment"][1]}.', f'BIS, IMF, OECD (CC BY 4.0), Eurostat, {dd(dz)}',
        f'{en}: interest rate {v["Interest rate"][0]}, inflation {v["Inflation"][0]}, unemployment {v["Unemployment"][0]}.', f'{pl}: stopa {v["Interest rate"][1]}, inflacja {v["Inflation"][1]}, bezrobocie {v["Unemployment"][1]}.')


def _slowa():
    """Slowa z zywa liczba: (nazwa en, pl), (co to jest en, pl), (liczba en, pl), (podpis liczby en, pl), (sens en, pl), data albo (rok, miesiac), zrodlo, (koncowka na X en, pl). Kazde liczone dopiero wtedy, gdy przychodzi jego kolej."""
    def rentownosc():
        d, v = J('rynki')['ust'][-1][:2]
        return ('Bond yield', 'Rentowność obligacji'), ('What you earn in a year by lending money to a government.', 'Ile zarabia się w rok, pożyczając pieniądze państwu.'), (f'{v:.2f}%', f'{p(v, 2)}%'), ('a year: US government bonds, 10 years', 'rocznie: 10-letnie obligacje rządu USA'), \
            ('When the yield goes up, the price of older bonds goes down, and loans usually get dearer.', 'Gdy rentowność rośnie, starsze obligacje tanieją, a kredyty zwykle drożeją.'), swieze(D(d), 6), '', (f'US, 10 years: {v:.2f}%.', f'USA, 10 lat: {p(v, 2)}%.')

    def realna():
        k = J('kredyty-lokaty')['k']['PL']
        r, m = _mies(k[0], 80)
        v = k[3] - k[5]
        return ('Real interest rate', 'Realne oprocentowanie'), ('Interest minus inflation: how much more you can really buy.', 'Odsetki minus inflacja: o ile więcej naprawdę można kupić.'), (f'{zn(v)}{e(v)}%', f'{zn(v)}{p(v)}%'), \
            (f'Poland: deposits pay {k[3]:.2f}%, prices rise {e(k[5])}%', f'Polska: lokaty dają {p(k[3], 2)}%, ceny rosną o {p(k[5])}%'), ('Below zero, your savings grow in number but shrink in what they can buy.', 'Poniżej zera oszczędności rosną na papierze, ale można za nie kupić coraz mniej.'), (r, m), 'ECB, Eurostat', (f'Poland: {zn(v)}{e(v)}%.', f'Polska: {zn(v)}{p(v)}%.')

    def etf():
        b = J('etf')['assets']['btc']
        dz, v = swieze(D(b['asof']), 5), b['m'] / 1000
        return ('ETF', 'ETF'), ('A fund you buy on the stock exchange like a share. It holds many assets or follows one price.', 'Fundusz kupowany na giełdzie jak akcja. Trzyma wiele aktywów albo śledzi jedną cenę.'), (f'{zn(v)}${e(v)}B', f'{zn(v)}{p(v)} mld USD'), \
            (f'US bitcoin ETFs: money in or out over {b["m_n"]} sessions', f'ETF-y na bitcoina w USA: bilans wpłat z {b["m_n"]} sesji'), ('One purchase can spread money over many companies. The fund can still lose value.', 'Jeden zakup może rozłożyć pieniądze na wiele firm. Fundusz nadal może tracić na wartości.'), dz, '', ('It can still lose value.', 'Nadal może tracić na wartości.')

    def stablecoin():
        a, b = J('stable-emitenci')['hist']['tot'][-1]
        return ('Stablecoin', 'Stablecoin'), ('A digital coin meant to always cost the same, usually one dollar.', 'Cyfrowa moneta, która ma zawsze kosztować tyle samo, zwykle jednego dolara.'), (f'${b/1e9:.0f}B', f'{b/1e9:.0f} mld USD'), ('the value of all stablecoins', 'tyle są warte wszystkie stablecoiny'), \
            ('The fixed price is a promise of the issuer, not a bank guarantee. Some stablecoins have collapsed.', 'Stała cena to obietnica emitenta, a nie gwarancja banku. Zdarzały się stablecoiny, które upadły.'), swieze(D(a), 3), 'DefiLlama', (f'Together: ${b/1e9:.0f}B.', f'Razem: {b/1e9:.0f} mld $.')

    def dlug_pkb():
        s = J('dlug-panstw')
        v = s['k']['US'][1]
        return ('Debt to GDP', 'Dług do PKB'), ('A country’s debt compared with everything it makes in a year.', 'Dług państwa w porównaniu z tym, co kraj wytwarza przez rok.'), (f'{e(v, 0)}%', f'{p(v, 0)}%'), (f'US public debt, IMF estimate for {s["rok"]}', f'dług publiczny USA, szacunek MFW na {s["rok"]} rok'), \
            ('The bigger the debt, the more tax money goes on interest.', 'Im większy dług, tym więcej pieniędzy z podatków idzie na odsetki.'), swieze(D(s['asof']), 230), 'IMF', (f'US: {e(v, 0)}%.', f'USA: {p(v, 0)}%.')

    def fundusz_pieniezny():
        d, v = J('ici')['mm']['w'][-1][:2]
        return ('Money market fund', 'Fundusz pieniężny'), ('A place to park cash: it lends for a very short time and pays interest.', 'Miejsce na gotówkę: pożycza ją na bardzo krótko i wypłaca odsetki.'), (f'${v/1e6:.2f}T', f'{p(v/1e6, 2)} bln USD'), ('waits in such funds in the US', 'tyle czeka w takich funduszach w USA'), \
            ('Low risk, low profit. When inflation is higher than the interest, the money still loses value.', 'Małe ryzyko, mały zysk. Gdy inflacja jest wyższa niż odsetki, pieniądze i tak tracą na wartości.'), swieze(D(d), 16), 'ICI', (f'${v/1e6:.2f}T waits there in the US.', f'W USA czeka tam {p(v/1e6, 2)} bln $.')

    def dzwignia():
        return ('Leverage', 'Dźwignia'), ('Playing with borrowed money. Profits grow, and losses grow just as fast.', 'Gra za pożyczone pieniądze. Zyski rosną szybciej, ale straty tak samo.'), ('−10%', '−10%'), ('is all it takes to lose everything at 10x leverage', 'tyle spadku wystarczy, by przy dźwigni 10x stracić całą wpłatę'), \
            ('The higher the leverage, the smaller the move that takes all your money.', 'Im wyższa dźwignia, tym mniejszy ruch ceny zabiera wszystkie pieniądze.'), TERAZ.date(), '', ('At 10x, a 10% fall takes it all.', 'Przy 10x spadek o 10% zabiera wszystko.')

    def regula72():
        c = J('inflacja')['c']['PL']
        r, m = _mies(c['m'], 100)
        if not 1 < c['v'] < 20:
            raise ValueError('regula 72 tu nie pasuje')
        n = round(72 / c['v'])
        return ('Rule of 72', 'Reguła 72'), ('Divide 72 by the yearly growth in %. You get the years it takes to double.', 'Podziel 72 przez roczny wzrost w %. Wynik to liczba lat, po których coś się podwoi.'), (f'{n} years', f'{n} {"lata" if n % 10 in (2, 3, 4) and n not in (12, 13, 14) else "lat"}'), \
            (f'for prices to double at {e(c["v"])}% inflation, the latest figure for Poland', f'tyle trwa podwojenie cen przy inflacji {p(c["v"])}%, jaka jest teraz w Polsce'), ('Even low inflation halves the value of cash kept in a drawer, only slowly.', 'Nawet niska inflacja z czasem zmniejsza o połowę wartość gotówki trzymanej w szufladzie.'), (r, m), '', (f'At {e(c["v"])}% inflation prices double in {n} years.', f'Przy inflacji {p(c["v"])}% ceny podwoją się w {n} {"lata" if n % 10 in (2, 3, 4) and n not in (12, 13, 14) else "lat"}.')

    def dywersyfikacja():
        ix = J('indeksy')['ix']
        w = []
        for k, (_, en, pl) in IX.items():
            d = ix.get(k, {}).get('d') or []
            if len(d) > 30 and TERAZ.date() - D(d[-1][0]) <= dt.timedelta(days=6):
                w.append(((d[-1][1] / _dawniej([q[:2] for q in d], D(d[-1][0]), 30) - 1) * 100, en, pl, D(d[-1][0])))
        a, z = max(w), min(w)
        if len(w) < 8 or a[0] - z[0] > 60:
            raise ValueError('za malo gield')
        r = a[0] - z[0]
        return ('Diversification', 'Dywersyfikacja'), ('Not putting all your money in one place.', 'Nie trzymać wszystkich pieniędzy w jednym miejscu.'), (f'{r:.0f} points', f'{r:.0f} pkt proc.'), \
            (f'between the best and the worst market in 30 days: {a[1]} {zn(a[0])}{e(a[0])}%, {z[1]} {zn(z[0])}{e(z[0])}%', f'różnicy między najlepszą i najgorszą giełdą przez 30 dni: {a[2]} {zn(a[0])}{p(a[0])}%, {z[2]} {zn(z[0])}{p(z[0])}%'), \
            ('Nobody knows which market will be next to fall. Spread money loses less on one mistake.', 'Nikt nie wie, która giełda spadnie jako następna. Rozłożone pieniądze mniej tracą na jednym błędzie.'), max(q[3] for q in w), '', (f'In 30 days markets differed by {r:.0f} points.', f'W 30 dni giełdy różniły się o {r:.0f} pkt proc.')

    def rezerwy_walutowe():
        c = J('rezerwy')['countries']['CHN']
        r, m = _mies(c['asof'], 75)
        return ('Currency reserves', 'Rezerwy walutowe'), ('A central bank’s savings: dollars, euros and gold for hard times.', 'Oszczędności banku centralnego: dolary, euro i złoto na trudne czasy.'), (f'${e(c["total"], 0)}B', f'{p(c["total"], 0)} mld USD'), ('held by China', 'tyle mają Chiny'), \
            ('Big reserves help stop a currency from crashing, and so protect savings held in it.', 'Duże rezerwy pomagają zatrzymać załamanie waluty, a więc chronią oszczędności w tej walucie.'), (r, m), 'IMF', (f'China: ${e(c["total"], 0)}B.', f'Chiny: {p(c["total"], 0)} mld $.')

    def bank_centralny():
        s = J('stopy')
        v = s['rows']['PL']['rate']
        return ('Interest rate', 'Stopa procentowa'), ('The price of money set by a central bank. Loans and deposits follow it.', 'Cena pieniądza, którą ustala bank centralny. Podążają za nią kredyty i lokaty.'), (f'{v:g}%', f'{v:g}%'.replace('.', ',')), ('is the main rate in Poland now', 'wynosi teraz główna stopa w Polsce'), \
            ('When it falls, loan payments usually get smaller and deposits pay less.', 'Gdy spada, raty zwykle maleją, a lokaty dają mniej.'), swieze(D(s['asof']), 7), 'BIS', (f'Poland: {v:g}%.', f'Polska: {v:g}%.'.replace('%.', '%').replace('.', ',') + '.')

    return [rentownosc, etf, dzwignia, realna, stablecoin, bank_centralny, regula72, dlug_pkb, dywersyfikacja, fundusz_pieniezny, rezerwy_walutowe]


@temat('slowko', 44, 'nauka')
def slowko(plik):
    L = _slowa()
    n, co, li, pod, se, dz, zr, kx = L[_kolej(len(L))]()
    mies = isinstance(dz, tuple)
    den, dpl = (f'{MEP[dz[1]-1]} {dz[0]}', f'{MPP[dz[1]-1]} {dz[0]}') if mies else (de(dz), dp(dz))
    if plik:
        k = lambda j, d: g.karta(('en', 'pl')[j], d, n[j], co[j], g.duza(li[j], pod[j]), zr and ('Data: ', 'Dane: ')[j] + zr, (), plik.name, se[j])
        g.zapisz(k(0, den), k(1, dpl), plik)
    maly = lambda t: t[0].lower() + t[1:]
    kr = [re.split(r'[.:] ', maly(x))[0].rstrip('.') + '.' for x in co]
    pr = (f'Example: {li[0]} ({pod[0]}).', f'Przykład: {li[1]} ({pod[1]}).') if n[0] != 'Leverage' else kx
    x = tekst(f'{n[0]}: {maly(co[0])} {pr[0]}', f'{n[1]}: {maly(co[1])} {pr[1]}', (zr + ', ' if zr else '') + (f'{dz[1]:02d}.{dz[0]}' if mies else dd(dz)), f'{n[0]}: {kr[0]}| {kx[0]}', f'{n[1]}: {kr[1]}| {kx[1]}')
    return [n[0], li[1]], {**x, 'sens': se}


# --- portale polecaja sie nawzajem ---
@temat('kanaly', 330, 'kanaly')
def kanaly(plik):
    en, pl = (('Instagram', 'A few charts a day, explained simply'), ('X', 'Short facts all day long'), ('Telegram', 'Everything first, plus world news'), ('Discord', 'A Polish community where you can talk')), (('Instagram', 'Kilka wykresów dziennie, prosto wyjaśnionych'), ('X', 'Krótkie fakty przez cały dzień'), ('Telegram', 'Wszystko najwcześniej i wiadomości ze świata'), ('Discord', 'Polska społeczność, w której można porozmawiać'))
    dz = TERAZ.astimezone(zoneinfo.ZoneInfo('Europe/Warsaw')).date()
    r = lambda w: ''.join(f'<div style="border:2px solid #2c2c2e;border-radius:24px;padding:15px 32px"><div style="font-size:39px;font-weight:700">{g.esc(a)} <span style="color:#0A84FF">{sens.DISCORD if a == "Discord" else "@capitalflowia"}</span></div><div style="font-size:30px;color:#c7c7cc;margin-top:4px">{g.esc(b)}</div></div>' for a, b in w)
    if plik:
        dwie(plik, (de(dz), 'Where money goes, in pictures', 'Pick the place you like best.', r(en)),
             (dp(dz), 'Dokąd płyną pieniądze, w obrazkach', 'Wybierz miejsce, które Ci pasuje.', r(pl)))
    return [str(dz)], tekst('CapitalFlowAI shows where the world’s money goes. Find us on Instagram, X, Telegram and Discord.', 'CapitalFlowAI pokazuje, dokąd płyną pieniądze na świecie. Jesteśmy na Instagramie, X, Telegramie i Discordzie.', dd(dz),
        'Where does the world’s money go? See it in pictures.| Also: Instagram, Telegram, Discord', 'Dokąd płyną pieniądze? Zobacz w obrazkach.| Też: Instagram, Telegram, ' + sens.DISCORD)


if __name__ == '__main__':
    import social  # ten sam bezpiecznik tekstu co przy wysylaniu
    cel = pathlib.Path(sys.argv[1]).resolve()
    zle = 0
    for n in sys.argv[2:] or TEMATY:
        t0 = time.time()
        try:
            _, x = TEMATY[n]['f'](cel / n)
            w = {k: f(n, x) for k, f in uklad.PORTALE.items()}
            if zle_ := [f'{k}: {b}' for k, t in w.items() if (b := social.zly_tekst(k, t))]:
                raise ValueError('; '.join(zle_))
            (cel / f'{n}.txt').write_text('\n\n'.join(f'=== {k} ===\n{v}' for k, v in w.items()) + '\n', encoding='utf8')
            print(f'OK {n}: X {uklad.waga_x(w["x"])} z 280, {time.time()-t0:.0f} s', flush=True)
        except Exception as x:
            zle += 1
            print(f'BLAD {n}: {type(x).__name__} {x}', flush=True)
    sys.exit(1 if zle else 0)

#!/usr/bin/env python3
"""v612 + v616 + v618 + v619 (polecenie właściciela 18.12.2026: „strona łatwiejsza do wyszukania w Google”): strony tematyczne do wyszukiwarek.
Strona główna jest aplikacją — treść powstaje w przeglądarce (JavaScript), a wyszukiwarka widzi jeden tytuł i jeden opis. Ten skrypt przy każdym wydaniu
składa z plików danych wydania małe, zwykłe strony HTML (bez JavaScriptu), po polsku i po angielsku: własny tytuł, opis, nagłówek, kilka zdań z bieżącymi
liczbami i datą, tabelka, odnośnik do pełnej karty w aplikacji, dane strukturalne schema.org (Dataset — wyszukiwarka zbiorów danych) i pary hreflang.
Do tego strony zbiorcze /pl/ i /en/ oraz pełna mapa strony (sitemap.xml) z datami zmian.
Zasady jak na stronie: bez nazw dostawców danych, bez porad („kup” / „sprzedaj”), brak liczby = „—” albo zdanie „dane chwilowo niedostępne” (nigdy zero).
Błąd tematu = strona bez liczb (adres zostaje — stałe adresy są ważne dla wyszukiwarek). Użycie: strony_seo.py <katalog_wydania> [dzień RRRR-MM-DD]."""
import datetime, html, json, os, re, sys

BASE = 'https://capitalflowai-app.github.io'
JEZ = ('pl', 'en')


def _j(site, n):
    try:
        with open(os.path.join(site, 'data', n + '.json'), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float('inf')


def fmt(v, lang, d=0):
    """Liczba w zapisie języka: pl „1 234,5”, en „1,234.5”; brak = „—”; minus typograficzny."""
    if not _num(v):
        return '—'
    s = f'{abs(v):,.{d}f}'
    if lang == 'pl':
        s = s.replace(',', ' ').replace('.', ',')
    return ('−' if v < 0 and any(c in '123456789' for c in s) else '') + s


def usd(v, d=0):
    """Kwota po angielsku ze znakiem przed symbolem: −$89, $1,234."""
    s = fmt(v, 'en', d)
    return s if s == '—' else (s.replace('−', '−$') if s.startswith('−') else '$' + s)


def pct(v, lang, d=1):
    return '—' if not _num(v) else ('+' if v > 0 else '') + fmt(v, lang, d) + '%'


MIES = {'pl': ['stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia', 'września', 'października', 'listopada', 'grudnia'],
        'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']}
MIES_M = {'pl': ['styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec', 'lipiec', 'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień'], 'en': MIES['en']}


def dzien(s, lang):
    try:
        d = datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return '—'
    return f'{d.day} {MIES[lang][d.month - 1]} {d.year}' if lang == 'pl' else f'{MIES[lang][d.month - 1]} {d.day}, {d.year}'


def miesiac(s, lang):
    try:
        y, m = int(str(s)[:4]), int(str(s)[5:7])
        return f'{MIES_M[lang][m - 1]} {y}'
    except (ValueError, IndexError):
        return '—'


E = html.escape


# ---------- tematy: każdy zwraca {asof, tekst: [akapity], tab: [(nazwa, wartość)], opis} albo zgłasza wyjątek ----------
def t_etf(site, lang, coin='btc'):
    e = _j(site, 'etf') or {}
    a = (e.get('assets') or {}).get(coin) or {}
    nm = {'btc': ('bitcoina', 'bitcoin'), 'eth': ('ether', 'ether')}[coin]
    day = [r for r in (a.get('day') or []) if isinstance(r, list) and len(r) == 2 and _num(r[0]) and _num(r[1])]
    if len(day) < 5:
        raise ValueError('za mało dni')
    ost = day[-1]
    d = datetime.datetime.fromtimestamp(ost[0], datetime.timezone.utc).date().isoformat()
    t5 = sum(v for _, v in day[-5:]); t20 = sum(v for _, v in day[-20:])
    if lang == 'pl':
        kier = 'napłynęło' if ost[1] >= 0 else 'odpłynęło'
        tekst = [f'Ostatni dzień notowań ({dzien(d, lang)}): {'do' if ost[1] >= 0 else 'z'} funduszy ETF na {nm[0]} w USA {kier} {fmt(abs(ost[1]), lang)} mln USD.',
                 f'Suma z 5 ostatnich dni: {fmt(t5, lang)} mln USD, z 20 dni: {fmt(t20, lang)} mln USD. Dodatnia liczba oznacza, że inwestorzy wpłacali pieniądze, ujemna — że je wypłacali.']
        tab = [('Ostatni dzień', fmt(ost[1], lang) + ' mln USD'), ('5 dni', fmt(t5, lang) + ' mln USD'), ('20 dni', fmt(t20, lang) + ' mln USD')]
    else:
        kier = 'flowed into' if ost[1] >= 0 else 'flowed out of'
        tekst = [f'Latest trading day ({dzien(d, lang)}): ${fmt(abs(ost[1]), lang)} million {kier} US spot {nm[1]} ETFs.',
                 f'Last 5 days: {usd(t5)} million; last 20 days: {usd(t20)} million. A positive number means investors added money, a negative one means they took it out.']
        tab = [('Latest day', usd(ost[1]) + ' m'), ('5 days', usd(t5) + ' m'), ('20 days', usd(t20) + ' m')]
    return {'asof': d, 'tekst': tekst, 'tab': tab}


def t_etf_eth(site, lang):
    return t_etf(site, lang, 'eth')


KRAJE = {'US': ('USA', 'United States'), 'XM': ('Strefa euro', 'Euro area'), 'GB': ('Wielka Brytania', 'United Kingdom'), 'CH': ('Szwajcaria', 'Switzerland'),
         'JP': ('Japonia', 'Japan'), 'PL': ('Polska', 'Poland'), 'CA': ('Kanada', 'Canada'), 'AU': ('Australia', 'Australia'), 'CN': ('Chiny', 'China'),
         'IN': ('Indie', 'India'), 'BR': ('Brazylia', 'Brazil'), 'TR': ('Turcja', 'Türkiye'), 'KR': ('Korea Płd.', 'South Korea'), 'MX': ('Meksyk', 'Mexico')}


def stopa(v, lang):
    """Stopa procentowa bez zbędnych zer: 4,125% · 2,5% · 0,75%."""
    if not _num(v):
        return '—'
    s = f'{v:.3f}'.rstrip('0').rstrip('.')
    return (s.replace('.', ',') if lang == 'pl' else s).replace('-', '−') + '%'


def t_stopy(site, lang):
    j = _j(site, 'stopy') or {}
    R = {k: r for k, r in (j.get('rows') or {}).items() if isinstance(r, dict) and _num(r.get('rate'))}
    if len(R) < 5 or not all(k in R for k in ('US', 'XM')):
        raise ValueError('za mało krajów')
    L = 0 if lang == 'pl' else 1
    pp = 'pkt proc.' if lang == 'pl' else 'pp'
    d12 = [r['d12'] for r in R.values() if _num(r.get('d12'))]
    w, n_ = sum(1 for x in d12 if x > 0), sum(1 for x in d12 if x < 0)
    if lang == 'pl':
        tekst = [f'Stopy procentowe banków centralnych ({dzien(j.get("asof"), lang)}): USA {stopa(R["US"]["rate"], lang)}, strefa euro {stopa(R["XM"]["rate"], lang)}'
                 + (f', Polska {stopa(R["PL"]["rate"], lang)}' if 'PL' in R else '') + '.',
                 f'W ciągu roku stopy podniosło {w}, a obniżyło {n_} z {len(R)} śledzonych banków centralnych. Wyższe stopy zwykle przyciągają kapitał do danej waluty, niższe — zachęcają do szukania zysku gdzie indziej.']
    else:
        tekst = [f'Central bank interest rates ({dzien(j.get("asof"), lang)}): United States {stopa(R["US"]["rate"], lang)}, euro area {stopa(R["XM"]["rate"], lang)}'
                 + (f', Poland {stopa(R["PL"]["rate"], lang)}' if 'PL' in R else '') + '.',
                 f'Over the past year {w} of {len(R)} tracked central banks raised rates and {n_} cut them. Higher rates usually attract capital to a currency; lower rates push investors to look for returns elsewhere.']
    def zm(x):
        if not _num(x):
            return ''
        if x == 0:
            return ' · ' + ('bez zmian w roku' if lang == 'pl' else 'unchanged over the year')
        return f' · {"r/r" if lang == "pl" else "y/y"} {("+" if x > 0 else "") + fmt(x, lang, 2)} {pp}'
    N = {**KRAJE_INF2, **KRAJE_INF}
    wr = lambda k: (N[k][L], stopa(R[k]['rate'], lang) + zm(R[k].get('d12')))   # noqa: E731
    rs = sorted((k for k in R if k in N and k not in KRAJE), key=lambda k: _abc(N[k][L]))   # v729: zdanie mówi o wszystkich bankach, więc tabela też
    return {'asof': str(j.get('asof') or '')[:10], 'tekst': tekst, 'tab': [wr(k) for k in KRAJE if k in R], 'reszta': (f'{"Pozostałe kraje" if lang == "pl" else "Other countries"} ({len(rs)})', [wr(k) for k in rs]) if rs else None}


def t_wieloryby(site, lang):
    w = _j(site, 'wieloryby-btc') or {}
    s = {g: x for g, x in (w.get('salda') or {}).items() if isinstance(x, dict) and _num(x.get('btc'))}
    if not s:
        raise ValueError('brak sald')
    suma = sum(x['btc'] for x in s.values())
    asof = max(str(x.get('t', ''))[:10] for x in s.values())
    px = w.get('btc_usd')
    if lang == 'pl':
        tekst = [f'Śledzimy największe portfele bitcoina giełd {", ".join(sorted(s))}, ogłoszone przez same giełdy. Razem trzymają {fmt(suma, lang)} BTC'
                 + (f' (ok. {fmt(suma * px / 1e9, lang, 1)} mld USD).' if _num(px) else '.'),
                 'Spadek salda często oznacza, że klienci wypłacają monety na własne portfele; wzrost — że wpłacają je na giełdę. Pełna strona pokazuje też zmiany od wczoraj.']
        tab = [(g, fmt(x['btc'], lang) + ' BTC') for g, x in sorted(s.items(), key=lambda z: -z[1]['btc'])] + [('Razem', fmt(suma, lang) + ' BTC')]
    else:
        tekst = [f'We track the largest bitcoin wallets of {", ".join(sorted(s))}, as published by the exchanges themselves. Together they hold {fmt(suma, lang)} BTC'
                 + (f' (about ${fmt(suma * px / 1e9, lang, 1)} billion).' if _num(px) else '.'),
                 'A falling balance often means customers withdraw coins to their own wallets; a rising one means they deposit them on the exchange. The full page also shows changes since yesterday.']
        tab = [(g, fmt(x['btc'], lang) + ' BTC') for g, x in sorted(s.items(), key=lambda z: -z[1]['btc'])] + [('Total', fmt(suma, lang) + ' BTC')]
    return {'asof': asof, 'tekst': tekst, 'tab': tab}


def t_m2(site, lang):
    p = _j(site, 'pieniadz') or {}
    o = p.get('o') or {}
    if not _num(o.get('usd')):
        raise ValueError('brak sumy')
    K = o.get('kraje') or {}
    nz = {'pl': {'us': 'USA', 'ez': 'Strefa euro', 'jp': 'Japonia', 'gb': 'Wielka Brytania'},
          'en': {'us': 'United States', 'ez': 'Euro area', 'jp': 'Japan', 'gb': 'United Kingdom'}}[lang]
    if lang == 'pl':
        tekst = [f'Stan na {miesiac(o.get("m"), lang)}: w USA, strefie euro, Japonii i Wielkiej Brytanii jest w obiegu razem {fmt(o["usd"] / 1000, lang, 1)} bln USD.',
                 f'Rok do roku: {pct(o.get("r12"), lang)} w dolarach i {pct(o.get("r12s"), lang)} bez wpływu kursów walut. Więcej pieniądza w obiegu często idzie w parze z rosnącymi cenami akcji, złota i krypto — ale nie zawsze i nie od razu.']
        tab = [(nz[k], f'{fmt((K.get(k) or {}).get("usd", 0) / 1000, lang, 1)} bln USD · r/r {pct((K.get(k) or {}).get("r12"), lang)}') for k in ('us', 'ez', 'jp', 'gb') if k in K]
    else:
        tekst = [f'As of {miesiac(o.get("m"), lang)}: ${fmt(o["usd"] / 1000, lang, 1)} trillion circulates in the US, the euro area, Japan and the UK combined.',
                 f'Year on year: {pct(o.get("r12"), lang)} in dollars and {pct(o.get("r12s"), lang)} without exchange-rate effects. More money in circulation often goes hand in hand with rising stock, gold and crypto prices — but not always and not right away.']
        tab = [(nz[k], f'${fmt((K.get(k) or {}).get("usd", 0) / 1000, lang, 1)} tn · y/y {pct((K.get(k) or {}).get("r12"), lang)}') for k in ('us', 'ez', 'jp', 'gb') if k in K]
    return {'asof': str(p.get('at', ''))[:10], 'tekst': tekst, 'tab': tab}


FGP_TXT = {'pl': {'h': 'Co było potem z ceną bitcoina?', 'th': ('Nastrój', 'Po 1 miesiącu', 'Po 3 miesiącach', 'Po 12 miesiącach'), 'z': '{u}&nbsp;z&nbsp;{n}<br>({p}%)', 'few': 'za mało przypadków',
                  'p': 'Tabela pokazuje, ile razy od {m} bitcoin był później droższy niż w dniu z danym nastrojem.', 'b': 'dowolny dzień',
                  'q': 'Często słyszy się, że strach innych to dobra okazja. Zanim w to uwierzysz, porównaj pierwszy wiersz tabeli z ostatnim. To nie prognoza: przypadków jest mało, a rynek się zmienia.'},
           'en': {'h': 'What happened to the bitcoin price next?', 'th': ('Mood', 'After 1 month', 'After 3 months', 'After 12 months'), 'z': '{u}&nbsp;of&nbsp;{n}<br>({p}%)', 'few': 'too few cases',
                  'p': 'The table shows how many times since {m} bitcoin later cost more than on a day with a given mood.', 'b': 'any day',
                  'q': 'It is often said that other people’s fear is a good opportunity. Before you believe it, compare the first row of the table with the last one. This is not a forecast: the cases are few and the market changes.'}}
FGP_KL = {'Extreme Fear': 0, 'Fear': 1, 'Neutral': 2, 'Greed': 3, 'Extreme Greed': 4}


def fg_potem(site, lang, sl):
    """v666: tabela „nastrój → cena bitcoina później” z części a3.fg pliku dzis-hist (ten sam rachunek co karta na stronie głównej); brak albo zły kształt = pusty tekst."""
    b, K = ((_j(site, 'dzis-hist') or {}).get('a3') or {}).get('fg'), FGP_TXT[lang]
    try:
        W = [(sl[i], b['z'][k]) for i, k in enumerate(('EF', 'F', 'N', 'G', 'EG'))] + [(K['b'], b['b'])]
        if any([e['h'] for e in w] != [30, 91, 365] or any(not 0 <= e.get('u', 0) <= e['n'] for e in w) for _, w in W):
            return ''
        kom = lambda e: K['z'].format(u=e['u'], n=e['n'], p=int(100 * e['u'] / e['n'] + 0.5)) if e['n'] >= 8 and 'u' in e else E(K['few'])   # noqa: E731
        t = ''.join(f'<tr><th scope="row">{E(n)}</th>' + ''.join(f'<td>{kom(e)}</td>' for e in w) + '</tr>' for n, w in W)
        m = {'pl': 'lutego 2018 roku', 'en': 'February 2018'}[lang] if b['od'] == '2018-02-01' else b['od'][:4]
        return (f'<h2 id="potem">{E(K["h"])}</h2><p>{E(K["p"].format(m=m))}</p><table class="d w"><thead><tr>' + ''.join(f'<th>{E(x)}</th>' for x in K['th']) + f'</tr></thead><tbody>{t}</tbody></table><p>{E(K["q"])}</p>')
    except (KeyError, TypeError, AttributeError):
        return ''


def t_fng(site, lang):
    k = _j(site, 'krypto') or {}
    d = [r for r in ((k.get('fng') or {}).get('d') or []) if isinstance(r, list) and len(r) >= 2 and _num(r[1])]
    if not d:
        raise ValueError('brak indeksu')
    ost = d[-1]; v = ost[1]
    sl = {'pl': ['skrajny strach', 'strach', 'neutralnie', 'chciwość', 'skrajna chciwość'], 'en': ['extreme fear', 'fear', 'neutral', 'greed', 'extreme greed']}[lang]
    st = sl[FGP_KL.get(ost[2] if len(ost) > 2 else None, 0 if v < 25 else 1 if v < 45 else 2 if v <= 55 else 3 if v < 75 else 4)]   # v666: etykieta źródła — jak na stronie głównej
    sr = sum(r[1] for r in d[-30:]) / len(d[-30:])
    if lang == 'pl':
        tekst = [f'Indeks strachu i chciwości rynku krypto ({dzien(ost[0], lang)}): {fmt(v, lang)} na 100 — {st}.',
                 f'Średnia z 30 dni: {fmt(sr, lang)}. Indeks mierzy nastrój inwestorów od 0 (skrajny strach) do 100 (skrajna chciwość); nastrój nie przewiduje cen.']
        tab = [('Dziś', fmt(v, lang)), ('Średnia 30 dni', fmt(sr, lang)), ('Najniżej w 30 dniach', fmt(min(r[1] for r in d[-30:]), lang)), ('Najwyżej w 30 dniach', fmt(max(r[1] for r in d[-30:]), lang))]
    else:
        tekst = [f'Crypto Fear & Greed Index ({dzien(ost[0], lang)}): {fmt(v, lang)} out of 100 — {st}.',
                 f'30-day average: {fmt(sr, lang)}. The index measures investor mood from 0 (extreme fear) to 100 (extreme greed); mood does not predict prices.']
        tab = [('Today', fmt(v, lang)), ('30-day average', fmt(sr, lang)), ('30-day low', fmt(min(r[1] for r in d[-30:]), lang)), ('30-day high', fmt(max(r[1] for r in d[-30:]), lang))]
    return {'asof': str(ost[0])[:10], 'tekst': tekst, 'tab': tab, 'html': fg_potem(site, lang, sl)}


def _ser(x, k=1):
    """[[dzień, …, wartość na miejscu k], …] → uporządkowane [(dzień, wartość)] (tylko prawdziwe liczby)."""
    return sorted((r[0], r[k]) for r in (x if isinstance(x, list) else []) if isinstance(r, list) and len(r) > k and isinstance(r[0], str) and _num(r[k]))


def _przed(s, dni):
    """Ostatnia wartość co najmniej tyle dni przed końcem szeregu (najwyżej 10 dni wcześniej niż trzeba); brak = None."""
    cel = datetime.date.fromisoformat(s[-1][0][:10]) - datetime.timedelta(days=dni)
    k = [(d, v) for d, v in s if d[:10] <= cel.isoformat()]
    return k[-1][1] if k and (cel - datetime.date.fromisoformat(k[-1][0][:10])).days <= 10 else None


def _zm(a, b):
    return (a / b - 1) * 100 if _num(a) and _num(b) and b else None


def t_polska(site, lang):
    pl = lang == 'pl'
    tekst, tab, daty = [], [], []
    p = (_j(site, 'polska-dlug') or {}).get('pos') or {}
    m, z, r = p.get('m') or [], (p.get('s') or {}).get('zagr') or [], (p.get('s') or {}).get('razem') or []
    if len(m) == len(z) == len(r) and len(m) > 12 and all(_num(x) for x in (z[-1], z[-2], z[-13], r[-1])) and r[-1]:
        d1, d12, ud = (z[-1] - z[-2]) / 1000, (z[-1] - z[-13]) / 1000, z[-1] / r[-1] * 100
        daty.append(str(p.get('dzien') or ''))
        if pl:
            tekst.append(f'Inwestorzy z zagranicy mają polskie obligacje skarbowe na rynku krajowym o wartości {fmt(z[-1] / 1000, lang, 1)} mld zł ({miesiac(m[-1], lang)}) — {fmt(ud, lang, 1)}% całości.')
            tekst.append(f'W ostatnim miesiącu ich stan {"wzrósł" if d1 >= 0 else "spadł"} o {fmt(abs(d1), lang, 1)} mld zł, a w ciągu roku {"wzrósł" if d12 >= 0 else "spadł"} o {fmt(abs(d12), lang, 1)} mld zł.')
            tab += [('Obligacje w rękach zagranicy', fmt(z[-1] / 1000, lang, 1) + ' mld zł'), ('Zmiana w miesiącu', ('+' if d1 > 0 else '') + fmt(d1, lang, 1) + ' mld zł'), ('Zmiana w roku', ('+' if d12 > 0 else '') + fmt(d12, lang, 1) + ' mld zł')]
        else:
            tekst.append(f'Foreign investors hold PLN {fmt(z[-1] / 1000, lang, 1)} billion of Polish domestic government bonds ({miesiac(m[-1], lang)}) — {fmt(ud, lang, 1)}% of the total.')
            tekst.append(f'Their holdings {"rose" if d1 >= 0 else "fell"} by PLN {fmt(abs(d1), lang, 1)} billion over the last month and {"rose" if d12 >= 0 else "fell"} by PLN {fmt(abs(d12), lang, 1)} billion over the year.')
            tab += [('Bonds held by foreigners', f'PLN {fmt(z[-1] / 1000, lang, 1)} bn'), ('Monthly change', f'{"+" if d1 > 0 else ""}{fmt(d1, lang, 1)} bn'), ('Yearly change', f'{"+" if d12 > 0 else ""}{fmt(d12, lang, 1)} bn')]
    k = _j(site, 'polska-kapital') or {}
    f, u = k.get('fdi') or {}, k.get('ue') or {}
    w, q = (f.get('in') or {}).get('w') or [], f.get('q') or []
    if len(w) >= 4 and len(w) == len(q) and all(_num(x) for x in w[-4:]):
        s4 = sum(w[-4:]) / 1000
        daty.append(str(f.get('asof') or ''))
        kw = f'{q[-1][6:]}. kwartału {q[-1][:4]}' if pl else f'Q{q[-1][6:]} {q[-1][:4]}'
        tekst.append(f'Inwestycje bezpośrednie z zagranicy w Polsce w 12 miesiącach do {kw}: {fmt(s4, lang, 1)} mld euro netto.' if pl else f'Foreign direct investment in Poland over the 12 months to {kw}: {"−" if s4 < 0 else ""}€{fmt(abs(s4), lang, 1)} billion net.')
        tab.append(('Inwestycje bezpośrednie, 12 miesięcy', fmt(s4, lang, 1) + ' mld euro') if pl else ('Direct investment, 12 months', f'{"−" if s4 < 0 else ""}€{fmt(abs(s4), lang, 1)} bn'))
    if _num(u.get('total')) and _num(u.get('plan')) and u['plan'] > 0:
        daty.append(str(u.get('asof') or ''))
        pr = u['total'] / u['plan'] * 100
        tekst.append(f'Z budżetu Unii Europejskiej wypłacono Polsce od 2021 r. {fmt(u["total"] / 1000, lang, 1)} mld euro ({fmt(pr, lang)}% planu).' if pl else f'Since 2021 the European Union budget has paid out €{fmt(u["total"] / 1000, lang, 1)} billion to Poland ({fmt(pr, lang)}% of the plan).')
        tab.append(('Wypłaty z budżetu UE od 2021 r.', fmt(u['total'] / 1000, lang, 1) + ' mld euro') if pl else ('EU budget payments since 2021', f'€{fmt(u["total"] / 1000, lang, 1)} bn'))
    if not tekst:
        raise ValueError('brak danych o Polsce')
    return {'asof': max(d[:10] for d in daty if d) if any(daty) else '', 'tekst': tekst, 'tab': tab}


def t_zloto(site, lang):
    pl = lang == 'pl'
    s = _ser(((_j(site, 'surowce-hist') or {}).get('d') or {}).get('gold'))
    if len(s) < 25:
        raise ValueError('za mało dni')
    d, v = s[-1]
    m1, r1 = _zm(v, _przed(s, 30)), _zm(v, _przed(s, 365))
    tekst = [(f'Uncja złota kosztowała {fmt(v, lang)} USD ({dzien(d, lang)}, cena z rynku w Londynie). ' if pl else f'An ounce of gold cost ${fmt(v, lang)} ({dzien(d, lang)}, London market price). ')
             + (f'Zmiana w ciągu miesiąca: {pct(m1, lang)}, w ciągu roku: {pct(r1, lang)}.' if pl else f'Change over a month: {pct(m1, lang)}, over a year: {pct(r1, lang)}.')]
    tab = [('Cena uncji' if pl else 'Price per ounce', fmt(v, lang) + ' USD' if pl else '$' + fmt(v, lang)), ('Zmiana w miesiącu' if pl else 'One-month change', pct(m1, lang)), ('Zmiana w roku' if pl else 'One-year change', pct(r1, lang))]
    su = _j(site, 'surowce') or {}
    F = {}
    for k in ('GLD', 'GLDM', 'IAU'):
        x = _ser((((su.get('fundusze') or {}).get('f') or {}).get(k) or {}).get('d'))
        if len(x) > 20:
            F[k] = dict(x)
    if len(F) == 3:   # te same dni we wszystkich trzech funduszach
        w = sorted(set.intersection(*(set(x) for x in F.values())))
        if len(w) > 20:
            t = {q: sum(x[q] for x in F.values()) for q in (w[-1], w[-21])}
            zt = t[w[-1]] - t[w[-21]]
            tekst.append(f'Trzy duże fundusze złota z USA trzymają razem {fmt(t[w[-1]], lang)} ton. Przez 20 dni notowań {"przybyło" if zt >= 0 else "ubyło"} {fmt(abs(zt), lang, 1)} t — znak, że inwestorzy {"wpłacali" if zt >= 0 else "wypłacali"} pieniądze.' if pl
                         else f'Three large US gold funds hold {fmt(t[w[-1]], lang)} tonnes in total. Over 20 trading days they {"added" if zt >= 0 else "lost"} {fmt(abs(zt), lang, 1)} t — a sign that investors {"put money in" if zt >= 0 else "took money out"}.')
            tab += [('Złoto w trzech funduszach' if pl else 'Gold in three funds', fmt(t[w[-1]], lang) + ' t'), ('Zmiana w 20 dni notowań' if pl else 'Change over 20 trading days', ('+' if zt > 0 else '') + fmt(zt, lang, 1) + ' t')]
    b = _ser((((su.get('banki') or {}).get('kr') or {}).get('PL') or {}).get('d'))
    if b:
        tekst.append(f'Polski bank centralny ma {fmt(b[-1][1], lang)} ton złota ({miesiac(b[-1][0], lang)}).' if pl else f'Poland\'s central bank owns {fmt(b[-1][1], lang)} tonnes of gold ({miesiac(b[-1][0], lang)}).')
        tab.append(('Złoto polskiego banku centralnego' if pl else 'Gold of Poland\'s central bank', fmt(b[-1][1], lang) + ' t'))
    return {'asof': d[:10], 'tekst': tekst, 'tab': tab}


TWN2 = ('Tajwan (druga giełda)', 'Taiwan (second exchange)')   # v801: dzienne zakupy zagranicy są w otwartych danych tylko dla drugiej giełdy


def _tw_druga(o):
    """Druga giełda Tajwanu → [[dzień, ≈ mln USD]] z końca historii bez luk: sesja bez odczytu urywa szereg (suma „20 sesji” nie może jej przeskoczyć)."""
    d = ((o.get('tw') or {}).get('tp') or {}).get('d') or []
    s = []
    for r in reversed(d):
        if not (isinstance(r, list) and len(r) > 5 and _num(r[5])):
            break
        s.append([r[0], r[5]])
    return s[::-1]


def _tw_wiersze(o, lang, kw):
    """Tajwan w tabelce: ostatnia sesja drugiej giełdy (do 20 sesji historii) i udział zagranicy w akcjach giełdy głównej."""
    pl, s, w = lang == 'pl', _tw_druga(o), []
    if 0 < len(s) < 20:
        w.append((f'{TWN2[0 if pl else 1]} — {"sesja" if pl else "session"} {dzien(s[-1][0], lang)}', kw(s[-1][1])))
    h = ((o.get('tw') or {}).get('tb') or {}).get('h') or []
    if h and isinstance(h[-1], list) and len(h[-1]) > 2 and _num(h[-1][1]) and _num(h[-1][2]) and h[-1][1] > 0:
        p = fmt(h[-1][2] / h[-1][1] * 100, lang, 1)
        w.append((f'Tajwan, główna giełda — akcje w rękach zagranicy, {dzien(h[-1][0], lang)}', p + '%') if pl else (f'Taiwan, main exchange — shares held by foreigners, {dzien(h[-1][0], lang)}', p + '%'))
    return w


def t_zagranica(site, lang):
    """Zakupy netto akcji przez zagranicę: Indie, Tajwan, Korea — ostatnia sesja i 20 sesji; Brazylia — bieżący miesiąc (rynek podaje tylko sumę miesiąca)."""
    pl = lang == 'pl'
    o, k, b = _j(site, 'obce') or {}, _j(site, 'korea-dzien') or {}, _j(site, 'brazylia-akcje') or {}
    R = []
    for nz, s in ((('Indie', 'India'), _ser((o.get('in') or {}).get('d'), 1)), (TWN2, _tw_druga(o)), (('Korea Południowa', 'South Korea'), _ser(k.get('d'), 4))):
        if len(s) >= 20:
            R.append((nz[0 if pl else 1], s[-1][0], s[-1][1], sum(v for _, v in s[-20:])))
    if len(R) < 2:
        raise ValueError('za mało rynków')
    kw = lambda v: ((('+' if v > 0 else '') + fmt(v, lang) + ' mln USD') if pl else (('+' if v > 0 else '') + usd(v) + ' m'))   # noqa: E731
    nap, odp = [r for r in R if r[3] > 0], [r for r in R if r[3] < 0]
    lista = lambda x: ', '.join(f'{r[0]} ({kw(r[3])})' for r in sorted(x, key=lambda r: -abs(r[3])))   # noqa: E731
    tekst = [('Przez ostatnie 20 sesji zagraniczni inwestorzy ' if pl else 'Over the last 20 sessions foreign investors were ')
             + '; '.join(([('kupowali więcej akcji, niż sprzedawali: ' if pl else 'net buyers of stocks in: ') + lista(nap)] if nap else []) + ([('sprzedawali więcej, niż kupowali: ' if pl else 'net sellers in: ') + lista(odp)] if odp else [])) + '.',
             'Liczby to zakupy minus sprzedaż akcji przez inwestorów spoza kraju, przeliczone na dolary. Dodatnia liczba oznacza napływ kapitału, ujemna — odpływ.' if pl
             else 'The figures are purchases minus sales of shares by investors from abroad, converted into dollars. A positive number means capital is flowing in, a negative one that it is flowing out.']
    tab = []
    for nz, d, v1, v20 in R:
        tab += [(f'{nz} — {"sesja" if pl else "session"} {dzien(d, lang)}', kw(v1)), (f'{nz} — {"20 sesji" if pl else "20 sessions"}', kw(v20))]
    tab += _tw_wiersze(o, lang, kw)
    m = _ser(b.get('m'), 5)
    if m:
        tab.append((f'{"Brazylia" if pl else "Brazil"} — {miesiac(m[-1][0], lang)}', kw(m[-1][1])))
    return {'asof': max(r[1] for r in R)[:10], 'tekst': tekst, 'tab': tab}


# ---------- v624: wykres (zwykły SVG, bez skryptów) i tabela ostatnich odczytów ----------
# ---------- v626: inflacja na świecie, stablecoiny, kalendarz wydarzeń ----------
KRAJE_INF = dict(KRAJE, DE=('Niemcy', 'Germany'), FR=('Francja', 'France'), IT=('Włochy', 'Italy'), ES=('Hiszpania', 'Spain'), CZ=('Czechy', 'Czechia'), HU=('Węgry', 'Hungary'),
                 RO=('Rumunia', 'Romania'), SE=('Szwecja', 'Sweden'))
KRAJE_INF2 = {p[0]: (p[1], p[2]) for p in (x.split(':') for x in (   # v729: kraje z tabeli „Pozostałe kraje” — te same nazwy co w aplikacji
    'AE:Zjednoczone Emiraty Arabskie:United Arab Emirates|AR:Argentyna:Argentina|AT:Austria:Austria|BE:Belgia:Belgium|BG:Bułgaria:Bulgaria|CL:Chile:Chile|CO:Kolumbia:Colombia|'
    'CY:Cypr:Cyprus|DK:Dania:Denmark|DZ:Algieria:Algeria|EE:Estonia:Estonia|FI:Finlandia:Finland|GR:Grecja:Greece|HK:Hongkong:Hong Kong|HR:Chorwacja:Croatia|'
    'ID:Indonezja:Indonesia|IE:Irlandia:Ireland|IL:Izrael:Israel|IS:Islandia:Iceland|KW:Kuwejt:Kuwait|LT:Litwa:Lithuania|LU:Luksemburg:Luxembourg|LV:Łotwa:Latvia|'
    'MA:Maroko:Morocco|MK:Macedonia Północna:North Macedonia|MT:Malta:Malta|MY:Malezja:Malaysia|NL:Holandia:Netherlands|NO:Norwegia:Norway|NZ:Nowa Zelandia:New Zealand|'
    'PE:Peru:Peru|PH:Filipiny:Philippines|PT:Portugalia:Portugal|RS:Serbia:Serbia|RU:Rosja:Russia|SA:Arabia Saudyjska:Saudi Arabia|SG:Singapur:Singapore|SI:Słowenia:Slovenia|'
    'SK:Słowacja:Slovakia|TH:Tajlandia:Thailand|ZA:Republika Południowej Afryki:South Africa|AL:Albania:Albania|AM:Armenia:Armenia|AO:Angola:Angola|AZ:Azerbejdżan:Azerbaijan|'
    'BA:Bośnia i Hercegowina:Bosnia & Herzegovina|BD:Bangladesz:Bangladesh|BH:Bahrajn:Bahrain|BO:Boliwia:Bolivia|BW:Botswana:Botswana|BY:Białoruś:Belarus|'
    'CI:Côte d’Ivoire:Côte d’Ivoire|CM:Kamerun:Cameroon|CR:Kostaryka:Costa Rica|DO:Dominikana:Dominican Republic|EC:Ekwador:Ecuador|EG:Egipt:Egypt|ET:Etiopia:Ethiopia|'
    'GE:Gruzja:Georgia|GH:Ghana:Ghana|GT:Gwatemala:Guatemala|HN:Honduras:Honduras|IQ:Irak:Iraq|IR:Iran:Iran|JM:Jamajka:Jamaica|JO:Jordania:Jordan|KE:Kenia:Kenya|'
    'KG:Kirgistan:Kyrgyzstan|KH:Kambodża:Cambodia|KZ:Kazachstan:Kazakhstan|LA:Laos:Laos|LB:Liban:Lebanon|LK:Sri Lanka:Sri Lanka|LY:Libia:Libya|MD:Mołdawia:Moldova|'
    'ME:Czarnogóra:Montenegro|MN:Mongolia:Mongolia|MU:Mauritius:Mauritius|MZ:Mozambik:Mozambique|NA:Namibia:Namibia|NG:Nigeria:Nigeria|NI:Nikaragua:Nicaragua|NP:Nepal:Nepal|'
    'OM:Oman:Oman|PA:Panama:Panama|PK:Pakistan:Pakistan|PY:Paragwaj:Paraguay|QA:Katar:Qatar|RW:Rwanda:Rwanda|SN:Senegal:Senegal|SV:Salwador:El Salvador|'
    'TJ:Tadżykistan:Tajikistan|TN:Tunezja:Tunisia|TT:Trynidad i Tobago:Trinidad & Tobago|TZ:Tanzania:Tanzania|UA:Ukraina:Ukraine|UG:Uganda:Uganda|UY:Urugwaj:Uruguay|'
    'UZ:Uzbekistan:Uzbekistan|VE:Wenezuela:Venezuela|VN:Wietnam:Vietnam|XK:Kosowo:Kosovo|ZM:Zambia:Zambia|ZW:Zimbabwe:Zimbabwe').split('|'))}
INF_WIEK = 4   # miesiące: starszy odczyt kraju nie trafia na stronę


def _mies_wst(m, n):
    """Miesiąc 'RRRR-MM' cofnięty o n miesięcy."""
    k = int(m[:4]) * 12 + int(m[5:7]) - 1 - n
    return f'{k // 12:04d}-{k % 12 + 1:02d}'


def _inflacja(site):
    """→ (plik, {kraj: {miesiąc: wartość}}) — kraje z odczytem nie starszym niż INF_WIEK miesięcy od najnowszego."""
    j = _j(site, 'inflacja') or {}
    S = {k: dict(_ser((j.get('c') or {}).get(k, {}).get('s'))) for k in KRAJE_INF if isinstance((j.get('c') or {}).get(k), dict)}
    S = {k: s for k, s in S.items() if s}
    nowy = max((max(s) for s in S.values()), default='')
    return j, {k: s for k, s in S.items() if max(s) >= _mies_wst(nowy, INF_WIEK)}


def _abc(t):
    """Klucz kolejności alfabetycznej z polskimi literami (Łotwa po Luksemburgu, nie na końcu)."""
    return ''.join({'ą': 'a~', 'ć': 'c~', 'ę': 'e~', 'ł': 'l~', 'ń': 'n~', 'ó': 'o~', 'ś': 's~', 'ź': 'z}', 'ż': 'z~', 'ô': 'o'}.get(x, x) for x in t.lower())


def _inflacja_reszta(j, nowy):
    """v729: kraje spoza głównej tabeli → {kraj: (miesiąc, % r/r, % rok wcześniej albo None)}; ta sama granica wieku co główna tabela."""
    R = {}
    for k in KRAJE_INF2:
        x, w = (j.get('c') or {}).get(k), (j.get('inne') or {}).get(k)
        s = dict(_ser(x.get('s'))) if isinstance(x, dict) else {}
        if s:
            m = max(s)
            R[k] = (m, s[m], s.get(_mies_wst(m, 12)))
        elif isinstance(w, list) and len(w) == 3 and isinstance(w[0], str) and len(w[0]) == 7 and w[0][4] == '-' and _num(w[1]):
            R[k] = (w[0], w[1], w[2] if _num(w[2]) else None)
    return {k: v for k, v in R.items() if v[0] >= _mies_wst(nowy, INF_WIEK)}


def t_inflacja(site, lang):
    j, S = _inflacja(site)
    if len(S) < 5 or not all(k in S for k in ('US', 'XM')):
        raise ValueError('za mało krajów')
    pl, L = lang == 'pl', 0 if lang == 'pl' else 1
    ost = {k: (max(s), s[max(s)]) for k, s in S.items()}
    rok = {k: ost[k][1] - s[_mies_wst(ost[k][0], 12)] for k, s in S.items() if _mies_wst(ost[k][0], 12) in s}
    w, n_ = sum(1 for x in rok.values() if round(x, 1) > 0), sum(1 for x in rok.values() if round(x, 1) < 0)
    op = lambda k: f'{fmt(ost[k][1], lang, 1)}% ({miesiac(ost[k][0], lang)})'   # noqa: E731
    if pl:
        tekst = [f'Inflacja — o ile procent ceny są wyższe niż rok wcześniej: USA {op("US")}, strefa euro {op("XM")}' + (f', Polska {op("PL")}' if 'PL' in S else '') + '.',
                 f'W porównaniu z odczytem sprzed roku inflacja jest wyższa w {w}, a niższa w {n_} z {len(rok)} porównanych gospodarek. Wyższa inflacja zwykle oznacza wyższe stopy procentowe na dłużej, a to wpływa na to, gdzie płynie kapitał.']
    else:
        tekst = [f'Inflation — how much higher prices are than a year earlier: United States {op("US")}, euro area {op("XM")}' + (f', Poland {op("PL")}' if 'PL' in S else '') + '.',
                 f'Compared with the reading a year earlier, inflation is higher in {w} and lower in {n_} of the {len(rok)} economies compared. Higher inflation usually means higher interest rates for longer, which affects where capital flows.']
    ost, rok = {**ost}, {**rok}
    R = _inflacja_reszta(j, max(m for m, _ in ost.values()))
    for k, (m, v, p) in R.items():
        ost[k] = (m, v)
        if p is not None:
            rok[k] = v - p

    def zm(k):
        if k not in rok:
            return ''
        x = round(rok[k], 1)
        return ' · ' + (('bez zmian w roku' if pl else 'unchanged over the year') if x == 0 else f'{"r/r" if pl else "y/y"} {"+" if x > 0 else ""}{fmt(x, lang, 1)} {"pkt proc." if pl else "pp"}')
    N = {**KRAJE_INF2, **KRAJE_INF}
    nz = lambda k: N[k][L] + ('' if ost[k][0] == max(m for m, _ in ost.values()) else f' ({miesiac(ost[k][0], lang)})')   # noqa: E731
    return {'asof': str(j.get('at') or '')[:10], 'tekst': tekst, 'tab': [(nz(k), fmt(ost[k][1], lang, 1) + '%' + zm(k)) for k in KRAJE_INF if k in S],
            'reszta': (f'{"Pozostałe kraje" if pl else "Other countries"} ({len(R)})', [(nz(k), fmt(ost[k][1], lang, 1) + '%' + zm(k)) for k in sorted(R, key=lambda k: _abc(N[k][L]))]) if R else None}


def t_stablecoiny(site, lang):
    pl = lang == 'pl'
    p = ((_j(site, 'krypto') or {}).get('stabh') or {}).get('pelne') or {}   # tylko pełne dni (ostatni dzień w toku pominięty)
    d, c = p.get('d') or {}, p.get('pct') or {}
    if not all(_num(x) for x in (p.get('cur'), d.get('7'), d.get('30'), c.get('7'), c.get('30'))) or dzien(p.get('do'), lang) == '—':
        raise ValueError('brak stanu stablecoinów')
    def mld(v, z=False):   # poniżej 100 mln — w milionach (zamiast „0,0 mld”)
        a, j = (v / 1e6, (0, ' mln USD', ' m')) if abs(v) < 1e8 else (v / 1e9, (1, ' mld USD', ' bn'))
        return ('+' if z and v > 0 else '') + (fmt(a, lang, j[0]) + j[1] if pl else usd(a, j[0]) + j[2])
    ru = lambda v: ('wzrosła' if v >= 0 else 'spadła') if pl else ('rose' if v >= 0 else 'fell')   # noqa: E731
    if pl:
        tekst = [f'W obiegu są stablecoiny powiązane z dolarem o wartości {mld(p["cur"])} ({dzien(p["do"], lang)}).',
                 f'W ciągu 7 dni ich wartość {ru(d["7"])} o {mld(abs(d["7"]))} ({pct(c["7"], lang)}), a w ciągu 30 dni {ru(d["30"])} o {mld(abs(d["30"]))} ({pct(c["30"], lang)}).',
                 'Stablecoin to cyfrowy odpowiednik dolara na rynku krypto. Gdy przybywa ich w obiegu, na rynek krypto zwykle wpływają nowe dolary; gdy ubywa — są z niego wypłacane.']
    else:
        tekst = [f'Dollar-linked stablecoins worth {mld(p["cur"])} are in circulation ({dzien(p["do"], lang)}).',
                 f'Over 7 days their value {ru(d["7"])} by {mld(abs(d["7"]))} ({pct(c["7"], lang)}), and over 30 days it {ru(d["30"])} by {mld(abs(d["30"]))} ({pct(c["30"], lang)}).',
                 'A stablecoin is a digital equivalent of the dollar on the crypto market. When more of them circulate, new dollars are usually entering crypto; when fewer do, money is being withdrawn.']
    tab = [('Razem' if pl else 'Total', mld(p['cur']))]
    e = (_j(site, 'stable-emitenci') or {}).get('emit') or {}
    for r in [r for r in (e.get('rows') or []) if isinstance(r, list) and len(r) > 5 and isinstance(r[0], str) and _num(r[2]) and _num(r[5])][:6]:
        tab.append((r[0], f'{mld(r[2])} · {"30 dni" if pl else "30 days"} {mld(r[5], True)}'))
    return {'asof': p['do'], 'tekst': tekst, 'tab': tab}


WYD = {   # te same nazwy co w kalendarzu na stronie głównej; wydarzenie spoza listy = pominięte
    'fomc': ('Decyzja Fed o stopach procentowych', 'Fed interest-rate decision'), 'fomc_min': ('Protokół z posiedzenia Fed', 'Minutes of the Fed meeting'),
    'eu_stopy': ('Decyzja EBC o stopach procentowych', 'ECB interest-rate decision'), 'uk_stopy': ('Decyzja Banku Anglii o stopach procentowych', 'Bank of England interest-rate decision'),
    'jp_stopy': ('Decyzja Banku Japonii o stopach procentowych', 'Bank of Japan interest-rate decision'), 'pl_stopy': ('Decyzja RPP o stopach procentowych w Polsce', 'Polish central bank (NBP) interest-rate decision'), 'us_pkb': ('PKB USA', 'US GDP'),
    'us_pce': ('Inflacja PCE i wydatki Amerykanów', 'PCE inflation and US consumer spending'), 'us_sprzedaz': ('Sprzedaż detaliczna w USA', 'US retail sales'),
    'us_cpi': ('Inflacja CPI w USA', 'US CPI inflation'), 'us_praca': ('Rynek pracy USA: zatrudnienie i bezrobocie', 'US jobs report: employment and unemployment'),
    'eu_cpi_flash': ('Inflacja w strefie euro: szybki szacunek', 'Euro-area inflation: flash estimate'), 'eu_cpi': ('Inflacja w strefie euro: odczyt końcowy', 'Euro-area inflation: final reading'),
    'eu_pkb_flash': ('PKB strefy euro: szybki szacunek', 'Euro-area GDP: flash estimate'), 'eu_pkb': ('PKB strefy euro i zatrudnienie: aktualizacja', 'Euro-area GDP and employment: update'),
    'eu_bezrob': ('Bezrobocie w strefie euro', 'Euro-area unemployment'), 'pl_cpi': ('Inflacja w Polsce (odczyt pełny)', 'Inflation in Poland (full reading)'),
    'pl_szybki': ('Inflacja w Polsce: szybki szacunek (zwykle tego dnia)', 'Inflation in Poland: flash estimate (usually on this day)'),
    'pl_sprzedaz': ('Sprzedaż detaliczna w Polsce', 'Retail sales in Poland'), 'pl_bezrob': ('Bezrobocie w Polsce', 'Unemployment in Poland'),
    'pl_pkb_sz': ('PKB Polski: szybki szacunek', 'Poland’s GDP: flash estimate'), 'pl_pkb': ('PKB Polski', 'Poland’s GDP'), 'pl_prod': ('Produkcja przemysłowa w Polsce', 'Industrial production in Poland'),
    'pl_praca': ('Zatrudnienie i płace w Polsce', 'Employment and wages in Poland')}
KAL_WIEK = 5   # dni: starszy plik kalendarza = strona bez terminów
TERAZ = None   # chwila budowy strony, UTC (ustawia zbuduj)


def _czas_pl(t):
    """Czas UTC → polski (zmiana czasu: ostatnia niedziela marca i października, 1:00 UTC)."""
    nd = lambda m: datetime.datetime(t.year, m, 31 - (datetime.date(t.year, m, 31).weekday() + 1) % 7, 1)   # noqa: E731
    return t + datetime.timedelta(hours=2 if nd(3) <= t < nd(10) else 1)


def t_kalendarz(site, lang):
    pl, L = lang == 'pl', 0 if lang == 'pl' else 1
    teraz = TERAZ or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    W, at = {}, []
    for n in ('kalendarz', 'kalendarz2'):
        j = _j(site, n) or {}
        a = str(j.get('at') or '')[:10]
        if dzien(a, lang) == '—' or (teraz.date() - datetime.date.fromisoformat(a)).days > KAL_WIEK:
            continue
        at.append(a)
        for x in [x for p in (j.get('e') or {}).values() if isinstance(p, list) for x in p if isinstance(x, dict)]:
            if x.get('k') in WYD and (x.get('w') in (2, 3) or x.get('r') == 'pl'):
                try:
                    t = datetime.datetime.strptime(str(x.get('t')), '%Y-%m-%dT%H:%MZ')
                except ValueError:
                    continue
                W[(t, x['k'])] = x.get('g') == 'r'
    R = [(_czas_pl(t) if pl else t, WYD[k][L], ok) for (t, k), ok in sorted(W.items()) if t >= teraz][:15]
    if len(R) < 3:
        raise ValueError('za mało terminów')
    def kiedy(t, ok):   # po angielsku skrót miesiąca: pełna data z „UTC” nie mieści się obok nazwy na telefonie (375 px)
        d = dzien(t.date().isoformat(), lang) if pl else f'{MIES["en"][t.month - 1][:3]} {t.day}, {t.year}'
        return f'{d}, {("ok. " if pl else "~") if ok else ""}{t.hour}:{t.minute:02d}' + ('' if pl else ' UTC')
    d0 = R[0][0].date()
    naj = [n for t, n, _ in R if t.date() == d0]
    if pl:
        tekst = [f'Najbliższy dzień z ważnymi wydarzeniami to {dzien(d0.isoformat(), lang)}: ' + '; '.join(naj) + '.',
                 'Po takich publikacjach kursy walut, akcji, obligacji i krypto często mocno się zmieniają. Godziny podajemy według czasu polskiego.']
    else:
        tekst = [f'The next day with major events is {dzien(d0.isoformat(), lang)}: ' + '; '.join(naj) + '.',
                 'Currencies, stocks, bonds and crypto often move sharply after such releases. Times are in UTC; ~ marks the usual release time.']
    return {'asof': max(at), 'tekst': tekst, 'tab': [(n, kiedy(t, ok)) for t, n, ok in R]}


def _data(s, lang):
    return miesiac(s, lang) if len(str(s)) == 7 else dzien(s, lang)


def wykres(w, lang):
    """w = {'n': podpis, 's': [(dzień albo miesiąc, wartość)], 'typ': 'slupki' | 'linia', 'f': wartość → tekst}. Słupki od zera (napływ w górę, odpływ w dół), linia od najniższej do
    najwyższej wartości. Opisy są zwykłym tekstem pod rysunkiem (czytelne na telefonie), a każdy punkt ma podpowiedź <title>. Mniej niż 8 punktów = bez wykresu."""
    s = [(d, v) for d, v in (w.get('s') or []) if _num(v)]
    if len(s) < 8:
        return ''
    S, H, n, f = 1000.0, 200.0, len(s), w['f']
    V = [v for _, v in s]
    g, d = max(V), min(V)
    if w['typ'] == 'slupki':
        g, d = max(g, 0), min(d, 0)
    roz = (g - d) or abs(g) or 1.0
    y = lambda v: 4 + (H - 8) * (g - v) / roz   # noqa: E731
    k = S / n
    if w['typ'] == 'slupki':
        x = ''.join(f'<rect class="{"p" if v >= 0 else "n"}" x="{i * k + k * .12:.1f}" width="{k * .76:.1f}" y="{min(y(v), y(0)):.1f}" height="{max(abs(y(v) - y(0)), 1):.1f}"/>' for i, (_, v) in enumerate(s))
        x += f'<line class="z" x1="0" x2="{S:.0f}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>'
    else:
        x = '<polyline class="l" points="' + ' '.join(f'{i * k + k / 2:.1f},{y(v):.1f}' for i, (_, v) in enumerate(s)) + '"/>'
    x += ''.join(f'<rect class="h" x="{i * k:.1f}" width="{k:.1f}" y="0" height="{H:.0f}"><title>{E(_data(t, lang))}: {E(f(v))}</title></rect>' for i, (t, v) in enumerate(s))
    mx, mn = max(s, key=lambda r: r[1]), min(s, key=lambda r: r[1])
    op = (f'Najwyżej: {f(mx[1])} ({_data(mx[0], lang)}) · najniżej: {f(mn[1])} ({_data(mn[0], lang)})' if lang == 'pl'
          else f'Highest: {f(mx[1])} ({_data(mx[0], lang)}) · lowest: {f(mn[1])} ({_data(mn[0], lang)})')
    return (f'<figure><figcaption>{E(w["n"])}</figcaption><svg viewBox="0 0 {S:.0f} {H:.0f}" preserveAspectRatio="none" role="img" aria-label="{E(w["n"])}. {E(op)}">{x}</svg>'
            f'<div class="o"><span>{E(_data(s[0][0], lang))}</span><span>{E(_data(s[-1][0], lang))}</span></div><p class="m">{E(op)}</p></figure>')


def tabela(h, lang):
    """h = {'n': nagłówek, 'k': [nazwy kolumn], 'r': [[dzień, tekst, …]]} — najnowszy dzień pierwszy."""
    if not h or not h.get('r'):
        return ''
    return (f'<h2>{E(h["n"])}</h2><table class="d"><thead><tr>' + ''.join(f'<th scope="col">{E(k)}</th>' for k in h['k']) + '</tr></thead><tbody>'
            + ''.join(f'<tr><th scope="row">{E(_data(r[0], lang))}</th>' + ''.join(f'<td>{E(c)}</td>' for c in r[1:]) + '</tr>' for r in h['r']) + '</tbody></table>' + (f'<p class="m">{E(h["u"])}</p>' if h.get('u') else ''))


WIEL_GW = {'pl': '* Liczba z poprzedniej listy portfeli. Giełda ogłosiła potem nową listę, więc skok między nimi to nie wpłata ani wypłata.',
           'en': '* Figure from the previous wallet list. The exchange later published a new list, so the jump between them is not a deposit or a withdrawal.'}   # v729


def _hist(site, slug, lang):
    """→ ([wykresy], tabela) tematu; temat bez serii = ([], None). Te same pliki i jednostki co zdania na stronie."""
    pl = lang == 'pl'
    mln = lambda v: ('+' if v > 0 else '') + (fmt(v, lang) + ' mln USD' if pl else usd(v) + ' m')   # noqa: E731
    dz, ms = ('Dzień', 'Miesiąc') if pl else ('Day', 'Month')
    if slug in ('przeplywy-etf-bitcoin', 'przeplywy-etf-ether'):
        a = (((_j(site, 'etf') or {}).get('assets') or {}).get('btc' if slug.endswith('bitcoin') else 'eth') or {}).get('day') or []
        s = [(datetime.datetime.fromtimestamp(r[0], datetime.timezone.utc).date().isoformat(), r[1]) for r in a if isinstance(r, list) and len(r) == 2 and _num(r[0]) and _num(r[1])]
        return ([{'n': 'Wpłaty minus wypłaty każdego dnia notowań' if pl else 'Deposits minus withdrawals on each trading day', 's': s[-60:], 'typ': 'slupki', 'f': mln}],
                {'n': 'Ostatnie 20 dni notowań' if pl else 'Last 20 trading days', 'k': [dz, 'Przepływ netto' if pl else 'Net flow'], 'r': [[d, mln(v)] for d, v in reversed(s[-20:])]})
    if slug == 'pieniadz-na-swiecie-m2':
        s = _ser((_j(site, 'pieniadz') or {}).get('suma'))
        f = lambda v: fmt(v / 1000, lang, 2) + ' bln USD' if pl else '$' + fmt(v / 1000, lang, 2) + ' tn'   # noqa: E731
        return ([{'n': 'Pieniądz w obiegu w czterech gospodarkach razem' if pl else 'Money in circulation in the four economies combined', 's': s[-36:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie 12 miesięcy' if pl else 'Last 12 months', 'k': [ms, 'Razem' if pl else 'Total'], 'r': [[d, f(v)] for d, v in reversed(s[-12:])]})
    if slug == 'strach-i-chciwosc-krypto':
        s = _ser(((_j(site, 'krypto') or {}).get('fng') or {}).get('d'))
        f = lambda v: fmt(v, lang)   # noqa: E731
        return ([{'n': 'Wskaźnik dzień po dniu (0–100)' if pl else 'Index day by day (0–100)', 's': s[-90:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie 14 dni' if pl else 'Last 14 days', 'k': [dz, 'Wskaźnik' if pl else 'Index'], 'r': [[d, f(v)] for d, v in reversed(s[-14:])]})
    if slug == 'cena-zlota-i-fundusze':
        s = _ser(((_j(site, 'surowce-hist') or {}).get('d') or {}).get('gold'))
        f = lambda v: fmt(v, lang) + ' USD' if pl else '$' + fmt(v, lang)   # noqa: E731
        return ([{'n': 'Cena uncji złota przez pół roku' if pl else 'Price of an ounce of gold over half a year', 's': s[-125:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie 10 dni notowań' if pl else 'Last 10 trading days', 'k': [dz, 'Cena uncji' if pl else 'Price per ounce'], 'r': [[d, f(v)] for d, v in reversed(s[-10:])]})
    if slug == 'kapital-do-polski':
        p = (_j(site, 'polska-dlug') or {}).get('pos') or {}
        m, z = p.get('m') or [], (p.get('s') or {}).get('zagr') or []
        s = [(a, b / 1000) for a, b in zip(m, z) if _num(b)] if len(m) == len(z) else []
        f = lambda v: fmt(v, lang, 1) + ' mld zł' if pl else 'PLN ' + fmt(v, lang, 1) + ' bn'   # noqa: E731
        return ([{'n': 'Polskie obligacje w rękach zagranicy' if pl else 'Polish government bonds held by foreigners', 's': s[-60:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie 12 miesięcy' if pl else 'Last 12 months', 'k': [ms, 'Stan na koniec miesiąca' if pl else 'End of month'], 'r': [[d, f(v)] for d, v in reversed(s[-12:])]})
    if slug == 'zagraniczni-inwestorzy-rynki-wschodzace':
        o = _j(site, 'obce') or {}
        R = [(nz[0 if pl else 1], _ser(x, k)) for nz, x, k in ((('Indie', 'India'), (o.get('in') or {}).get('d'), 1), (TWN2, _tw_druga(o), 1),
                                                               (('Korea Południowa', 'South Korea'), (_j(site, 'korea-dzien') or {}).get('d'), 4))]
        R = [(n, s) for n, s in R if len(s) >= 20]
        D = sorted({d for _, s in R for d, _ in s[-10:]}, reverse=True)[:10]
        return ([{'n': n + (' — zakupy minus sprzedaż akcji, każda sesja' if pl else ' — purchases minus sales of shares, each session'), 's': s[-60:], 'typ': 'slupki', 'f': mln} for n, s in R],
                {'n': 'Ostatnie sesje' if pl else 'Latest sessions', 'k': [dz] + [n for n, _ in R], 'r': [[d] + [mln(dict(s)[d]) if d in dict(s) else '—' for _, s in R] for d in D]} if R else None)
    if slug == 'wieloryby-bitcoin':
        L_ = {g: [r for r in L if isinstance(r, list) and len(r) > 2 and _num(r[2])] for g, L in ((_j(site, 'wieloryby-btc') or {}).get('hist') or {}).items() if isinstance(L, list)}
        h = {g: {r[0]: r[2] for r in L} for g, L in L_.items()}
        stare = {(g, r[0]) for g, L in L_.items() for r in L if r[3:4] != max(L)[3:4]}   # v729: dni policzone z innej listy portfeli niż dzisiejsza (giełdy ogłaszają nową co miesiąc)
        G = sorted(h)
        D = sorted(set.intersection(*(set(x) for x in h.values()))) if h else []   # tylko dni, w których odczytaliśmy wszystkie giełdy
        f = lambda v: fmt(v, lang) + ' BTC'   # noqa: E731
        return ([{'n': 'Największe portfele giełd razem' if pl else 'Largest exchange wallets combined', 's': [(d, sum(h[g][d] for g in G)) for d in D if all((g, d) not in stare for g in G)][-90:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie dni' if pl else 'Latest days', 'k': [dz] + G, 'r': [[d] + [f(h[g][d]) + (' *' if (g, d) in stare else '') for g in G] for d in reversed(D[-14:])],
                 'u': (WIEL_GW[lang] if any((g, d) in stare for g in G for d in D[-14:]) else '')} if len(D) >= 2 else None)
    if slug == 'inflacja-na-swiecie':
        S = _inflacja(site)[1]
        G = [(k, KRAJE_INF[k][0 if pl else 1]) for k in (('PL', 'US', 'XM') if pl else ('US', 'XM', 'PL')) if k in S]
        f = lambda v: fmt(v, lang, 1) + '%'   # noqa: E731
        D = sorted({m for k, _ in G for m in S[k]}, reverse=True)[:12]
        return ([{'n': n + (' — inflacja rok do roku' if pl else ' — inflation, year on year'), 's': sorted(S[k].items()), 'typ': 'linia', 'f': f} for k, n in G],
                {'n': 'Ostatnie 12 miesięcy' if pl else 'Last 12 months', 'k': [ms] + [n for _, n in G], 'r': [[m] + [f(S[k][m]) if m in S[k] else '—' for k, _ in G] for m in D]})
    if slug == 'stablecoiny-w-obiegu':
        o = (_j(site, 'krypto') or {}).get('stabh') or {}
        s = [(d, v) for d, v in _ser(o.get('dd')) if d <= str((o.get('pelne') or {}).get('do') or '')]   # bez dnia w toku
        f = lambda v: fmt(v / 1e9, lang, 1) + ' mld USD' if pl else '$' + fmt(v / 1e9, lang, 1) + ' bn'   # noqa: E731
        z = lambda a, b: ('+' if a > b else '') + (fmt((a - b) / 1e6, lang) + ' mln USD' if pl else usd((a - b) / 1e6) + ' m')   # noqa: E731
        return ([{'n': 'Wartość stablecoinów w obiegu przez pół roku' if pl else 'Value of stablecoins in circulation over half a year', 's': s[-182:], 'typ': 'linia', 'f': f}],
                {'n': 'Ostatnie 14 dni' if pl else 'Last 14 days', 'k': [dz, 'W obiegu' if pl else 'In circulation', 'Zmiana w dniu' if pl else 'Daily change'],
                 'r': [[s[i][0], f(s[i][1]), z(s[i][1], s[i - 1][1]) if (datetime.date.fromisoformat(s[i][0]) - datetime.date.fromisoformat(s[i - 1][0])).days == 1 else '—'] for i in range(len(s) - 1, max(len(s) - 15, 0), -1)]})
    return [], None


def historia(site, slug, lang):
    """HTML wykresów i tabeli oraz zakres dat „od/do” do danych strukturalnych; kłopot z danymi = pusto (zdania i liczby strony zostają)."""
    try:
        W, h = _hist(site, slug, lang)
        x = ''.join(wykres(w, lang) for w in W)
        s = [d for w in W for d, _ in w['s']] if x else []
        return x + tabela(h, lang), f'{min(s)}/{max(s)}' if s else None
    except Exception as e:
        print(f'historia {slug}: {e}')
        return '', None


OBL_N = {'OTS': ('na 3 miesiące', '3 months'), 'ROR': ('na rok', '1 year'), 'DOR': ('na 2 lata', '2 years'), 'TOS': ('na 3 lata', '3 years'), 'COI': ('na 4 lata', '4 years'),
         'EDO': ('na 10 lat', '10 years'), 'ROS': ('na 6 lat, rodzinne', '6 years, family'), 'ROD': ('na 12 lat, rodzinne', '12 years, family')}
OBL_DNI = 5   # dni nowego miesiąca, przez które pokazujemy jeszcze ofertę poprzedniego; potem strona bez liczb


def t_obligacje(site, lang):
    """v636: oferta detalicznych obligacji skarbowych na ten miesiąc — ile zostaje po podatku i jak to wygląda przy obecnej inflacji."""
    o = (_j(site, 'polska-dlug') or {}).get('of') or {}
    pl, L, P = lang == 'pl', 0 if lang == 'pl' else 1, {p['k']: p for p in o['poz'] if p['k'] in OBL_N}
    if o['asof'] < ((TERAZ or datetime.datetime.now()) - datetime.timedelta(days=OBL_DNI)).strftime('%Y-%m'):
        raise ValueError('stara oferta')
    z = [k for k in OBL_N if k in P and k not in ('ROS', 'ROD')]
    po = {k: P[k]['r1'] * (1 - KALK['belka'] / 100) for k in P}
    f2 = lambda x: fmt(x, lang, 2)   # noqa: E731
    lo, hi = min(z, key=lambda k: P[k]['r1']), max(z, key=lambda k: P[k]['r1'])
    m = miesiac(o['asof'], lang)
    tekst = ([f'Oferta na {m}: oprocentowanie na start od {f2(P[lo]["r1"])}% ({OBL_N[lo][0]}) do {f2(P[hi]["r1"])}% ({OBL_N[hi][0]}) w skali roku. Od odsetek państwo pobiera 19% podatku — w tabeli jest też liczba po podatku.'] if pl else
             [f'Offer for {m}: starting rates from {f2(P[lo]["r1"])}% ({OBL_N[lo][1]}) to {f2(P[hi]["r1"])}% ({OBL_N[hi][1]}) a year. Interest is taxed at 19% — the table also shows the rate after tax.'])
    s = _inflacja(site)[1].get('PL')
    if s:
        mi, n = max(s), sum(1 for k in z if round(po[k], 2) > s[max(s)])
        iv = f'{fmt(s[mi], lang, 1)}%'
        tekst.append(f'Ceny w Polsce są o {iv} wyższe niż rok wcześniej ({miesiac(mi, lang)}). Na start po podatku więcej niż ta inflacja daje {n} z {len(z)} rodzajów obligacji dostępnych dla każdego. Nikt nie wie, jaka inflacja będzie za rok.' if pl else
                     f'Prices in Poland are {iv} higher than a year earlier ({miesiac(mi, lang)}). At the start, {n} of the {len(z)} bond types open to everyone pay more than that after tax. Nobody knows what inflation will be in a year.')
    tekst.append('Obligacje na 4 i 10 lat od drugiego roku płacą tyle, ile wynosi inflacja, plus stały dodatek. Obligacje na rok i 2 lata co miesiąc idą za stopą NBP. Na 3 miesiące i 3 lata oprocentowanie się nie zmienia. Rodzinne są tylko dla osób z programu 800 plus.' if pl else
                 'From the second year the 4-year and 10-year bonds pay inflation plus a fixed margin. The 1-year and 2-year bonds follow the Polish central bank rate every month. The 3-month and 3-year rates are fixed. Family bonds are only for people in the 800 plus child benefit programme.')

    def n_(k):
        b, mz = P[k]['b'], P[k]['mz']
        d = '' if not b else (', potem ' if pl else ', then ') + (('inflacja' if pl else 'inflation') if b == 'cpi' else ('stopa NBP' if pl else 'central bank rate')) + (f' + {f2(mz)}%' if mz else '')
        return f'{OBL_N[k][L][0].upper()}{OBL_N[k][L][1:]} ({k}){d}'
    return {'asof': str(o.get('at') or '')[:10], 'tekst': tekst, 'tab': [(n_(k), f'{f2(P[k]["r1"])}% · {"po podatku" if pl else "after tax"} {f2(po[k])}%') for k in OBL_N if k in P]}


TEMATY = [  # (adres, funkcja, karta w aplikacji, {lang: (tytuł, nagłówek, opis stały)})
    ('przeplywy-etf-bitcoin', t_etf, 'c-etf', {
        'pl': ('Przepływy ETF bitcoina dziś — napływy i odpływy', 'Przepływy funduszy ETF na bitcoina', 'Ile pieniędzy wpływa do funduszy ETF na bitcoina w USA i ile z nich wypływa — dzień po dniu.'),
        'en': ('Bitcoin ETF flows today — inflows and outflows', 'Bitcoin ETF flows', 'How much money flows into and out of US spot bitcoin ETFs — day by day.')}),
    ('przeplywy-etf-ether', t_etf_eth, 'c-etf', {
        'pl': ('Przepływy ETF ether dziś — napływy i odpływy', 'Przepływy funduszy ETF na ether', 'Ile pieniędzy wpływa do funduszy ETF na ether w USA i ile z nich wypływa — dzień po dniu.'),
        'en': ('Ether ETF flows today — inflows and outflows', 'Ether ETF flows', 'How much money flows into and out of US spot ether ETFs — day by day.')}),
    ('stopy-procentowe-swiat', t_stopy, '', {
        'pl': ('Stopy procentowe banków centralnych świata dziś', 'Stopy procentowe banków centralnych', 'Aktualne stopy procentowe głównych banków centralnych świata i ich zmiana w ciągu roku.'),
        'en': ('Central bank interest rates around the world today', 'Central bank interest rates', 'Current policy rates of the main central banks and their change over the past year.')}),
    ('kapital-do-polski', t_polska, '', {
        'pl': ('Kapitał zagraniczny w Polsce — obligacje, inwestycje, środki z UE', 'Kapitał zagraniczny w Polsce', 'Ile polskich obligacji mają inwestorzy z zagranicy, ile inwestują w Polsce i ile pieniędzy wypłaciła Unia Europejska.'),
        'en': ('Foreign capital in Poland — bonds, investment, EU funds', 'Foreign capital in Poland', 'How many Polish government bonds foreign investors hold, how much they invest in Poland and how much the EU has paid out.')}),
    ('cena-zlota-i-fundusze', t_zloto, '', {
        'pl': ('Cena złota dziś i złoto w funduszach', 'Cena złota i złoto w funduszach', 'Ile kosztuje uncja złota, jak zmieniła się cena i czy największe fundusze kupują złoto, czy je sprzedają.'),
        'en': ('Gold price today and gold held by funds', 'Gold price and gold held by funds', 'What an ounce of gold costs, how the price has changed and whether the largest funds are adding or shedding gold.')}),
    ('zagraniczni-inwestorzy-rynki-wschodzace', t_zagranica, '', {
        'pl': ('Zagraniczni inwestorzy na giełdach: Indie, Tajwan, Korea, Brazylia', 'Zagraniczni inwestorzy na rynkach wschodzących', 'Czy zagraniczny kapitał napływa na giełdy Indii, Tajwanu, Korei Południowej i Brazylii, czy z nich odpływa.'),
        'en': ('Foreign investor flows: India, Taiwan, South Korea, Brazil stocks', 'Foreign investors in emerging markets', 'Whether foreign capital is flowing into or out of the stock markets of India, Taiwan, South Korea and Brazil.')}),
    ('wieloryby-bitcoin', t_wieloryby, 'c-wieloryby-btc', {
        'pl': ('Wieloryby bitcoina — największe portfele giełd', 'Wieloryby bitcoina na giełdach', 'Ile bitcoinów trzymają największe portfele giełd i czy monety wypływają, czy wpływają.'),
        'en': ('Bitcoin whales — largest exchange wallets', 'Bitcoin whales on exchanges', 'How many bitcoins the largest exchange wallets hold and whether coins are leaving or arriving.')}),
    ('pieniadz-na-swiecie-m2', t_m2, 'g-m2', {
        'pl': ('Pieniądz na świecie (M2) — USA, strefa euro, Japonia, Wielka Brytania', 'Pieniądz na świecie (M2)', 'Ile pieniędzy jest w obiegu w największych gospodarkach i jak szybko go przybywa.'),
        'en': ('Global money supply (M2) — US, euro area, Japan, UK', 'Global money supply (M2)', 'How much money circulates in the largest economies and how fast it grows.')}),
    ('strach-i-chciwosc-krypto', t_fng, 'c-fg', {
        'pl': ('Indeks strachu i chciwości krypto dziś', 'Indeks strachu i chciwości (krypto)', 'Nastrój inwestorów na rynku krypto od 0 do 100 — dziś i w ostatnich 30 dniach.'),
        'en': ('Crypto Fear & Greed Index today', 'Crypto Fear & Greed Index', 'Investor mood in crypto from 0 to 100 — today and over the last 30 days.')}),
    ('inflacja-na-swiecie', t_inflacja, '', {
        'pl': ('Inflacja na świecie — Polska, USA, strefa euro i inne kraje', 'Inflacja na świecie', 'Aktualna inflacja w Polsce, w największych gospodarkach i w kilkudziesięciu innych krajach oraz jej zmiana w ciągu roku.'),
        'en': ('Inflation around the world — US, euro area, Poland and more', 'Inflation around the world', 'Current inflation in the largest economies, in Poland and in dozens of other countries, and how it has changed over the year.')}),
    ('obligacje-skarbowe-oprocentowanie', t_obligacje, '', {
        'pl': ('Obligacje skarbowe — oprocentowanie w tym miesiącu i ile zostaje po podatku', 'Obligacje skarbowe: ile zostaje po podatku', 'Aktualne oprocentowanie detalicznych obligacji skarbowych, zysk po podatku i porównanie z inflacją.'),
        'en': ('Polish retail treasury bonds — current rates and what is left after tax', 'Polish treasury bonds: what is left after tax', 'Current rates of Polish retail treasury bonds, the return after tax and a comparison with inflation.')}),
    ('stablecoiny-w-obiegu', t_stablecoiny, 'c-emit', {
        'pl': ('Stablecoiny w obiegu — USDT, USDC i inne, stan na dziś', 'Stablecoiny w obiegu', 'Ile cyfrowych dolarów (stablecoinów) jest w obiegu i czy ich przybywa, czy ubywa.'),
        'en': ('Stablecoin supply today — USDT, USDC and others', 'Stablecoins in circulation', 'How many digital dollars (stablecoins) are in circulation and whether the amount is growing or shrinking.')}),
    ('kalendarz-ekonomiczny', t_kalendarz, 'g-kalendarz', {
        'pl': ('Kalendarz ekonomiczny — decyzje banków centralnych i ważne dane', 'Kalendarz ekonomiczny', 'Najbliższe decyzje banków centralnych i publikacje danych, które mogą poruszyć rynkami.'),
        'en': ('Economic calendar — central bank decisions and key data', 'Economic calendar', 'Upcoming central bank decisions and data releases that can move markets.')}),
]
ADR_EN = {'przeplywy-etf-bitcoin': 'bitcoin-etf-flows', 'przeplywy-etf-ether': 'ether-etf-flows', 'stopy-procentowe-swiat': 'central-bank-interest-rates',
          'kapital-do-polski': 'foreign-capital-in-poland', 'cena-zlota-i-fundusze': 'gold-price-and-fund-holdings',
          'zagraniczni-inwestorzy-rynki-wschodzace': 'foreign-investors-emerging-markets',
          'wieloryby-bitcoin': 'bitcoin-whales', 'pieniadz-na-swiecie-m2': 'global-money-supply-m2',
          'strach-i-chciwosc-krypto': 'crypto-fear-and-greed',
          'obligacje-skarbowe-oprocentowanie': 'polish-treasury-bonds-rates',
          'inflacja-na-swiecie': 'inflation-around-the-world', 'stablecoiny-w-obiegu': 'stablecoin-supply', 'kalendarz-ekonomiczny': 'economic-calendar'}
TXT = {'pl': {'nd': 'Dane chwilowo niedostępne — aktualne liczby są na pełnej stronie.', 'go': 'Otwórz pełną kartę z wykresami', 'akt': 'Dane z dnia', 'spr': 'Sprawdzone', 'home': 'Strona główna',
              'hub_t': 'Kalkulatory i dane dla inwestora — CapitalFlowAI', 'hub_h': 'Kalkulatory i dane dla inwestora', 'hub_n': 'Policz i sprawdź', 'hub_l': 'Liczby na dziś',
              'hub_d': 'Bezpłatne narzędzia i dane: odkładanie co miesiąc, podatek, IKE, IKZE i OKI, inflacja, kurs złotego, obligacje skarbowe, fundusze ETF, złoto, stopy procentowe, bitcoin i nastroje rynku. Dane z oficjalnych źródeł, każda liczba z datą.',
              'disc': 'Obserwacja, nie prognoza. To nie jest porada inwestycyjna ani rekomendacja. © 2027 CapitalFlowAI. Wszelkie prawa zastrzeżone.', 'inne': 'Inne tematy', 'lng': 'English version'},
       'en': {'nd': 'Data temporarily unavailable — current figures are on the full page.', 'go': 'Open the full card with charts', 'akt': 'Data as of', 'spr': 'Checked', 'home': 'Home',
              'hub_t': 'Calculators and data for investors — CapitalFlowAI', 'hub_h': 'Calculators and data for investors', 'hub_n': 'Calculate and check', 'hub_l': 'Today’s numbers',
              'hub_d': 'Free tools and data: monthly investing, Polish investment tax and IKE, IKZE, OKI accounts, inflation, the zloty exchange rate, treasury bonds, ETFs, gold, interest rates, bitcoin and market mood. Data from official sources, every number dated.',
              'disc': 'Observation, not a forecast. This is not investment advice or a recommendation. © 2027 CapitalFlowAI. All rights reserved.', 'inne': 'Other topics', 'lng': 'Wersja polska'}}
CSS = ('summary{cursor:pointer;padding:8px 0;font-weight:600}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0b0d12;color:#e8eaf0}'
       'main{max-width:760px;margin:0 auto;padding:24px 18px 48px}a{color:#4da3ff}h1{font-size:26px;line-height:1.25;margin:.4em 0}'
       'table{border-collapse:collapse;width:100%;margin:14px 0}td{padding:8px 6px;border-bottom:1px solid #262b36}td:last-child{text-align:right;font-weight:600;white-space:nowrap}'
       '.m{color:#9aa3b2;font-size:14px}.b{display:inline-block;margin:14px 0;padding:10px 16px;border-radius:10px;background:#1f6feb;color:#fff;text-decoration:none}'
       'nav a{margin-right:12px}ul{padding-left:20px}h2{font-size:19px;margin:1.6em 0 .4em}figure{margin:20px 0}figcaption{font-weight:600}svg{display:block;width:100%;height:190px;margin:8px 0 4px}.o{display:flex;justify-content:space-between;color:#9aa3b2;font-size:13px}figure .m{margin:4px 0 0}'
       '.p{fill:#30d158}.n{fill:#ff453a}.l{fill:none;stroke:#4da3ff;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round}.z{stroke:#9aa3b2;stroke-width:1;vector-effect:non-scaling-stroke}.h{fill:transparent}.h:hover{fill:rgba(128,140,160,.25)}'
       '.d th{padding:8px 6px;border-bottom:1px solid #262b36;text-align:right;font-weight:600}.d td{text-align:right;font-weight:400;white-space:normal;font-variant-numeric:tabular-nums}.d th:first-child{text-align:left;font-weight:400}.d thead th{color:#9aa3b2;font-size:14px}@media (max-width:374px){td:last-child{white-space:normal}}'
       '@media (prefers-color-scheme:light){body{background:#fff;color:#111}a{color:#0a58ca}.b{color:#fff}td,.d th{border-color:#e3e6ec}.m,.o,.d thead th{color:#5b6372}.p{fill:#248a3d}.n{fill:#d70015}.l{stroke:#0a66d6}}')


def adres(slug, lang):
    return f'/{lang}/' + (slug if lang == 'pl' else ADR_EN[slug]) + '/'


def strona(lang, tytul, opis, kan, alt, tresc, ld):
    ldj = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')   # tekst danych nie zamknie znacznika script
    hl = ''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{u}">' for l, u in alt) + (f'<link rel="alternate" hreflang="x-default" href="{BASE}{dict(alt)["en"]}">' if 'x-default' not in dict(alt) else '')
    return (f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; style-src \'unsafe-inline\'; img-src \'self\'">'
            f'<title>{E(tytul)}</title><meta name="description" content="{E(opis)}"><link rel="canonical" href="{BASE}{kan}">{hl}'
            f'<link rel="alternate" type="application/rss+xml" title="CapitalFlowAI" href="/{lang}/rss.xml">'
            f'<link rel="icon" href="/img/favicon.svg" type="image/svg+xml"><meta property="og:type" content="website"><meta property="og:site_name" content="CapitalFlowAI">'
            f'<meta property="og:title" content="{E(tytul)}"><meta property="og:description" content="{E(opis)}"><meta property="og:url" content="{BASE}{kan}">'
            f'<meta property="og:image" content="{BASE}/img/og.png"><meta name="twitter:card" content="summary_large_image">'
            f'<script type="application/ld+json">{ldj}</script><style>{CSS}</style></head>'
            f'<body><main>{tresc}</main></body></html>\n')


# ---------- v619: „Tydzień w liczbach” (data/tygodnie.json) i kanał RSS ----------
TYG_KAT = {'pl': 'tydzien', 'en': 'week'}
TYG_TXT = {
    'pl': {'h': 'Tydzień w liczbach', 'opis': 'Co tydzień jedna strona z liczbami: przepływy funduszy ETF, zmiana ceny bitcoina, giełd i złota oraz zakupy zagranicznych inwestorów.',
           'pop': 'Poprzedni tydzień', 'nast': 'Następny tydzień', 'wst': 'Liczby z ostatnich dni mogą się jeszcze nieznacznie zmienić.', 'wsz': 'Wszystkie tygodnie'},
    'en': {'h': 'The week in numbers', 'opis': 'One page of numbers every week: ETF flows, the change in the price of bitcoin, stock markets and gold, and purchases by foreign investors.',
           'pop': 'Previous week', 'nast': 'Next week', 'wst': 'Figures for the last few days may still change slightly.', 'wsz': 'All weeks'}}


def zakres(od, do, lang):
    """Daty tygodnia: „14–20 grudnia 2026”, „30 listopada – 6 grudnia 2026”; „December 14–20, 2026”, „November 30 – December 6, 2026”."""
    a, b = datetime.date.fromisoformat(od), datetime.date.fromisoformat(do)
    M = MIES[lang]
    if lang == 'pl':
        if (a.year, a.month) == (b.year, b.month):
            return f'{a.day}–{b.day} {M[b.month - 1]} {b.year}'
        return f'{a.day} {M[a.month - 1]}{" " + str(a.year) if a.year != b.year else ""} – {b.day} {M[b.month - 1]} {b.year}'
    if (a.year, a.month) == (b.year, b.month):
        return f'{M[b.month - 1]} {a.day}–{b.day}, {b.year}'
    return f'{M[a.month - 1]} {a.day}{", " + str(a.year) if a.year != b.year else ""} – {M[b.month - 1]} {b.day}, {b.year}'


def tygodnie(site):
    """Poprawne wiersze archiwum tygodni, najstarszy pierwszy (zły wpis pomijamy)."""
    out = []
    for t in (_j(site, 'tygodnie') or {}).get('t') or []:
        try:
            datetime.date.fromisoformat(t['od']); datetime.date.fromisoformat(t['do'])
            if isinstance(t['m'], dict) and len(t['id']) == 8 and t['id'][4:6] == '-W' and (t['id'][:4] + t['id'][6:]).isdigit():
                out.append(t)
        except (TypeError, KeyError, ValueError):
            continue
    return sorted(out, key=lambda t: t['od'])


def adres_tyg(t, lang):
    return f'/{lang}/{TYG_KAT[lang]}/{t["id"].lower()}/'


def tydzien_tresc(t, lang):
    """(zdania, tabelka) jednego tygodnia; liczba, której nie ma, jest pomijana."""
    pl, m = lang == 'pl', t['m']
    v = lambda k: m.get(k) if _num(m.get(k)) else None   # noqa: E731
    kw = lambda x: ((('+' if x > 0 else '') + fmt(x, lang) + ' mln USD') if pl else (('+' if x > 0 else '') + usd(x) + ' m'))   # noqa: E731
    z, tab = [], []
    for k, n in (('etf_btc', ('bitcoina', 'bitcoin')), ('etf_eth', ('ether', 'ether'))):
        x = v(k)
        if x is not None:
            z.append(f'{"Do funduszy ETF na" if x >= 0 else "Z funduszy ETF na"} {n[0]} w USA {"napłynęło" if x >= 0 else "odpłynęło"} {fmt(abs(x), lang)} mln USD.' if pl
                     else f'${fmt(abs(x), lang)} million {"flowed into" if x >= 0 else "flowed out of"} US spot {n[1]} ETFs.')
            tab.append((f'Fundusze ETF na {n[0]}' if pl else f'US {n[1]} ETFs', kw(x)))
    ceny = [(k, p, e) for k, p, e in (('btc', 'bitcoin', 'bitcoin'), ('eth', 'ether', 'ether'), ('sp', 'S&P 500', 'S&P 500'), ('wig20', 'WIG20', 'WIG20'), ('zloto', 'złoto', 'gold')) if v(k) is not None]
    if ceny:
        z.append(('Zmiana w tygodniu: ' if pl else 'Change over the week: ') + ', '.join(f'{p if pl else e} {pct(v(k), lang)}' for k, p, e in ceny) + '.')
        if v('btc_c') is not None:
            z.append(f'Na koniec tygodnia bitcoin kosztował {fmt(v("btc_c"), lang)} USD.' if pl else f'At the end of the week bitcoin cost ${fmt(v("btc_c"), lang)}.')
        tab += [((p[0].upper() + p[1:]) if pl else (e[0].upper() + e[1:]), pct(v(k), lang)) for k, p, e in ceny]
    zag = [(k, p, e) for k, p, e in (('in', 'Indie', 'India'), ('tw', 'Tajwan', 'Taiwan'), ('kr', 'Korea Południowa', 'South Korea')) if v(k) is not None]
    if zag:
        z.append(('Zagraniczni inwestorzy na giełdach (zakupy minus sprzedaż): ' if pl else 'Foreign investors in stock markets (purchases minus sales): ') + ', '.join(f'{p if pl else e} {kw(v(k))}' for k, p, e in zag) + '.')
        tab += [(('Zagranica — ' + p) if pl else (f'Foreign investors — {e}'), kw(v(k))) for k, p, e in zag]
    if v('fng') is not None:
        z.append(f'Indeks strachu i chciwości rynku krypto na koniec tygodnia: {fmt(v("fng"), lang)} na 100.' if pl else f'Crypto Fear & Greed Index at the end of the week: {fmt(v("fng"), lang)} out of 100.')
        tab.append(('Strach i chciwość (krypto)' if pl else 'Fear & Greed (crypto)', fmt(v('fng'), lang)))
    return z, tab


def strony_tygodni(site):
    """Strony /pl/tydzien/…, /en/week/… i ich spisy. → wpisy mapy strony [(adres, data, pary języków)] (bez archiwum = pusta lista, bez stron)."""
    T = tygodnie(site)
    mapa = []
    if not T:
        return mapa
    for lang in JEZ:
        X, Y, inny = TXT[lang], TYG_TXT[lang], 'en' if lang == 'pl' else 'pl'
        spis_u = f'/{lang}/{TYG_KAT[lang]}/'
        spis_alt = [(l, f'/{l}/{TYG_KAT[l]}/') for l in JEZ]
        li = []
        for i, t in enumerate(T):
            z, tab = tydzien_tresc(t, lang)
            u, alt, zk = adres_tyg(t, lang), [(l, adres_tyg(t, l)) for l in JEZ], zakres(t['od'], t['do'], lang)
            h1 = f'{Y["h"]}: {zk}'
            sas = [(T[i - 1], Y['pop'])] if i else []
            sas += [(T[i + 1], Y['nast'])] if i + 1 < len(T) else []
            tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › <a href="{spis_u}">{Y["h"]}</a> · <a href="{adres_tyg(t, inny)}">{X["lng"]}</a></nav><h1>{E(h1)}</h1>'
                     + ''.join(f'<p>{E(p)}</p>' for p in z) + '<table>' + ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in tab) + '</table>'
                     + ('' if t.get('z') else f'<p class="m">{Y["wst"]}</p>') + f'<a class="b" href="/?lang={lang}">{X["home"]}</a><p class="m">{X["disc"]}</p><p>'
                     + ' · '.join(f'<a href="{adres_tyg(s, lang)}">{n}</a>' for s, n in sas) + '</p>')
            ld = {'@context': 'https://schema.org', '@type': 'Dataset', 'name': h1, 'description': ' '.join(z)[:4900], 'url': BASE + u, 'inLanguage': lang, 'isAccessibleForFree': True,
                  'temporalCoverage': f'{t["od"]}/{t["do"]}', 'dateModified': t['do'], 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}}
            _zapisz(site, u, strona(lang, f'{h1} | CapitalFlowAI', ' '.join(z)[:300], u, alt, tresc, ld))
            mapa.append((u, t['do'], alt))
            li.append(f'<li><a href="{u}">{E(zk)}</a> — {E(z[0])}</li>')
        # v654: ostatni tydzień w całości na górze spisu (z, tab, zk — po pętli z ostatniego tygodnia)
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> · <a href="{dict(spis_alt)[inny]}">{X["lng"]}</a></nav><h1>{Y["h"]}</h1><h2>{E(zk)}</h2>' + ''.join(f'<p>{E(p)}</p>' for p in z)
                 + '<table>' + ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in tab) + '</table>' + ('' if T[-1].get('z') else f'<p class="m">{Y["wst"]}</p>')
                 + f'<h2>{Y["wsz"]}</h2><ul>' + ''.join(reversed(li))
                 + f'</ul><a class="b" href="/?lang={lang}">{X["home"]}</a><p class="m">{X["disc"]}</p>')
        ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': Y['h'], 'url': BASE + spis_u, 'inLanguage': lang, 'description': Y['opis']}
        _zapisz(site, spis_u, strona(lang, f'{Y["h"]} | CapitalFlowAI', Y['opis'], spis_u, spis_alt, tresc, ld))
        mapa.append((spis_u, T[-1]['do'], spis_alt))
    return mapa


def _zapisz(site, u, tekst):
    p = os.path.join(site, u.strip('/'))
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(tekst)


RSS_TEMATY = ('przeplywy-etf-bitcoin', 'przeplywy-etf-ether', 'zagraniczni-inwestorzy-rynki-wschodzace', 'cena-zlota-i-fundusze')   # codzienne liczby; reszta zmienia się rzadko


def rss(site, lang, wpisy):
    """/pl/rss.xml, /en/rss.xml (RSS 2.0): ostatni stan tematów codziennych (wpisy) i 12 ostatnich tygodni. guid = adres + dzień danych — czytnik nie powtarza wpisu."""
    X, Y = TXT[lang], TYG_TXT[lang]
    poz = [(d, h + ' — ' + dzien(d, lang), u, o) for d, h, u, o in wpisy]
    for t in tygodnie(site)[-12:]:
        poz.append((t['do'], f'{Y["h"]}: {zakres(t["od"], t["do"], lang)}', adres_tyg(t, lang), ' '.join(tydzien_tresc(t, lang)[0])))
    D, MM = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'), [m[:3] for m in MIES['en']]
    def data(s):   # RFC 822 — zawsze po angielsku
        d = datetime.date.fromisoformat(s)
        return f'{D[d.weekday()]}, {d.day:02d} {MM[d.month - 1]} {d.year} 00:00:00 +0000'
    x = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
         f'<title>{E(X["hub_t"])}</title><link>{BASE}/{lang}/</link><description>{E(X["hub_d"])}</description><language>{lang}</language>'
         f'<atom:link href="{BASE}/{lang}/rss.xml" rel="self" type="application/rss+xml"/>']
    for d, h, u, o in sorted(poz, key=lambda p: (p[0], p[1]), reverse=True):
        x.append(f'<item><title>{E(h)}</title><link>{BASE}{u}</link><guid isPermaLink="false">{BASE}{u}#{d}</guid><pubDate>{data(d)}</pubDate><description>{E(o)}</description></item>')
    x.append('</channel></rss>')
    with open(os.path.join(site, lang, 'rss.xml'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(x) + '\n')


# ---------- v634: kalkulator „ile zostaje po podatku” ----------
# Zasady na 2027 rok: IKE — M.P. 2026 poz. 1081; IKZE — M.P. 2026 poz. 1062; warunki wypłat — Dz.U. 2026 poz. 91 (art. 34 i 34a); OKI — Dz.U. 2026 poz. 1098 (art. 23, 25, 26, 43).
# Raz w roku, po ogłoszeniu limitów (październik–listopad), zmienić liczby, „rok” i „at”; kontrola przypomina od 1 grudnia.
KALK = {'rok': 2027, 'at': '2026-12-19', 'belka': 19, 'ike': 30099, 'ikze': 12039.6, 'ikze_dg': 18059.4, 'ikze_pod': 10, 'oki_st': 0.85, 'oki_zw': {'pl': 100000, 'osz': 25000, 'sw': 0}}
KALK_W = {'start': 10000, 'mies': 500, 'lata': 20, 'zysk': 6, 'rodz': 'pl', 'pit': 12, 'dg': False}   # przykład na stronie i wartości na start
NARZ_ZNAK = '<!--narzedzia-->'   # v641: miejsce na odnośniki do pozostałych narzędzi (narzedzia_odnosniki)
KALK_ADR = {'pl': '/pl/ile-zostaje-po-podatku-ike-ikze-oki/', 'en': '/en/poland-investment-tax-calculator-ike-ikze-oki/'}
KALK_TXT = {
    'pl': {'tyt': 'Kalkulator: ile zostaje po podatku — zwykłe konto, IKE, IKZE i OKI w 2027 roku', 'h': 'Ile zostaje po podatku: zwykłe konto, IKE, IKZE, OKI',
           'opis': 'Wpisz kwotę, czas i zakładany zysk. Zobacz, ile zostanie po podatku na zwykłym koncie, IKE, IKZE i nowym osobistym koncie inwestycyjnym (OKI).',
           'rok': 'Zasady na {r} rok', 'wst': 'Od 1 stycznia 2027 jest w Polsce nowe konto: OKI. Na każdym koncie podatek liczy się inaczej. Te same wpłaty i ten sam zysk dają więc na koniec inną kwotę.',
           'start': 'Kwota na start (zł)', 'mies': 'Dopłata co miesiąc (zł)', 'lata': 'Ile lat', 'zysk': 'Zakładany zysk rocznie (%)', 'rodz': 'W co inwestujesz (ważne dla OKI)', 'pit': 'Twoja stawka PIT (ważna dla IKZE)',
           'r': {'pl': 'Polskie akcje, obligacje i ich fundusze', 'osz': 'Lokaty, konta, obligacje skarbowe', 'sw': 'Akcje i fundusze zagraniczne'},
           'dg': 'Prowadzę działalność gospodarczą (wyższy limit IKZE)', 'blad': 'Wpisz liczbę w każdym polu.', 'wp': 'Razem wpłacone',
           'n': {'zw': 'Zwykłe konto', 'ike': 'IKE', 'ikze': 'IKZE', 'oki': 'OKI'}, 'pod': 'Podatek: {x}.', 'zwrot': 'W kwocie jest zwrot z PIT: {x}.', 'nad': 'Ponad roczny limit: {x} wpłat policzone jak na zwykłym koncie.',
           'war': 'Najważniejsze warunki', 'w': [
               ('Zwykłe konto', 'Podatek 19% od zysku, gdy sprzedajesz. Przy stracie nie ma podatku. Pieniądze wypłacasz, kiedy chcesz.'),
               ('IKE', 'Bez podatku, gdy wypłacasz po 60. roku życia (albo po 55., jeśli masz już prawo do emerytury) i wpłacałeś w co najmniej 5 różnych latach albo ponad połowę wpłat zrobiłeś co najmniej 5 lat przed wypłatą. Przy wcześniejszej wypłacie: 19% od zysku. Limit wpłat w 2027 roku: 30 099 zł.'),
               ('IKZE', 'Wpłatę odliczasz od dochodu w PIT. Po 65. roku życia i wpłatach w co najmniej 5 latach płacisz 10% od całej wypłaty. Przy wcześniejszej wypłacie cała kwota dolicza się do dochodu. Limit w 2027 roku: 12 039,60 zł, a dla prowadzących działalność 18 059,40 zł.'),
               ('OKI', 'Nie ma 19% od zysku. Płacisz co roku 0,85% (stawka na 2027 rok) od wartości konta ponad kwotę wolną — także w roku straty. Pieniądze wypłacasz, kiedy chcesz. Podatek rozliczasz sam do 31 maja następnego roku.')],
           'ok_h': 'Kwota wolna w OKI zależy od tego, co kupujesz', 'ok': [
               'Do 100 000 zł: akcje spółek z kapitałem w złotych, obligacje w złotych oraz fundusze, które mają co najmniej 70% takich aktywów.',
               'W tym najwyżej 25 000 zł: lokaty, konta oszczędnościowe i detaliczne obligacje skarbowe.',
               'Bez kwoty wolnej: reszta, na przykład większość funduszy na akcje świata. Podatek liczy się od pierwszej złotówki.',
               'Przy zysku niższym niż około 4,5% w danym roku 0,85% od wartości to więcej niż 19% od tego zysku.'],
           'uw_h': 'O czym pamiętać', 'uw': 'Zysk jest tu taki sam każdego roku, a w życiu raz jest, raz go nie ma. Rachunek nie obejmuje opłat, inflacji ani przyszłych zmian przepisów. Limity i stawki z 2027 roku są użyte dla całego okresu; stawka OKI w kolejnych latach zależy od stopy NBP. Na zwykłym koncie podatek jest policzony raz, na końcu — przy lokatach pobiera się go co roku, więc zostaje trochę mniej.',
           'pryw': 'Wpisane liczby zostają w Twojej przeglądarce. Nic nie wysyłamy.', 'go': 'Zobacz, co dziś dzieje się na rynkach',
           'prz': 'Przykład: {s} na start i {m} co miesiąc przez {l} lat, zysk {z}% rocznie, polskie aktywa, PIT {p}%. Wpłacone razem: {w}.', 'th': ('Konto', 'Zostaje', 'Podatek')},
    'en': {'tyt': 'Poland investment tax calculator 2027 — standard account, IKE, IKZE and OKI', 'h': 'What is left after tax in Poland: standard account, IKE, IKZE, OKI',
           'opis': 'Enter an amount, a time span and an assumed return. See what is left after tax on a standard account, IKE, IKZE and the new personal investment account (OKI).',
           'rok': 'Rules for {r}', 'wst': 'From 1 January 2027 there is a new account in Poland: OKI. Each account is taxed differently, so the same deposits and the same return end in a different amount.',
           'start': 'Starting amount (PLN)', 'mies': 'Monthly deposit (PLN)', 'lata': 'Years', 'zysk': 'Assumed return per year (%)', 'rodz': 'What you invest in (matters for OKI)', 'pit': 'Your income tax rate (matters for IKZE)',
           'r': {'pl': 'Polish shares, bonds and their funds', 'osz': 'Deposits, savings, treasury bonds', 'sw': 'Foreign shares and funds'},
           'dg': 'I am self-employed (higher IKZE limit)', 'blad': 'Enter a number in every field.', 'wp': 'Total paid in',
           'n': {'zw': 'Standard account', 'ike': 'IKE', 'ikze': 'IKZE', 'oki': 'OKI'}, 'pod': 'Tax: {x}.', 'zwrot': 'Includes an income tax refund of {x}.', 'nad': 'Above the yearly limit: {x} of deposits counted as on a standard account.',
           'war': 'Key conditions', 'w': [
               ('Standard account', '19% tax on the gain when you sell. No tax on a loss. You can withdraw at any time.'),
               ('IKE', 'No tax if you withdraw after the age of 60 (or 55 with pension rights) and paid in during at least 5 different years, or made more than half of the deposits at least 5 years before the withdrawal. Earlier withdrawal: 19% on the gain. Deposit limit in 2027: PLN 30,099.'),
               ('IKZE', 'Deposits reduce your taxable income. After the age of 65 and with deposits in at least 5 years you pay 10% on the whole withdrawal. On an earlier withdrawal the whole amount is added to your income. Limit in 2027: PLN 12,039.60, or PLN 18,059.40 for the self-employed.'),
               ('OKI', 'No 19% tax on gains. Each year you pay 0.85% (the 2027 rate) on the account value above the tax-free amount — also in a year with a loss. You can withdraw at any time. You file the tax yourself by 31 May of the following year.')],
           'ok_h': 'The OKI tax-free amount depends on what you buy', 'ok': [
               'Up to PLN 100,000: shares of companies with share capital in zloty, bonds in zloty, and funds holding at least 70% of such assets.',
               'Of which no more than PLN 25,000: term deposits, savings accounts and retail treasury bonds.',
               'No tax-free amount: everything else, for example most funds investing in world shares. Tax applies from the first zloty.',
               'With a return below about 4.5% in a given year, 0.85% of the value is more than 19% of that gain.'],
           'uw_h': 'Keep in mind', 'uw': 'The return here is the same every year; in real life it is not. The calculation leaves out fees, inflation and future changes in the law. The 2027 limits and rates are used for the whole period; later OKI rates depend on the NBP rate. On a standard account the tax is counted once, at the end — on term deposits it is taken every year, so a little less is left.',
           'pryw': 'The numbers you enter stay in your browser. Nothing is sent.', 'go': 'See what is happening on the markets today',
           'prz': 'Example: {s} to start and {m} every month for {l} years, a {z}% return per year, Polish assets, {p}% income tax. Total paid in: {w}.', 'th': ('Account', 'What is left', 'Tax')}}
KALK_CSS = ('form.k{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 14px;margin:18px 0}.k label{display:block;font-size:14px;color:#9aa3b2}.k .s{grid-column:1/-1}'
            '.k input:not([type=checkbox]),.k select{box-sizing:border-box;width:100%;min-height:44px;margin-top:4px;padding:8px 10px;font:inherit;font-size:16px;color:#e8eaf0;background:transparent;border:1px solid #5b6372;border-radius:8px}'
            '.k select option{color:#111;background:#fff}.k [aria-invalid=true]{border-color:#ff453a}.k .c{display:flex;gap:10px;align-items:center;min-height:44px}.k input[type=checkbox]{width:20px;height:20px;flex:none;accent-color:#1f6feb}'
            '.kr{margin:0 0 16px}.kr b{font-weight:600}.kr div{display:flex;justify-content:space-between;gap:12px}.kr strong{white-space:nowrap;font-variant-numeric:tabular-nums}.kr i{display:block;height:10px;margin:6px 0;border-radius:5px;background:#4da3ff}.kr .m{margin:0}'
            '@media (max-width:420px){form.k{grid-template-columns:minmax(0,1fr)}}@media (prefers-color-scheme:light){.k label{color:#5b6372}.k input:not([type=checkbox]),.k select{border-color:#8b93a1;color:#111}.kr i{background:#0a66d6}}')


def kalk(w, p=None):
    """Ten sam rachunek co kalkulator.js: {wp, zw, ike, ikze, oki} — n = ile zostaje po podatku, p = podatek, nad = wpłaty ponad roczny limit, zwrot = suma zwrotów z PIT."""
    p = p or KALK
    n, r, B = w['lata'] * 12, (1 + w['zysk'] / 100) ** (1 / 12) - 1, p['belka'] / 100

    def konto(lim):
        a = z = wa = wz = rok = 0.0
        for m in range(n):
            rok = 0.0 if m % 12 == 0 else rok
            d = w['mies'] + (w['start'] if m == 0 else 0)
            x = min(d, max(0.0, lim - rok))
            rok += x; wa += x; wz += d - x
            a = (a + x) * (1 + r); z = (z + d - x) * (1 + r)
        pz = max(0.0, z - wz) * B
        return a, z - pz, pz, wa, wz
    zw, ike, iz = konto(0), konto(p['ike']), konto(p['ikze_dg' if w['dg'] else 'ikze'])
    zwrot, pw = iz[3] * w['pit'] / 100, iz[0] * p['ikze_pod'] / 100
    v = pod = s = 0.0
    for m in range(n):
        v += w['mies'] + (w['start'] if m == 0 else 0)
        s += v; v *= 1 + r; s += v
        if m % 12 == 11:   # średnia wartość konta w roku ponad kwotę wolną × stawka
            x = max(0.0, s / 24 - p['oki_zw'][w['rodz']]) * p['oki_st'] / 100
            v -= x; pod += x; s = 0.0
    return {'wp': zw[4], 'zw': {'n': zw[1], 'p': zw[2]}, 'ike': {'n': ike[0] + ike[1], 'p': ike[2], 'nad': ike[4]},
            'ikze': {'n': iz[0] - pw + iz[1] + zwrot, 'p': pw + iz[2], 'nad': iz[4], 'zwrot': zwrot}, 'oki': {'n': v, 'p': pod}}


def _zl(x, lang):
    return fmt(x, lang) + '\u00a0zł' if lang == 'pl' else 'PLN\u00a0' + fmt(x, lang)


def strony_kalkulatora(site):
    """v634: strony /pl/… i /en/… z kalkulatorem i jego skrypt /kalkulator.js; zwraca wpisy mapy strony. Bez JavaScriptu zostaje policzony przykład i warunki."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalkulator.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(site, 'kalkulator.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    o, alt = kalk(KALK_W), [(l, KALK_ADR[l]) for l in JEZ]
    for lang in JEZ:
        K, T, u = KALK_TXT[lang], TXT[lang], KALK_ADR[lang]
        atr = lambda x: E(json.dumps(x, ensure_ascii=False), quote=True)   # noqa: E731
        pole = lambda k, krok: f'<label>{E(K[k])}<input id="k-{k}" type="text" inputmode="{krok}" autocomplete="off" value="{KALK_W[k]}"></label>'   # noqa: E731
        form = (f'<form class="k" id="kalk" data-p="{atr(KALK)}" data-t="{atr({k: K[k] for k in ("pod", "zwrot", "nad")})}">' + pole('start', 'decimal') + pole('mies', 'decimal') + pole('lata', 'numeric') + pole('zysk', 'decimal')
                + f'<label class="s">{E(K["rodz"])}<select id="k-rodz">' + ''.join(f'<option value="{k}"{" selected" if k == KALK_W["rodz"] else ""}>{E(v)}</option>' for k, v in K['r'].items()) + '</select></label>'
                + f'<label class="s">{E(K["pit"])}<select id="k-pit">' + ''.join(f'<option value="{k}"{" selected" if k == KALK_W["pit"] else ""}>{k}%</option>' for k in (12, 19, 32)) + '</select></label>'
                + f'<label class="s c"><input type="checkbox" id="k-dg">{E(K["dg"])}</label></form><p id="k-blad" role="alert" hidden>{E(K["blad"])}</p>')
        mx = max(o[k]['n'] for k in K['n'])
        opis = lambda k: ' '.join([K['pod'].format(x=_zl(o[k]['p'], lang))] + ([K['zwrot'].format(x=_zl(o[k]['zwrot'], lang))] if o[k].get('zwrot', 0) > 0 else []) + ([K['nad'].format(x=_zl(o[k]['nad'], lang))] if o[k].get('nad', 0) > 0.5 else []))   # noqa: E731
        wyn = (f'<section aria-live="polite"><p>{E(K["wp"])}: <b id="k-wp">{_zl(o["wp"], lang)}</b></p>'
               + ''.join(f'<div class="kr"><div><b>{E(v)}</b><strong id="k-n-{k}">{_zl(o[k]["n"], lang)}</strong></div><i id="k-b-{k}" style="width:{o[k]["n"] / mx * 100:.1f}%"></i><p class="m" id="k-o-{k}">{E(opis(k))}</p></div>' for k, v in K['n'].items()) + '</section>')
        prz = K['prz'].format(s=_zl(KALK_W['start'], lang), m=_zl(KALK_W['mies'], lang), l=KALK_W['lata'], z=KALK_W['zysk'], p=KALK_W['pit'], w=_zl(o['wp'], lang))
        inne = ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY)
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(K["h"])} · <a href="{KALK_ADR["en" if lang == "pl" else "pl"]}">{T["lng"]}</a></nav>'
                 f'<h1>{E(K["h"])}</h1><p class="m">{E(K["rok"].format(r=KALK["rok"]))}</p><p>{E(K["wst"])}</p>{form}{wyn}<p class="m">{E(K["pryw"])}</p>'
                 f'<h2>{E(K["war"])}</h2>' + ''.join(f'<p><b>{E(a)}.</b> {E(b)}</p>' for a, b in K['w'])
                 + f'<h2>{E(K["ok_h"])}</h2><ul>' + ''.join(f'<li>{E(x)}</li>' for x in K['ok']) + '</ul>'
                 + f'<p>{E(prz)}</p><table class="d"><thead><tr>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in K['th']) + '</tr></thead><tbody>'
                 + ''.join(f'<tr><th scope="row">{E(v)}</th><td>{_zl(o[k]["n"], lang)}</td><td>{_zl(o[k]["p"], lang)}</td></tr>' for k, v in K['n'].items()) + '</tbody></table>'
                 + f'<h2>{E(K["uw_h"])}</h2><p>{E(K["uw"])}</p><a class="b" href="/?lang={lang}">{E(K["go"])}</a><p class="m">{T["disc"]}</p><h2>{T["inne"]}</h2><ul>{NARZ_ZNAK}{inne}</ul><script src="/kalkulator.js"></script>')
        ld = [{'@context': 'https://schema.org', '@type': 'WebApplication', 'name': K['h'], 'description': K['opis'], 'url': BASE + u, 'inLanguage': lang, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
               'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN'}, 'dateModified': KALK['at'], 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': K['h'], 'item': BASE + u}]}]
        _zapisz(site, u, strona(lang, K['tyt'] + ' | CapitalFlowAI', K['opis'], u, alt, tresc, ld).replace('</style></head>', KALK_CSS + '</style></head>', 1))
    return [(KALK_ADR[l], KALK['at'], alt) for l in JEZ]


# --- v639: kalkulator inflacji — urzędowy miesięczny wskaźnik cen w Polsce od 1999 r. (część sdds.cpi pliku polska-2, 1998 = 100); ten sam rachunek w narzedzia/inflacja.js
INF_ADR = {'pl': '/pl/kalkulator-inflacji/', 'en': '/en/poland-inflation-calculator/'}
INF_OD = 1999
INF_W = {'kwota': 10000, 'lat': 10}   # przykład na stronie: tyle zł tyle lat temu
INF_LATA = 15                          # tyle ostatnich pełnych lat w tabeli „ceny w ciągu roku”
INF_TXT = {
    'pl': {'tyt': 'Kalkulator inflacji w Polsce — ile warte są dziś pieniądze sprzed lat', 'h': 'Kalkulator inflacji: ile warte są dziś pieniądze sprzed lat',
           'opis': 'Wpisz kwotę i miesiąc od 1999 roku. Zobaczysz, ile dziś potrzeba, żeby kupić to samo, i ile straciła gotówka.',
           'dane': 'Ceny do: {m}', 'kwota': 'Kwota w złotych', 'mc': 'Miesiąc', 'rok': 'Rok',
           'dzis': 'Żeby kupić to samo, dziś potrzeba', 'sila': 'Ta sama gotówka kupuje dziś tyle, co wtedy', 'zm': 'Zmiana wartości gotówki trzymanej w domu', 'sr': 'Ceny rosły średnio co roku o',
           'zysk': 'Tyle rocznie musiała dawać lokata, żeby nie stracić (przy podatku 19%)',
           'blad': 'Wpisz kwotę, np. 1000.', 'brak': 'Dla tego miesiąca nie ma jeszcze danych.', 'pryw': 'Liczy się tylko w Twojej przeglądarce. Nic nie wysyłamy i nie zapisujemy.',
           'prz': 'Przykład: {a} ({m}) to dziś {b}. Ceny wzrosły w tym czasie o {p}%.',
           't1': 'Ile dziś warte jest 100 zł sprzed lat', 'th1': ('Kiedy', 'Dziś potrzeba', 'Ceny wzrosły o'), 't2': 'O ile rosły ceny w kolejnych latach', 'th2': ('Rok', 'Od grudnia do grudnia'),
           'uw': 'To średnia cen zakupów wszystkich gospodarstw w Polsce. Twoje wydatki mogły drożeć szybciej albo wolniej. Dawna inflacja nie mówi, jaka będzie następna.', 'go': 'Otwórz CapitalFlowAI'},
    'en': {'tyt': 'Poland inflation calculator — what past money is worth today', 'h': 'Poland inflation calculator: what past money is worth today',
           'opis': 'Enter an amount and a month since 1999. See how much you need today to buy the same things and how much cash has lost.',
           'dane': 'Prices up to: {m}', 'kwota': 'Amount in Polish zloty', 'mc': 'Month', 'rok': 'Year',
           'dzis': 'To buy the same today you need', 'sila': 'The same cash today buys what this bought then', 'zm': 'Change in the value of cash kept at home', 'sr': 'Prices rose on average each year by',
           'zysk': 'A deposit had to pay this much a year not to lose value (with 19% tax)',
           'blad': 'Enter an amount, e.g. 1000.', 'brak': 'There is no data for this month yet.', 'pryw': 'Calculated only in your browser. We do not send or store anything.',
           'prz': 'Example: {a} ({m}) equals {b} today. Prices rose by {p}% over that time.',
           't1': 'What 100 zloty from the past is worth today', 'th1': ('When', 'Needed today', 'Prices rose by'), 't2': 'How much prices rose year by year', 'th2': ('Year', 'December to December'),
           'uw': 'This is the average for the purchases of all households in Poland. Your own spending may have risen faster or slower. Past inflation does not tell what comes next.', 'go': 'Open CapitalFlowAI'}}


def inf_szereg(site):
    """→ (wartości wskaźnika od 1999-01 miesiąc po miesiącu, 'RRRR-MM' ostatniego) albo wyjątek (dziura, zła wartość, data niezgodna z długością)."""
    c = ((_j(site, 'polska-2') or {}).get('sdds') or {}).get('cpi') or {}
    v, a = c.get('v'), str(c.get('asof') or '')
    if c.get('od') != f'{INF_OD}-01' or not isinstance(v, list) or len(v) < 300 or not all(_num(x) and 50 <= x <= 2000 for x in v):
        raise ValueError('brak wskaźnika cen')
    if a != f'{INF_OD + (len(v) - 1) // 12}-{(len(v) - 1) % 12 + 1:02d}':
        raise ValueError('data wskaźnika cen nie pasuje do liczby miesięcy')
    return v, a


def inf_licz(v, i, kwota, belka=None):
    """Ten sam rachunek co inflacja.js: {dzis, sila, zm, sr, zysk}; i — numer miesiąca od stycznia 1999; miesiąc bez danych = None. Średnia roczna dopiero od pełnego roku."""
    n = len(v) - 1
    if not 0 <= i <= n:
        return None
    w, lat = v[n] / v[i], (n - i) / 12
    sr = (w ** (1 / lat) - 1) * 100 if lat >= 1 else None
    return {'dzis': kwota * w, 'sila': kwota / w, 'zm': (1 / w - 1) * 100, 'sr': sr, 'zysk': sr / (1 - (KALK['belka'] if belka is None else belka) / 100) if sr is not None and sr > 0 else None}


def strony_inflacji(site):
    """v639: strony PL/EN z kalkulatorem inflacji i skrypt /inflacja.js; zwraca wpisy mapy strony. Bez pliku danych strona zostaje (stały adres), ale bez liczb."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inflacja.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(site, 'inflacja.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    try:
        v, a = inf_szereg(site)
    except Exception as e:
        print(f'inflacja (bez liczb): {e}'); v, a = None, None
    alt, dzis = [(l, INF_ADR[l]) for l in JEZ], (TERAZ or datetime.datetime.now()).date().isoformat()
    for lang in JEZ:
        K, T, u = INF_TXT[lang], TXT[lang], INF_ADR[lang]
        inne = ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY)
        zl = lambda x: fmt(x, lang, 2) + '\u00a0zł' if lang == 'pl' else 'PLN\u00a0' + fmt(x, lang, 2)   # noqa: E731
        pr = lambda x: '—' if x is None else fmt(x, lang, 1) + '%'   # noqa: E731
        if v:
            n = len(v) - 1
            ost, i0 = INF_OD + n // 12, n - 12 * INF_W['lat']
            mies = lambda i: f'{INF_OD + i // 12}-{i % 12 + 1:02d}'   # noqa: E731
            o = inf_licz(v, i0, INF_W['kwota'])
            opcje = lambda L, w: ''.join(f'<option value="{k}"{" selected" if k == w else ""}>{E(str(t))}</option>' for k, t in L)   # noqa: E731
            dane = E(json.dumps({'od': INF_OD, 'belka': KALK['belka'], 'v': v}, separators=(',', ':')), quote=True)
            form = (f'<form class="k" id="infl" data-p="{dane}"><label class="s">{E(K["kwota"])}<input id="i-kwota" type="text" inputmode="decimal" autocomplete="off" value="{INF_W["kwota"]}"></label>'
                    f'<label>{E(K["mc"])}<select id="i-mc">{opcje([(k + 1, t) for k, t in enumerate(MIES_M[lang])], i0 % 12 + 1)}</select></label>'
                    f'<label>{E(K["rok"])}<select id="i-rok">{opcje([(y, y) for y in range(ost, INF_OD - 1, -1)], INF_OD + i0 // 12)}</select></label></form>'
                    f'<p id="i-blad" role="alert" hidden>{E(K["blad"])}</p><p id="i-brak" role="alert" hidden>{E(K["brak"])}</p>')
            wyn = '<section aria-live="polite">' + ''.join(f'<div class="kr"><div><span>{E(K[k])}</span><strong id="i-{k}">{f(o[k])}</strong></div></div>' for k, f in (('dzis', zl), ('sila', zl), ('zm', pr), ('sr', pr), ('zysk', pr))) + '</section>'
            T1 = [n - 12 * k for k in (1, 3, 5, 10, 15, 20) if n - 12 * k >= 0] + [0]
            t1 = ''.join(f'<tr><th scope="row">{E(miesiac(mies(i), lang))}</th><td>{zl(inf_licz(v, i, 100)["dzis"])}</td><td>{pr((v[n] / v[i] - 1) * 100)}</td></tr>' for i in T1)
            G = [(y, (v[(y - INF_OD) * 12 + 11] / v[(y - INF_OD) * 12 - 1] - 1) * 100) for y in range(ost, INF_OD, -1) if (y - INF_OD) * 12 + 11 <= n][:INF_LATA]
            t2 = ''.join(f'<tr><th scope="row">{y}</th><td>{pr(x)}</td></tr>' for y, x in G)
            gl = lambda t: '<thead><tr>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in t) + '</tr></thead>'   # noqa: E731
            srodek = (f'<p class="m">{E(K["dane"].format(m=miesiac(a, lang)))}</p><p>{E(K["opis"])}</p>{form}{wyn}<p class="m">{E(K["pryw"])}</p>'
                      + f'<p>{E(K["prz"].format(a=_zl(INF_W["kwota"], lang), m=miesiac(mies(i0), lang), b=zl(o["dzis"]), p=fmt((v[n] / v[i0] - 1) * 100, lang, 1)))}</p>'
                      + f'<h2>{E(K["t1"])}</h2><table class="d">{gl(K["th1"])}<tbody>{t1}</tbody></table><h2>{E(K["t2"])}</h2><table class="d">{gl(K["th2"])}<tbody>{t2}</tbody></table><p>{E(K["uw"])}</p>')
        else:
            srodek = f'<p>{E(K["opis"])}</p><p>{T["nd"]}</p>'
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(K["h"])} · <a href="{INF_ADR["en" if lang == "pl" else "pl"]}">{T["lng"]}</a></nav><h1>{E(K["h"])}</h1>{srodek}'
                 + f'<a class="b" href="/?lang={lang}">{E(K["go"])}</a><p class="m">{T["disc"]}</p><h2>{T["inne"]}</h2><ul>{NARZ_ZNAK}{inne}</ul>'
                 + ('<script src="/inflacja.js"></script>' if v else ''))
        ld = [{'@context': 'https://schema.org', '@type': 'WebApplication', 'name': K['h'], 'description': K['opis'], 'url': BASE + u, 'inLanguage': lang, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
               'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN'}, 'dateModified': dzis, 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': K['h'], 'item': BASE + u}]}]
        _zapisz(site, u, strona(lang, K['tyt'] + ' | CapitalFlowAI', K['opis'], u, alt, tresc, ld).replace('</style></head>', KALK_CSS + '.kr span{flex:1}</style></head>', 1))
    return [(INF_ADR[l], dzis, alt) for l in JEZ]


# --- v640: wpływ kursu złotego na zagraniczne inwestycje — średnie miesięczne kursy od 1999 r. (data/kursy-pln.json); ten sam rachunek w narzedzia/waluta.js
WAL_ADR = {'pl': '/pl/wplyw-kursu-zlotego-na-inwestycje/', 'en': '/en/zloty-exchange-rate-impact-calculator/'}
WAL_KODY = ('USD', 'EUR', 'GBP', 'CHF')
WAL_W = {'kwota': 10000, 'proc': 20, 'lat': 4, 'wal': 'USD'}   # przykład na stronie
WAL_TXT = {
    'pl': {'tyt': 'Wpływ kursu złotego na zagraniczne inwestycje — kalkulator', 'h': 'Zagraniczna inwestycja w złotych: ile dała cena, a ile kurs',
           'opis': 'Wpisz kwotę, walutę i miesiąc zakupu. Zobaczysz, ile z wyniku to zmiana ceny, a ile zmiana kursu złotego.',
           'dane': 'Kursy do: {m} (średnia miesiąca)', 'kwota': 'Kwota w złotych', 'wal': 'Waluta inwestycji', 'mc': 'Miesiąc zakupu', 'rok': 'Rok zakupu', 'proc': 'O ile % zmieniła się cena w tej walucie',
           'w': {'USD': 'dolar (USD)', 'EUR': 'euro (EUR)', 'GBP': 'funt (GBP)', 'CHF': 'frank (CHF)'},
           'dzis': 'Dziś w złotych to', 'cena': 'Zmiana przez cenę inwestycji', 'kurs': 'Zmiana przez kurs złotego', 'zk': 'Kurs: wtedy → dziś', 'prog': 'Przy takiej zmianie ceny wychodzi się na zero w złotych',
           'blad': 'Wpisz liczby, np. kwotę 10000 i zmianę ceny 20 albo -15.', 'brak': 'Dla tego miesiąca nie ma jeszcze danych.', 'pryw': 'Liczy się tylko w Twojej przeglądarce. Nic nie wysyłamy i nie zapisujemy.',
           't1': 'O ile zmienił się kurs do złotego', 'th1': 'Od kiedy', 'p1': 'Plus oznacza, że waluta zdrożała i zagraniczna inwestycja jest warta więcej złotych. Minus działa odwrotnie.',
           't2': 'Jak mocno kurs potrafi się zmienić w rok', 'th2': ('Waluta', 'Najwięcej w górę', 'Najwięcej w dół'), 'p2': 'Największe zmiany w ciągu 12 miesięcy od 1999 roku. W nawiasie miesiąc, w którym się skończyły.',
           't4': 'Waluta mocno zdrożała. Co było potem?', 'th4': ('Waluta', 'Po 1 miesiącu', 'Po 3 miesiącach', 'Po 12 miesiącach'), 'z4': '{u} z {n} ({p}%)', 'few4': 'za mało przypadków',
           'p4': 'Od 1999 roku były miesiące, w których waluta zdrożała o co najmniej {p}%. Tabela pokazuje, ile razy później była jeszcze droższa.',
           'q4': 'Wynik blisko 50% znaczy, że sam skok kursu nie mówił, co będzie dalej. Im mniej przypadków, tym mniej pewny wynik.', 'o4': 'Ostatni pełny miesiąc ({m}) wobec poprzedniego: {l}.',
           'h3': 'Fundusze z dopiskiem „hedged”', 'p3': 'Dopisek „PLN hedged” oznacza, że fundusz ogranicza wpływ kursu złotego. Dopisek „EUR hedged” dotyczy kursu do euro, a nie do złotego.',
           'uw': 'To kursy średnie z całych miesięcy. W banku i u brokera kurs jest inny, a wymiana zwykle kosztuje. Dawne zmiany kursu nie mówią, jakie będą następne.', 'go': 'Otwórz CapitalFlowAI'},
    'en': {'tyt': 'How the zloty exchange rate changes foreign investments — calculator', 'h': 'Foreign investment in zloty: how much came from price and how much from the exchange rate',
           'opis': 'Enter an amount, a currency and the month of purchase. See how much of the result is price and how much is the zloty exchange rate.',
           'dane': 'Exchange rates up to: {m} (monthly average)', 'kwota': 'Amount in Polish zloty', 'wal': 'Investment currency', 'mc': 'Month of purchase', 'rok': 'Year of purchase', 'proc': 'Price change in that currency, %',
           'w': {'USD': 'US dollar (USD)', 'EUR': 'euro (EUR)', 'GBP': 'pound (GBP)', 'CHF': 'Swiss franc (CHF)'},
           'dzis': 'Worth today in zloty', 'cena': 'Change from the investment price', 'kurs': 'Change from the zloty exchange rate', 'zk': 'Exchange rate: then → today', 'prog': 'Price change at which you break even in zloty',
           'blad': 'Enter numbers, e.g. amount 10000 and price change 20 or -15.', 'brak': 'There is no data for this month yet.', 'pryw': 'Calculated only in your browser. We do not send or store anything.',
           't1': 'How exchange rates against the zloty have changed', 'th1': 'Since', 'p1': 'Plus means the currency became more expensive, so a foreign investment is worth more zloty. Minus works the other way.',
           't2': 'How much the rate can change in one year', 'th2': ('Currency', 'Largest rise', 'Largest fall'), 'p2': 'The largest 12-month changes since 1999. The month in brackets is when they ended.',
           't4': 'A currency jumped. What happened next?', 'th4': ('Currency', 'After 1 month', 'After 3 months', 'After 12 months'), 'z4': '{u} of {n} ({p}%)', 'few4': 'too few cases',
           'p4': 'Since 1999 there were months when a currency rose by at least {p}% against the zloty. The table shows how many times it later cost even more.',
           'q4': 'A result close to 50% means that the jump alone did not tell what came next. The fewer the cases, the less certain the result.', 'o4': 'Last full month ({m}) against the previous one: {l}.',
           'h3': 'Funds marked “hedged”', 'p3': '“PLN hedged” means the fund limits the effect of the zloty exchange rate. “EUR hedged” is about the rate against the euro, not the zloty.',
           'uw': 'These are averages of whole months. Banks and brokers use different rates, and exchanging money usually costs something. Past changes do not tell what comes next.', 'go': 'Open CapitalFlowAI'}}


def wal_szereg(site):
    """→ ({waluta: [zł za jednostkę od 1999-01 miesiąc po miesiącu]}, 'RRRR-MM' ostatniego) albo wyjątek (brak waluty, różna długość, zła wartość, data niezgodna z długością)."""
    j = _j(site, 'kursy-pln') or {}
    w, a = j.get('w') if isinstance(j.get('w'), dict) else {}, str(j.get('asof') or '')
    n = len(w.get('USD') or [])
    if j.get('od') != f'{INF_OD}-01' or n < 300 or any(not isinstance(w.get(k), list) or len(w[k]) != n or not all(_num(x) and 1 <= x <= 12 for x in w[k]) for k in WAL_KODY):
        raise ValueError('brak kursów złotego')
    if a != f'{INF_OD + (n - 1) // 12}-{(n - 1) % 12 + 1:02d}':
        raise ValueError('data kursów nie pasuje do liczby miesięcy')
    return {k: w[k] for k in WAL_KODY}, a


def wal_potem(site):
    """v664: część a3.pln pliku dzis-hist (co było po mocnym wzroście kursu) albo None, gdy jej brak lub jest niepełna."""
    b = ((_j(site, 'dzis-hist') or {}).get('a3') or {}).get('pln')
    try:
        return b if b['p'] > 0 and all([e['h'] for e in b['w'][k]] == [1, 3, 12] and all(0 <= e.get('u', 0) <= e['n'] for e in b['w'][k]) for k in WAL_KODY) else None
    except (KeyError, TypeError, AttributeError):
        return None


def wal_licz(a, i, kwota, proc):
    """Ten sam rachunek co waluta.js: {dzis, cena, kurs, k0, k1, zk, prog}; dzis = kwota + cena + kurs. Miesiąc bez danych = None."""
    n = len(a) - 1
    if not 0 <= i <= n:
        return None
    k, c = a[n] / a[i], 1 + proc / 100
    return {'dzis': kwota * c * k, 'cena': kwota * proc / 100, 'kurs': kwota * c * (k - 1), 'k0': a[i], 'k1': a[n], 'zk': (k - 1) * 100, 'prog': (1 / k - 1) * 100}


def _zn(x, lang, d):
    """Liczba ze znakiem (+ / −); zero po zaokrągleniu bez znaku."""
    s = fmt(x, lang, d)
    return '+' + s if x > 0 and any(z in '123456789' for z in s) else s


def strony_waluty(site):
    """v640: strony PL/EN z kalkulatorem wpływu kursu złotego i skrypt /waluta.js; zwraca wpisy mapy strony. Bez pliku danych strona zostaje (stały adres), ale bez liczb."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'waluta.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(site, 'waluta.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    try:
        W, a = wal_szereg(site)
    except Exception as e:
        print(f'kurs złotego (bez liczb): {e}'); W, a = None, None
    alt, dzis = [(l, WAL_ADR[l]) for l in JEZ], (TERAZ or datetime.datetime.now()).date().isoformat()
    for lang in JEZ:
        K, T, u = WAL_TXT[lang], TXT[lang], WAL_ADR[lang]
        inne = ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY)
        zl = lambda x: fmt(x, lang, 2) + '\u00a0zł' if lang == 'pl' else 'PLN\u00a0' + fmt(x, lang, 2)   # noqa: E731
        zlz = lambda x: _zn(x, lang, 2) + '\u00a0zł' if lang == 'pl' else _zn(x, lang, 2)[:-len(fmt(abs(x), lang, 2))] + 'PLN\u00a0' + fmt(abs(x), lang, 2)   # noqa: E731 — znak przed „PLN”
        if W:
            n = len(W['USD']) - 1
            ost, i0 = INF_OD + n // 12, n - 12 * WAL_W['lat']
            mies = lambda i: miesiac(f'{INF_OD + i // 12}-{i % 12 + 1:02d}', lang)   # noqa: E731
            o = wal_licz(W[WAL_W['wal']], i0, WAL_W['kwota'], WAL_W['proc'])
            opcje = lambda L, w: ''.join(f'<option value="{k}"{" selected" if k == w else ""}>{E(str(t))}</option>' for k, t in L)   # noqa: E731
            dane = E(json.dumps({'od': INF_OD, 'w': W}, separators=(',', ':')), quote=True)
            form = (f'<form class="k" id="walk" data-p="{dane}"><label>{E(K["kwota"])}<input id="w-kwota" type="text" inputmode="decimal" autocomplete="off" value="{WAL_W["kwota"]}"></label>'
                    f'<label>{E(K["wal"])}<select id="w-wal">{opcje([(k, K["w"][k]) for k in WAL_KODY], WAL_W["wal"])}</select></label>'
                    f'<label>{E(K["mc"])}<select id="w-mc">{opcje([(k + 1, t) for k, t in enumerate(MIES_M[lang])], i0 % 12 + 1)}</select></label>'
                    f'<label>{E(K["rok"])}<select id="w-rok">{opcje([(y, y) for y in range(ost, INF_OD - 1, -1)], INF_OD + i0 // 12)}</select></label>'
                    f'<label class="s">{E(K["proc"])}<input id="w-proc" type="text" autocomplete="off" value="{WAL_W["proc"]}"></label></form>'
                    f'<p id="w-blad" role="alert" hidden>{E(K["blad"])}</p><p id="w-brak" role="alert" hidden>{E(K["brak"])}</p>')
            R = (('dzis', zl(o['dzis'])), ('cena', zlz(o['cena'])), ('kurs', zlz(o['kurs'])), ('zk', f'{fmt(o["k0"], lang, 2)} → {zl(o["k1"])} ({_zn(o["zk"], lang, 1)}%)'), ('prog', _zn(o['prog'], lang, 1) + '%'))
            wyn = '<section aria-live="polite">' + ''.join(f'<div class="kr"><div><span>{E(K[k])}</span><strong id="w-{k}">{x}</strong></div></div>' for k, x in R) + '</section>'
            L1 = [n - 12 * k for k in (1, 3, 5, 10, 15, 20) if n - 12 * k >= 0]
            t1 = ''.join(f'<tr><th scope="row">{E(mies(i))}</th>' + ''.join(f'<td>{_zn((W[k][n] / W[k][i] - 1) * 100, lang, 1)}%</td>' for k in WAL_KODY) + '</tr>' for i in L1)
            t2 = ''
            for k in WAL_KODY:
                z = [((W[k][i] / W[k][i - 12] - 1) * 100, i) for i in range(12, n + 1)]
                t2 += f'<tr><th scope="row">{E(K["w"][k])}</th>' + ''.join(f'<td>{_zn(x, lang, 1)}% ({E(mies(i)).replace(' ', chr(160))})</td>' for x, i in (max(z), min(z))) + '</tr>'
            gl = lambda t: '<thead><tr>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in t) + '</tr></thead>'   # noqa: E731
            srodek = (f'<p class="m">{E(K["dane"].format(m=miesiac(a, lang)))}</p><p>{E(K["opis"])}</p>{form}{wyn}<p class="m">{E(K["pryw"])}</p>'
                      f'<h2>{E(K["t1"])}</h2><p>{E(K["p1"])}</p><table class="d w">{gl((K["th1"],) + WAL_KODY)}<tbody>{t1}</tbody></table>'
                      f'<h2>{E(K["t2"])}</h2><p>{E(K["p2"])}</p><table class="d">{gl(K["th2"])}<tbody>{t2}</tbody></table>')
            B = wal_potem(site)
            if B:   # v664
                kom = lambda e: E(K['z4'].format(u=e['u'], n=e['n'], p=int(100 * e['u'] / e['n'] + 0.5)) if e['n'] >= 8 and 'u' in e else K['few4']).replace(' (', '<br>(')   # noqa: E731
                t4 = ''.join(f'<tr><th scope="row">{E(K["w"][k])}</th>' + ''.join(f'<td>{kom(e)}</td>' for e in B['w'][k]) + '</tr>' for k in WAL_KODY)
                zm = ', '.join(f'{K["w"][k]} {_zn((W[k][n] / W[k][n - 1] - 1) * 100, lang, 1)}%' for k in WAL_KODY)
                srodek += (f'<h2 id="potem">{E(K["t4"])}</h2><p>{E(K["p4"].format(p=B["p"]))}</p><table class="d w">{gl(K["th4"])}<tbody>{t4}</tbody></table>'
                           f'<p>{E(K["q4"])}</p><p class="m">{E(K["o4"].format(m=miesiac(a, lang), l=zm))}</p>')
        else:
            srodek = f'<p>{E(K["opis"])}</p><p>{T["nd"]}</p>'
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(K["h"])} · <a href="{WAL_ADR["en" if lang == "pl" else "pl"]}">{T["lng"]}</a></nav><h1>{E(K["h"])}</h1>{srodek}'
                 + f'<h2>{E(K["h3"])}</h2><p>{E(K["p3"])}</p><p>{E(K["uw"])}</p><a class="b" href="/?lang={lang}">{E(K["go"])}</a><p class="m">{T["disc"]}</p>'
                 + f'<h2>{T["inne"]}</h2><ul>{NARZ_ZNAK}{inne}</ul>'
                 + ('<script src="/waluta.js"></script>' if W else ''))
        ld = [{'@context': 'https://schema.org', '@type': 'WebApplication', 'name': K['h'], 'description': K['opis'], 'url': BASE + u, 'inLanguage': lang, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
               'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN'}, 'dateModified': dzis, 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': K['h'], 'item': BASE + u}]}]
        _zapisz(site, u, strona(lang, K['tyt'] + ' | CapitalFlowAI', K['opis'], u, alt, tresc, ld).replace('</style></head>', KALK_CSS + '.kr span{flex:1}@media (max-width:420px){.w td,.w th{padding:8px 3px;font-size:14px}}</style></head>', 1))
    return [(WAL_ADR[l], dzis, alt) for l in JEZ]


# --- v641: lista kontrolna przed zakupem inwestycji — dziesięć pytań i rachunek „ile mogę stracić” z najgłębszych dawnych spadków (część sp pliku dzis-hist); ten sam rachunek w narzedzia/lista.js
LISTA_ADR = {'pl': '/pl/lista-kontrolna-przed-inwestycja/', 'en': '/en/investment-checklist/'}
LISTA_W = {'kwota': 10000, 'oszcz': 50000, 'co': 'usa'}   # przykład na stronie
LISTA_CO = ('usa', 'swiat', 'europa', 'japonia', 'em', 'chiny', 'zloto', 'obl', 'btc', 'eth')
LISTA_TXT = {
    'pl': {'tyt': 'Lista kontrolna przed zakupem inwestycji — 10 pytań', 'h': 'Lista kontrolna: 10 pytań przed zakupem inwestycji',
           'opis': 'Sprawdź, ile możesz stracić, i odpowiedz sobie na dziesięć pytań, zanim zainwestujesz.',
           'h1': 'Ile mogę stracić?', 'kwota': 'Ile chcę zainwestować (zł)', 'oszcz': 'Wszystkie moje oszczędności (zł)', 'co': 'W co',
           'n': {'usa': 'akcje USA', 'swiat': 'akcje świata (średnia z 14 krajów)', 'europa': 'akcje Europy', 'japonia': 'akcje Japonii', 'em': 'akcje rynków wschodzących', 'chiny': 'akcje Chin', 'zloto': 'złoto',
                 'obl': 'obligacje USA', 'btc': 'bitcoin', 'eth': 'ether'},
           'dd': 'Najgłębszy spadek od końca 2016 roku', 'okres': 'Od szczytu do dołka', 'zost': 'Tyle zostałoby z tej kwoty', 'odr': 'Tyle musi potem wzrosnąć cena, żeby to odrobić', 'kiedy': 'Cena wróciła do szczytu',
           'cz': 'Ta kwota to część moich oszczędności', 'nie': 'jeszcze nie', 'blad': 'Wpisz kwoty, np. 10000 i 50000.', 'pryw': 'Liczy się tylko w Twojej przeglądarce. Nic nie wysyłamy i nie zapisujemy.',
           'h2': 'Dziesięć pytań', 'p2': 'Zaznacz te, na które odpowiadasz „tak”.', 'ile': 'Zaznaczono {n} z {r}.',
           'q': ('Czy wiem, po co odkładam te pieniądze?', 'Czy mogę nie ruszać tych pieniędzy przez kilka lat?', 'Czy mam osobno pieniądze na nagłe wydatki?', 'Czy wiem, ile mogę stracić, i czy to wytrzymam?',
                 'Czy wiem, co zrobię, gdy cena spadnie o 20%?', 'Czy znam koszty: prowizję, opłatę roczną i wymianę waluty?', 'Czy wiem, jaki podatek zapłacę?', 'Czy wiem, jak szybko mogę wycofać pieniądze?',
                 'Czy decyduję bez pośpiechu i bez obietnic pewnego zysku?', 'Czy wiem, że firmy nie ma na liście ostrzeżeń nadzoru finansowego?'),
           'h3': 'Najgłębsze spadki od końca 2016 roku', 'th': ('Rynek', 'Spadek', 'Od szczytu do dołka', 'Powrót do szczytu'),
           'uw': 'Ceny w dolarach, bez dywidend i odsetek i bez zmiany kursu złotego. Następny spadek może być głębszy niż te, które już były.', 'go': 'Otwórz CapitalFlowAI'},
    'en': {'tyt': 'Investment checklist — 10 questions before you invest', 'h': 'Checklist: 10 questions before you invest',
           'opis': 'See how much you could lose and answer ten questions before you put money into an investment.',
           'h1': 'How much could I lose?', 'kwota': 'Amount I want to invest (PLN)', 'oszcz': 'All my savings (PLN)', 'co': 'In what',
           'n': {'usa': 'US stocks', 'swiat': 'world stocks (average of 14 countries)', 'europa': 'European stocks', 'japonia': 'Japanese stocks', 'em': 'emerging market stocks', 'chiny': 'Chinese stocks', 'zloto': 'gold',
                 'obl': 'US bonds', 'btc': 'bitcoin', 'eth': 'ether'},
           'dd': 'Deepest fall since the end of 2016', 'okres': 'From peak to low', 'zost': 'This is what would be left', 'odr': 'The price must then rise this much to recover', 'kiedy': 'Price was back at the peak',
           'cz': 'Share of my savings', 'nie': 'not yet', 'blad': 'Enter amounts, e.g. 10000 and 50000.', 'pryw': 'Calculated only in your browser. We do not send or store anything.',
           'h2': 'Ten questions', 'p2': 'Tick the ones you answer with “yes”.', 'ile': 'Ticked: {n} of {r}.',
           'q': ('Do I know what I am saving this money for?', 'Can I leave this money untouched for several years?', 'Do I keep separate money for emergencies?', 'Do I know how much I could lose, and can I live with it?',
                 'Do I know what I will do if the price falls by 20%?', 'Do I know the costs: commission, yearly fee and currency exchange?', 'Do I know what tax I will pay?', 'Do I know how quickly I can take the money out?',
                 'Am I deciding without a rush and without promises of a certain profit?', 'Do I know that the company is not on the financial regulator’s warning list?'),
           'h3': 'Deepest falls since the end of 2016', 'th': ('Market', 'Fall', 'From peak to low', 'Back at the peak'),
           'uw': 'Prices in US dollars, without dividends and interest and without the zloty exchange rate. The next fall may be deeper than the ones so far.', 'go': 'Open CapitalFlowAI'}}


def lista_spadki(site):
    """→ {rynek: [spadek %, dzień szczytu, dzień dołka, dzień powrotu albo None]} tylko poprawne wiersze; wyjątek, gdy brakuje rynku z przykładu albo mniej niż 6 rynków."""
    r = (((_j(site, 'dzis-hist') or {}).get('sp') or {}).get('r')) or {}
    d = lambda x: isinstance(x, str) and len(x) == 10 and x[4] == x[7] == '-' and x.replace('-', '').isdigit()   # noqa: E731
    o = {k: r[k] for k in LISTA_CO if isinstance(r.get(k), list) and len(r[k]) == 4 and _num(r[k][0]) and -99.5 < r[k][0] < 0 and d(r[k][1]) and d(r[k][2]) and r[k][1] < r[k][2] and (r[k][3] is None or (d(r[k][3]) and r[k][3] > r[k][2]))}
    if LISTA_W['co'] not in o or len(o) < 6:
        raise ValueError('brak danych o dawnych spadkach')
    return o


def lista_licz(kwota, dd, oszcz):
    """Ten sam rachunek co lista.js: {zost — ile zostanie, odr — potrzebny wzrost %, cz — część oszczędności %}."""
    w = 1 + dd / 100
    return {'zost': kwota * w, 'odr': (1 / w - 1) * 100, 'cz': kwota / oszcz * 100 if oszcz > 0 else None}


def strony_listy(site):
    """v641: strony PL/EN z listą kontrolną i skrypt /lista.js; zwraca wpisy mapy strony. Bez danych o spadkach zostają same pytania."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lista.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(site, 'lista.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    try:
        S = lista_spadki(site)
    except Exception as e:
        print(f'lista kontrolna (bez spadków): {e}'); S = None
    alt, dzis = [(l, LISTA_ADR[l]) for l in JEZ], (TERAZ or datetime.datetime.now()).date().isoformat()
    for lang in JEZ:
        K, T, u = LISTA_TXT[lang], TXT[lang], LISTA_ADR[lang]
        inne = ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY)
        rach = tab = ''
        if S:
            okres = lambda r: f'{miesiac(r[1], lang)} – {miesiac(r[2], lang)}'   # noqa: E731
            kiedy = lambda r: miesiac(r[3], lang) if r[3] else K['nie']   # noqa: E731
            dane = E(json.dumps({k: {'dd': r[0], 'okres': okres(r), 'kiedy': kiedy(r)} for k, r in S.items()}, ensure_ascii=False, separators=(',', ':')), quote=True)
            r, o = S[LISTA_W['co']], lista_licz(LISTA_W['kwota'], S[LISTA_W['co']][0], LISTA_W['oszcz'])
            W = (('dd', fmt(r[0], lang, 1) + '%'), ('okres', okres(r)), ('zost', _zl(o['zost'], lang)), ('odr', '+' + fmt(o['odr'], lang) + '%'), ('kiedy', kiedy(r)), ('cz', fmt(o['cz'], lang) + '%'))
            rach = (f'<h2>{E(K["h1"])}</h2><form class="k" id="lista" data-p="{dane}"><label class="s">{E(K["co"])}<select id="l-co">'
                    + ''.join(f'<option value="{k}"{" selected" if k == LISTA_W["co"] else ""}>{E(K["n"][k])}</option>' for k in S)
                    + f'</select></label><label>{E(K["kwota"])}<input id="l-kwota" type="text" inputmode="decimal" autocomplete="off" value="{LISTA_W["kwota"]}"></label>'
                    f'<label>{E(K["oszcz"])}<input id="l-oszcz" type="text" inputmode="decimal" autocomplete="off" value="{LISTA_W["oszcz"]}"></label></form><p id="l-blad" role="alert" hidden>{E(K["blad"])}</p>'
                    '<section aria-live="polite">' + ''.join(f'<div class="kr"><div><span>{E(K[k])}</span><strong id="l-{k}">{E(x)}</strong></div></div>' for k, x in W) + f'</section><p class="m">{E(K["pryw"])}</p>')
            mc = lambda x: f'{x[5:7]}{"." if lang == "pl" else "/"}{x[:4]}'   # noqa: E731 — krótka data, żeby tabela mieściła się na telefonie
            tab = (f'<h2>{E(K["h3"])}</h2><table class="d w"><thead><tr>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in K['th']) + '</tr></thead><tbody>'
                   + ''.join(f'<tr><th scope="row">{E(K["n"][k])}</th><td>{fmt(x[0], lang, 1)}%</td><td>{mc(x[1])} – {mc(x[2])}</td><td>{mc(x[3]) if x[3] else E(K["nie"])}</td></tr>' for k, x in sorted(S.items(), key=lambda z: z[1][0])) + f'</tbody></table><p>{E(K["uw"])}</p>')
        pyt = (f'<h2>{E(K["h2"])}</h2><p>{E(K["p2"])}</p><form id="pytania">' + ''.join(f'<label class="q"><input type="checkbox" autocomplete="off"><span>{E(x)}</span></label>' for x in K['q'])
               + f'<p id="l-ile" role="status" data-t="{E(K["ile"], quote=True)}"></p></form>')
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(K["h"])} · <a href="{LISTA_ADR["en" if lang == "pl" else "pl"]}">{T["lng"]}</a></nav><h1>{E(K["h"])}</h1><p>{E(K["opis"])}</p>{rach}{pyt}{tab}'
                 f'<a class="b" href="/?lang={lang}">{E(K["go"])}</a><p class="m">{T["disc"]}</p><h2>{T["inne"]}</h2><ul>{NARZ_ZNAK}{inne}</ul><script src="/lista.js"></script>')
        ld = [{'@context': 'https://schema.org', '@type': 'WebApplication', 'name': K['h'], 'description': K['opis'], 'url': BASE + u, 'inLanguage': lang, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
               'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN'}, 'dateModified': dzis, 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': K['h'], 'item': BASE + u}]}]
        css = KALK_CSS + '.kr span{flex:1}.kr strong{white-space:normal;text-align:right}.q{display:flex;gap:12px;align-items:center;min-height:44px;padding:4px 0}.q input{width:22px;height:22px;flex:none;accent-color:#1f6feb}@media (max-width:420px){.w td,.w th{padding:8px 3px;font-size:14px}}'
        _zapisz(site, u, strona(lang, K['tyt'] + ' | CapitalFlowAI', K['opis'], u, alt, tresc, ld).replace('</style></head>', css + '</style></head>', 1))
    return [(LISTA_ADR[l], dzis, alt) for l in JEZ]


# --- v644: odkładanie co miesiąc na prawdziwych cenach — średnie miesięczne ceny od 2017 r. (data/ceny-mies.json) razy średni kurs dolara (data/kursy-pln.json); ten sam rachunek w narzedzia/regularnie.js
REG_ADR = {'pl': '/pl/odkladanie-co-miesiac-kalkulator/', 'en': '/en/monthly-investing-calculator/'}
REG_OD = 2017
REG_CO = ('usa', 'europa', 'japonia', 'em', 'chiny', 'zloto', 'btc', 'eth')
REG_W = {'co': 'usa', 'kwota': 500, 'lat': 5}   # przykład na stronie
REG_TXT = {
    'pl': {'tyt': 'Odkładanie co miesiąc — kalkulator na prawdziwych cenach', 'h': 'Odkładanie co miesiąc: ile byłoby z tego dziś',
           'opis': 'Wybierz rynek, kwotę i początek. Zobaczysz, ile byłoby dziś z wpłat co miesiąc, a ile z jednej wpłaty na początku.',
           'dane': 'Ceny do: {m} (średnia miesiąca)', 'co': 'W co', 'kwota': 'Ile co miesiąc (zł)', 'mc': 'Od miesiąca', 'rok': 'Od roku',
           'razem': 'Wpłacone razem', 'dzis': 'Warte dziś', 'min': 'Najgłębiej poniżej wpłat', 'l': 'Gdyby całą tę sumę wpłacić na początku', 'nie': 'nigdy poniżej wpłat',
           'blad': 'Wpisz kwotę, np. 500.', 'brak': 'Wybierz wcześniejszy miesiąc. Potrzebne są co najmniej dwa miesiące cen.', 'pryw': 'Liczy się tylko w Twojej przeglądarce. Nic nie wysyłamy i nie zapisujemy.',
           't': 'Wynik zależy od tego, kiedy się zaczęło', 'th': ('Początek: styczeń', 'Co miesiąc', 'Wszystko na początku'),
           'p': 'Gdy ceny długo rosną, więcej daje wpłata na początku. Gdy po wpłacie spadają, mniej traci się, wpłacając co miesiąc. Z góry nie wiadomo, jak będzie.',
           'uw': 'Wynik w złotych, bez dywidend, prowizji i podatku. Pieniądze czekające na następne wpłaty niczego tu nie zarabiają. Dawne wyniki nie mówią, jakie będą następne.', 'go': 'Otwórz CapitalFlowAI'},
    'en': {'tyt': 'Monthly investing calculator on real prices', 'h': 'Investing every month: what it would be worth today',
           'opis': 'Choose a market, an amount and a start. See what monthly payments would be worth today and what one payment at the start would be worth.',
           'dane': 'Prices up to: {m} (monthly average)', 'co': 'In what', 'kwota': 'Amount each month (PLN)', 'mc': 'From month', 'rok': 'From year',
           'razem': 'Paid in total', 'dzis': 'Worth today', 'min': 'Deepest below the amount paid in', 'l': 'If the whole sum had been paid in at the start', 'nie': 'never below the amount paid in',
           'blad': 'Enter an amount, e.g. 500.', 'brak': 'Choose an earlier month. At least two months of prices are needed.', 'pryw': 'Calculated only in your browser. We do not send or store anything.',
           't': 'The result depends on when you started', 'th': ('Start: January', 'Every month', 'All at the start'),
           'p': 'When prices rise for a long time, one payment at the start gives more. When they fall after it, monthly payments lose less. Nobody knows in advance which it will be.',
           'uw': 'Results in Polish zloty, without dividends, fees and tax. Money waiting for the next payments earns nothing here. Past results do not tell what comes next.', 'go': 'Open CapitalFlowAI'}}


def reg_szereg(site):
    """→ ({rynek: [cena w zł od 2017-01 miesiąc po miesiącu]}, 'RRRR-MM' ostatniego wspólnego miesiąca cen i kursu) albo wyjątek."""
    j = _j(site, 'ceny-mies') or {}
    r, a = j.get('r') if isinstance(j.get('r'), dict) else {}, str(j.get('asof') or '')
    n = len(r.get(REG_W['co']) or [])
    if j.get('v') != 1 or j.get('od') != f'{REG_OD}-01' or n < 60 or any(not isinstance(r.get(k), list) or len(r[k]) != n or not all(_num(x) and x > 0 for x in r[k]) for k in REG_CO):
        raise ValueError('brak cen miesięcznych')
    if a != f'{REG_OD + (n - 1) // 12}-{(n - 1) % 12 + 1:02d}':
        raise ValueError('data cen nie pasuje do liczby miesięcy')
    W, _ = wal_szereg(site)
    U = W['USD'][(REG_OD - INF_OD) * 12:]
    m = min(n, len(U))
    return {k: [float(f'{x * y:.5g}') for x, y in zip(r[k][:m], U[:m])] for k in REG_CO}, f'{REG_OD + (m - 1) // 12}-{(m - 1) % 12 + 1:02d}'


def reg_licz(v, i, kwota):
    """Ten sam rachunek co regularnie.js: wpłata co miesiąc od i do ostatniego miesiąca i ta sama suma wpłacona w miesiącu i; min / lmin — najgłębiej poniżej wpłat (%), mi / lmi — w którym miesiącu."""
    n = len(v) - 1
    if not 0 <= i < n:
        return None
    j, m, mi, lm, lmi = 0.0, 0.0, i, 0.0, i
    for k in range(i, n + 1):
        j += 1 / v[k]
        a, b = j * v[k] / (k - i + 1) - 1, v[k] / v[i] - 1
        if a < m - 1e-12:
            m, mi = a, k
        if b < lm - 1e-12:
            lm, lmi = b, k
    N, w, l = n - i + 1, j * v[n] / (n - i + 1), v[n] / v[i]
    return {'razem': kwota * N, 'dzis': kwota * N * w, 'proc': (w - 1) * 100, 'min': m * 100, 'mi': mi, 'ldzis': kwota * N * l, 'lproc': (l - 1) * 100, 'lmin': lm * 100, 'lmi': lmi}


def strony_regularne(site):
    """v644: strony PL/EN z kalkulatorem odkładania co miesiąc i skrypt /regularnie.js; zwraca wpisy mapy strony. Bez danych strona zostaje (stały adres), ale bez liczb."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regularnie.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(site, 'regularnie.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    try:
        V, a = reg_szereg(site)
    except Exception as e:
        print(f'odkładanie co miesiąc (bez liczb): {e}'); V, a = None, None
    alt, dzis = [(l, REG_ADR[l]) for l in JEZ], (TERAZ or datetime.datetime.now()).date().isoformat()
    for lang in JEZ:
        K, T, u = REG_TXT[lang], TXT[lang], REG_ADR[lang]
        inne = ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY)
        if V:
            v = V[REG_W['co']]; n = len(v) - 1; i0 = max(0, n - 12 * REG_W['lat'])
            ost, o = REG_OD + n // 12, reg_licz(v, i0, REG_W['kwota'])
            pr = lambda x: _zn(x, lang, 0) + '%'   # noqa: E731
            mc = lambda k: f'{k % 12 + 1:02d}{"." if lang == "pl" else "/"}{REG_OD + k // 12}'   # noqa: E731
            naj = lambda x, k: f'{pr(x)} ({mc(k)})' if x < -0.5 else K['nie']   # noqa: E731
            opcje = lambda L, w: ''.join(f'<option value="{k}"{" selected" if k == w else ""}>{E(str(t))}</option>' for k, t in L)   # noqa: E731
            rz = lambda k, x: f'<div class="kr"><div><span>{E(K[k.lstrip("l")])}</span><strong id="r-{k}">{E(x)}</strong></div></div>'   # noqa: E731
            dane = E(json.dumps({'od': REG_OD, 'nie': K['nie'], 'v': V}, ensure_ascii=False, separators=(',', ':')), quote=True)
            srodek = (f'<p class="m">{E(K["dane"].format(m=miesiac(a, lang)))}</p><p>{E(K["opis"])}</p><form class="k" id="regk" data-p="{dane}"><label>{E(K["co"])}<select id="r-co">'
                      + opcje([(k, LISTA_TXT[lang]['n'][k]) for k in REG_CO], REG_W['co']) + f'</select></label><label>{E(K["kwota"])}<input id="r-kwota" type="text" inputmode="decimal" autocomplete="off" value="{REG_W["kwota"]}"></label>'
                      f'<label>{E(K["mc"])}<select id="r-mc">{opcje([(k + 1, t) for k, t in enumerate(MIES_M[lang])], i0 % 12 + 1)}</select></label>'
                      f'<label>{E(K["rok"])}<select id="r-rok">{opcje([(y, y) for y in range(ost, REG_OD - 1, -1)], REG_OD + i0 // 12)}</select></label></form>'
                      f'<p id="r-blad" role="alert" hidden>{E(K["blad"])}</p><p id="r-brak" role="alert" hidden>{E(K["brak"])}</p><section aria-live="polite">'
                      + rz('razem', _zl(o['razem'], lang)) + rz('dzis', f'{_zl(o["dzis"], lang)} ({pr(o["proc"])})') + rz('min', naj(o['min'], o['mi']))
                      + f'<h3>{E(K["l"])}</h3>' + rz('ldzis', f'{_zl(o["ldzis"], lang)} ({pr(o["lproc"])})') + rz('lmin', naj(o['lmin'], o['lmi'])) + f'</section><p class="m">{E(K["pryw"])}</p>'
                      f'<h2>{E(K["t"])}</h2><table class="d w"><thead><tr>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in K['th']) + '</tr></thead><tbody id="r-tab">'
                      + ''.join(f'<tr data-r="{y}"><th scope="row">{y}</th><td>{pr(x["proc"])}</td><td>{pr(x["lproc"])}</td></tr>' for y in range(REG_OD, ost + 1) for x in [reg_licz(v, (y - REG_OD) * 12, 1)] if x)
                      + f'</tbody></table><p>{E(K["p"])}</p>')
        else:
            srodek = f'<p>{E(K["opis"])}</p><p>{T["nd"]}</p>'
        tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(K["h"])} · <a href="{REG_ADR["en" if lang == "pl" else "pl"]}">{T["lng"]}</a></nav><h1>{E(K["h"])}</h1>{srodek}<p>{E(K["uw"])}</p>'
                 f'<a class="b" href="/?lang={lang}">{E(K["go"])}</a><p class="m">{T["disc"]}</p><h2>{T["inne"]}</h2><ul>{NARZ_ZNAK}{inne}</ul>' + ('<script src="/regularnie.js"></script>' if V else ''))
        ld = [{'@context': 'https://schema.org', '@type': 'WebApplication', 'name': K['h'], 'description': K['opis'], 'url': BASE + u, 'inLanguage': lang, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
               'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN'}, 'dateModified': dzis, 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': K['h'], 'item': BASE + u}]}]
        css = KALK_CSS + '.kr span{flex:1}.kr strong{white-space:normal;text-align:right}h3{font-size:1rem;margin:22px 0 4px}@media (max-width:420px){.w td,.w th{padding:8px 3px;font-size:14px}}'
        _zapisz(site, u, strona(lang, K['tyt'] + ' | CapitalFlowAI', K['opis'], u, alt, tresc, ld).replace('</style></head>', css + '</style></head>', 1))
    return [(REG_ADR[l], dzis, alt) for l in JEZ]


def narzedzia_odnosniki(site, N):
    """Zamienia znacznik NARZ_ZNAK na stronach narzędzi na odnośniki do pozostałych narzędzi — tylko tych, które powstały w tym wydaniu. N = [(adresy, teksty, wpisy mapy)]."""
    for A, _, _ in N:
        for lang in JEZ:
            p = os.path.join(site, A[lang].strip('/'), 'index.html')
            with open(p, encoding='utf-8') as f:
                h = f.read()
            with open(p, 'w', encoding='utf-8') as f:
                f.write(h.replace(NARZ_ZNAK, ''.join(f'<li><a href="{B[lang]}">{E(X[lang]["h"])}</a></li>' for B, X, _ in N if B is not A)))


def glowna_bez_js(site):
    """v842: strona główna dla programów bez JavaScriptu: do opisu w index.html (#bez-js) wpisuje czas danych i po jednym zdaniu z bieżącą liczbą na temat. Zwraca liczbę zdań z liczbami.
    Temat bez danych = sam odnośnik; brak miejsca na wpis = wyjątek i zostaje opis stały z repozytorium (zapis w całości albo wcale)."""
    p = os.path.join(site, 'index.html')
    with open(p, encoding='utf-8') as f:
        h = f.read()
    try:
        at = datetime.datetime.fromisoformat((_j(site, 'meta') or {}).get('at')).astimezone(datetime.timezone.utc).replace(tzinfo=None)
    except (TypeError, ValueError):
        at = TERAZ
    pl, ile = _czas_pl(at), 0
    for lang in JEZ:
        W = []
        for slug, f, _, opisy in TEMATY:
            try:
                zd = f(site, lang)['tekst'][0]; ile += 1
                if slug == 'wieloryby-bitcoin':   # bez wyliczania giełd: samo „ile razem”
                    zd = re.sub(r'^.*?(?:Razem|Together they) ', {'pl': 'Największe portfele giełd razem ', 'en': 'The largest exchange wallets together '}[lang], zd)
                n1 = opisy[lang][1]
                zd = E(zd[len(n1):] if zd.startswith(n1 + ' (') else ': ' + zd)   # bez powtarzania tytułu
            except Exception:
                zd = ''
            W.append(f'<li><a href="{adres(slug, lang)}">{E(opisy[lang][1])}</a>{zd}</li>')
        g = f'{pl.hour:02d}:{pl.minute:02d}'
        czas = (f'Dane odświeżone: <time datetime="{at.isoformat(timespec="minutes")}Z">{dzien(pl.date(), lang)}, {g}</time> czasu polskiego.' if lang == 'pl'
                else f'Data refreshed: <time datetime="{at.isoformat(timespec="minutes")}Z">{dzien(pl.date(), lang)}, {g}</time> Polish time.')
        for wz, nowe in ((rf'(<p id="bj-czas-{lang}">).*?(</p>)', czas), (rf'(<ul id="bj-l-{lang}">).*?(</ul>)', ''.join(W))):
            h, n = re.subn(wz, lambda m, t=nowe: m[1] + t + m[2], h, flags=re.S)
            if n != 1:
                raise ValueError(f'{n} miejsc na opis bez JavaScriptu ({lang})')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        f.write(h)
    os.replace(p + '.tmp', p)
    return ile


SPRAWDZONE = ('pieniadz-na-swiecie-m2', 'inflacja-na-swiecie', 'kapital-do-polski', 'kalendarz-ekonomiczny')   # v742: liczby miesięczne albo terminy — przy tytule dzień sprawdzenia; miesiąc danych jest w tekście


def zbuduj(site, dzis=None):
    """Zapisuje strony tematyczne, strony zbiorcze i sitemap.xml w katalogu wydania; zwraca liczbę stron z liczbami (reszta — bez liczb)."""
    global TERAZ
    TERAZ = datetime.datetime.fromisoformat(dzis) if dzis else datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    dzis = TERAZ.date().isoformat()
    glowna = [('pl', '/?lang=pl'), ('en', '/?lang=en'), ('x-default', '/')]   # jak w sitemap.xml repozytorium i w <head> strony głównej
    mapa = [('/', dzis, glowna), ('/?lang=en', dzis, glowna)]
    z_liczbami = 0
    try:   # v619: archiwum tygodni; błąd = strony bez tygodni (tematy i mapa strony powstają dalej)
        tyg = strony_tygodni(site)
    except Exception as e:
        print(f'tygodnie: {e}'); tyg = []
    N = []   # v641: narzędzia, które powstały: (adresy, teksty, wpisy mapy); błąd jednego = strony bez niego i bez odnośników do niego
    for nazwa, f, A, X in (('lista kontrolna', strony_listy, LISTA_ADR, LISTA_TXT), ('odkładanie co miesiąc', strony_regularne, REG_ADR, REG_TXT), ('kalkulator', strony_kalkulatora, KALK_ADR, KALK_TXT), ('inflacja', strony_inflacji, INF_ADR, INF_TXT), ('kurs złotego', strony_waluty, WAL_ADR, WAL_TXT)):
        try:
            N.append((A, X, f(site)))
        except Exception as e:
            print(f'{nazwa}: {e}')
    try:
        narzedzia_odnosniki(site, N)
    except Exception as e:
        print(f'odnośniki narzędzi: {e}')
    for lang in JEZ:
        T = TXT[lang]
        linki, kanal = [], []
        ka_li = lambda z_opisem: ''.join(f'<li><a href="{A[lang]}">{E(X[lang]["h"])}</a>{" — " + E(X[lang]["opis"]) if z_opisem else ""}</li>' for A, X, _ in N)   # noqa: E731
        ty_li = f'<li><a href="/{lang}/{TYG_KAT[lang]}/">{TYG_TXT[lang]["h"]}</a>%s</li>' if tyg else ''
        for slug, f, karta, opisy in TEMATY:
            tyt, h1, opis = opisy[lang]
            try:
                r = f(site, lang); z_liczbami += 1
            except Exception:
                r = None
            kan = adres(slug, lang)
            alt = [(l, adres(slug, l)) for l in JEZ]
            asof = (r or {}).get('asof') or dzis
            opis_m = (opis + ' ' + r['tekst'][0]) if r else opis
            wyk, zakr = historia(site, slug, lang) if r else ('', None)   # v624
            tab = ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in (r['tab'] if r else []))
            rs = (r or {}).get('reszta')   # v729: dłuższa lista pod tabelą, rozwijana kliknięciem
            reszta = f'<details><summary>{E(rs[0])}</summary><table>' + ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in rs[1]) + '</table></details>' if rs else ''
            inne = ka_li(False) + ''.join(f'<li><a href="{adres(s2, lang)}">{E(o2[lang][1])}</a></li>' for s2, _, _, o2 in TEMATY if s2 != slug) + (ty_li % '' if ty_li else '')
            tresc = (f'<nav class="m"><a href="/{lang}/">CapitalFlowAI</a> › {E(h1)} · <a href="{adres(slug, "en" if lang == "pl" else "pl")}">{T["lng"]}</a></nav>'
                     f'<h1>{E(h1)}</h1><p class="m">{T["spr" if slug in SPRAWDZONE else "akt"]}: {dzien(asof, lang)}</p>'
                     + (''.join(f'<p>{E(p)}</p>' for p in r['tekst']) + (f'<table>{tab}</table>' if tab else '') + reszta + wyk + r.get('html', '') if r else f'<p>{E(opis)}</p><p>{T["nd"]}</p>')
                     + f'<a class="b" href="/?lang={lang}{"#" + karta if karta else ""}">{T["go"]}</a><p class="m">{T["disc"]}</p><h2>{T["inne"]}</h2><ul>{inne}</ul>')
            ld = {'@context': 'https://schema.org', '@type': 'Dataset', 'name': h1, 'description': opis_m[:4900], 'url': BASE + kan, 'inLanguage': lang,
                  'isAccessibleForFree': True, 'dateModified': asof, 'creator': {'@type': 'Organization', 'name': 'CapitalFlowAI', 'url': BASE + '/'}}   # bez pola licencji: dane pochodzą od wielu wydawców (decyzja właściciela 11.10: bez strony licencji)
            if zakr:
                ld['temporalCoverage'] = zakr
            ld = [ld, {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [   # v624: ścieżka nawigacji w wynikach wyszukiwania
                {'@type': 'ListItem', 'position': 1, 'name': 'CapitalFlowAI', 'item': f'{BASE}/{lang}/'}, {'@type': 'ListItem', 'position': 2, 'name': h1, 'item': BASE + kan}]}]
            p = os.path.join(site, kan.strip('/'))
            os.makedirs(p, exist_ok=True)
            with open(os.path.join(p, 'index.html'), 'w', encoding='utf-8') as fh:
                fh.write(strona(lang, tyt + ' | CapitalFlowAI', opis_m[:300], kan, alt, tresc, ld))
            linki.append((kan, h1, opis))
            if r and slug in RSS_TEMATY:
                kanal.append((asof, h1, kan, ' '.join(r['tekst'][:2])))
            mapa.append((kan, asof, alt))
        hub = (f'<nav class="m"><a href="/?lang={lang}">{T["home"]}</a> · <a href="/{"en" if lang == "pl" else "pl"}/">{T["lng"]}</a></nav><h1>{E(T["hub_h"])}</h1><p>{E(T["hub_d"])}</p>' + (f'<h2>{E(T["hub_n"])}</h2><ul>{ka_li(True)}</ul>' if N else '') + f'<h2>{E(T["hub_l"])}</h2><ul>'
               + ''.join(f'<li><a href="{u}">{E(h)}</a> — {E(o)}</li>' for u, h, o in linki) + (ty_li % (' — ' + E(TYG_TXT[lang]['opis'])) if ty_li else '') + f'</ul><a class="b" href="/?lang={lang}">{T["go"]}</a><p class="m">{T["disc"]}</p>')
        ld = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'CapitalFlowAI', 'url': BASE + '/', 'inLanguage': lang, 'description': T['hub_d']}
        os.makedirs(os.path.join(site, lang), exist_ok=True)
        with open(os.path.join(site, lang, 'index.html'), 'w', encoding='utf-8') as fh:
            fh.write(strona(lang, T['hub_t'], T['hub_d'], f'/{lang}/', [('pl', '/pl/'), ('en', '/en/')], hub, ld))
        mapa.append((f'/{lang}/', dzis, [('pl', '/pl/'), ('en', '/en/'), ('x-default', '/en/')]))
        try:
            rss(site, lang, kanal)
        except Exception as e:
            print(f'rss {lang}: {e}')
    mapa += [w for n in N for w in n[2]] + tyg
    x = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u, lm, alt in mapa:
        x.append(f'  <url><loc>{BASE}{u}</loc><lastmod>{lm}</lastmod>' + ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{a}"/>' for l, a in alt) + '</url>')
    x.append('</urlset>')
    tmp = os.path.join(site, 'sitemap.xml.tmp')   # zapis w całości albo wcale (błąd = zostaje prosta mapa strony z repozytorium)
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(x) + '\n')
    os.replace(tmp, os.path.join(site, 'sitemap.xml'))
    # strona „nie ma takiej strony” (GitHub Pages podaje ją dla nieznanych adresów); noindex — wyszukiwarka jej nie zapisuje
    with open(os.path.join(site, '404.html'), 'w', encoding='utf-8') as fh:
        fh.write('<!DOCTYPE html>\n<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">'
                 '<title>Nie ma takiej strony · Page not found | CapitalFlowAI</title><style>' + CSS + '</style></head><body><main><h1>Nie ma takiej strony · Page not found</h1>'
                 '<p><a href="/">CapitalFlowAI — strona główna</a> · <a href="/?lang=en">home page (English)</a></p>'
                 '<p><a href="/pl/">Tematy</a> · <a href="/en/">Topics</a></p></main></body></html>\n')
    if os.path.isfile(os.path.join(site, 'index.html')):
        try:
            print(f'v842: opis strony głównej bez JavaScriptu ({glowna_bez_js(site)} zdań z liczbami)')
        except Exception as e:
            print(f'::warning title=opis bez JavaScriptu::zostaje opis stały — {e}')
    return z_liczbami


if __name__ == '__main__':
    if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]):
        print('użycie: strony_seo.py <katalog_wydania> [RRRR-MM-DD]'); sys.exit(2)
    n = zbuduj(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f'v612: strony tematyczne zapisane ({n} z {2 * len(TEMATY)} z bieżącymi liczbami)')

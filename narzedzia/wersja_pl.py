#!/usr/bin/env python3
"""Polskie wersje grafik: czyta gotowe pliki html (angielskie) i zapisuje <nazwa>-pl.png. Uzycie: wersja_pl.py <folder z html> <folder wyjsciowy>"""
import re, sys, subprocess, pathlib, concurrent.futures as cf
TMP, OUT = (pathlib.Path(x).resolve() for x in sys.argv[1:3])
import sens
from miejsca import CHROME, OPCJE, REPO
MK = dict(Jan='sty', Feb='lut', Mar='mar', Apr='kwi', May='maj', Jun='cze', Jul='lip', Aug='sie', Sep='wrz', Oct='paź', Nov='lis', Dec='gru')
MD = dict(zip(MK, 'stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia'.split()))
MP = dict(zip('January February March April May June July August September October November December'.split(), 'Styczeń Luty Marzec Kwiecień Maj Czerwiec Lipiec Sierpień Wrzesień Październik Listopad Grudzień'.split()))
MN = {k: i + 1 for i, k in enumerate(MK)}
n = lambda x: x.replace(',', '\u00a0').replace('.', ',')
narz = lambda x: f'{x} ' + ('narzędzia' if 2 <= int(x) <= 4 else 'narzędzi')
SL = {'Not investment advice': 'To nie porada inwestycyjna', 'Which currencies central banks hold': 'W jakich walutach banki centralne trzymają rezerwy', 'US dollar': 'Dolar USA', 'Euro': 'Euro', 'Japanese yen': 'Jen japoński', 'British pound': 'Funt brytyjski',
 'Chinese yuan': 'Juan chiński', 'Canadian dollar': 'Dolar kanadyjski', 'Australian dollar': 'Dolar australijski', 'Swiss franc': 'Frank szwajcarski', 'Other currencies': 'Inne waluty', 'Who holds US government debt?': 'Kto trzyma dług rządu USA?',
 '$ billion': 'mld USD', '1 year': '1 rok', 'Japan': 'Japonia', 'United Kingdom': 'Wielka Brytania', 'China': 'Chiny', 'Belgium': 'Belgia', 'Cayman Islands': 'Kajmany', 'Luxembourg': 'Luksemburg', 'Canada': 'Kanada', 'Ireland': 'Irlandia', 'France': 'Francja', 'Switzerland': 'Szwajcaria',
 'US bitcoin ETFs:': 'ETF-y na bitcoina w USA:', 'Bitcoin broke below its 2026 range': 'Bitcoin wypadł dołem z zakresu z 2026 roku', 'Bitcoin broke above its 2026 range': 'Bitcoin wybił się górą z zakresu z 2026 roku', 'Range': 'Zakres',
 'Zone where tools agree': 'Strefa zgodności narzędzi', 'Price': 'Cena', 'Bitcoin: where the chart tools agree': 'Bitcoin: gdzie narzędzia są zgodne', '4-hour candles. Several tools point to the same prices.': 'Świece 4-godzinne. Kilka narzędzi wskazuje te same ceny.',
 'Where big bitcoin traders get liquidated': 'Likwidacje dużych graczy na bitcoinie', 'The largest traders on Hyperliquid, by liquidation price.': 'Najwięksi gracze na Hyperliquid według ceny likwidacji.', 'CapitalFlow': 'CapitalFlow', 'AI': 'AI', 'capitalflowai-app.github.io': 'capitalflowai-app.github.io'}
SL |= {sens.NAGL[0]: sens.NAGL[1], sens.KANALY: sens.KANALY, **dict(sens.SENS.values())}
DM = r'([A-Z][a-z]{2}) (\d+)'; CZ = r'([A-Z][a-z]{2}) (\d+), (\d{4}), (\d\d:\d\d UTC)'; cz = lambda a, b, c, d: f'{b}.{MN[a]:02d}.{c}, {d}'
R = [(r'Q(\d) (\d{4})', lambda m: f'{["I","II","III","IV"][int(m[1])-1]} kwartał {m[2]}'), (r'([A-Z][a-z]+) (\d{4})', lambda m: f'{MP[m[1]]} {m[2]}'), (DM + r', (\d{4})', lambda m: f'{m[2]} {MD[m[1]]} {m[3]}'), (DM, lambda m: f'{m[2]} {MK[m[1]]}'),
 (r'Share of global currency reserves\. The dollar’s share: (\S+) pp in a quarter, (\S+) pp in a year\.', lambda m: f'Udział w rezerwach walutowych świata. Udział dolara: {n(m[1])} pkt proc. w kwartał, {n(m[2])} pkt proc. w rok.'),
 (r'Foreign holders own \$([\d,]+)B of US Treasuries, (up|down) \$([\d.]+)B in a year\. The 10 largest:', lambda m: f'Zagranica ma papiery skarbowe USA za {n(m[1])} mld USD, o {n(m[3])} mld {"więcej" if m[2]=="up" else "mniej"} niż rok temu. 10 największych:'),
 (r'([+−])\$([\d.]+)B', lambda m: f'{m[1]}{n(m[2])} mld USD'), (r' in (\d+) sessions', lambda m: f' w {m[1]} sesje' if m[1][-1] in '234' and m[1][-2:-1] != '1' else f' w {m[1]} sesji'),
 (r'Daily net flow, \$ million\. Money came in on (\d+) of (\d+) days, including ([+−])\$?([\d,]+)M on ' + DM + r'\.', lambda m: f'Dzienny przepływ netto, mln USD. Pieniądze napłynęły w {m[1]} z {m[2]} dni, w tym {m[3]}{n(m[4])} mln USD {m[6]} {MD[m[5]]}.'),
 (r'Daily net flow, \$ million\. Money came in on (\d+) of (\d+) days\. On ' + DM + r': ([+−])\$?([\d,]+)M\.', lambda m: f'Dzienny przepływ netto, mln USD. Pieniądze napłynęły w {m[1]} z {m[2]} dni. {m[4]} {MD[m[3]]}: {m[5]}{n(m[6])} mln USD.'),
 (r'Daily candles\. The range lasted from ' + DM + ' to ' + DM + r'\.', lambda m: f'Świece dzienne. Zakres trwał od {m[2]} {MD[m[1]]} do {m[4]} {MD[m[3]]}.'), (DM + r': closed at \$([\d,]+)', lambda m: f'{m[2]} {MK[m[1]]}: zamknięcie {n(m[3])} $'),
 (r'(\d+) tools', lambda m: narz(m[1])), (r'\$(\d+)k', r'\1 tys.'), (r'\$(\d+–\d+)k', r'\1 tys.'), (r'(<|&lt;)?\$([\d,]+)M', lambda m: f'{m[1] or ""}{n(m[2])} mln $'), (r'(?:now )?\$([\d,]+)', lambda m: f'{n(m[1])} $'),
 (r'Shorts: \$([\d,]+)M', lambda m: f'Shorty (na spadek): {n(m[1])} mln $'), (r'Longs: \$([\d,]+)M', lambda m: f'Longi (na wzrost): {n(m[1])} mln $'),
 (r'Price at ' + CZ + r'\. Prices: (.+)', lambda m: f'Cena z {cz(*m.groups()[:4])}. Dane: {m[5]}'), (r'Positions at ' + CZ + r'\. Data: Hyperliquid, one exchange, not the whole market\.', lambda m: f'Pozycje z {cz(*m.groups()[:4])}. Dane: Hyperliquid, jedna giełda, nie cały rynek.'),
 (r'[+−]?[\d,]*\d(?:\.\d+)?%?', lambda m: n(m[0]))]
def tl(m):
    x = m[1]
    if not x.strip(): return m[0]
    if x in SL: return f'>{SL[x]}<'
    for r, f in R:
        q = re.fullmatch(r, x)
        if q: return f'>{q.expand(f) if isinstance(f, str) else f(q)}<'
    raise SystemExit(f'Brak tlumaczenia: {x!r}')
def pl(h):
    st = []; h = re.sub(r'<style>.*?</style>', lambda m: (st.append(m[0]), f'<STYL{len(st)-1}>')[1], h, flags=re.S).replace('lang="en"', 'lang="pl"')
    h = re.sub(r'>([^<]+)<', tl, h); ext = ''.join(f"@font-face{{font-family:IS;font-weight:{w};src:url('file://{REPO}/fonts/InstrumentSans-{w}-latin-ext.woff2');unicode-range:U+0100-02AF,U+1E00-1EFF}}" for w in (400, 500, 600, 700))
    h = re.sub(r'<STYL(\d+)>', lambda m: st[int(m[1])], h); return h.replace('</style>', ext + '</style>', 1)
def shot(f):
    k = f.stem + '-pl'; g = TMP / f'{k}.html'; g.write_text(pl(f.read_text(encoding='utf8')), encoding='utf8'); (OUT / f'{k}.png').unlink(missing_ok=True)
    subprocess.run([CHROME, *OPCJE, f'--user-data-dir={TMP}/p-{k}', f'--screenshot={OUT}/{k}.png', f'file://{g}'], capture_output=True, timeout=50); return k, (OUT / f'{k}.png').exists()
if __name__ == '__main__':
    with cf.ThreadPoolExecutor(3) as ex: print(*ex.map(shot, sorted(f for f in TMP.glob('*.html') if re.match(r'(ig|k)\d-', f.name) and not f.stem.endswith('-pl'))), sep='\n')

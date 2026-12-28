#!/usr/bin/env python3
"""Angielskie grafiki rynkow 1080x1350 (polskie robi potem wersja_pl.py). Liczby tylko z publicznych plikow strony.
Uzycie: grafiki_rynki.py <folder z tic/etf/cofer json> <folder wyjsciowy> <folder tymczasowy> [ig1|ig2|ig3 ...]"""
import json, sys, subprocess, datetime as dt, pathlib, concurrent.futures as cf
SRC, OUT, TMP = map(pathlib.Path, sys.argv[1:4])
import sens
from miejsca import CHROME, OPCJE, REPO
J = lambda n: json.loads((SRC / f'{n}.json').read_text())
sg = lambda v, d=1: ('+' if v > 0 else '−' if v < 0 else '') + f'{abs(v):,.{d}f}'
fonts = ''.join(f"@font-face{{font-family:IS;font-weight:{w};src:url('file://{REPO}/fonts/InstrumentSans-{w}-latin.woff2')}}" for w in (400, 500, 600, 700))
CSS = fonts + """
*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;background:#000;color:#f5f5f7;font-family:IS;padding:72px 72px 60px;display:flex;flex-direction:column;font-variant-numeric:tabular-nums}
.top{display:flex;justify-content:space-between;align-items:center}.logo{font-weight:700;font-size:44px;letter-spacing:-1.2px}.logo b{color:#0A84FF}
.pill{border:2px solid #3a3a3c;border-radius:99px;padding:10px 24px;font-size:26px;font-weight:500;color:#c7c7cc}
h1{font-size:70px;line-height:1.06;letter-spacing:-2px;font-weight:700;margin-top:54px;text-wrap:balance}.sub{font-size:32px;line-height:1.35;color:#a1a1a6;margin-top:20px}
.ch{flex:1;display:flex;flex-direction:column;justify-content:space-between;margin:28px 0 24px}
.foot{border-top:2px solid #2c2c2e;padding-top:26px;display:flex;justify-content:space-between;font-size:27px;color:#a1a1a6}.foot b{color:#f5f5f7;font-weight:600}
.row{display:grid;align-items:center;font-size:32px;font-weight:500}.bar{height:26px;border-radius:0 5px 5px 0;background:#0A84FF}.num{text-align:right;font-weight:600}
.u{color:#30D158}.d{color:#FF453A}.hd{font-size:25px;color:#a1a1a6;font-weight:500}.fl{width:38px;height:38px;border-radius:50%;object-fit:cover;display:block}
""" + sens.STYL
def page(pill, h1, sub, chart, temat):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><style>{CSS}</style><body><div class="top"><div class="logo">CapitalFlow<b>AI</b></div><div class="pill">{pill}</div></div>
<h1>{h1}</h1><div class="sub">{sub}</div><div class="ch">{chart}</div>{sens.ramka(temat, "en")}<div class="foot"><b>capitalflowai-app.github.io</b><span>Not investment advice</span></div><div class="kan">{sens.KANALY}</div></body></html>"""
P = {}
# 1. rezerwy wedlug walut
c = J('cofer'); y, q = c['asof'].split('-'); R = c['rows']
N = dict(USD='US dollar', EUR='Euro', JPY='Japanese yen', GBP='British pound', CNY='Chinese yuan', CAD='Canadian dollar', AUD='Australian dollar', CHF='Swiss franc', OTHC='Other currencies')
keys = sorted((k for k in R if k != 'OTHC'), key=lambda k: -R[k]['sh']) + ['OTHC']; mx = R['USD']['sh']
rows = ''.join(f'<div class="row" style="grid-template-columns:290px 1fr 130px"><span>{N[k]}</span><div class="bar" style="width:{max(R[k]["sh"]/mx*100,.6):.2f}%{";background:#8E8E93" if k=="OTHC" else ""}"></div><span class="num">{R[k]["sh"]:.2f}%</span></div>' for k in keys)
P['ig1-reserve-currencies'] = page(f'{q} {y}', "Which currencies central banks hold", f"Share of global currency reserves. The dollar’s share: {sg(R['USD']['d1'],2)} pp in a quarter, {sg(R['USD']['d4'],2)} pp in a year.", rows, 'rezerwy-walut')
# 2. kto trzyma obligacje USA
h = J('tic')['holders']; m = dt.datetime.strptime(h['asof'], '%Y-%m').strftime('%B %Y')
F = {'Japan':'jp','United Kingdom':'gb','China, Mainland':'cn','Belgium':'be','Cayman Islands':'ky','Luxembourg':'lu','Canada':'ca','Ireland':'ie','France':'fr','Switzerland':'ch'}
top = h['top'][:10]; mx = top[0][1]; g = 'grid-template-columns:62px 272px 1fr 140px 150px'
rows = f'<div class="row hd" style="{g}"><span></span><span></span><span></span><span class="num">$ billion</span><span class="num">1 year</span></div>' + ''.join(
 f'<div class="row" style="{g}"><img class="fl" src="file://{REPO}/img/flagi/{F[n]}.svg"><span>{n.replace(", Mainland","")}</span><div class="bar" style="width:{v/mx*100:.2f}%"></div><span class="num">{v:,.1f}</span><span class="num {"u" if d12>0 else "d"}">{sg(d12)}</span></div>' for n, v, d1, d12 in top)
P['ig2-treasury-holders'] = page(m, 'Who holds US government debt?', f"Foreign holders own ${h['total']:,.0f}B of US Treasuries, {'up' if h['total_d12']>0 else 'down'} ${abs(h['total_d12']):.1f}B in a year. The 10 largest:", rows, 'dlug-usa')
# 3. ETF-y na bitcoina, 22 sesje
b = J('etf')['assets']['btc']; d = b['day'][-b['m_n']:]; assert abs(sum(v for _, v in d) - b['m']) < .01 and d[-1][1] == b['d1']
D = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc); lab = lambda t: D(t).strftime('%b ') + str(D(t).day)
W, H, L = 936, 540, 96; KR = next(k for k in (100, 200, 400, 500, 1000, 2000, 5000) if max(abs(v) for _, v in d) <= 3 * k); hi = KR * max(1, -int(-max(v for _, v in d) // KR)) * 1.15; lo = -KR * max(1, -int(min(v for _, v in d) // KR)) * 1.15; Y = lambda v: 20 + (hi - v) / (hi - lo) * (H - 70); st = (W - L) / len(d); bw = st - 10; s = ''
for t in [k * KR for k in range(4, -5, -1) if lo < k * KR < hi]:
    s += f'<line x1="{L}" x2="{W}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{"#8e8e93" if t==0 else "#2c2c2e"}" stroke-width="2"/><text x="{L-14}" y="{Y(t)+9:.1f}" text-anchor="end">{sg(t,0) if t else "0"}</text>'
for i, (t, v) in enumerate(d):
    x = L + i * st + 5; a, z = sorted((Y(0), Y(v))); r = min(5, (z - a) / 2); col = '#30D158' if v > 0 else '#FF453A'
    s += (f'<path fill="{col}" d="M{x:.1f} {z:.1f}V{a+r:.1f}Q{x:.1f} {a:.1f} {x+r:.1f} {a:.1f}H{x+bw-r:.1f}Q{x+bw:.1f} {a:.1f} {x+bw:.1f} {a+r:.1f}V{z:.1f}Z"/>' if v > 0 else
          f'<path fill="{col}" d="M{x:.1f} {a:.1f}V{z-r:.1f}Q{x:.1f} {z:.1f} {x+r:.1f} {z:.1f}H{x+bw-r:.1f}Q{x+bw:.1f} {z:.1f} {x+bw:.1f} {z-r:.1f}V{a:.1f}Z"/>')
cx = lambda i: L + i * st + 5 + bw / 2; i0 = min(range(len(d)), key=lambda i: d[i][1])
s += f'<text class="v" x="{W}" y="{Y(d[-1][1])+(-16 if d[-1][1]>0 else 36):.1f}" text-anchor="end">{sg(d[-1][1],0)}</text><text class="v" x="{cx(i0):.1f}" y="{Y(d[i0][1])+36:.1f}" text-anchor="middle">{sg(d[i0][1],0)}</text>'
for i, an in ((0, 'start'), (len(d)//2, 'middle'), (len(d)-1, 'end')): s += f'<text x="{L+5 if i==0 else W if an=="end" else cx(i):.1f}" y="{H-4}" text-anchor="{an}">{lab(d[i][0])}</text>'
P['ig3-bitcoin-etf-flows'] = page(lab(d[-1][0]) + D(d[-1][0]).strftime(', %Y'), f"US bitcoin ETFs:<br><span style='white-space:nowrap'>{sg(b['m']/1000).replace('−','−$').replace('+','+$')}B</span> in {len(d)} sessions", f"Daily net flow, $ million. Money came in on {sum(v>0 for _,v in d)} of {len(d)} days, including {sg(b['d1'],0).replace('+','+$')}M on {lab(d[-1][0])}." if b['d1'] > 0 else f"Daily net flow, $ million. Money came in on {sum(v>0 for _,v in d)} of {len(d)} days. On {lab(d[-1][0])}: {sg(b['d1'],0).replace('−','−$')}M.",
 f'<style>svg text{{fill:#a1a1a6;font:500 25px IS}}svg .v{{fill:#f5f5f7;font-weight:600;font-size:30px;stroke:#000;stroke-width:10px;paint-order:stroke}}</style><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{s}</svg>', 'etf-btc')
def shot(kv):
    k, v = kv; f = TMP / f'{k}.html'; f.write_text(v)
    subprocess.run([CHROME,*OPCJE,f'--user-data-dir={TMP}/prof-{k}',f'--screenshot={OUT}/{k}.png',f'file://{f}'], capture_output=True, timeout=50)
    return k, (OUT / f'{k}.png').exists()
P = {k: v for k, v in P.items() if not sys.argv[4:] or k[:3] in sys.argv[4:]}
with cf.ThreadPoolExecutor(3) as ex: print(*ex.map(shot, P.items()))

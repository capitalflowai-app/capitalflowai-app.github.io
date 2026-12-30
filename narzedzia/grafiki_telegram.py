#!/usr/bin/env python3
"""Rysuje grafiki 1080x1350 w stylu strony, od razu po angielsku i po polsku. Biblioteka dla tematy.py i wiadomosci.

karta() sklada strone, slupki() / linia() / kolumny() / tabela() / lista() rysuja srodek, zapisz() robi dwa pliki PNG.
"""
import concurrent.futures as cf, html, pathlib, re, subprocess, tempfile

import sens
from miejsca import CHROME, OPCJE, REPO

GR, RD, BL = '#30D158', '#FF453A', '#0A84FF'
W, H = 936, 540
esc = lambda t: re.sub(r'(?<!\w)([wzioauWZIOAU]) ', '\\1\u00a0', html.escape(t))  # jednoliterowe slowa nie zostaja na koncu wiersza

_f = lambda w, z, r: f"@font-face{{font-family:IS;font-weight:{w};src:url('file://{REPO}/fonts/InstrumentSans-{w}-{z}.woff2'){r}}}"
CSS = ''.join(_f(w, 'latin', '') + _f(w, 'latin-ext', ';unicode-range:U+0100-02AF,U+1E00-1EFF') for w in (500, 600, 700)) + """
*{box-sizing:border-box;margin:0}html{background:#000}body{width:1080px;height:1350px;background:#000;color:#f5f5f7;font-family:IS;font-weight:500;padding:72px 72px 60px;display:flex;flex-direction:column;font-variant-numeric:tabular-nums}
.top{display:flex;justify-content:space-between;align-items:center}.logo{font-weight:700;font-size:44px;letter-spacing:-1.2px}.logo b{color:#0A84FF}.pill{border:2px solid #3a3a3c;border-radius:99px;padding:10px 24px;font-size:26px;color:#c7c7cc}
h1{line-height:1.08;letter-spacing:-2px;font-weight:700;margin-top:48px;text-wrap:balance}.sub{font-size:31px;line-height:1.35;color:#a1a1a6;margin-top:18px}
.ch{flex:1;display:flex;flex-direction:column;justify-content:space-evenly;margin:28px 0 24px;min-height:0}.src{font-size:22px;color:#8e8e93;margin-bottom:18px}
.foot{border-top:2px solid #2c2c2e;padding-top:24px;display:flex;justify-content:space-between;font-size:27px;color:#a1a1a6}.foot b{color:#f5f5f7;font-weight:600}
.r{display:grid;align-items:center;font-size:31px;column-gap:18px}.fl{width:38px;height:38px;border-radius:50%;object-fit:cover;display:block}.n{text-align:right;font-weight:600;white-space:nowrap}.u{color:#30D158}.d{color:#FF453A}.g{color:#a1a1a6}
.tor{position:relative;height:26px}.tor i{position:absolute;top:0;height:26px;display:block}.tor u{position:absolute;top:-9px;height:44px;width:2px;background:#48484a}
.hd{font-size:25px;color:#a1a1a6}text{font-family:IS;font-weight:500;fill:#a1a1a6;font-size:25px}.v{fill:#f5f5f7;font-weight:600;font-size:32px;stroke:#000;stroke-width:9px;paint-order:stroke}
.li{display:grid;grid-template-columns:46px 1fr;column-gap:22px;font-size:37px;line-height:1.32;align-items:start}.li i{width:14px;height:14px;border-radius:50%;background:#0A84FF;margin:18px 0 0 14px}
.box{border-left:6px solid #0A84FF;padding:4px 0 4px 28px;font-size:33px;line-height:1.36;color:#c7c7cc}.box b{display:block;color:#0A84FF;font-size:27px;margin-bottom:8px;font-weight:600}.fg{display:flex;gap:18px;margin-top:44px}.fg img{width:92px;height:92px;border-radius:50%;object-fit:cover}
""" + sens.STYL


def flaga(k):
    p = REPO / 'img/flagi' / f'{k}.svg'
    if not p.exists():
        raise ValueError(f'brak flagi {k}')
    return f'file://{p}'


def karta(jezyk, data, tytul, opis, srodek, zrodlo='', flagi=(), temat='', sens_=None):
    zrodlo = sens.podpis(zrodlo)
    n = len(tytul)
    px = 70 if n <= 44 else 62 if n <= 64 else 54 if n <= 90 else 47
    fg = '<div class="fg">' + ''.join(f'<img src="{flaga(k)}">' for k in flagi) + '</div>' if flagi else ''
    return (f'<!doctype html><html lang="{jezyk}"><meta charset="utf-8"><style>{CSS}</style><body><div class="top"><div class="logo">CapitalFlow<b>AI</b></div><div class="pill">{esc(data)}</div></div>{fg}'
            f'<h1 style="font-size:{px}px">{esc(tytul)}</h1>' + (f'<div class="sub">{esc(opis)}</div>' if opis else '') + f'<div class="ch">{srodek}</div>' + sens.ramka(temat, jezyk, sens_) + (f'<div class="src">{esc(zrodlo)}</div>' if zrodlo else '') +
            f'<div class="foot"><b>capitalflowai-app.github.io</b><span>{"Not investment advice" if jezyk == "en" else "To nie porada inwestycyjna"}</span></div><div class="kan">{sens.KANALY}</div></body></html>')


def slupki(w, kolor=None):
    """w: [(flaga albo None, nazwa, wartosc, napis)]. Wartosci ze znakiem: zielony/czerwony od wspolnego zera."""
    ma_fl, znak = any(x[0] for x in w), any(x[2] < 0 for x in w) or kolor is None
    hi, lo = max(0, *(x[2] for x in w)), min(0, *(x[2] for x in w))
    zakres = (hi - lo) or 1
    zero = -lo / zakres * 100
    kol = ('42px ' if ma_fl else '') + '300px 1fr 170px'
    s = ''
    for f, nazwa, v, napis in w:
        dl = max(abs(v) / zakres * 100, .7 if v else 0)
        r = '0 5px 5px 0' if v >= 0 else '5px 0 0 5px'
        k = (GR if v > 0 else RD) if znak else kolor
        s += (f'<div class="r" style="grid-template-columns:{kol}">' + (f'<img class="fl" src="{flaga(f)}">' if f else '<span></span>' if ma_fl else '') + f'<span>{esc(nazwa)}</span>'
              f'<div class="tor"><i style="left:{zero if v >= 0 else zero - dl:.2f}%;width:{dl:.2f}%;background:{k};border-radius:{r}"></i>' + (f'<u style="left:{zero:.2f}%"></u>' if znak else '') + f'</div><span class="n">{esc(napis)}</span></div>')
    return s


def tabela(naglowki, w):
    """w: [(flaga, nazwa, wartosc, zmiana, kierunek)], kierunek: 1, 0, -1"""
    k = 'grid-template-columns:42px 1fr 220px 220px'
    return f'<div class="r hd" style="{k}"><span></span><span></span>' + ''.join(f'<span class="n">{esc(x)}</span>' for x in naglowki) + '</div>' + ''.join(
        f'<div class="r" style="{k}"><img class="fl" src="{flaga(f)}"><span>{esc(a)}</span><span class="n">{esc(b)}</span><span class="n {"u" if z > 0 else "d" if z < 0 else "g"}">{esc(c)}</span></div>' for f, a, b, c, z in w)


def lista(w):
    """w: [(kiedy, flaga, co)]"""
    return ''.join(f'<div class="r" style="grid-template-columns:225px 42px 1fr"><span class="g" style="white-space:nowrap">{esc(a)}</span><img class="fl" src="{flaga(f)}"><span style="line-height:1.2">{esc(b)}</span></div>' for a, f, b in w)


def fakty(w):
    """w: [(co, liczba, kiedy)]: kafelki w dwoch kolumnach"""
    return '<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px">' + ''.join(f'<div style="border:2px solid #2c2c2e;border-radius:24px;padding:11px 26px 13px"><div style="font-size:29px;color:#c7c7cc;line-height:1.2">{esc(a)}</div><div style="font-size:58px;font-weight:700;letter-spacing:-2px;line-height:1.14">{esc(b)}</div><div style="font-size:24px;color:#8e8e93">{esc(k)}</div></div>' for a, b, k in w) + '</div>'


def duza(liczba, podpis):
    """Jedna wielka liczba z podpisem."""
    return f'<div><div style="font-size:{170 if len(liczba) <= 7 else 130 if len(liczba) <= 11 else 104}px;font-weight:700;letter-spacing:-5px;line-height:1.05;color:{BL};white-space:nowrap">{esc(liczba)}</div><div style="font-size:42px;line-height:1.3;color:#c7c7cc;margin-top:22px">{esc(podpis)}</div></div>'


def _os(lo, hi):
    z = (hi - lo) or abs(hi) or 1
    for k in [m * 10 ** e for e in range(-4, 9) for m in (1, 2, 5)]:
        if z / k <= 5:
            return k
    raise ValueError('za duzy zakres')


def linia(p, fmt, daty):
    """p: wartosci po kolei, fmt: jak je pisac, daty: (poczatek, srodek, koniec)"""
    lo, hi = min(p), max(p)
    k = _os(lo, hi)
    m = (hi - lo) * .12 or 1
    lo, hi = lo - m, hi + m
    lf = 120
    X = lambda i: lf + i / (len(p) - 1) * (W - lf - 14)
    Y = lambda v: 24 + (hi - v) / (hi - lo) * (H - 96)
    s = ''
    i = int(lo // k) + 1
    while i * k < hi:
        s += f'<line x1="{lf}" x2="{W}" y1="{Y(i*k):.1f}" y2="{Y(i*k):.1f}" stroke="#2c2c2e" stroke-width="2"/><text x="{lf-16}" y="{Y(i*k)+9:.1f}" text-anchor="end">{esc(fmt(i*k))}</text>'
        i += 1
    s += '<path fill="none" stroke="%s" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" d="M%s"/>' % (BL, 'L'.join(f'{X(i):.1f} {Y(v):.1f}' for i, v in enumerate(p)))
    # napis nad albo pod cala linia w tym miejscu, zeby jej nie zaslanial
    szer = len(fmt(p[-1], True)) * 18 + 14
    blisko = [Y(v) for i, v in enumerate(p) if X(i) > W - szer]
    nad, pod = min(blisko) - 24, max(blisko) + 46
    yn = nad if nad > 30 and (Y(p[-1]) - nad <= pod - Y(p[-1]) + 40 or pod > H - 60) else pod
    s += f'<circle cx="{X(len(p)-1):.1f}" cy="{Y(p[-1]):.1f}" r="10" fill="{BL}" stroke="#000" stroke-width="4"/><text class="v" x="{W}" y="{yn:.1f}" text-anchor="end">{esc(fmt(p[-1], True))}</text>'
    return _svg(s + _daty(daty, lf))


def kolumny(p, fmt, daty):
    """p: wartosci (moga byc ujemne), podpisana ostatnia i skrajna"""
    lo, hi = min(0, *p), max(0, *p)
    k = _os(lo, hi)
    m = (hi - lo) * .12
    lo, hi = (lo - m if lo < 0 else 0), (hi + m if hi > 0 else 0)
    lf = 120
    st = (W - lf) / len(p)
    b = min(46, st - 10)
    Y = lambda v: 24 + (hi - v) / (hi - lo) * (H - 96)
    s = ''
    i = -int(-lo // k)
    while i * k <= hi:
        s += f'<line x1="{lf}" x2="{W}" y1="{Y(i*k):.1f}" y2="{Y(i*k):.1f}" stroke="{"#8e8e93" if i == 0 else "#2c2c2e"}" stroke-width="2"/><text x="{lf-16}" y="{Y(i*k)+9:.1f}" text-anchor="end">{esc(fmt(i*k))}</text>'
        i += 1
    skr = max(range(len(p)), key=lambda i: abs(p[i]))
    for i, v in enumerate(p):
        x = lf + (i + .5) * st - b / 2
        a, z = sorted((Y(0), Y(v)))
        r = min(5, (z - a) / 2)
        s += (f'<path fill="{GR}" d="M{x:.1f} {z:.1f}V{a+r:.1f}Q{x:.1f} {a:.1f} {x+r:.1f} {a:.1f}H{x+b-r:.1f}Q{x+b:.1f} {a:.1f} {x+b:.1f} {a+r:.1f}V{z:.1f}Z"/>' if v > 0 else
              f'<path fill="{RD}" d="M{x:.1f} {a:.1f}V{z-r:.1f}Q{x:.1f} {z:.1f} {x+r:.1f} {z:.1f}H{x+b-r:.1f}Q{x+b:.1f} {z:.1f} {x+b:.1f} {z-r:.1f}V{a:.1f}Z"/>')
    for i in {skr, len(p) - 1}:
        s += f'<text class="v" x="{W if i == len(p) - 1 else lf + (i + .5) * st:.1f}" y="{Y(p[i]) + (-16 if p[i] > 0 else 40):.1f}" text-anchor="{"end" if i == len(p) - 1 else "middle"}">{esc(fmt(p[i], True))}</text>'
    return _svg(s + _daty(daty, lf))


def _daty(d, lf):
    return ''.join(f'<text x="{x:.1f}" y="{H-6}" text-anchor="{a}">{esc(t)}</text>' for t, x, a in zip(d, (lf, (lf + W) / 2, W), ('start', 'middle', 'end')))


def _svg(s):
    return f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{s}</svg>'


def punkty(w, naglowek, dlaczego):
    return ''.join(f'<div class="li"><i></i><span>{esc(x)}</span></div>' for x in w) + f'<div class="box"><b>{esc(naglowek)}</b>{esc(dlaczego)}</div>'


def zapisz(en, pl, plik):
    """Zapisuje <plik>.png i <plik>-pl.png. Sprawdza tez, czy tekst miesci sie na grafice."""
    plik = pathlib.Path(plik)
    plik.parent.mkdir(parents=True, exist_ok=True)
    # skrypt w stronie wpisuje do tytulu, czy cos wystaje poza kadr
    kontrola = '<script>addEventListener("load",()=>document.fonts.ready.then(()=>{const c=document.querySelector(".ch"),b=document.body;let z=b.scrollHeight>1350||b.scrollWidth>1080||c.scrollHeight>c.clientHeight+2;document.querySelectorAll(".r>span,h1,.pill").forEach(e=>{if(e.scrollWidth>e.clientWidth+2)z=true});document.title=z?"WYSTAJE":"MIESCI"}))</script>'

    def jedna(x):
        kod, cel = x
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            f = pathlib.Path(t) / 'g.html'
            f.write_text(kod.replace('</body>', kontrola + '</body>'), encoding='utf8')
            op = [CHROME, *OPCJE]
            cel.unlink(missing_ok=True)
            subprocess.run(op + [f'--user-data-dir={t}/p', f'--screenshot={cel}', f'file://{f}'], capture_output=True, timeout=60)
            d = subprocess.run(op + [f'--user-data-dir={t}/p', '--dump-dom', '--virtual-time-budget=3000', f'file://{f}'], capture_output=True, text=True, timeout=60).stdout
        if not cel.exists():
            raise ValueError(f'nie powstala grafika {cel.name}')
        if '<title>MIESCI</title>' not in d:
            raise ValueError(f'tekst nie miesci sie na grafice {cel.name}')
    with cf.ThreadPoolExecutor(2) as ex:
        list(ex.map(jedna, [(en, plik.with_name(plik.name + '.png')), (pl, plik.with_name(plik.name + '-pl.png'))]))

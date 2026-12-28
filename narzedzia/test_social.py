#!/usr/bin/env python3
"""Test automatu bez internetu i bez wysylania: udawane portale, udawany czas, losowe awarie. Uzycie: test_social.py [ile symulacji]"""
import collections, datetime as dt, json, os, pathlib, random, sys, tempfile, types

os.environ['SOCIAL_BEZ_GITA'] = '1'
os.environ['GITHUB_ACTIONS'] = '1'
os.environ['TELEGRAM_KEY'] = os.environ['BUFFER_KEY'] = 'proba'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import portale as P, social as S, uklad

GRUPY = ['rynki', 'rynki', 'usa', 'usa', 'krypto', 'krypto', 'gospodarka', 'gospodarka', 'kanaly']


class Padl(BaseException):
    """Serwer zgasl w polowie pracy."""


def symulacja(ziarno, dni=14, awarie=True):
    r = random.Random(ziarno)
    zegar = [dt.datetime(2027, 1, 4, 0, 3, tzinfo=dt.timezone.utc)]
    wyslane = collections.defaultdict(list)  # portal -> [(czas, tekst)] naprawde opublikowane
    buf = {}
    zdalny = {'stan': None}
    psuj = lambda p: awarie and r.random() < p
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        t = pathlib.Path(t)
        (t / 'kolejka').mkdir(), (t / 'stan').mkdir()
        S.KAT, S.STAN, S.LOG, S.STOP, S.KOL, S.PROBA = t, t / 'stan/stan.json', t / 'stan/dziennik.log', t / 'STOP', t / 'kolejka', t / 'PROBA'
        S.teraz = lambda: zegar[0]
        S.print = lambda *a, **k: None

        def zapisz(s, opis):
            if psuj(.02):
                raise Padl
            if psuj(.03):
                return False
            zdalny['stan'] = json.dumps(s)
            if psuj(.02):
                raise Padl
            return True
        S.zapisz = zapisz

        def tg(tekst, ob, cicho=True):
            assert len(ob) == 2 and all(o.exists() for o in ob)
            if psuj(.05):
                raise P.Blad('odmowa')
            wyslane['telegram'].append((zegar[0], tekst))
            if psuj(.04):
                raise P.Niepewne('urwane')
            if psuj(.02):
                raise Padl
            return f'https://t.me/x/{len(wyslane["telegram"])}'

        def bufor(p, k, tekst, ob):
            assert len(ob) == 2 and all(o.exists() for o in ob)
            if psuj(.05):
                raise P.Blad('odmowa')
            i = f'id{len(buf)}'
            z = 'error' if psuj(.05) else 'sent'
            buf[i] = {'id': i, 'portal': p, 'text': tekst + ' ', 'status': z, 'sentAt': zegar[0].isoformat(), 'dueAt': None, 'createdAt': zegar[0].isoformat(), 'externalLink': f'https://{p}/{i}', 'error': {'message': 'x'} if z == 'error' else None}
            if z == 'sent':
                wyslane[p].append((zegar[0], tekst))
            if psuj(.04):
                raise P.Niepewne('urwane')
            if psuj(.02):
                raise Padl
            return i, ''

        def czekaj(p, i, czasy=()):
            if psuj(.1):
                return ''
            if buf[i]['status'] == 'error':
                raise P.Blad('portal odrzucil')
            return buf[i]['externalLink']

        def kanal(p):
            if psuj(.03):
                raise P.Blad('brak polaczenia')
            return {'org': 'o', 'id': p}
        P.telegram, P.buffer, P.poczekaj, P.kanal = tg, bufor, czekaj, kanal
        P.ostatnie = lambda k: [x for x in buf.values() if x['portal'] == k['id']][::-1][:40]
        P.stan_posta = lambda i: buf[i]

        def tem(n, g, co_ile):
            def f(plik):
                if psuj(.05):
                    raise ValueError('nie pobrano x.json')
                o = int(zegar[0].timestamp() // (co_ile * 3600))
                if plik:
                    for q in ('.png', '-pl.png'):
                        plik.with_name(plik.name + q).write_bytes(b'x')
                return [n, o], {'n': n, 'o': o}
            return {'f': f, 'godz': co_ile, 'grupa': g}
        T = {('kanaly' if g == 'kanaly' else f't{i}'): tem('kanaly' if g == 'kanaly' else f't{i}', g, 330 if g == 'kanaly' else [20, 20, 24, 24, 44, 68, 200, 400][i]) for i, g in enumerate(GRUPY)}
        tekst = lambda n, x: f'{x["n"]}/{x["o"]} {uklad.NIE_PORADA}'
        sys.modules['tematy'] = types.SimpleNamespace(TEMATY=T)
        S.sys.modules['uklad'] = types.SimpleNamespace(PORTALE={p: tekst for p in S.PLAN}, NIE_PORADA=uklad.NIE_PORADA)

        def karty(d, plik):
            for q in ('.png', '-pl.png'):
                plik.with_name(plik.name + q).write_bytes(b'x')
        sys.modules['nowina'] = types.SimpleNamespace(karty=karty, tekst=lambda d, p: f'{d["tytul"]} {uklad.NIE_PORADA}')
        koniec = zegar[0] + dt.timedelta(days=dni)
        przerwa_od = zegar[0] + dt.timedelta(days=5)
        nr = 0
        while zegar[0] < koniec:
            if awarie and przerwa_od < zegar[0] < przerwa_od + dt.timedelta(hours=30):  # serwer nie dziala ponad dobe
                zegar[0] += dt.timedelta(minutes=20)
                continue
            if zegar[0].hour in (7, 16) and zegar[0].minute < 20:
                nr += 1
                (t / f'kolejka/{zegar[0]:%Y-%m-%d-%H}-w{nr}.json').write_text(json.dumps({'czas': zegar[0].isoformat(), 'tytul': f'w{nr}'}))
            if zdalny['stan'] is not None:
                S.STAN.write_text(zdalny['stan'])
            elif S.STAN.exists():
                S.STAN.unlink()
            if S.pora():
                try:
                    S.przebieg(True)
                except Padl:
                    pass
            zegar[0] += dt.timedelta(minutes=r.choice([10, 15, 20, 45]) if awarie else 15)
    return wyslane


def sprawdz(w, opis, awarie):
    for p, x in w.items():
        dane = [(c, t) for c, t in x if not t.startswith('w')]
        ile = collections.Counter(t for _, t in x)
        assert max(ile.values()) == 1, (opis, p, 'powtorka', ile.most_common(2))
        dni = collections.Counter(c.astimezone(S.PL).date() for c, _ in dane)
        assert max(dni.values()) <= S.PLAN[p]['dzien'], (opis, p, 'za duzo', dni)
        for (a, _), (b, _) in zip(dane, dane[1:]):
            assert (b - a).total_seconds() >= S.PLAN[p]['przerwa'] * 3600 - 1, (opis, p, 'za szybko', a, b)
        for c, _ in dane:
            assert S.okno(p, c.astimezone(S.PL)), (opis, p, 'poza godzinami', c)
        for n in {t.split('/')[0] for _, t in dane}:
            k = [c for c, t in dane if t.split('/')[0] == n]
            assert all((b - a).total_seconds() >= S.PLAN[p]['temat'] * 3600 - 1 for a, b in zip(k, k[1:])), (opis, p, n, 'temat wrocil za wczesnie')
    if not awarie:
        d = {p: len(x) for p, x in w.items()}
        assert d['instagram'] >= 14 and d['x'] >= 28 and d['telegram'] >= 40, (opis, 'za malo postow', d)


if __name__ == '__main__':
    N = int(sys.argv[1]) if sys.argv[1:] else 40
    w = symulacja(0, awarie=False)
    sprawdz(w, 'bez awarii', False)
    print('bez awarii, 14 dni:', {p: len(x) for p, x in w.items()})
    s = collections.Counter()
    for z in range(1, N + 1):
        w = symulacja(z)
        sprawdz(w, f'ziarno {z}', True)
        s.update({p: len(x) for p, x in w.items()})
    print(f'{N} symulacji z awariami, srednio postow:', {p: round(v / N, 1) for p, v in s.items()})
    print('OK: zadnych powtorek, limity i godziny zachowane')

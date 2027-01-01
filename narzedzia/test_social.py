#!/usr/bin/env python3
"""Test automatu bez internetu i bez wysylania: udawane portale, udawany czas, losowe awarie. Uzycie: test_social.py [ile symulacji] [od ktorej]"""
import collections, datetime as dt, html, json, os, pathlib, random, re, sys, tempfile, types

os.environ['SOCIAL_BEZ_GITA'] = '1'
os.environ['GITHUB_ACTIONS'] = '1'
os.environ['TELEGRAM_KEY'] = os.environ['BUFFER_KEY'] = os.environ['DISCORD_KEY'] = 'proba'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import portale as P, sens, social as S, uklad
import nowina as _nowina
import ze_strony as ZE_STRONY

PRAWDZIWE = {'uklad': uklad, 'nowina': _nowina, 'sens': sens}  # symulacja podstawia wlasne, a uklady sprawdzamy na prawdziwych

# tyle tematow i taki rytm nowych danych jak w tematy.py: codzienne, tygodniowe i miesieczne
RYTM = [(g, h) for h, w in ((24, ['akcje', 'waluty', 'obligacje', 'krypto', 'krypto', 'krypto', 'krypto', 'krypto', 'surowce', 'krypto', 'krypto']), (48, ['gospodarka', 'nauka']),
                            (168, ['przeplywy', 'przeplywy', 'przeplywy', 'surowce', 'waluty', 'waluty', 'obligacje', 'kalendarz']), (720, ['stopy', 'stopy', 'stopy', 'stopy', 'waluty', 'gospodarka', 'gospodarka', 'przeplywy', 'obligacje']),
                            (2200, ['gospodarka', 'gospodarka', 'gospodarka', 'obligacje', 'waluty'])) for g in w] + [('kanaly', 330)]


STAN_KONCOWY = {}


RELACJE, OZNACZONE = [], []  # relacje i posty z Discorda: (tekst, czy @everyone)


class Padl(BaseException):
    """Serwer zgasl w polowie pracy."""


def symulacja(ziarno, dni=14, awarie=True, zgoda='discord\n'):
    r = random.Random(ziarno)
    RELACJE.clear(), OZNACZONE.clear()
    zegar = [dt.datetime(2027, 1, 4, 0, 3, tzinfo=dt.timezone.utc)]
    wyslane = collections.defaultdict(list)  # portal -> [(czas, tekst)] naprawde opublikowane
    buf = {}
    zdalny = {'stan': None}
    psuj = lambda p: awarie and r.random() < p
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        t = pathlib.Path(t)
        (t / 'kolejka').mkdir(), (t / 'stan').mkdir()
        S.KAT, S.STAN, S.LOG, S.STOP, S.KOL, S.PROBA, S.ZGODA = t, t / 'stan/stan.json', t / 'stan/dziennik.log', t / 'STOP', t / 'kolejka', t / 'PROBA', t / 'ZGODA'
        if zgoda:
            S.ZGODA.write_text(zgoda)
        zdalny['zgoda'] = zgoda
        S.teraz = lambda: zegar[0]
        S.print = lambda *a, **k: None

        def zapisz(s, opis):
            if psuj(.02):
                raise Padl
            if psuj(.03):
                return False
            S.policz(s)
            zdalny['stan'] = json.dumps(s)
            zdalny['zgoda'] = S.ZGODA.read_text() if S.ZGODA.exists() else ''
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

        def dc(tekst, ob, wszyscy=False):
            assert len(ob) == 2 and all(o.exists() for o in ob)
            if psuj(.05):
                raise P.Blad('odmowa')
            wyslane['discord'].append((zegar[0], tekst))
            OZNACZONE.append((tekst.split('/')[0].split()[0], wszyscy))
            if psuj(.04):
                raise P.Niepewne('urwane')
            if psuj(.02):
                raise Padl
            return f'https://discord.com/channels/1/2/{len(wyslane["discord"])}'

        def bufor(p, k, tekst, ob, rodzaj='post'):
            P.licznik[0] += 1
            assert len(ob) == (1 if rodzaj == 'story' else 2) and all(o.exists() for o in ob)
            if psuj(.05):
                raise P.Blad('odmowa')
            i = f'id{len(buf)}'
            z = 'error' if psuj(.05) else 'sent'
            buf[i] = {'id': i, 'portal': p, 'text': tekst + ' ', 'status': z, 'sentAt': zegar[0].isoformat(), 'dueAt': None, 'createdAt': zegar[0].isoformat(), 'externalLink': f'https://x.com/123/status/{i}' if p == 'x' else f'https://{p}/{i}/', 'error': {'message': 'x'} if z == 'error' else None}
            if rodzaj == 'story':
                assert p == 'instagram'
                RELACJE.append(tekst)
            elif z == 'sent':
                wyslane[p].append((zegar[0], tekst))
            if psuj(.04):
                raise P.Niepewne('urwane')
            if psuj(.02):
                raise Padl
            return i, f'https://twitter.com/Nazwa/status/{i}' if p == 'x' and z == 'sent' else ''  # jak naprawde: na X adres zmienia sie po chwili

        def stan_posta(i):
            P.licznik[0] += 1
            if psuj(.05):
                raise P.Niepewne('urwane')
            return buf[i]

        def kanal(p):
            if not P._mig:  # jak naprawde: dwa zapytania raz na przebieg
                P.licznik[0] += 2
                P._mig.append([])
            if psuj(.03):
                raise P.Blad('brak polaczenia')
            return {'org': 'o', 'id': p}
        P.telegram, P.discord, P.buffer, P.stan_posta, P.kanal = tg, dc, bufor, stan_posta, kanal
        P.ostatnie = lambda k: [x for x in list(buf.values())[::-1][:60] if x['portal'] == k['id']]

        def tem(n, g, co_ile):
            def f(plik):
                if psuj(.05):
                    raise ValueError('nie pobrano x.json')
                o = int(zegar[0].timestamp() // (co_ile * 3600))
                if plik:
                    for q in ('.png', '-pl.png'):
                        plik.with_name(plik.name + q).write_bytes(b'x')
                return [n, o], {'n': n, 'o': o}
            return {'f': f, 'godz': min(co_ile, 140) if g != 'kanaly' else co_ile, 'grupa': g}
        T = {n: tem(n, g, h) for i, (g, h) in enumerate(RYTM) for n in ['kanaly' if g == 'kanaly' else f't{i}']}
        # stopka jak naprawde, a temat t7 ma na Telegramie zepsuty tekst: tam nie moze wyjsc, a pozostalym portalom nie moze przeszkadzac
        tekst = lambda p: lambda n, x: f'{x["n"]}/{x["o"]} {"None" if (p, n) == ("telegram", "t7") else ""}{uklad.NIE_PORADA}\n{sens.INNE.get(p, "")}'
        sys.modules['tematy'] = types.SimpleNamespace(TEMATY=T)
        S.sys.modules['uklad'] = types.SimpleNamespace(PORTALE={p: tekst(p) for p in S.PLAN}, NIE_PORADA=uklad.NIE_PORADA, sam_czas=uklad.sam_czas)

        def karty(d, plik):
            for q in ('.png', '-pl.png'):
                plik.with_name(plik.name + q).write_bytes(b'x')
        sys.modules['relacja'] = types.SimpleNamespace(rysuj=lambda o, dzial: o)
        sys.modules['nowina'] = types.SimpleNamespace(karty=karty, tekst=lambda d, p: f'{d["tytul"]} {uklad.NIE_PORADA}')

        def wybierz(byly, tematy=()):  # co 3 godziny nowa wiadomosc na stronie, czasem strona nie odpowiada
            if psuj(.1):
                raise ValueError('nie pobrano')
            o = int(zegar[0].timestamp() // 10800)
            for k in range(o, o - 4, -1):
                n_ = f'2026-01-01-strona-tem{k % 4}-s{k}'
                if n_ not in byly and f'tem{k % 4}' not in tematy:
                    return n_, {'tytul': f's{k}', 'strona': 1}
        sys.modules['ze_strony'] = types.SimpleNamespace(wybierz=wybierz)
        koniec = zegar[0] + dt.timedelta(days=dni)
        przerwa_od = zegar[0] + dt.timedelta(days=5)
        nr = 0
        while zegar[0] < koniec:
            if awarie and przerwa_od < zegar[0] < przerwa_od + dt.timedelta(hours=30):  # serwer nie dziala ponad dobe
                zegar[0] += dt.timedelta(minutes=20)
                continue
            if zegar[0].hour in (7, 16) and zegar[0].minute < 20:
                nr += 1
                (t / f'kolejka/{zegar[0]:%Y-%m-%d-%H}-w{nr}.json').write_text(json.dumps({'czas': zegar[0].isoformat(), 'tytul': f'w{nr}', 'wszyscy': nr % 5 == 0, 'pilne': nr % 3 == 0}))
            if zdalny['stan'] is not None:
                S.STAN.write_text(zdalny['stan'])
            elif S.STAN.exists():
                S.STAN.unlink()
            S.ZGODA.write_text(zdalny['zgoda']) if zdalny['zgoda'] else S.ZGODA.unlink(missing_ok=True)
            if S.pora():
                try:
                    S.przebieg(True)
                except Padl:
                    pass
            zegar[0] += dt.timedelta(minutes=r.choice([10, 15, 20, 45]) if awarie else 15)
        STAN_KONCOWY.clear()
        STAN_KONCOWY.update(json.loads(zdalny['stan']))
    posty = collections.Counter(x['text'].split('/')[0].split()[0] for x in buf.values() if x['portal'] == 'instagram' and not x['text'].startswith(S.RELACJA))
    for t_, n in collections.Counter(RELACJE).items():
        assert n <= 2 * posty[re.sub(r'.*-', '', t_.split(' · ')[1])], ('relacja bez posta', t_, n)
    if not awarie:  # zrzut Petera (pilne) idzie na kazdy portal przy najblizszym przebiegu
        for p in ('x', 'instagram', 'discord'):
            w_ = {t.split()[0]: c for c, t in wyslane.get(p, []) if t[0] == 'w'}
            for q in range(3, nr, 3):
                assert p == 'discord' and not zgoda.strip() or 'discord t' in zgoda or f'w{q}' in w_ and w_[f'w{q}'].minute <= 20, ('zrzut nie wyszedl od razu', p, q)
    grupy = {n: t['grupa'] for n, t in T.items()}
    for n, w in OZNACZONE:  # @everyone: zawsze krypto i najwazniejsze wiadomosci, nigdy reszta
        assert w == (int(n[1:]) % 5 == 0 if n[0] == 'w' else n[0] != 's' and grupy[n] == 'krypto'), ('oznaczenie', n, w)
    return wyslane


def sprawdz(w, opis, awarie):
    for p, x in w.items():
        dane = [(c, t) for c, t in x if t[0] not in 'ws']
        ze_str = [c for c, t in x if t[0] == 's']
        for a, b in zip(ze_str, ze_str[1:]):
            assert (b - a).total_seconds() >= S.STRONA[p]['co'] * 3600 - 1, (opis, p, 'wiadomosci ze strony za czesto', a, b)
        assert max(collections.Counter(c.astimezone(S.PL).date() for c in ze_str).values(), default=0) <= S.STRONA[p]['dzien'], (opis, p, 'za duzo wiadomosci ze strony')
        assert awarie or len(ze_str) >= 7, (opis, p, 'za malo wiadomosci ze strony', len(ze_str))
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
        assert d['instagram'] >= 60 and d['x'] >= 115 and d['telegram'] >= 130 and d['discord'] >= 70, (opis, 'za malo postow', d)
        ma = {p: {t.split('/')[0] for _, t in x} for p, x in w.items()}
        assert 't7' not in ma['telegram'] and 't7' in ma['x'], (opis, 'zly tekst na jednym portalu')


if __name__ == '__main__':
    N, od = int(sys.argv[1]) if sys.argv[1:] else 40, int(sys.argv[2]) if sys.argv[2:] else 1
    w = symulacja(0, awarie=False)
    sprawdz(w, 'bez awarii', False)
    print('bez awarii, 14 dni:', {p: len(x) for p, x in w.items()})
    b = STAN_KONCOWY['buffer']
    print('relacje:', len(RELACJE), 'posty na Discordzie z @everyone:', sum(w for _, w in OZNACZONE), 'z', len(OZNACZONE))
    assert len(RELACJE) == 2 * len(w['instagram']) and not any(z for z in (STAN_KONCOWY.get('trwa') or {}).values() if S.godz_od(z['kiedy']) > 5), 'relacje albo niepotwierdzone posty'
    print('zapytania do Buffera na dobe:', round(sum(b.values()) / len(b)), 'najwiecej', max(b.values()))
    assert sum(b.values()) / len(b) * 30 < S.BUFOR['oszczednie'], 'za duzo zapytan'
    # kazdy prawdziwy uklad przechodzi przez bezpiecznik tekstu, a zepsuty nie (29.12.2026 stopka z „|” uciszyla Telegram)
    X = {'en': 'A costs 5.', 'pl': 'A kosztuje 5.', 'dane': 'TajneBiuro, CC BY 4.0, 29.12.2026, 08:14 UTC', 'xen': 'A 5.| B', 'xpl': 'A 5.| B', 'sens': ('Why.', 'Czemu.')}
    N_ = {'data': '2026-12-29', 'nazwy': ['TajnyPortal'], 'hasztagi': ['Gold', 'Zloto', 'C'], 'en': {'tytul': 'T', 'tekst': 'A.'}, 'pl': {'tytul': 'T', 'tekst': 'A.'}}
    for p in S.PLAN:
        assert not S.zly_tekst(p, PRAWDZIWE['uklad'].PORTALE[p]('ropa', X)) and not S.zly_tekst(p, PRAWDZIWE['nowina'].tekst(N_, p)), p
        assert S.zly_tekst(p, PRAWDZIWE['uklad'].PORTALE[p]('ropa', {**X, 'en': 'None', 'xen': 'nan'})) and S.zly_tekst(p, 'bez zastrzezenia'), p
    assert uklad._pierwsze('Spotkanie ws. Iranu dzis. Potem') == ('Spotkanie ws. Iranu dzis.', ' Potem'), 'skrot konczy zdanie'
    # wiadomosci ze strony: wybor i teksty na prawdziwym ukladzie danych
    ZS, t_ = ZE_STRONY, dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc)
    W = lambda id_, temat='fed', tyt='Fed signals more rate hikes', zm=-1.2, sila=1, **k: {'temat': temat, 't0': '2026-12-31T05:00Z', 'red': 5, 'id': id_, 'en_tytul': tyt, 'pl_tytul': 'Iraq i Fed', 'en': 'A.', 'pl': 'B.', 'foto': 'a-1', 'r': {'spx': {'zm': zm, 'sila': sila, 's': 1, 'h': 3.2}}, **k}
    J_ = lambda *w: {'ceny': '2026-12-31T08:16Z', 'at': '2026-12-31T07:00Z', 'ryn': {'spx': ['Akcje USA', 'US stocks']}, 'tem': {k: ['F', 'F', 'Czemu.', 'Why.'] for k in ('fed', 'ormuz', 'cla')}, 'w': list(w)}
    n_, d_ = ZS.wybierz([], teraz=t_, j=J_(W('a1')))
    assert n_ == '2026-12-31-strona-fed-a1-fed-signals-more-rate-hikes' and d_['pl']['tytul'] == 'Irak i Fed' and 'US stocks −1.2%' in d_['en']['tekst'] and 'Akcje USA −1,2%' in d_['pl']['tekst'], d_
    for p in S.PLAN:
        assert not S.zly_tekst(p, PRAWDZIWE['nowina'].tekst(d_, p)), p
    for zle in (W('a', red=3), W('a', foto='fed'), W('a', sila=0), W('a', 'ormuz'), W('a', t0='2026-12-30T12:00Z'), W('a', tyt='Irandu Vaanam Box Office Success'), W('a', tyt='Trump announces HUGE swap'), W('a', tyt='US stocks rise on Fed'), W('a', 'cla', 'India cuts tariffs on UK spirits'), W('a', tyt='US stocks drop 5-6% on Fed')):
        assert not ZS.wybierz([], teraz=t_, j=J_(zle)), zle
    assert not ZS.wybierz([], teraz=t_, j=J_(W('a', tyt='Shares down after Fed minutes, oil drops'), {**W('b', red=1), 'r': {'ropa': {'zm': 3.2, 'sila': 2, 'h': 3}}})), 'sprzeczna z cena'
    assert ZS.wybierz([], teraz=t_, j=J_(W('a', 'cla', 'Trump raises tariffs on Canadian cars to 35%'))), 'wazne cla przechodza'
    assert not ZS.wybierz([n_], teraz=t_, j=J_(W('a1'))) and not ZS.wybierz(['2026-12-31-0743-fed-signals-rate-hikes-ahead'], teraz=t_, j=J_(W('b'))) and not ZS.wybierz([], {'fed'}, teraz=t_, j=J_(W('b'))), 'powtorka'
    # zadnych nazw zrodel w tekstach; na grafice tylko podpis, ktorego wymaga licencja (Peter, 30.12.2026)
    for p in S.PLAN:
        for t_ in (PRAWDZIWE['uklad'].PORTALE[p]('ropa', X), PRAWDZIWE['nowina'].tekst(N_, p), PRAWDZIWE['nowina'].tekst({**N_, 'obraz': 'x', 'czas_wykresu': '12:30', **{j: {**N_[j], 'punkty': ['a', 'b']} for j in ('en', 'pl')}}, p)):
            assert not re.search(r'Tajn|CC BY|TradingView|Data:|Dane:|Sources|Źród', t_), (p, t_)
    assert S.zly_tekst('telegram', PRAWDZIWE['uklad'].PORTALE['telegram']('ropa', X).replace('📅 ', '📅 TajneBiuro, ')), 'bezpiecznik zrodel'
    pod = PRAWDZIWE['sens'].podpis
    assert [pod(q) for q in ('Data: EIA', 'Dane: Eurostat, BLS (USA)', 'Data: BIS. US: middle.', 'Price at 1.12.2026, 08:14 UTC. Data: Binance Vision, CC BY-NC-SA 4.0', 'Data: CFTC. Note.', '')] == ['', 'Dane: Eurostat', 'Data: BIS. US: middle.', 'Price at 1.12.2026, 08:14 UTC. Data: Binance Vision, CC BY-NC-SA 4.0', 'Note.', ''], 'podpis'
    # alarm, gdy portal milczy w swoich godzinach; noc sie nie liczy
    st = lambda h: {'portale': {p: {'posty': [{'kiedy': h, 'co': 'a', 'link': 'a'}]} for p in S.PLAN}, 'bledy': {}}
    zeg, S.teraz = S.teraz, lambda: dt.datetime(2026, 12, 30, 7, 51, tzinfo=dt.timezone.utc)
    with tempfile.TemporaryDirectory() as t_:
        S.STOP, S.ZGODA = pathlib.Path(t_) / 'STOP', pathlib.Path(t_) / 'ZGODA'
        assert any(x.startswith('telegram: od 29.12 13:27') for x in S.cisza(st('2026-12-29T12:27:00+00:00'))) and not S.cisza(st('2026-12-29T21:30:00+00:00')), 'alarm o ciszy'
    S.teraz = zeg
    # konczy sie darmowy limit: polowa postow, potem nic; Telegram bez zmian
    dzis = str(S.teraz().date())
    lim = lambda n, d=0: [S.limit(p, {'buffer': {'2026-01-01': n, dzis: d}}) for p in ('telegram', 'x', 'instagram')]
    assert (lim(0), lim(1700), lim(1900), lim(0, 450)) == ([10, 6, 3], [10, 3, 2], [10, 0, 0], [10, 0, 0]), 'zly limit'
    # Discord: bez zgody milczy, zgoda na jeden post dziala raz, takze przy awariach
    w = symulacja(0, 4, False, '')
    assert not w.get('discord') and len(w['telegram']) > 20, 'Discord bez zgody'
    for z in range(od, od + 4):
        w = symulacja(z, 6, True, 'discord t3\ndiscord t20\n')
        d = [t.split('/')[0] for _, t in w.get('discord', [])]
        assert len(d) == len(set(d)) and set(d) <= {'t3', 't20'}, ('zgoda na jeden post', d)
    assert set(t.split('/')[0] for _, t in symulacja(0, 6, False, 'discord t3\ndiscord t20\n')['discord']) == {'t3', 't20'}
    # tekst na Discord: linki z https://, bez przypadkowego formatowania
    assert uklad.linki_discord('a_b *c* capitalflowai-app.github.io\n📲 x.com/capitalflowia · Crypto.com') == 'a\\_b \\*c\\* https://capitalflowai-app.github.io\n📲 https://x.com/capitalflowia · Crypto.com'
    # etykiety cen na wykresie: kolejnosc jak na osi, bez nachodzenia, w kadrze
    r = {}
    k = (pathlib.Path(__file__).resolve().parent / 'wykres_krypto.py').read_text(encoding='utf8')
    exec(k[k.index('def rozsun('):k.index('def swiece(')], r)
    los = random.Random(od)
    for _ in range(3000):
        w = sorted([(los.uniform(0, 480), 24, 34, 1) for _ in range(los.randint(0, 6))] + [(los.uniform(0, 480), 27, 27, 3)])
        y = r['rozsun'](w, 498)
        assert y[0] >= w[0][1] - .01 and y[-1] <= 498 - w[-1][2] + .01 and all(b - a >= p[2] + q[1] - .01 for a, b, p, q in zip(y, y[1:], w, w[1:])), (w, y)
    # portale polecaja sie nawzajem, a zaproszenie na Discord liczy sie na X jako link
    assert uklad.waga_x('discord.gg/Tf5AcJsfjF') == 23 and 'discord.gg/' in sens.INNE['instagram'] and 'discord.gg/' not in sens.INNE['discord']
    # Telegram: pogrubione pierwsze zdanie, nazwy jako linki, widoczny tekst bez zmian, znaki specjalne osloniete
    t = '🇬🇧 S&P 500 fell <1% in 2026. X rose 2.5%.\n💡 Why.\n\n🇵🇱 S&P 500 spadł o 3 mld. Wzrósł X.\n💡 Co.\n\n' + uklad.koniec('telegram', '29.12.2026', ['#Gold'])
    h = uklad.html_telegram(t)
    assert html.unescape(re.sub(r'<[^>]+>', '', h)) == t, h
    assert '<b>S&amp;P 500 fell &lt;1% in 2026.</b> X rose' in h and '<b>S&amp;P 500 spadł o 3 mld. Wzrósł X.</b>' in h and h.count('<a href="https://') == 4 and f'<a href="https://{sens.DISCORD}">Discord</a>' in h, h
    s = collections.Counter()
    for z in range(od, od + N):
        w = symulacja(z)
        sprawdz(w, f'ziarno {z}', True)
        s.update({p: len(x) for p, x in w.items()})
    print(f'{N} symulacji z awariami, srednio postow:', {p: round(v / N, 1) for p, v in s.items()})
    print('OK: zadnych powtorek, limity i godziny zachowane')

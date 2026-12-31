#!/usr/bin/env python3
"""Automat Telegrama, X, Instagrama i Discorda. Dziala na serwerze GitHuba, wiec zaden komputer nie musi byc wlaczony.

Uzycie:
  social.py pora        wypisuje „tak", gdy ktorys portal moze teraz dostac post (szybkie, bez internetu)
  social.py podglad     jeden przebieg bez wysylania
  social.py wyslij      jeden przebieg naprawde: najwyzej jeden post na kazdy portal
  social.py sprawdz     czy klucze dzialaja (niczego nie wysyla)
Plik PROBA w galezi: nastepny przebieg narysuje podane tematy (pusty = wszystkie, „klucze” = tylko sprawdzenie kluczy) do stan/proba, niczego nie wysle i usunie ten plik.
Plik ZGODA w galezi: „discord” = Discord publikuje sam; „discord temat” = zgoda na jeden post z tego tematu albo wiadomosc z kolejki. Bez zgody Discord milczy.

Zasady: post tylko z dwiema grafikami i tylko przy nowych danych. Przed wyslaniem zapisuje zamiar w repozytorium, wiec po awarii nigdy nie wysle
drugi raz tego samego. Blad jednego portalu albo tematu nie zatrzymuje reszty. Wylacznik: plik STOP (pusty = wszystko, albo nazwy portali; „relacje” = tylko relacje na Instagramie).
Ten sam skrypt moze zastapic serwer na Macu: oba korzystaja z tego samego zapisu w repozytorium, wiec sie nie dubluja.
"""
import datetime as dt, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, time, traceback, zoneinfo

import portale as P

KAT = pathlib.Path(__file__).resolve().parent.parent
STAN, LOG, STOP, KOL, PROBA, ZGODA = KAT / 'stan/stan.json', KAT / 'stan/dziennik.log', KAT / 'STOP', KAT / 'kolejka', KAT / 'PROBA', KAT / 'ZGODA'
PL = zoneinfo.ZoneInfo('Europe/Warsaw')
# okna: w kazdym najwyzej jeden post z danych (godziny polskie); przerwa: najmniej godzin miedzy postami; temat: najmniej godzin, zanim temat wroci na ten portal
PLAN = {'telegram': {'okna': [(h, h + 1) for h in range(8, 23)], 'dzien': 10, 'przerwa': .8, 'temat': 20, 'klucz': 'TELEGRAM_KEY'},
        'x': {'okna': [(8, 10.5), (10.5, 13), (13, 15.5), (15.5, 18), (18, 20.25), (20.25, 22.5)], 'dzien': 6, 'przerwa': 1.75, 'temat': 68, 'klucz': 'BUFFER_KEY'},
        'instagram': {'okna': [(8, 12), (12, 16.5), (16.5, 22)], 'dzien': 3, 'przerwa': 3.5, 'temat': 140, 'klucz': 'BUFFER_KEY'},
        'discord': {'okna': [(8.5, 12), (12, 15), (15, 18), (18, 21.5)], 'dzien': 4, 'przerwa': 2, 'temat': 68, 'klucz': 'DISCORD_KEY'}}
ZA_ZGODA = ('discord',)  # te portale czekaja na plik ZGODA
NOWINY = {'x': {'dzien': 3, 'godz': (8, 22)}, 'instagram': {'dzien': 1, 'godz': (10, 16)}, 'discord': {'dzien': 2, 'godz': (8, 21)}}  # na Telegram wiadomosci wysyla od razu Mac
# wiadomosci z dolu strony Global (ze_strony.py, Peter 31.12.2026): „dzien” liczy je razem z wiadomosciami z Maca, „co” to najmniej godzin miedzy nimi, „odstep” od kazdego innego posta
STRONA = {'telegram': {'dzien': 3, 'godz': (9, 22), 'co': 3.5, 'odstep': .3}, 'x': {'dzien': 3, 'godz': (9, 22), 'co': 4, 'odstep': .7},
          'instagram': {'dzien': 2, 'godz': (12, 21), 'co': 20, 'odstep': 1.5}, 'discord': {'dzien': 3, 'godz': (10, 21), 'co': 20, 'odstep': 1.5}}
PILNE = {'dzien': 6, 'godz': (7, 23), 'wiek': 6}  # zrzuty wykresow od Petera: ida od razu, poza rytmem i limitem wiadomosci
# darmowy Buffer: 600 zapytan na dobe i 1000 na kanal w 30 dni (dwa kanaly = 2000). Jeden post to okolo 3 zapytania, relacja 1. Blisko limitu postow jest mniej, zeby nigdy nie stanac.
BUFOR = {'doba': 450, 'oszczednie': 1650, 'stop': 1900}
PROB = 5
CISZA = {'telegram': 4, 'x': 6, 'instagram': 10, 'discord': 8}  # po tylu godzinach bez posta (liczone tylko w porze publikacji) jest alarm
RELACJA = 'CapitalFlowAI story'  # po tym tekscie poznajemy relacje wsrod postow w Bufferze (na Instagramie go nie widac)


def teraz():
    return dt.datetime.now(dt.timezone.utc)


def lok(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(PL)


def godz_od(iso):
    return (teraz() - dt.datetime.fromisoformat(iso.replace('Z', '+00:00'))).total_seconds() / 3600


def odcisk(d):
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:20]


# --- stan w repozytorium ---
def czytaj():
    s = json.loads(STAN.read_text(encoding='utf8')) if STAN.exists() else {}
    for p in PLAN:
        q = s.setdefault('portale', {}).setdefault(p, {})
        q.setdefault('tematy', {}), q.setdefault('posty', [])
    s.setdefault('bledy', {}), s.setdefault('klucze', {})
    s['bledy'] = {n: b for n, b in s['bledy'].items() if not b['co'].endswith('brak grafiki albo zly tekst')}  # falszywe wpisy z 29-30.12.2026
    return s


def loguj(t):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    s = LOG.read_text(encoding='utf8').splitlines()[-400:] if LOG.exists() else []
    LOG.write_text('\n'.join(s + [f'{teraz().astimezone(PL):%Y-%m-%d %H:%M} {t}']) + '\n', encoding='utf8')
    print(t, flush=True)


def _git(*a):
    return subprocess.run(['git', '-C', str(KAT), *a], capture_output=True, text=True, timeout=90)


def swieze(z):
    """Post przyjety przez Buffera czeka na potwierdzenie do nastepnego pobrania postow. Po 3 godzinach pytamy o niego osobno."""
    return godz_od(z['kiedy']) < 3


def stoi(p):
    """Czy portal jest wylaczony plikiem STOP."""
    if not STOP.exists():
        return False
    w = STOP.read_text(encoding='utf8').split()
    return not w or p in w


def zgoda(p):
    """None = portal publikuje sam, inaczej zbior tematow, na ktore Peter juz sie zgodzil."""
    if p not in ZA_ZGODA:
        return None
    w = [x.split() for x in ZGODA.read_text(encoding='utf8').splitlines()] if ZGODA.exists() else []
    return None if [p] in w else {x[1] for x in w if len(x) == 2 and x[0] == p}


def zuzyj_zgode(p, co):
    """Zgoda na jeden post dziala raz. Znika przed wyslaniem, razem z zapisem zamiaru. Zwraca, czy byla taka zgoda."""
    byla = bool(zgoda(p))
    if byla:
        w = [x for x in ZGODA.read_text(encoding='utf8').splitlines() if x.split() != [p, co]]
        ZGODA.write_text('\n'.join(w) + '\n', encoding='utf8') if any(x.strip() for x in w) else ZGODA.unlink()
    return byla


def zapisz(s, opis):
    """Zapisuje stan i wysyla go do repozytorium. False = repozytorium nie przyjelo, wtedy niczego nie wysylamy."""
    policz(s)
    STAN.parent.mkdir(parents=True, exist_ok=True)
    t = STAN.with_suffix('.tmp')
    t.write_text(json.dumps(s, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    t.replace(STAN)
    if os.environ.get('SOCIAL_BEZ_GITA'):
        return True
    _git('add', '-A', 'stan', 'kolejka')
    if ZGODA.exists() or _git('ls-files', 'ZGODA').stdout:
        _git('add', '-A', 'ZGODA')
    if _git('diff', '--cached', '--quiet').returncode == 0:
        return True
    _git('commit', '-q', '-m', f'{opis} [skip ci]')
    for _ in range(4):
        if _git('push', '-q', 'origin', 'HEAD:social').returncode == 0:
            return True
        if _git('fetch', '-q', 'origin', 'social').returncode:
            time.sleep(5)
            continue
        # inny komputer zapisal w tym czasie stan: ustepujemy, bo mogl wyslac to samo. Nowe wiadomosci w kolejce nie przeszkadzaja.
        if any(f.startswith('stan/') for f in _git('diff', '--name-only', 'HEAD...origin/social').stdout.split()) or _git('rebase', '-q', 'origin/social').returncode:
            _git('rebase', '--abort')
            break
    print('UWAGA: repozytorium nie przyjelo stanu', flush=True)
    return False


# --- kiedy ---
def numer(link):
    """Ostatnia czesc adresu, czyli numer posta. Buffer podaje najpierw twitter.com/<nazwa>/status/<nr>, a po chwili x.com/<konto>/status/<nr>."""
    return link.split('?')[0].rstrip('/').rsplit('/', 1)[-1]


def limit(p, s):
    """Ile postow z danych na dobe. Dla Buffera mniej, gdy konczy sie darmowy limit zapytan."""
    if p not in P.USLUGI:
        return PLAN[p]['dzien']
    b, dzis = s.get('buffer') or {}, str(teraz().date())
    razem = sum(b.values())
    return 0 if razem >= BUFOR['stop'] or b.get(dzis, 0) >= BUFOR['doba'] else (PLAN[p]['dzien'] + 1) // 2 if razem >= BUFOR['oszczednie'] else PLAN[p]['dzien']


def policz(s):
    """Dopisuje zapytania do Buffera i zostawia ostatnie 30 dni."""
    if P.licznik[0]:
        b, dzis = s.setdefault('buffer', {}), str(teraz().date())
        b[dzis] = b.get(dzis, 0) + P.licznik[0]
        s['buffer'] = {d: n for d, n in b.items() if d > str(teraz().date() - dt.timedelta(days=30))}
        P.licznik[0] = 0


def okno(p, t):
    g = t.hour + t.minute / 60
    return next((o for o in PLAN[p]['okna'] if o[0] <= g < o[1]), None)


def w_oknie(o, t, dzis):
    return t.date() == dzis and o[0] <= t.hour + t.minute / 60 < o[1]


def mozna(p, s, zajete=()):
    """Czy portal moze teraz dostac post z danych. zajete: czasy postow znanych Bufferowi (takze zaplanowanych)."""
    q, t = s['portale'][p], teraz().astimezone(PL)
    o = okno(p, t)
    if not o or q.get('pauza', '') > teraz().isoformat() or zgoda(p) == set():
        return False
    # przez Buffera (X, Instagram) wiadomosc ze strony zajmuje miejsce jednego zwyklego posta, zeby nie przekroczyc darmowego limitu zapytan
    cz = [lok(x['kiedy']) for x in q['posty'] if not x.get('nowina') or x.get('strona') and p in P.USLUGI] + list(zajete)
    return (not any(w_oknie(o, x, t.date()) for x in cz) and sum(x.date() == t.date() for x in cz) < limit(p, s)
            and all(abs((t - x).total_seconds()) > PLAN[p]['przerwa'] * 3600 for x in cz))


def nowina_dla(p, s):
    """Najnowsza wiadomosc ze swiata, ktorej ten portal jeszcze nie mial."""
    if p not in NOWINY or not limit(p, s) or s['portale'][p].get('pauza', '') > teraz().isoformat():
        return
    t, q = teraz().astimezone(PL), s['portale'][p]
    dzis = [x for x in q['posty'] if x.get('nowina') and lok(x['kiedy']).date() == t.date()]
    zwykle = NOWINY[p]['godz'][0] <= t.hour < NOWINY[p]['godz'][1] and sum(not x.get('pilne') and not x.get('strona') for x in dzis) < NOWINY[p]['dzien'] and not any(godz_od(x['kiedy']) < 1.5 for x in q['posty'])
    pilne = PILNE['godz'][0] <= t.hour < PILNE['godz'][1] and sum(bool(x.get('pilne')) for x in dzis) < PILNE['dzien']
    ok, w = zgoda(p), []
    for f in sorted(KOL.glob('*.json'), reverse=True):
        if ok is not None and f.stem not in ok:
            continue
        try:
            d = json.loads(f.read_text(encoding='utf8'))
            if (pilne and godz_od(d['czas']) < PILNE['wiek'] if d.get('pilne') else zwykle and godz_od(d['czas']) < 20) and f.stem not in {x['co'] for x in q['posty']} and not s['bledy'].get(f'{f.stem}/{p}'):
                w.append((f.stem, d))
        except (ValueError, KeyError):
            continue
    return min(w, key=lambda x: (not x[1].get('pilne'), not x[1].get('wszyscy')), default=None)  # zrzut Petera, potem najwazniejsza, potem najnowsza


def pora_strony(p, s):
    """Czy portal moze teraz dostac wiadomosc z dolu strony Global (bez internetu)."""
    c, q, t = STRONA[p], s['portale'][p], teraz().astimezone(PL)
    if not limit(p, s) or zgoda(p) == set() or max(q.get('pauza', ''), q.get('strona', '')) > teraz().isoformat():
        return False
    return (c['godz'][0] <= t.hour < c['godz'][1] and sum(bool(x.get('nowina') and not x.get('pilne')) and lok(x['kiedy']).date() == t.date() for x in q['posty']) < c['dzien']
            and not any(godz_od(x['kiedy']) < (c['co'] if x.get('strona') else c['odstep']) for x in q['posty']))


def strona_dla(p, s, naprawde):
    """Najwazniejsza swieza wiadomosc ze strony, ktorej ten portal jeszcze nie mial. Gdy zadna sie nie nadaje, nastepna proba za 45 minut."""
    if not pora_strony(p, s):
        return
    import ze_strony
    swoje = [x for x in s['portale'][p]['posty'] if x.get('strona')]
    try:
        n = ze_strony.wybierz([x['co'] for x in swoje] + [f.stem for f in KOL.glob('*.json')], {x['co'].split('-')[4] for x in swoje if godz_od(x['kiedy']) < 12})
        if n and f'{n[0]}/{p}' not in s['bledy'] and (zgoda(p) is None or n[0] in zgoda(p)):
            return n
    except Exception as e:  # strona nie odpowiada: zwykle posty ida dalej
        loguj(f'{p}: wiadomosci ze strony: {e}'[:240])
    if naprawde:
        s['portale'][p]['strona'] = (teraz() + dt.timedelta(minutes=45)).isoformat()


def klucze():
    return {'telegram': bool(P.klucz('TELEGRAM_KEY')), 'buffer': bool(P.klucz('BUFFER_KEY')), 'discord': bool(P.klucz('DISCORD_KEY'))}


def pora():
    s = czytaj()
    if PROBA.exists() or any(not swieze(z) for z in (s.get('trwa') or {}).values()) or os.environ.get('GITHUB_ACTIONS') and s['klucze'].get('jest') != klucze():
        return True
    return any(P.klucz(PLAN[p]['klucz']) and not stoi(p) and (s['portale'][p].get('zamiar') or mozna(p, s) or nowina_dla(p, s) or pora_strony(p, s)) for p in PLAN)


# --- jeden przebieg ---
def wpis(s, p, z, link):
    q = s['portale'][p]
    q['posty'] = (q['posty'] + [{'kiedy': teraz().isoformat(), 'co': z['co'], 'link': link, **{y: 1 for y in ('nowina', 'pilne', 'strona') if z.get(y)}}])[-80:]
    if not z.get('nowina'):
        q['tematy'][z['co']] = {'kiedy': teraz().isoformat(), 'odcisk': z['odcisk'], 'grupa': z['grupa'], 'link': link}
    q.pop('pauza', None), q.pop('blad', None)


def pauza(s, p, powod):
    b = s['portale'][p].get('blad') or {'ile': 0, 'od': teraz().isoformat()}
    ile = b['ile'] + 1
    s['portale'][p]['blad'] = {'ile': ile, 'od': b['od'], 'co': powod[:220], 'kiedy': teraz().isoformat()}
    s['portale'][p]['pauza'] = (teraz() + dt.timedelta(hours=min(12, 1.5 * 2 ** (ile - 1)))).isoformat()


def dokoncz(s, p):
    """Poprzedni przebieg przerwal sie w trakcie wysylania: sprawdz, co sie stalo, zanim cokolwiek wyslesz."""
    z = s['portale'][p].get('zamiar')
    if not z:
        return True
    if p not in P.USLUGI:  # Telegram i Discord nie pozwalaja sprawdzic, wiec lepiej opuscic post niz go powtorzyc
        wpis(s, p, z, 'niepewne')
        loguj(f'{p}: nie wiadomo, czy {z["co"]} doszedl, nie powtarzam')
    else:
        try:
            jest = next((x for x in P.ostatnie(P.kanal(p)) if x['text'].strip() == z['tekst'].strip() and x['status'] != 'error'), None)
        except (P.Blad, P.Niepewne) as e:
            loguj(f'{p}: nie moge sprawdzic poprzedniego posta ({e}), czekam')
            return False
        if jest:
            wpis(s, p, z, jest.get('externalLink') or 'opublikowany')
        loguj(f'{p}: poprzedni post {z["co"]} {"jednak doszedl" if jest else "nie doszedl, moge probowac znowu"}')
    s['portale'][p].pop('zamiar')
    return zapisz(s, 'social: sprawdzony poprzedni post')


def trwajace(s, p, znane):
    """Posty, ktore Buffer przyjal, ale jeszcze nie potwierdzil publikacji. znane: posty pobrane przed chwila, wiec bez dodatkowych zapytan."""
    for id_, z in list((s.get('trwa') or {}).items()):
        if z['portal'] != p:
            continue
        try:
            x = next((x for x in znane if x['id'] == id_), None) or P.stan_posta(id_)
        except (P.Blad, P.Niepewne):
            continue
        if x['status'] == 'sent':
            for y in s['portale'][z['portal']]['posty']:
                if y['link'] == id_:
                    y['link'] = x.get('externalLink') or 'opublikowany'
            for v in s['portale'][p]['tematy'].values():
                if v.get('link') == id_:
                    v['link'] = x.get('externalLink') or 'opublikowany'
            loguj(f'{p}: OPUBLIKOWANO {z["co"]}: {x.get("externalLink")}')
            s['trwa'].pop(id_)
        elif x['status'] == 'error' or godz_od(z['kiedy']) > 6:
            q = s['portale'][z['portal']]
            q['posty'] = [y for y in q['posty'] if y['link'] != id_]
            q['tematy'] = {n: v for n, v in q['tematy'].items() if v.get('link') != id_}
            s['trwa'].pop(id_)
            pauza(s, z['portal'], f'portal odrzucil post: {str((x.get("error") or {}).get("message"))}')
            loguj(f'{z["portal"]}: NIE OPUBLIKOWANO {z["co"]}: {str((x.get("error") or {}).get("message"))[:160]}')
    if not s.get('trwa'):
        s.pop('trwa', None)


def relacje(s, k, co, ob, dzial):
    """Po poscie na Instagramie te same grafiki ida jako dwie relacje. Relacja nigdy nie jest powtarzana, a jej blad niczego nie zatrzymuje."""
    import relacja
    r = s['portale']['instagram'].setdefault('relacje', {'id': [], 'czeka': [], 'zle': 0})
    if stoi('relacje') or r.get('pauza', '') > teraz().isoformat() or sum((s.get('buffer') or {}).values()) >= BUFOR['oszczednie']:
        return
    try:
        for o, nazwa in zip(ob, dzial):
            id_, _ = P.buffer('instagram', k, f'{RELACJA} · {co}', [relacja.rysuj(o, nazwa)], 'story')
            r['id'], r['czeka'] = (r['id'] + [id_])[-40:], (r['czeka'] + [id_])[-10:]
        loguj(f'instagram: relacje {co}')
    except Exception as e:
        zla_relacja(r, f'{co}: {e}')
    zapisz(s, f'social: relacje {co}')


def zla_relacja(r, powod):
    r['zle'] += 1
    if r['zle'] >= 3:  # cos jest nie tak na stale: odpoczynek, zeby nie marnowac limitu
        r['pauza'], r['zle'] = (teraz() + dt.timedelta(days=3)).isoformat(), 0
    loguj(f'instagram: relacja nie wyszla: {powod}'[:240])


def sprawdz_relacje(s, znane):
    r = s['portale']['instagram'].get('relacje') or {'czeka': []}
    for x in znane:
        if x['id'] in r['czeka'] and x['status'] in ('sent', 'error'):
            r['czeka'].remove(x['id'])
            if x['status'] == 'sent':
                r['zle'] = 0
            else:
                zla_relacja(r, str((x.get('error') or {}).get('message')))


def wyslij(s, p, z, tekst, ob, k):
    q = s['portale'][p]
    q['zamiar'] = {'tekst': tekst, 'kiedy': teraz().isoformat(), **z}
    na_raz = zuzyj_zgode(p, z['co'])
    if not zapisz(s, f'social: zaraz wysylam {z["co"]} ({p})'):
        q.pop('zamiar')
        return loguj(f'{p}: repozytorium nie dziala, nic nie wysylam')
    try:
        if p == 'telegram':
            link = P.telegram(tekst, ob)
        elif p == 'discord':
            link = P.discord(tekst, ob, bool(z.get('wszyscy')))
            while P.uwagi:
                loguj(P.uwagi.pop())
        else:
            id_, link = P.buffer(p, k, tekst, ob)
            if not link:
                link = id_
                s.setdefault('trwa', {})[id_] = {'portal': p, 'co': z['co'], 'kiedy': teraz().isoformat()}
    except P.Blad as e:
        q.pop('zamiar')
        if na_raz:  # na pewno nie wyslano, wiec zgoda nadal obowiazuje
            ZGODA.write_text((ZGODA.read_text(encoding='utf8') if ZGODA.exists() else '') + f'{p} {z["co"]}\n', encoding='utf8')
        pauza(s, p, str(e))
        loguj(f'{p}: NIE WYSLANO {z["co"]}: {e}')
    except P.Niepewne as e:  # zamiar zostaje, sprawdzi go nastepny przebieg
        loguj(f'{p}: niepewne {z["co"]}: {e}')
    else:
        q.pop('zamiar')
        wpis(s, p, z, link)
        loguj(f'{p}: {"PRZYJETE" if link in (s.get("trwa") or {}) else "WYSLANO"} {z["co"]}: {link}')
        zapisz(s, f'social: {z["co"]} ({p})')
        return True
    zapisz(s, f'social: {z["co"]} ({p})')


def cisza(s):
    """Alarmy: portal milczy w swoich godzinach albo wiele tematow naraz jest odrzucanych. Czyta to serwer (dziennik) i Mac (powiadomienie)."""
    w, t = [], teraz().astimezone(PL)
    for p in PLAN:
        q = s['portale'].get(p) or {}
        if stoi(p) or zgoda(p) == set() or not q.get('posty') or not limit(p, s):
            continue
        a, b, c, g = PLAN[p]['okna'][0][0], PLAN[p]['okna'][-1][1], lok(q['posty'][-1]['kiedy']), 0
        while c < t and g < 200:
            g += .25 * (a <= c.hour + c.minute / 60 < b)
            c += dt.timedelta(minutes=15)
        if g > CISZA[p] * (1 if limit(p, s) == PLAN[p]['dzien'] else 2):
            w.append(f'{p}: od {lok(q["posty"][-1]["kiedy"]):%d.%m %H:%M} nie bylo posta, a powinien')
    zle = [n for n, b in s['bledy'].items() if godz_od(b['kiedy']) < 8]
    if len(zle) >= 5:
        w.append(f'automat nie dziala od niedawna poprawnie: {len(zle)} tematow odrzuconych, np. {zle[-1]}: {s["bledy"][zle[-1]]["co"]}')
    return w


def zly_tekst(p, t):
    """Co jest nie tak z gotowym tekstem ('' = dobry). Stopka z nazwami kanalow jest stala, wiec jej znaki „|” sa w porzadku."""
    import sens, uklad
    if uklad.NIE_PORADA not in t:
        return 'zly tekst: brak zastrzezenia'
    if d := re.search(r'📅 (.*)', t):
        if d[1] != uklad.sam_czas(d[1]):
            return f'zly tekst: obok daty jest „{d[1]}”'
    m = re.search(r'\bnan\b|None|\|', t.replace(sens.INNE.get(p) or '\0', ''))
    return f'zly tekst: „{m[0]}”' if m else ''


def kandydaci(p, s, T):
    q, ok = s['portale'][p], zgoda(p)
    if ok is not None:
        T = {n: t for n, t in T.items() if n in ok}
    ost = max(q['tematy'].values(), key=lambda v: v['kiedy'], default={}).get('grupa')
    w = [n for n, t in T.items() if (n not in q['tematy'] or godz_od(q['tematy'][n]['kiedy']) >= max(t['godz'], PLAN[p]['temat'])) and all(b not in s['bledy'] or godz_od(s['bledy'][b]['kiedy']) >= 6 for b in (n, f'{n}/{p}'))]
    # raz na dwa tygodnie post o pozostalych kanalach, potem inna grupa niz ostatnio, potem to, czego najdawniej nie bylo
    return sorted(w, key=lambda n: (n != 'kanaly', T[n]['grupa'] == ost, q['tematy'].get(n, {}).get('kiedy', '')))


def przebieg(naprawde):
    s, kl = czytaj(), klucze()
    P._mig.clear()
    if naprawde and os.environ.get('GITHUB_ACTIONS') and s['klucze'].get('jest') != kl:  # Mac po tym poznaje, ze serwer przejal prace
        s['klucze'] = {'jest': kl, 'od': teraz().isoformat()}
        loguj(f'klucze: Telegram {"jest" if kl["telegram"] else "brak"}, Buffer {"jest" if kl["buffer"] else "brak"}, Discord {"jest" if kl["discord"] else "brak"}')
        zapisz(s, 'social: klucze')
    for p in {z['portal'] for z in (s.get('trwa') or {}).values() if not swieze(z)} if naprawde and kl['buffer'] else ():
        trwajace(s, p, [])
        zapisz(s, 'social: potwierdzone posty')
    import nowina, sens, tematy, uklad
    gotowe = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as kat:
        kat = pathlib.Path(kat) if naprawde else KAT / 'podglad'
        for p in PLAN:
            if stoi(p) or naprawde and not (P.klucz(PLAN[p]['klucz']) and dokoncz(s, p)):
                continue
            k, zajete = None, []
            n = nowina_dla(p, s) or strona_dla(p, s, naprawde)
            if not n and not mozna(p, s):
                continue
            try:
                if naprawde and p in P.USLUGI:
                    k = P.kanal(p)
                    trwajace(s, p, P.ostatnie(k))
                    if p == 'instagram':
                        sprawdz_relacje(s, P.ostatnie(k))
                    if s['portale'][p].get('pauza', '') > teraz().isoformat():  # poprzedni post jednak odrzucony
                        zapisz(s, f'social: {p} odrzucil post')
                        continue
                    swoje = {numer(x['link']) for x in s['portale'][p]['posty']} | set((s['portale'][p].get('relacje') or {}).get('id', []))  # te juz policzone, dochodza posty dodane w Bufferze recznie
                    zajete = [lok(x['sentAt'] or x['dueAt'] or x['createdAt']) for x in P.ostatnie(k) if x['status'] != 'error' and not x['text'].startswith(RELACJA) and x['id'] not in swoje and numer(x.get('externalLink') or '-') not in swoje]
            except (P.Blad, P.Niepewne) as e:
                pauza(s, p, str(e))
                loguj(f'{p}: {e}')
                zapisz(s, f'social: {p} nie odpowiada')
                continue
            if n:
                nr, d = n
                try:
                    plik = kat / nr
                    if nr not in gotowe:
                        nowina.karty(d, plik)
                        gotowe[nr] = 1
                    t = nowina.tekst(d, p)
                    if co := zly_tekst(p, t):
                        raise ValueError(co)
                except Exception as e:
                    s['bledy'][f'{nr}/{p}'] = {'ile': 1, 'od': teraz().isoformat(), 'kiedy': teraz().isoformat(), 'co': f'{type(e).__name__}: {e}'[:200]}
                    loguj(f'{p}: pominieta wiadomosc {nr}: {e}'[:240])
                    zapisz(s, 'social: pominieta wiadomosc')
                    continue
                ob = [plik.with_name(f'{nr}.png'), plik.with_name(f'{nr}-pl.png')]
                if naprawde:
                    wsz = p == 'discord' and bool(d.get('wszyscy') or {h.lower() for h in d.get('hasztagi') or []} & sens.KRYPTO)
                    if wyslij(s, p, {'co': nr, 'nowina': 1, **({'wszyscy': 1} if wsz else {}), **{y: 1 for y in ('pilne', 'strona') if d.get(y)}}, t, ob, k) and p == 'instagram':
                        relacje(s, k, nr, ob, sens.DZIALY.get(d.get('dzial'), sens.DZIALY['nowina']))
                else:
                    print(f'--- {p}: wiadomosc {nr}\n{t}')
                continue
            if not mozna(p, s, zajete):
                continue
            prob, byl = 0, False
            for n in kandydaci(p, s, tematy.TEMATY):
                if prob >= PROB:
                    break
                stary = s['portale'][p]['tematy'].get(n, {}).get('odcisk')
                try:
                    if n not in gotowe:
                        o, _ = tematy.TEMATY[n]['f'](None)
                        if o is not None and odcisk(o) == stary:
                            continue
                        prob += 1
                        o, x = tematy.TEMATY[n]['f'](kat / n)
                        gotowe[n] = (odcisk(o), x)
                        s['bledy'].pop(n, None)
                    o, x = gotowe[n]
                    if o == stary:
                        continue
                    t = uklad.PORTALE[p](n, x)
                    ob = [kat / f'{n}.png', kat / f'{n}-pl.png']
                    if not all(q.exists() for q in ob):
                        raise ValueError('brak grafiki')
                    if co := zly_tekst(p, t):
                        s['bledy'][f'{n}/{p}'] = {'ile': 1, 'od': teraz().isoformat(), 'kiedy': teraz().isoformat(), 'co': co}
                        loguj(f'{p}: pominiety {n}: {co}')
                        continue
                except Exception as e:
                    b = s['bledy'].get(n, {'ile': 0, 'od': teraz().isoformat()})
                    s['bledy'][n] = {'ile': b['ile'] + 1, 'od': b['od'], 'kiedy': teraz().isoformat(), 'co': f'{type(e).__name__}: {e}'[:200]}
                    loguj(f'pominiety {n}: {e}'[:240])
                    if str(e).startswith('nie pobrano') and prob:
                        prob += 1
                    continue
                byl = True
                if naprawde:
                    gr = tematy.TEMATY[n]['grupa']
                    wsz = p == 'discord' and (gr == 'krypto' or n in sens.WSZYSCY)
                    if wyslij(s, p, {'co': n, 'odcisk': o, 'grupa': gr, **({'wszyscy': 1} if wsz else {})}, t, ob, k) and p == 'instagram':
                        relacje(s, k, n, ob, sens.DZIALY.get(gr, sens.DZIALY['gospodarka']))
                else:
                    print(f'--- {p}: {n}, grafiki {ob[0]}\n{t}\n')
                break
            if naprawde and not byl:  # nic nowego: nie sprawdzaj co kilka minut
                s['portale'][p]['pauza'] = (teraz() + dt.timedelta(minutes=100 if p in P.USLUGI else 50)).isoformat()
                zapisz(s, f'social: {p} bez nowych danych')
    if naprawde:
        for f in KOL.glob('*.json'):  # wiadomosci starsze niz 3 dni nie sa juz potrzebne
            if f.name[:10] < str(teraz().date() - dt.timedelta(days=3)):
                f.unlink()
        s['bledy'] = {n: b for n, b in s['bledy'].items() if '/' not in n or godz_od(b['kiedy']) < 72}
        al = cisza(s)
        if al != s.get('alarm', []):  # do dziennika tylko zmiany
            for x in al:
                loguj('ALARM ' + x)
            s['alarm'] = al
        zapisz(s, 'social: porzadek')


def proba():
    w = PROBA.read_text(encoding='utf8').split()
    PROBA.unlink()
    c = KAT / 'stan/proba'
    c.mkdir(parents=True, exist_ok=True)
    a = [str(KAT / 'narzedzia/social.py'), 'sprawdz'] if w == ['klucze'] else [str(KAT / 'narzedzia/tematy.py'), str(c), *w]
    r = subprocess.run([sys.executable, *a], capture_output=True, text=True, timeout=900)
    (c / 'wynik.txt').write_text(f'{teraz():%Y-%m-%d %H:%M} UTC\n{r.stdout}{r.stderr[-1500:]}', encoding='utf8')
    print(r.stdout)
    _git('add', '-A', 'PROBA')
    zapisz(czytaj(), 'social: proba rysowania')


def sprawdz():
    zle = 0
    try:
        u = P._tg('getChatMember', {'chat_id': P.KANAL_TG, 'user_id': str(P._tg('getMe')['id'])})
        print('telegram:', 'OK' if u.get('can_post_messages') else 'bot nie moze pisac na kanale')
    except (P.Blad, P.Niepewne) as e:
        zle += 1
        print('telegram: NIE,', e)
    for p in P.USLUGI:
        try:
            k = P.kanal(p)
            print(f'{p}: OK, postow w Bufferze: {len(P.ostatnie(k))}')
        except (P.Blad, P.Niepewne) as e:
            zle += 1
            print(f'{p}: NIE,', e)
    try:
        print(f'discord: OK, webhook „{P.discord_nazwa()}”')
    except (P.Blad, P.Niepewne) as e:
        zle += 1
        print('discord: NIE,', e)
    return zle


if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if a == ['pora']:
            print('tak' if pora() else 'nie')
        elif a in (['podglad'], ['wyslij']):
            if PROBA.exists() and a == ['wyslij']:
                proba()
            przebieg(a == ['wyslij'])
        elif a == ['sprawdz']:
            sys.exit(1 if sprawdz() else 0)
        else:
            sys.exit(__doc__)
    except SystemExit:
        raise
    except Exception as x:
        traceback.print_exc()
        loguj(f'BLAD: {type(x).__name__}: {x}'[:240])
        sys.exit(1)

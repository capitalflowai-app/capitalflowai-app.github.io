"""Wysylanie na Telegram (Bot API) i na Instagram oraz X (darmowe API Buffera). Klucze tylko ze zmiennych srodowiska, nigdy w bledach ani w logu."""
import base64, json, os, pathlib, ssl, time, urllib.error, urllib.request, uuid

NAZWA = 'capitalflowia'
KANAL_TG = '@' + NAZWA
USLUGI = {'x': 'twitter', 'instagram': 'instagram'}
_CERT = '/etc/ssl/cert.pem'  # macOS; na serwerze GitHuba Python zna certyfikaty sam
_SSL = ssl.create_default_context(cafile=_CERT if os.path.exists(_CERT) and os.uname().sysname == 'Darwin' else None)


class Blad(Exception):
    """Na pewno nie wyslano."""


class Niepewne(Exception):
    """Nie wiadomo, czy wyslano: polaczenie urwalo sie w trakcie."""


def klucz(n):
    return (os.environ.get(n) or '').strip()


def _http(url, dane=None, nagl=None, czas=60):
    """Zwraca (kod, tresc). W wyjatkach nigdy nie ma adresu ani naglowkow, bo moga zawierac klucz."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=dane, headers={'User-Agent': 'CapitalFlowAI-social/1.0', **(nagl or {})}), timeout=czas, context=_SSL) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except urllib.error.URLError as e:
        if isinstance(e.reason, (ConnectionRefusedError, OSError)) and not isinstance(e.reason, TimeoutError) and getattr(e.reason, 'errno', None) in (8, -2, -3, 61, 111, 101, 113, 51, 65):
            raise Blad('brak polaczenia z serwisem') from None
        raise Niepewne(f'urwane polaczenie ({type(e.reason).__name__})') from None
    except Exception as e:
        raise Niepewne(f'urwane polaczenie ({type(e).__name__})') from None


# --- Telegram ---
def _tg(metoda, pola=None, pliki=()):
    k = klucz('TELEGRAM_KEY')
    if not k:
        raise Blad('brak klucza Telegrama')
    d, n = None, {}
    if pola is not None:
        g = uuid.uuid4().hex
        d = b''
        for a, v in pola.items():
            v = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            d += f'--{g}\r\nContent-Disposition: form-data; name="{a}"\r\n\r\n{v}\r\n'.encode()
        for a, p in pliki:
            d += f'--{g}\r\nContent-Disposition: form-data; name="{a}"; filename="{p.name}"\r\nContent-Type: image/png\r\n\r\n'.encode() + p.read_bytes() + b'\r\n'
        d += f'--{g}--\r\n'.encode()
        n['Content-Type'] = 'multipart/form-data; boundary=' + g
    kod, t = _http(f'https://api.telegram.org/bot{k}/{metoda}', d, n)
    try:
        o = json.loads(t)
    except ValueError:
        o = {}
    if kod >= 500:
        raise Niepewne(f'Telegram odpowiedzial {kod}')
    if kod != 200 or not o.get('ok'):
        raise Blad(f'Telegram odmowil: {kod} {str(o.get("description") or "")[:120]}'.strip())
    return o['result']


def telegram(tekst, ob, cicho=True):
    if len(ob) != 2:
        raise Blad('post musi miec dwie grafiki')
    if len(tekst.encode('utf-16-le')) // 2 > 1024:
        raise Blad('tekst jest za dlugi na podpis pod grafika')
    m = [{'type': 'photo', 'media': f'attach://f{i}'} for i in range(2)]
    m[0]['caption'] = tekst
    w = _tg('sendMediaGroup', {'chat_id': KANAL_TG, 'media': m, 'disable_notification': cicho}, [(f'f{i}', o) for i, o in enumerate(ob)])
    return f'https://t.me/{NAZWA}/{w[0]["message_id"]}'


# --- Buffer: Instagram i X ---
licznik = [0]  # ile zapytan poszlo do Buffera, social.py zapisuje to w stanie


def _gql(zapytanie, zmienne=None):
    k = klucz('BUFFER_KEY')
    if not k:
        raise Blad('brak klucza Buffera')
    licznik[0] += 1
    kod, t = _http('https://api.buffer.com', json.dumps({'query': zapytanie, 'variables': zmienne or {}}).encode(), {'Content-Type': 'application/json', 'Authorization': f'Bearer {k}'})
    if kod == 429:
        raise Blad('Buffer: za duzo zapytan, trzeba poczekac')
    if kod >= 500:
        raise Niepewne(f'Buffer odpowiedzial {kod}')
    try:
        o = json.loads(t)
    except ValueError:
        raise Niepewne(f'Buffer: nieczytelna odpowiedz ({kod})') from None
    if o.get('errors'):
        e = o['errors'][0]
        c = (e.get('extensions') or {}).get('code') or ''
        if c == 'UNEXPECTED':
            raise Niepewne('Buffer: blad serwera')
        raise Blad(f'Buffer odmowil: {c} {str(e.get("message"))[:120]}')
    if kod != 200 or not o.get('data'):
        raise Blad(f'Buffer odmowil: {kod}')
    return o['data']


_mig = []  # konta i ostatnie posty pobrane raz na uruchomienie: darmowy plan daje 1000 zapytan na kanal w 30 dni


def _migawka():
    if not _mig:
        w = []
        for o in _gql('query{account{organizations{id}}}')['account']['organizations']:
            d = _gql('query($o:OrganizationId!){channels(input:{organizationId:$o}){id name service type isDisconnected isLocked isQueuePaused} '
                     'posts(first:60,input:{organizationId:$o,filter:{status:[sent,scheduled,sending,error]},sort:[{field:createdAt,direction:desc}]}){edges{node{id channelId status text dueAt sentAt createdAt externalLink error{message}}}}}', {'o': o['id']})
            w.append((o['id'], d['channels'], [e['node'] for e in d['posts']['edges']]))
        _mig.append(w)
    return _mig[0]


def kanal(portal):
    """Konto projektu w Bufferze. Inne konta sa pomijane, takze gdyby ktos je tam dodal."""
    for org, kanaly, _ in _migawka():
        for c in kanaly:
            if c['service'] == USLUGI[portal] and c['name'].lstrip('@').lower() == NAZWA:
                if c['isDisconnected']:
                    raise Blad(f'{portal}: Buffer stracil polaczenie z kontem, trzeba je polaczyc na nowo')
                if c['isLocked']:
                    raise Blad(f'{portal}: konto jest zablokowane w Bufferze')
                if portal == 'instagram' and c['type'] == 'profile':
                    raise Blad('instagram: konto prywatne nie pozwala publikowac samoczynnie, trzeba przelaczyc je na firmowe lub tworcy')
                return {'org': org, 'id': c['id']}
    raise Blad(f'{portal}: w Bufferze nie ma konta @{NAZWA}')


def ostatnie(k):
    """Ostatnie i zaplanowane posty konta: do liczenia i zeby niczego nie powtorzyc."""
    return [x for org, _, posty in _migawka() if org == k['org'] for x in posty if x['channelId'] == k['id']]


def _wgraj(k, p):
    b = lambda t: base64.b64encode(t.encode()).decode()
    tresc = p.read_bytes()
    n = {'Authorization': 'Bearer ' + klucz('BUFFER_KEY'), 'Tus-Resumable': '1.0.0', 'Content-Type': 'application/offset+octet-stream', 'Upload-Length': str(len(tresc)),
         'Upload-Metadata': f'filename {b(p.name)},organizationId {b(k["org"])}'}
    for proba in range(3):  # samo wgranie grafiki nic nie publikuje, wiec mozna je powtorzyc
        try:
            kod, t = _http('https://uploads.buffer.com/uploads', tresc, n, 90)
            if kod == 201:
                return json.loads(t)['id']
            powod = f'kod {kod}' + (' (klucz nie ma uprawnienia do grafik)' if kod == 403 else '')
            if kod in (401, 403):
                break
        except (Niepewne, ValueError, KeyError) as e:
            powod = str(e)[:80]
        time.sleep(4 * (proba + 1))
    raise Blad(f'Buffer nie przyjal grafiki: {powod}')


def stan_posta(id_):
    return _gql('query($i:PostInput!){post(input:$i){id status externalLink error{message}}}', {'i': {'id': id_}})['post']


def buffer(portal, k, tekst, ob):
    """Publikuje od razu. Zwraca (id, link albo '')."""
    if len(ob) != 2:
        raise Blad('post musi miec dwie grafiki')
    w = {'channelId': k['id'], 'schedulingType': 'automatic', 'mode': 'shareNow', 'needsApproval': False, 'text': tekst, 'assets': [{'image': {'id': _wgraj(k, p)}} for p in ob]}
    if portal == 'instagram':
        w['metadata'] = {'instagram': {'type': 'post', 'shouldShareToFeed': True}}
    r = _gql('mutation($i:CreatePostInput!){createPost(input:$i){__typename ... on PostActionSuccess{post{id status externalLink}} ... on MutationError{message}}}', {'i': w})['createPost']
    if r['__typename'] in ('UnexpectedError', 'RestProxyError'):  # Buffer sam nie wie, co sie stalo: nastepny przebieg poszuka tego posta
        raise Niepewne(f'{portal}: Buffer: {r["__typename"]}')
    if 'post' not in r:
        raise Blad(f'{portal}: Buffer nie przyjal posta: {r["__typename"]} {str(r.get("message"))[:160]}')
    return r['post']['id'], r['post'].get('externalLink') or ''


def poczekaj(portal, id_, czasy=(30, 45, 65)):
    """Czeka, az Buffer opublikuje post. Zwraca link albo '' (jeszcze trwa)."""
    for c in czasy:
        time.sleep(c)
        try:
            p = stan_posta(id_)
        except (Blad, Niepewne):
            continue
        if p['status'] == 'sent':
            return p.get('externalLink') or 'opublikowany'
        if p['status'] == 'error':
            raise Blad(f'{portal}: portal odrzucil post: {str((p.get("error") or {}).get("message"))[:160]}')
    return ''

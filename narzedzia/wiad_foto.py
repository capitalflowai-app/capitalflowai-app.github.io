#!/usr/bin/env python3
"""v851: fotoedytor sekcji „Wiadomości, które ruszają rynki” — każda wiadomość dostaje własne zdjęcie, które pokazuje to, o czym jest (polecenie właściciela z 30.12.2026).
  1. hasła — model AI (ten sam, który pisze teksty) mówi, co widać na najlepszym zdjęciu; bez modelu hasła bierze kod z nazw w tytule i z tematu;
  2. spis — własny spis tytułów kilkuset tysięcy zdjęć ze zbiorów, w których wszystko wolno pokazać bez podpisu: urzędy USA (domena publiczna) i autorzy, którzy oddali zdjęcia (CC0).
     Serwer szuka w nim u siebie, dokłada najnowsze zdjęcia z działów osób i miejsc z wiadomości, a raz dziennie dopisuje do spisu nowości z kilku zbiorów. To nie jest stały zbiór kilku zdjęć;
  3. oko — mały otwarty model porównuje obraz ze słowami. Zdjęcie wchodzi tylko wtedy, gdy jego opis nazywa to, o czym jest wiadomość, i obraz to potwierdza; mapy, loga, rysunki, dokumenty,
     agencje prasowe, sceny drastyczne i rozpoznawalne osoby, o których wiadomość nie mówi, odpadają;
  4. pamięć — raz użyte zdjęcie nie wraca przez dwa miesiące, a bardzo podobne do już pokazanego odpada.
Zdjęcia, spis i dowody licencji (numer pliku w archiwum, rodzaj licencji, dzień) leżą w gałęzi `wiad-foto`, nie w historii strony. Brak zdjęcia = zostaje niepowtarzalne zdjęcie tematu.
Użycie: wiad_foto.py ile <plik wiadomości> <katalog zdjęć> | dobierz <plik wiadomości> <katalog zdjęć>. Zawsze kod 0."""
import collections
import datetime as dt
import gzip
import html
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wiadomosci as wia   # noqa: E402

ARCH, ENCYKLOPEDIA, BAZA_HASEL = ('https://%s/w/api.php' % x for x in ('commons.wikimedia.org', 'en.wikipedia.org', 'www.wikidata.org'))
PLIKI = ('https://thumb.wikimedia.org/wikipedia/commons/thumb/', 'https://upload.wikimedia.org/wikipedia/commons/thumb/')   # drugi adres = zapas
UA = {'User-Agent': 'news-photo-picker/1.0 (low volume, public-domain images only)'}
API_CO_S, PLIK_CO_S = 6.6, 0.3                # zasady archiwum: do 10 pytań na minutę, po jednym naraz
MODEL = os.environ.get('FOTO_MODEL', '')      # katalog: tekst.onnx, obraz.onnx, tokenizer.json
WZOR = re.compile(r'a-[0-9a-f]{10}')          # nazwa własnego zdjęcia wiadomości
PROB = 3                                      # po tylu nieudanych przebiegach zostaje zdjęcie tematu
CZAS_S = float(os.environ.get('FOTO_CZAS_S') or 11 * 60)   # tyle trwa oglądanie nowych zdjęć; potem wybór
NA_HASLO, NA_TEMAT, NA_WIAD = 9, 4, 56        # tyle zdjęć ze spisu oglądamy na hasło wiadomości, na hasło tematu i na jedną wiadomość
NA_DZIAL, NA_SERIE = 12, 2                    # tyle nowych zdjęć z jednego działu i z jednej serii ujęć
PROG, PROG_R, PROG_M, PROG_O = 0.06, 0.085, 0.045, 0.025   # najniższe podobieństwo hasła do zdjęcia, którego opis nazywa to hasło: osoby i instytucje, rzeczy, miejsca, osoby z tytułu
NA_DZIEN, NA_DZIEN_R = 5, 6                    # raz dziennie dopisujemy nowości z tylu zbiorów: z pierwszego zawsze, dalej z najdawniej oglądanych, i z tylu działów RZECZY
# Zbiory, w których wszystko jest wolne
ZBIORY = ('Photographs from the White House during the second Trump administration', 'PD US DOS', 'PD US Navy', 'PD US DOE', 'PD US Treasury', 'PD US Coast Guard', 'PD US DHS CBP', 'PD US BLM', 'PD US TVA', 'PD US BPA',
          'PD US NIST', 'PD US money', 'PD US Federal Reserve', 'PD US DOT', 'PD US DOL', 'Executive Office of the President files', 'Images from Unsplash', 'Images from Pixabay', 'Files from Pexels')
BLISKIE = 0.93                                # zdjęcia podobniejsze niż tyle uznajemy za to samo
PAMIEC = 8000
TRZYMAJ_DNI = 4
NIE_WROCI_DNI = 60                            # tak długo użyte zdjęcie nie może wrócić na żadną wiadomość
ROZMIAR = (800, 450)
ZLE_SLOWA = re.compile(r'\b(?:maps?|logos?|flags?|coats? of arms|seals?|emblems?|insignia|patch|icons?|diagrams?|charts?|graphs?|infographics?|posters?|stamps?|banknotes? design|paintings?|drawings?|engravings?|'
                       r'illustrations?|cartoons?|renderings?|sketch|screenshots?|scans?|documents?|letters?|newspapers?|book|manuscripts?|signatures?|plaques?|memorials?|cemeter(?:y|ies)|graves?|funerals?|coffins?|'
                       r'corpses?|dead|deaths?|bod(?:y|ies)|wounded|injur\w+|casualt\w+|blood\w*|autops\w+|victims?|execution|nudes?|nudity|lego|toys?|models? of|scale model|miniatures?|video games?|cosplay|'
                       r'postcards?|tweet|truth social post|voa|reuters|ai.generated|midjourney|dall.?e|stable diffusion|generative|algorithm|satellite|aerial view of the moon|explosions?|explod\w+|nba|nfl|ufc|ncaa|football|basketball|soccer|golf|championships?|olympic\w*|world cup|easter|halloween|christmas|bombings?|car bombs?|wreck\w*|burning|insects?|birds?|butterfl\w+|fossils?|herbarium|specimens?)\b', re.I)
# Prawa: agencje prasowe i zdjęcia z obcych serwisów (nawet oznaczone jako wolne), stare druki, zrzuty ekranu i dzieła uznane za „zbyt proste” — nie.
OBCE = re.compile(r'\b(?:reuters|associated press|ap photo|afp|getty|epa.efe|shutterstock|alamy|bloomberg|xinhua|tass|ria novosti|sputnik|kcna|irna|tasnim|fars news|voa\w*|voice of america|rferl|radio free|unknown author)\b', re.I)
KAT_ZLE = re.compile(r'AI.generated|Midjourney|DALL|Stable Diffusion|Nudity|Corpses|\bDead |\bMaps |\bLogos |Flags of|Black and white|Postcards|Screenshots|\bScans |PD.text|PD.ineligible|PD.shape|PD US no notice|PD US not renewed|PD US expired|PD.old|PD.Art|PD VOA|Paintings|Drawings|Posters|Explosions|Car bombs|Bombings|Terroris|Food in |Food photographed|Coffee ', re.I)
URZAD = re.compile(r'PD.US.(?!no notice|not renewed|expired)|PD.USGov|\.gov\b|\.mil\b|dvids|white house|\bu\.?s\.? (?:navy|army|air force|marine|coast guard|department|embassy|secretary|senate|house|customs|geological|strategic)|department of|\bnasa\b|\bnoaa\b|PD.(?:self|user|author)|own work|self.published', re.I)
NIE = ('a map', 'a logo or an emblem', 'a page of text', 'a chart or a diagram', 'a computer screenshot', 'a painting or a drawing', 'a poster with text', 'an old black and white photograph',
       'an injured or dead person', 'a sports event or a trophy', 'a wedding or a birthday party', 'a flag on a plain background', 'an empty blurry picture', 'a toy or a scale model', 'a screenshot of a social media post', 'a vintage postcard',
       'a presentation slide with text', 'food or a drink on a table', 'smoke rising from an explosion or a fire', 'a close-up of flowers or plants', 'a concert stage with a crowd')
LADNE, BRZYDKIE = 'a sharp colorful professional news photograph in daylight', 'a dull dark blurry amateur snapshot'
OSOBY = ('a close-up portrait of a person', 'politicians and officials at a meeting', 'people posing for a group photo', 'a person speaking at a podium')
WESOLE, POWAZNE = 'a smiling person giving a thumbs up', 'a person with a serious face'
DAWNI = set('biden harris obama bush clinton kerry blinken tillerson pompeo mnuchin yellen nuland lew wolin geithner reagan nixon carter buttigieg granholm moniz emhoff pence psaki sherman albright cheney rumsfeld gore perdue zinke azar chao esper milley'.split())   # byli politycy USA: tylko gdy wiadomość ich nazywa
SMUTNE = re.compile(r'\b(?:strikes?|attack\w*|kill\w*|war|missiles?|dead|deaths?|bomb\w*|troops|airstrikes?|casualt\w+|prisoners?|hostages?|sanctions|nuclear|drones?|crash\w*|plunge\w*)\b', re.I)
PUSTE = {'the', 'of', 'in', 'at', 'and', 'a', 'an', 'on', 'for', 'to', 'building', 'skyline', 'view', 'us', 'unsplash', 'pixabay'}   # słowa, które w tytule zdjęcia niczego nie rozstrzygają
OGOLNE = {'the', 'and', 'for', 'with', 'from', 'over', 'after', 'says', 'new', 'year', 'years', 'day', 'big', 'photo', 'picture', 'image', 'crisis', 'price', 'prices', 'market', 'markets', 'news', 'economy', 'risk'}
# Temat → rzeczy, które da się sfotografować: używane, gdy do haseł samej wiadomości nic nie pasuje. Zdjęcia w spisie szukamy po tych słowach.
TEMAT_H = {
    'ormuz': ('Strait of Hormuz', 'oil tanker', 'Persian Gulf', 'Arabian Gulf', 'destroyer navy', 'Tehran', 'Red Sea'),
    'dane-usa': ('supermarket', 'container port', 'car factory', 'Times Square', 'Washington Monument', 'shopping street'),
    'fed': ('Federal Reserve', 'Eccles building', 'dollar banknote', 'Treasury building', 'Washington Monument'),
    'hack': ('hacker computer', 'computer keyboard', 'data center', 'laptop', 'bitcoin'),
    'krypto': ('bitcoin', 'cryptocurrency', 'bitcoin mining', 'data center'),
    'cla': ('container ship', 'container port', 'cargo ship', 'freight train', 'truck'),
    'sankcje': ('Treasury building', 'oil tanker', 'container port', 'European Commission', 'freight train'),
    'ropa': ('pumpjack', 'oil storage', 'oil refinery', 'oil tanker', 'oil platform', 'oil well', 'drilling rig', 'gas station'),
    'gaz': ('LNG carrier', 'LNG terminal', 'gas pipeline', 'natural gas', 'power line', 'power plant'),
    'zloto': ('gold bar', 'gold coin', 'gold mine', 'gold bullion', 'silver'),
    'ebc': ('European Central Bank', 'Frankfurt', 'euro banknote', 'euro coin'),
    'japonia': ('Bank of Japan', 'Tokyo Stock Exchange', 'yen banknote', 'Tokyo'),
    'anglia': ('Bank of England', 'City of London', 'pound banknote', 'London'),
    'oblig': ('Treasury building', 'New York Stock Exchange', 'dollar banknote', 'Wall Street'),
    'dolar': ('dollar banknote', 'dollar bill', 'euro banknote', 'money'),
    'chipy': ('semiconductor chip', 'computer chip', 'data center', 'wafer', 'supercomputer'),
    'azja': ('Tokyo Stock Exchange', 'Hong Kong', 'Seoul', 'Shanghai', 'Singapore'),
    'indie': ('Bombay Stock Exchange', 'Reserve Bank of India', 'Mumbai', 'New Delhi'),
    'gieldy': ('New York Stock Exchange', 'Wall Street', 'stock exchange', 'Times Square', 'Manhattan'),
    'chiny': ('Shanghai', 'Beijing', 'Shenzhen', 'container port'),
    'europa': ('European Commission', 'European Parliament', 'Brussels', 'Berlin', 'Paris', 'car factory'),
    'banki': ('bank vault', 'euro banknote', 'money', 'Frankfurt', 'bank'),
    'ukraina': ('Kyiv', 'Ukraine', 'Moscow Kremlin', 'Moscow'),
    'konflikt': ('aircraft carrier', 'fighter jet', 'Pentagon', 'destroyer navy', 'navy ship'),
    'spolki': ('Manhattan', 'office building', 'factory', 'data center', 'laptop'),
}
# Działy rzeczy i miejsc, których brakuje w ZBIORY: przeglądamy je do końca i bierzemy tylko wolne zdjęcia. Po dwukropku słowa dopisywane do tytułu, żeby hasło je znalazło (bez dwukropka: nazwa działu).
RZECZY = dict((x.partition(':')[0], x.partition(':')[2] or x) for x in '''Bitcoin:bitcoin coin cryptocurrency|Cryptocurrency|Bitcoin mining:bitcoin mining cryptocurrency|Data centers:data center server|Supercomputers|Semiconductors:semiconductor chip|Integrated circuits:computer chip circuit|
Computer keyboards:computer keyboard|Hackers:hacker computer|Computer security:computer security|Nvidia|Artificial intelligence|Container ships:container ship|Container terminals:container terminal port|Container cranes:container crane port|Port of Los Angeles|Port of Long Beach|
Freight trains:freight train|Trucks in the United States:truck|Oil tankers:oil tanker ship|Oil terminals:oil terminal|Oil refineries:oil refinery|Oil refineries in the United States:oil refinery|Oil refineries in Texas:oil refinery|Oil refineries in California:oil refinery|
Oil tanks:oil storage tank|Oil wells:oil well|Oil fields:oil field|Drilling rigs:oil drilling rig|Offshore platforms:oil platform offshore|Oil platforms in the Gulf of Mexico:oil platform offshore|Nodding donkey pumps:pumpjack oil well|Pumpjacks in California:pumpjack oil well|
Nodding donkey pumps in the United States:pumpjack oil well|Nodding donkey pumps in Texas:pumpjack oil well|Nodding donkey pumps in California:pumpjack oil well|Pipelines:pipeline|Trans-Alaska Pipeline System:oil pipeline|Natural gas|LNG carriers:LNG carrier ship|LNG terminals:LNG terminal|
Natural gas storage:natural gas storage|Gas stations in the United States:gas station fuel|Filling stations:gas station fuel|Electric power transmission:power line electricity|Pylons:power line electricity|Wind farms:wind farm|Gold bars:gold bar|Gold ingots:gold bar|Gold:gold|Gold mines:gold mine|
Gold coins:gold coin|Silver:silver|Copper mines:copper mine|Copper:copper|Banknotes:banknote money|Euro banknotes:euro banknote|Euro coins:euro coin|United States dollar banknotes:dollar banknote|Japanese yen:yen banknote|Pound sterling:pound banknote|Money:money|Coins:coin money|
Bank vaults:bank vault|Banks:bank|Factories:factory|Steel mills:steel mill factory|Steel industry:steel factory|Automobile factories:car factory|Automotive industry in the United States:car factory|Tesla, Inc.:Tesla|Boeing|Supermarkets:supermarket|Supermarkets in the United States:supermarket|
Wheat fields:wheat field|Stock exchanges:stock exchange|New York Stock Exchange|Wall Street|NASDAQ|Times Square|Federal Reserve:Federal Reserve|Tokyo Stock Exchange|Bank of Japan|Bank of England|European Central Bank|European Commission|Berlaymont building:European Commission Berlaymont|
European Parliament|Gavels:court judge gavel courthouse|Courthouses in Washington, D.C.:courthouse court|United States Supreme Court Building:Supreme Court courthouse|Federal courthouses in the United States:courthouse court|Court buildings in the United States:courthouse court|Reserve Bank of India|Bombay Stock Exchange|Strait of Hormuz|Persian Gulf|Suez Canal|Panama Canal|Red Sea|Tehran|Havana|Pyongyang|Baghdad|Riyadh|Doha|Kyiv|Moscow Kremlin|Beijing|Shanghai|Taipei|United Nations Security Council|United Nations Headquarters|
Aircraft carriers:aircraft carrier|Arleigh Burke class destroyers:destroyer navy ship|USS Gerald R. Ford (CVN-78):aircraft carrier|USS Abraham Lincoln (CVN-72):aircraft carrier|USS Harry S. Truman (CVN-75):aircraft carrier|USS Nimitz (CVN-68):aircraft carrier|
Lockheed Martin F-35 Lightning II:fighter jet F-35|Northrop Grumman B-2 Spirit:bomber jet B-2|General Atomics MQ-9 Reaper:drone MQ-9|Missiles:missile|MIM-104 Patriot:Patriot missile|Unmanned aerial vehicles:drone|Shahed 136:Shahed drone|Iranian Navy|Houthis:Houthi Yemen|Sanaa|Beirut|Damascus|Pentagon|The Pentagon:Pentagon|Views of Kyiv:Kyiv|Maidan Nezalezhnosti:Kyiv|Aerial photographs of Kyiv:Kyiv|Views of Tehran:Tehran|Azadi Tower:Tehran|Panoramics of Tehran:Tehran|Skylines of Tehran:Tehran|
Views of Moscow:Moscow|Red Square:Moscow Kremlin|Spasskaya Tower:Moscow Kremlin|Moscow International Business Center:Moscow|Views of Baghdad:Baghdad|Skylines of Doha:Doha|Views of Doha:Doha|Skylines of Pyongyang:Pyongyang|Views of Pyongyang:Pyongyang|Views of Beirut:Beirut|
Views of Damascus:Damascus|Views of Islamabad:Islamabad|Views of Caracas:Caracas|Views of Istanbul:Istanbul|Views of Beijing:Beijing|Skylines of Shanghai:Shanghai|Skylines of Dubai:Dubai|Skylines of London:London|City of London:City of London|
Port of Hamburg:container port ship|Port of Rotterdam:container port ship|Containers:container port'''.replace('\n', '').split('|'))
# Kraj z tytułu → miejsce, które da się pokazać
# Rzecz z tytułu → hasła, po których spis ją znajdzie
SLOWA_H = tuple((re.compile(r'\b(?:' + a + r')\b', re.I), b) for a, b in (
    ('gold|bullion', ('gold bar', 'gold bullion', 'gold mine')), ('silver', ('silver',)), ('copper', ('copper mine',)), (r'oil|crude|barrels?|opec\S*|brent|wti', ('pumpjack', 'oil storage', 'oil refinery')), ('gas|lng', ('LNG carrier', 'LNG terminal', 'gas pipeline')),
    (r'bitcoin|crypto\w*|coinbase|binance|stablecoins?|ethereum|ether|tokens?', ('bitcoin', 'cryptocurrency')), (r'chips?|semiconductors?|chipmakers?', ('semiconductor chip', 'computer chip')), ('ai|data cent(?:er|re)s?', ('supercomputer', 'data center')),
    (r'judges?|courts?|lawsuits?|ruling', ('Supreme Court', 'courthouse')), (r'tariffs?|imports?|exports?', ('container port', 'container ship')), ('fed|fomc|federal reserve', ('Federal Reserve', 'Eccles building')), (r'houthis?', ('Red Sea',)),
    (r'dollar', ('dollar banknote',)), ('yen', ('yen banknote', 'Bank of Japan')), ('euro', ('euro banknote',)), (r'navy|naval|warships?|carriers?', ('navy ship', 'aircraft carrier')), (r'jobs|unemployment|jobless|factory|manufacturing', ('factory', 'car factory')),
    (r'housing|homes?|mortgages?', ('house construction',)), (r'stocks?|shares|nasdaq|dow|wall street', ('New York Stock Exchange', 'Wall Street'))))
MIEJSCA = {'iran': 'Tehran', 'israel': 'Jerusalem', 'cuba': 'Havana', 'russia': 'Moscow Kremlin', 'ukraine': 'Kyiv', 'kyiv': 'Kyiv', 'china': 'Beijing', 'taiwan': 'Taipei',
           'north korea': 'Pyongyang', 'south korea': 'Seoul', 'korea': 'Seoul', 'japan': 'Tokyo', 'india': 'New Delhi', 'delhi': 'New Delhi', 'saudi arabia': 'Riyadh', 'saudi': 'Riyadh', 'arabia': 'Riyadh', 'qatar': 'Doha', 'qatari': 'Doha', 'uae': 'Dubai', 'iraq': 'Baghdad', 'turkey': 'Istanbul',
           'germany': 'Berlin', 'france': 'Paris', 'uk': 'London', 'britain': 'London', 'eu': 'European Commission', 'canada': 'Ottawa', 'mexico': 'Mexico City', 'brazil': 'Brasilia',
           'venezuela': 'Caracas', 'poland': 'Warsaw', 'switzerland': 'Zurich', 'australia': 'Sydney', 'yemen': 'Red Sea', 'lebanon': 'Beirut', 'syria': 'Damascus', 'egypt': 'Suez Canal', 'pakistan': 'Islamabad', 'un': 'United Nations',
           'trump': 'Donald Trump', 'putin': 'Vladimir Putin', 'zelenskyy': 'Volodymyr Zelenskyy', 'zelensky': 'Volodymyr Zelenskyy', 'xi': 'Xi Jinping', 'netanyahu': 'Benjamin Netanyahu', 'vance': 'JD Vance', 'nvidia': 'Nvidia'}
KRAJ_H = {'Tehran': 'Iran', 'Jerusalem': 'Israel', 'Havana': 'Cuba', 'Kyiv': 'Ukraine', 'Moscow Kremlin': 'Moscow', 'Taipei': 'Taiwan', 'Pyongyang': 'North Korea', 'Seoul': 'South Korea', 'Tokyo': 'Japan', 'New Delhi': 'India', 'Riyadh': 'Saudi Arabia', 'Doha': 'Qatar',
          'Baghdad': 'Iraq', 'Beirut': 'Lebanon', 'Damascus': 'Syria', 'Caracas': 'Venezuela', 'Islamabad': 'Pakistan', 'Beijing': 'China', 'European Commission': 'Brussels'}   # drugie hasło miejsca, gdy pierwsze ma mało zdjęć
LUDZIE_H = {'Donald Trump', 'Vladimir Putin', 'Volodymyr Zelenskyy', 'Xi Jinping', 'Benjamin Netanyahu', 'JD Vance'}
RZECZ_H = {x for _, h in SLOWA_H for x in h}
MIEJSCE_H = (set(MIEJSCA.values()) | set(KRAJ_H.values())) - LUDZIE_H - {'United Nations', 'European Commission', 'Nvidia'}
MIEJSCE_H |= {x for h in TEMAT_H.values() for x in h if not x.islower() and x not in ('Federal Reserve', 'European Commission', 'European Parliament')} | {'Mar-a-Lago'}
ZAPAS_H = ('container port', 'New York Stock Exchange', 'Manhattan', 'dollar banknote', 'Wall Street', 'container ship', 'factory')
POLECENIE = ('Jesteś fotoedytorem serwisu o rynkach. Do wiadomości dobierasz jedno zdjęcie z archiwum fotografii. Odpowiedz JSON. '
             '„opis”: jedno krótkie zdanie po angielsku, co widać na najlepszym zdjęciu: konkretna osoba, miejsce, budynek, statek, maszyna albo towar z tej wiadomości. '
             '„frazy”: dokładnie 4 hasła po angielsku, takie jak tytuły artykułów w encyklopedii, od najbardziej szczegółowego do ogólnego. Każde hasło ma 1–3 słowa i nazywa jedną rzecz, którą da się sfotografować: osobę, miejsce, budynek, statek, broń, maszynę, towar. Najwyżej jedna osoba, reszta to miejsca i rzeczy. '
             'Nazwiska tylko te, które są w wiadomości. Bez czasowników, liczb, dat i pojęć, których nie widać (crisis, price, market, tension). '
             'Przykład: „Oil prices fall after US stockpiles rise” → {"opis":"Large crude oil storage tanks in the United States","frazy":["Strategic Petroleum Reserve","Oil terminal","Pumpjack","Oil refinery"]}. '
             'Przykład: „Bank of Japan raises rates” → {"opis":"The Bank of Japan headquarters in Tokyo","frazy":["Bank of Japan","Kazuo Ueda","Japanese yen","Tokyo"]}.')
SCH = {'type': 'object', 'properties': {'opis': {'type': 'string'}, 'frazy': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 3, 'maxItems': 4}}, 'required': ['opis', 'frazy']}


# ---------- 1. hasła ----------
def czyste(f):
    """Hasło do wyszukiwarki: 1–5 słów łacińskich, bez znaków sterujących wyszukiwarką i bez samych pojęć."""
    f = re.sub(r'\s+', ' ', re.sub(r"[^A-Za-z0-9À-ž'. -]", ' ', str(f))).strip(" .-'")
    s = f.split()
    return f if 1 <= len(s) <= 5 and 3 <= len(f) <= 50 and any(len(x) > 2 and x.lower() not in OGOLNE for x in s) else None


def hasla_z_tytulu(w):
    """Bez modelu: nazwy własne z angielskiego tytułu (osoby, firmy), potem rzeczy (złoto, ropa, sąd), na końcu miejsca krajów."""
    t = re.sub(r"['’]s\b", ',', str(w.get('en_tytul') or '')); n = re.findall(r"(?:[A-Z][\w'-]+|US|UN|EU|UK)(?:\s+(?:of\s+)?(?:[A-Z][\w'-]+))*", t)
    n = [re.sub(r"'s$", '', x) for x in n if x.lower() not in OGOLNE]; m = []
    for x in n:
        k = wia.KRAJ.get(x.lower(), x.lower()); m += [MIEJSCA[k]] if k in MIEJSCA else [x] * (' ' in x or '-' in x) + [MIEJSCA[y] for y in map(str.lower, x.split()) if len(y) > 2 and y in MIEJSCA]
    m = list(dict.fromkeys(m)); return ([x for x in m if x not in MIEJSCA.values()][:3] + [x for r, h in SLOWA_H if r.search(t) for x in h][:5] + [x for x in m if x in MIEJSCA.values()] + [KRAJ_H[x] for x in m if x in KRAJ_H])[:11]


def hasla(w, ask=None, log=print):
    """(opis najlepszego zdjęcia, hasła własne wiadomości, hasła tematu)"""
    o, F = '', []
    if ask:
        try:
            j = wia._model(POLECENIE, f'Wiadomość: {w["en_tytul"]}\n{w["en"]}', SCH, 0.2, ask, 220); o = str(j.get('opis') or '')[:160]; F = list(j.get('frazy') or [])
        except Exception as e:  # noqa
            log(f'  hasła: {type(e).__name__} {str(e)[:80]}')
    F = [x for x in map(czyste, F + hasla_z_tytulu(w)) if x]; F = list(dict.fromkeys(F))[:14]
    return o or w['en_tytul'], F, [x for x in TEMAT_H.get(w.get('temat'), ZAPAS_H) if x not in F]


# ---------- 2. archiwum ----------
_OST = {}


def pobierz(u, limit=30, przerwa=PLIK_CO_S, klucz='plik'):
    """Jedno pytanie naraz, z przerwą; odmowa „za często” = czekamy tyle, ile prosi archiwum, i próbujemy raz."""
    for proba in (0, 1):
        time.sleep(max(0.0, _OST.get(klucz, 0.0) + przerwa - time.time())); _OST[klucz] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=limit) as r:
                return r.read(12_000_000)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or proba:
                raise
            s = e.headers.get('Retry-After') or ''; time.sleep(min(60, int(s) if s.isdigit() else 20))


def api(adres, get=pobierz, **p):
    p = {k: unicodedata.normalize('NFC', str(v)) for k, v in dict({'action': 'query', 'format': 'json', 'formatversion': '2'}, **p).items()}; j = json.loads(get(adres + '?' + urllib.parse.urlencode(p), przerwa=API_CO_S, klucz='api'))
    if 'error' in j:
        raise RuntimeError(f'archiwum: {str(j["error"].get("code"))[:60]}')
    return j


def api_pliki(get=pobierz, **p):
    """Pytanie o opisy plików; jeden plik, z którego archiwum nie umie zrobić miniatury, odrzuca całą paczkę — wtedy pytamy bez miniatur (adres miniatury składa `dobry`)."""
    try:
        return api(ARCH, get, **META, **p)
    except RuntimeError as e:
        if 'urlparamnormal' not in str(e):
            raise
        return api(ARCH, get, **{k: v for k, v in META.items() if k != 'iiurlwidth'}, **p)


def wolne(m):
    """Domena publiczna albo CC0 i brak obowiązku podpisu; każda wątpliwość = nie."""
    v = lambda k: str((m.get(k) or {}).get('value') or '').strip().lower()   # noqa: E731
    li, kr = v('License'), v('LicenseShortName'); skad = ' '.join(v(k) for k in ('Artist', 'Credit', 'ImageDescription', 'Categories'))
    cc0 = li == 'cc0' or kr == 'cc0'   # przy CC0 archiwum wpisuje „Copyrighted: True” (autor miał prawa i się ich zrzekł)
    if v('AttributionRequired') == 'true' or v('Copyrighted') == 'true' and not cc0 or OBCE.search(skad) or KAT_ZLE.search(v('Categories')):
        return False
    if cc0 and (r := rok(m) or 0) and any(x in skad and r > do for x, do in (('unsplash', 2017), ('pexels', 2017), ('pixabay', 2018))):   # potem te serwisy zmieniły licencję
        return False
    return cc0 or (li == 'pd' or li.startswith('pd-') or kr == 'public domain') and bool(URZAD.search(skad))   # domena publiczna: urząd USA albo sam autor


def rok(m):
    r = re.findall(r'\b(?:19|20)\d\d\b', html.unescape(re.sub(r'<[^>]+>', ' ', str((m.get('DateTimeOriginal') or {}).get('value') or ''))))
    return int(r[0]) if r else None


def dobry(p):
    """Plik z archiwum, który wolno i warto pokazać: licencja, rozmiar, kształt, rok, bez map, rysunków i scen drastycznych."""
    i = dict((p.get('imageinfo') or [{}])[0]); m = i.get('extmetadata') or {}; b = str(i.get('url') or '').split('?')[0].partition('/wikipedia/commons/')[2]
    if not i.get('thumburl') and b:
        i['thumburl'] = f'{PLIKI[0]}{b}/330px-{b.rsplit("/", 1)[-1]}'
    tyt = re.sub(r'^File:|\.\w+$', '', str(p.get('title') or '')).replace('_', ' ')
    if i.get('mime') not in ('image/jpeg', 'image/webp', 'image/png') or not str(i.get('thumburl') or '').startswith(PLIKI) or not wolne(m):
        return None
    sz, wy = int(i.get('width') or 0), int(i.get('height') or 0)
    if sz < 1000 or wy < 560 or not 1.15 <= sz / wy <= 2.6:
        return None
    r = rok(m)
    if r and r < 2005 or ZLE_SLOWA.search(tyt):
        return None
    kat = [k for k in str((m.get('Categories') or {}).get('value') or '').split('|') if not re.search(r'^(?:PD|CC|Files|Media|Pages|Self|Images|Uploaded|Template)|missing|licen[cs]e|Flickr|review|upload|Taken with|EXIF|SDC', k, re.I)]
    return {'n': int(p['pageid']), 't': tyt, 'c': (tyt + ' | ' + ' | '.join(kat))[:300], 'u': i['thumburl'].split('/commons/thumb/', 1)[1].split('?')[0], 's': sz, 'l': 'cc0' if 'cc0' in str((m.get('License') or {}).get('value') or '').lower() else 'pd', 'r': r,
            'o': int('personality' in str((m.get('Restrictions') or {}).get('value') or ''))}


META = {'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '330',
        'iiextmetadatafilter': 'License|LicenseShortName|AttributionRequired|Copyrighted|Restrictions|DateTimeOriginal|Categories|Artist|Credit|ImageDescription'}


def seria(t):
    return re.sub(r'[\W\d_]+', ' ', t.lower())[:32]


def pliki(dzial, get=pobierz):
    """Najnowsze zdjęcia z działu, które wolno pokazać; z jednej serii ujęć najwyżej dwa."""
    j = api_pliki(get, generator='categorymembers', gcmtitle='Category:' + dzial, gcmtype='file', gcmlimit='50', gcmsort='timestamp', gcmdir='desc'); S, W = collections.Counter(), []
    for p in (j.get('query') or {}).get('pages') or []:
        x = dobry(p)
        if x:
            k = seria(x['t']); S[k] += 1
            if S[k] <= NA_SERIE:
                W.append(x)
    return W


# ---------- spis ----------
def slowa(t):
    """Słowa tekstu bez liczby mnogiej: „Oil tankers” i „oil tanker” to to samo."""
    return [x[:-1] if len(x) > 3 and x[-1] == 's' and x[-2] != 's' else x for x in re.findall(r'[^\W\d_]{2,}', t.lower())]


def klucze(f):
    k = slowa(f); return [x for x in slowa(re.sub(r'\bUnited States\b', ' ', f)) if x not in PUSTE] or k


def do_spisu(t):
    """Tytuł nadaje się do spisu: zdjęcie (png to zwykle wykresy i zrzuty), co najmniej dwa zwykłe słowa, nic z listy złych słów."""
    m = re.fullmatch(r'(.+)\.(?:jpe?g|webp)', t, re.I); t = re.sub(r'\((?:Unsplash[^)]*|\d{8,})\)|_', ' ', m.group(1)) if m else ''; t = re.sub(r'\s+', ' ', t).strip()
    return t[:150] if len([x for x in re.findall(r'[^\W\d_]{3,}', t) if not x.isupper() or len(x) < 6]) >= 2 and not ZLE_SLOWA.search(t) else None


def wczytaj_spis(p):
    try:
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            return {int(a): b for a, _, b in (x.rstrip('\n').partition('\t') for x in f) if b}
    except Exception:  # noqa — brak pliku = pusty spis; zapełni się z czasem
        return {}


def zapisz_spis(p, S):
    with open(p + '.tmp', 'wb') as f:
        with gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0) as g:
            g.write(''.join(f'{n}\t{t}\n' for n, t in S.items()).encode())
    os.replace(p + '.tmp', p)


def odswiez(S, D, pomin, dzis, log=print, get=pobierz):
    """Raz dziennie dopisuje do spisu nowości z NA_DZIEN zbiorów (z każdego najwyżej 1500 zdjęć). D = {zbiór: dzień ostatniej wizyty}. Zwraca, ile zbiorów się udało."""
    ok = 0
    for z in [ZBIORY[0]] + sorted(ZBIORY[1:], key=lambda x: D.get(x, ''))[:NA_DZIEN - 1]:
        od, c, n = D.get(z, ''), {}, 0
        try:
            for _ in range(3):
                j = api(ARCH, get, list='categorymembers', cmtitle='Category:' + z, cmtype='file', cmlimit='500', cmprop='ids|title|timestamp', cmsort='timestamp', cmdir='desc', **c); L = (j.get('query') or {}).get('categorymembers') or []
                for x in L:
                    t = do_spisu(str(x.get('title'))[5:])
                    if t and str(x.get('timestamp')) >= od and x['pageid'] not in S and x['pageid'] not in pomin:
                        S[int(x['pageid'])] = t; n += 1
                c = j.get('continue') or {}
                if not c or not L or str(L[-1].get('timestamp')) < od:
                    break
            D[z] = dzis.isoformat(); ok += 1; log(f'spis: {n} nowości ({ZBIORY.index(z)}), razem {len(S)}')
        except Exception as e:  # noqa
            log(f'spis: {type(e).__name__} {str(e)[:80]}')
    for dz in sorted(RZECZY, key=lambda x: D.get(x, ''))[:NA_DZIEN_R]:
        try:
            n = z_dzialu(dz, RZECZY[dz], S, pomin, get); D[dz] = dzis.isoformat(); ok += 1; log(f'dział „{dz}”: {n} nowych')
        except Exception as e:  # noqa
            log(f'dział „{dz}”: {type(e).__name__} {str(e)[:80]}')
    return ok


def z_dzialu(dz, slw, S, pomin, get=pobierz, stron=4):
    """Dopisuje do spisu wszystkie wolne zdjęcia z działu (najwyżej 50 × `stron` plików); do tytułu dokłada słowa, po których ma je znaleźć hasło."""
    c, n = {}, 0
    for _ in range(stron):
        j = api_pliki(get, generator='categorymembers', gcmtitle='Category:' + dz, gcmtype='file', gcmlimit='50', gcmsort='timestamp', gcmdir='desc', **c)
        for p in (j.get('query') or {}).get('pages') or []:
            x = dobry(p)
            if x and x['n'] not in pomin:
                n += x['n'] not in S; S[x['n']] = f'{x["t"][:110]} · {slw}'
        c = j.get('continue') or {}
        if not c:
            break
    return n


def rzecz(f):
    """Hasło nazywa rzecz („gold bar”) albo miejsce („Kyiv”), a nie osobę czy instytucję."""
    return f.islower() or f in MIEJSCE_H


def w_spisie(B, H, S, pomin=()):
    """{wiadomość: [numery zdjęć]}: tytuł zdjęcia zawiera wszystkie słowa hasła; przy rzeczach i miejscach najpierw zdjęcia właśnie tego (krótki tytuł albo dział), dalej te, które nazywają więcej z wiadomości, potem najnowsze. Bez dawnych polityków. Z jednej serii najwyżej dwa."""
    Z = {}   # pierwsze słowo hasła → [(id wiadomości, nr hasła, słowa hasła)]
    for w in B:
        for i, f in enumerate(H[w['id']][1] + H[w['id']][2]):
            k = klucze(f); Z.setdefault(max(k, key=len), []).append((w['id'], i, frozenset(k), rzecz(f)))
    T = {w['id']: set(klucze(w['en_tytul'] + ' ' + H[w['id']][0])) - OGOLNE for w in B}; M = collections.defaultdict(list)
    for n, t in S.items():
        if n in pomin:
            continue
        s = set(slowa(t)); da = s & DAWNI
        for k in s & Z.keys():
            for i, nr, f, rz in Z[k]:
                if f <= s and not da - T[i]:
                    M[i, nr].append((rz and (' · ' in t or len(f) >= 0.3 * len(s)), len(s & T[i] - f), n))
    W = {}
    for w in B:
        i = w['id']; wl = len(H[i][1]); O = []; C = collections.Counter()
        for nr in range(wl + len(H[i][2])):
            ile = 0
            for *_, n in sorted(M.get((i, nr), ()), reverse=True):
                k = seria(S[n])
                if n not in O and C[k] < NA_SERIE:
                    O.append(n); C[k] += 1; ile += 1
                    if ile >= (NA_HASLO if nr < wl else NA_TEMAT):
                        break
        W[i] = O[:NA_WIAD]
    return W


def opisz(N, get=pobierz):
    """Pyta archiwum o licencję i wymiary zdjęć o podanych numerach (do 50 naraz); zwraca ({numer: zdjęcie, które wolno i warto pokazać}, {numery, o których archiwum odpowiedziało})."""
    c, W, zb = {}, {}, set()
    for _ in range(4):   # długą odpowiedź archiwum dzieli na części
        j = api_pliki(get, pageids='|'.join(map(str, N)), **c)
        for p in (j.get('query') or {}).get('pages') or []:
            if p.get('imageinfo') or p.get('missing'):
                x = dobry(p); zb.add(p['pageid']); W.update({x['n']: x} if x else {})
        c = j.get('continue') or {}
        if not c:
            break
    return W, zb


def dzialy_hasel(H, dzis, get=pobierz):
    """{hasło: [działy archiwum]}: dział wskazany w encyklopedii przy haśle, dział o tej samej nazwie i — dla osób — z bieżącego miesiąca i roku."""
    H = list(dict.fromkeys(H))[:48]; m = {h: h[0].upper() + h[1:] for h in H}; W = {h: [] for h in H}
    j = api(ENCYKLOPEDIA, get, titles='|'.join(dict.fromkeys(m.values())), redirects='1', prop='iwlinks|pageprops', ppprop='wikibase_item', iwprefix='commons', iwlimit='500').get('query') or {}
    for k in ('normalized', 'redirects'):
        for x in j.get(k) or []:
            for h in m:
                if m[h] == x['from']:
                    m[h] = x['to']
    L = {p['title']: [str(x['title'])[9:].replace('_', ' ') for x in p.get('iwlinks') or [] if str(x.get('title')).startswith('Category:')] for p in j.get('pages') or []}
    Q = {(p.get('pageprops') or {}).get('wikibase_item'): p['title'] for p in j.get('pages') or [] if (p.get('pageprops') or {}).get('wikibase_item')}
    if Q:   # nazwa działu bywa inna niż hasło (np. pisownia nazwiska)
        for i, x in (api(BAZA_HASEL, get, action='wbgetentities', ids='|'.join(Q), props='sitelinks', sitefilter='commonswiki').get('entities') or {}).items():
            t = str(((x.get('sitelinks') or {}).get('commonswiki') or {}).get('title') or '')
            if t and i in Q:
                L.setdefault(Q[i], []).append(re.sub(r'^Category:', '', t))
    mi, ro = dzis.strftime('%B %Y'), dzis.year; P = {}
    for h in H:
        n = m[h]; P[h] = list(dict.fromkeys([f'{x} in {y}' for x in [*L.get(n, [])[:1], n] for y in (mi, ro)] + L.get(n, [])[:2] + [n, re.sub(r'y$', 'ie', n) + 's']))
    T = list(dict.fromkeys(x for h in H for x in P[h])); jest = set()
    for i in range(0, len(T), 50):
        for p in (api(ARCH, get, titles='|'.join('Category:' + x for x in T[i:i + 50]), prop='categoryinfo').get('query') or {}).get('pages') or []:
            c = p.get('categoryinfo') or {}
            if c.get('files') or c.get('subcats'):
                jest.add(str(p['title'])[9:])
    for h in H:
        W[h] = [x for x in P[h] if x in jest][:2]
    return W


# ---------- 3. oko ----------
def ilo(a, b):
    return sum(x * y for x, y in zip(a, b))


class Oko:
    """Mały otwarty model obrazu i tekstu: im bliżej siebie wektory, tym lepiej zdjęcie pasuje do słów."""

    def __init__(self, kat=MODEL):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        o = ort.SessionOptions(); o.log_severity_level = 3; self.np = np
        self.t = ort.InferenceSession(os.path.join(kat, 'tekst.onnx'), o, providers=['CPUExecutionProvider']); self.i = ort.InferenceSession(os.path.join(kat, 'obraz.onnx'), o, providers=['CPUExecutionProvider'])
        self.tok = Tokenizer.from_file(os.path.join(kat, 'tokenizer.json')).compile(); self.nie = self.tekst(NIE); self.ladne, self.brzydkie = self.tekst((LADNE, BRZYDKIE)); self.osoby = self.tekst(OSOBY); self.wesole, self.powazne = self.tekst((WESOLE, POWAZNE))

    def _norm(self, s, wej):
        n = [o.name for o in s.get_outputs()]; x = s.run(['pooler_output' if 'pooler_output' in n else n[-1]], wej)[0]
        return (x / self.np.linalg.norm(x, axis=1, keepdims=True)).tolist()

    def tekst(self, T):
        W = []
        for t in T:
            i = self.tok.encode(re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', '', t.lower())).strip()).ids[:64]; i = i if i and i[-1] == 1 else i[:63] + [1]; W.append(i + [1] * (64 - len(i)))
        return self._norm(self.t, {'input_ids': self.np.array(W, dtype='int64')})

    def podobne(self, V, T):
        return (self.np.array(V, dtype='float32') @ self.np.array(T, dtype='float32').T).tolist()

    def obraz(self, O):
        from PIL import Image
        a = self.np.stack([self.np.asarray(x.convert('RGB').resize((224, 224), Image.BICUBIC), dtype='float32') / 127.5 - 1 for x in O]).transpose(0, 3, 1, 2)
        return self._norm(self.i, {'pixel_values': a})


def otworz(b):
    from PIL import Image, ImageOps
    x = Image.open(io.BytesIO(b)); x.load(); return ImageOps.exif_transpose(x).convert('RGB')


def zdjecie(u, get=pobierz):
    try:
        return otworz(get(PLIKI[0] + u))
    except urllib.error.URLError:
        return otworz(get(PLIKI[1] + u))


def ekran(x):
    """Czy to raczej zrzut ekranu, dokument albo rysunek na białym tle: ponad jedna piąta obrazu to czysta biel."""
    p = x.convert('L').resize((64, 64)).histogram(); return sum(p[250:]) > 64 * 64 * 0.22


def szare(x):
    """Zdjęcie czarno-białe."""
    r, g, b = x.convert('RGB').resize((48, 32)).split(); a, c, d = r.tobytes(), g.tobytes(), b.tobytes(); return sum(abs(i - j) + abs(j - k) for i, j, k in zip(a, c, d)) < 4 * len(a)


def zgodny(fraza, tyt):
    """Czy opis pliku w archiwum nazywa dokładnie to, czego szukamy (wszystkie ważne słowa hasła)."""
    k = klucze(fraza); return bool(k) and set(k) <= set(slowa(tyt))


def kadry(x):
    """Do trzech kadrów 16:9 (góra, środek, dół albo lewo, środek, prawo); model wybiera ten, na którym najlepiej widać temat."""
    s, w = x.size; c = ROZMIAR[0] / ROZMIAR[1]
    if s / w > c:
        k = int(w * c); return [x.crop((a, 0, a + k, w)) for a in sorted({0, (s - k) // 2, s - k})]
    k = int(s / c); return [x.crop((0, a, s, a + k)) for a in sorted({0, (w - k) // 2, w - k})]


def obejrzyj(P, X, znane, oko, koniec, log=print, get=pobierz):
    """Pobiera miniatury zdjęć P, liczy ich wektory i dopisuje je do X."""
    n = 0
    for i in range(0, len(P), 16):
        O = []
        for x in P[i:i + 16]:
            if x['n'] in znane or time.time() > koniec:
                continue
            znane.add(x['n'])
            try:
                o = zdjecie(x['u'], get)
                if not ekran(o) and not szare(o):
                    O.append((x, o))
            except Exception as e:  # noqa
                log(f'    {x["n"]}: {type(e).__name__}')
        for (x, _), v in zip(O, oko.obraz([o for _, o in O]) if O else []):
            X.append(dict(x, v=v)); n += 1
    return n


def wybierz(w, h, X, oko, uzyte, pokazane, ile_razy=None, rok_dzis=None):
    """Obejrzane zdjęcia X pasujące do wiadomości, od najlepszego. `h` = (opis, hasła wiadomości, hasła tematu), `uzyte` = numery już pokazane, `pokazane` = wektory zdjęć, które są teraz na stronie,
    `ile_razy` = ile wiadomości na stronie ma już zdjęcie dla danego hasła (żeby nie pokazywać w kółko tej samej osoby)."""
    opis, F, Z = h; H = F + Z; t = set(slowa(w['en_tytul'] + ' ' + w['en'])); tyt = set(klucze(w['en_tytul'])) - OGOLNE; C = ile_razy or {}; smutna = bool(SMUTNE.search(w['en_tytul'])); X = [x for x in X if x['n'] not in uzyte]; naj = []
    zt = set(hasla_z_tytulu(w)); wst = ' '.join(w['en_tytul'].split()[:4]); bohater = set(klucze(wst)) - OGOLNE; bohater_h = set(hasla_z_tytulu({'en_tytul': wst})) - RZECZ_H
    W = [(x, set(slowa(x['c'])), set(slowa(x['c'].split(' | ')[0]))) for x in X]; K = [set(klucze(f)) for f in H]; W = [q for q in W if any(k <= q[1] for k in K) and not (q[1] & DAWNI) - t]
    if not W:
        return naj
    V = [q[0]['v'] for q in W]; T = oko.tekst([f'a photo of {f}' for f in H] + [opis, w['en_tytul']]) + [oko.ladne, oko.brzydkie, oko.wesole, oko.powazne] + list(oko.osoby) + list(oko.nie); n = len(H); m = n + 6 + len(oko.osoby)
    for (x, sl, st), v, s in zip(W, V, oko.podobne(V, T)):
        so, sw, la, po, sn = s[n], s[n + 1], s[n + 2] - s[n + 3], max(s[n + 6:m]), max(s[m:]); P = []
        for i, f in enumerate(H):
            nazwana = i < len(F) and len(K[i]) > 1 and klucze(f)[-1] in t and not rzecz(f)   # osoba albo instytucja z wiadomości: wolno pokazać ludzi
            osoba = nazwana and K[i] <= st and klucze(f)[-1] in tyt and po > 0.02            # podpis zdjęcia i tytuł wiadomości nazywają tę samą osobę: model obrazu nie musi jej znać
            if not K[i] <= sl or s[i] < (PROG_R if f.islower() else PROG_O if osoba else PROG_M if K[i] <= st and f in MIEJSCE_H else PROG) or sn >= max(s[i], 0.05) or so < -0.02 and not f.islower():
                continue
            if not nazwana and (x['o'] or po > 0.5 * s[i]):   # samo miejsce albo rzecz: bez ludzi na pierwszym planie
                continue
            P.append((0.45 * s[i] + (0 if i >= len(F) else 0.01 if f in KRAJ_H.values() else 0.03 if f in zt or K[i] & tyt else 0.01) + (0.02 if f not in KRAJ_H.values() and (f in bohater_h or not f.islower() and K[i] & bohater) else 0) + (0.02 if K[i] <= st else 0) - 0.006 * i + 0.015 * min(3, len(tyt & st - K[i])) - 0.03 * C.get(f, 0), s[i], f))
        if P:
            b, sf, f = max(P); lu = po > 0.5 * sf; lat = max(0, (rok_dzis or 2026) - x['r']) if x['r'] else 5; naj.append(dict(x, f=f, sf=sf, so=so, st=sw, sn=sn, la=la, w=v, p=b + 0.35 * so + 0.25 * sw + 0.3 * la - (0.5 * max(0, s[n + 4] - s[n + 5]) if smutna else 0) - (min(0.04, 0.004 * lat) if lu else min(0.015, 0.001 * lat)), po=po))   # ludzie: im starsze zdjęcie, tym gorzej (ludzie się zmieniają)
    naj.sort(key=lambda x: -x['p']); return [x for x in naj[:60] if all(ilo(x['w'], p) < BLISKIE for p in pokazane)]


def zapisz_zdjecie(x, w, kat, oko, get=pobierz):
    o = zdjecie(re.sub(r'/\d+px-', '/1280px-' if x['s'] > 1280 else '/960px-', x['u'], count=1), get); K = kadry(o); a, b = oko.tekst([f'a photo of {x["f"]}', w['en_tytul']]); s = [ilo(v, a) + ilo(v, b) for v in oko.obraz(K)]
    k = K[max(range(len(K)), key=lambda i: s[i] + (0.008 if i == len(K) // 2 else 0))]
    from PIL import Image
    n = 'a-' + w['id']; k = k.resize(ROZMIAR, Image.LANCZOS); k.save(os.path.join(kat, n + '.tmp'), 'WEBP', quality=76, method=6); os.replace(os.path.join(kat, n + '.tmp'), os.path.join(kat, n + '.webp')); return n


# ---------- 4. pamięć ----------
def wlasne(w, kat):
    f = str(w.get('foto') or ''); return bool(WZOR.fullmatch(f)) and os.path.isfile(os.path.join(kat, f + '.webp'))


def przyjmij(W, kat):
    """Zdjęcie wiadomości już leży w gałęzi, a wpis o nim się nie zapisał (np. przerwany przebieg) — bierzemy je, zamiast szukać nowego. Zwraca, ile takich było."""
    n = 0
    for w in W:
        f = 'a-' + str(w.get('id') or '')
        if not wlasne(w, kat) and wlasne({'foto': f}, kat):
            w['foto'] = f; w.pop('fp', None); n += 1
    return n


def brakuje(W, kat):
    return [w for w in W if not wlasne(w, kat) and int(w.get('fp') or 0) < PROB and re.fullmatch(r'[0-9a-f]{10}', str(w.get('id') or ''))]


def posprzataj(kat, U, W, dzis):
    """Zostają zdjęcia z pliku wiadomości i z ostatnich dni (strona mogła jeszcze nie przejść na nowy plik)."""
    zyw = {str(w.get('foto')) for w in W}; st = (dzis - dt.timedelta(days=TRZYMAJ_DNI)).isoformat(); sw = {u['f'] for u in U if u.get('d', '') >= st}
    for p in os.listdir(kat):
        n = p[:-5]
        if p.endswith('.webp') and WZOR.fullmatch(n) and n not in zyw and n not in sw:
            os.remove(os.path.join(kat, p))


def main(a):
    if len(a) != 3 or a[0] not in ('ile', 'dobierz'):
        print(__doc__); return
    d = wia.wczytaj(a[1]); W = d.get('w') or []; kat = a[2]; os.makedirs(kat, exist_ok=True)
    if przyjmij(W, kat):
        wia.zapisz(a[1], d)
    B = brakuje(W, kat)
    if a[0] == 'ile':
        print(f'bez własnego zdjęcia: {len(B)} z {len(W)}')
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
                f.write(f'ile={len(B)}\n')
        return
    pam, sps = os.path.join(kat, 'uzyte.json'), os.path.join(kat, 'spis.gz'); j = wia.wczytaj(pam); U = j.get('u') or []; D = j.get('k') or {}; odrz = set(j.get('z') or []); dawno = (dt.datetime.now(wia.UTC).date() - dt.timedelta(days=NIE_WROCI_DNI)).isoformat(); uzyte = {u['n'] for u in U if u.get('d', '') >= dawno}; start = time.time(); dzis = dt.datetime.now(wia.UTC).date()
    X, znane, S, nowy, r_dnia = [], set(uzyte), wczytaj_spis(sps), 0, j.get('r')
    if r_dnia != dzis.isoformat():   # nowy dzień: nowości do spisu, użyte i odrzucone wypadają
        nowy = odswiez(S, D, uzyte | odrz, dzis); S = {n: t for n, t in S.items() if n not in uzyte and n not in odrz}
        if nowy:
            zapisz_spis(sps, S); odrz = set()
    oko = Oko(); O = []; koniec = min(start + CZAS_S, float(os.environ.get('FOTO_KONIEC') or 9e9) - 150)
    for w in W:
        if wlasne(w, kat):
            with open(os.path.join(kat, w['foto'] + '.webp'), 'rb') as f:
                O.append(otworz(f.read()))
    pok = oko.obraz(O) if O else []; ask = wia._ask
    try:
        pobierz(wia.URL.replace('/completion', '/health'), 5, 0, 'model')
    except Exception:  # noqa
        ask = None; print('bez modelu tekstu: hasła z tytułów i tematów')
    B = sorted(B, key=lambda x: str(x.get('t0')), reverse=True); H = {}
    for w in B:
        H[w['id']] = hasla(w, ask if time.time() < min(start + 6 * 60, koniec) else None); print(f'[{w["temat"]}] {w["en_tytul"][:90]} | {H[w["id"]][0]} | {H[w["id"]][1]}')
    ok, Q = True, {w['id']: [] for w in B}   # Q = zdjęcia do obejrzenia dla każdej wiadomości
    try:
        dz = dzialy_hasel([f for w in B for f in H[w['id']][1]], dzis) if B else {}; byl = {}
        for w in B:
            for k in list(dict.fromkeys(d for f in H[w['id']][1] for d in dz.get(f, [])[:1]))[:3]:
                if k not in byl and time.time() < min(start + CZAS_S * 0.6, koniec):
                    byl[k] = [x for x in pliki(k) if x['n'] not in znane][:NA_DZIAL]; Q[w['id']] += byl[k]
        print('działy haseł:', {k: len(v) for k, v in byl.items()})
    except Exception as e:  # noqa
        print(f'działy haseł: {type(e).__name__} {str(e)[:80]}')
    try:
        N = w_spisie(B, H, S, uzyte | odrz); T = list(dict.fromkeys(n for i in range(NA_WIAD) for w in B for n in N[w['id']][i:i + 1])); D2 = {}
        for i in range(0, len(T), 50):
            if time.time() > koniec:
                break
            O2, zb = opisz(T[i:i + 50]); D2.update(O2); odrz |= zb - set(O2)
        print(f'ze spisu: {len(T)} trafień, {len(D2)} dobrych')
        for w in B:
            Q[w['id']] += [dict(D2[n], c=f'{D2[n]["c"]} | {S[n]}') for n in N[w['id']] if n in D2]
    except Exception as e:  # noqa
        ok = False; print(f'spis: {type(e).__name__} {str(e)[:80]}')
    ile = obejrzyj([Q[w['id']][i] for i in range(max(map(len, Q.values()), default=0)) for w in B if i < len(Q[w['id']])], X, znane, oko, koniec); print(f'obejrzane zdjęcia: {ile}, {round(time.time() - start)} s')
    zyje = {w.get('foto') for w in W}; ile_razy = collections.Counter(u.get('h') for u in U if u['f'] in zyje)
    for w in sorted(B, key=lambda w: len(wybierz(w, H[w['id']], X, oko, uzyte, pok, None, dzis.year))):   # najpierw te, do których pasuje najmniej zdjęć
        naj = wybierz(w, H[w['id']], X, oko, uzyte, pok, ile_razy, dzis.year); print(f'[{w["temat"]}] {w["en_tytul"][:100]}: {len(naj)} pasujących')
        for x in naj[:4]:
            try:
                n = zapisz_zdjecie(x, w, kat, oko)
            except Exception as e:  # noqa
                print(f'  zapis {x["n"]}: {type(e).__name__} {str(e)[:80]}'); continue
            w['foto'] = n; w.pop('fp', None); uzyte.add(x['n']); pok.append(x['w']); U.append({'n': x['n'], 'l': x['l'], 'd': dzis.isoformat(), 'f': n, 'h': x['f']}); ile_razy[x['f']] += 1
            print(f'  OK „{x["f"]}”: plik {x["n"]} ({x["l"]}, {x["r"]}) p={x["p"]:.3f} sf={x["sf"]:.3f} so={x["so"]:.3f} st={x["st"]:.3f} sn={x["sn"]:.3f} la={x["la"]:.3f} po={x["po"]:.3f} | {x["c"][:80]}'); break
        else:
            w['fp'] = int(w.get('fp') or 0) + (1 if ok else 0); print('  brak pasującego zdjęcia')
    posprzataj(kat, U, W, dzis); wia.zapisz(pam, {'u': U[-PAMIEC:], 'k': D, 'z': sorted(odrz), 'r': dzis.isoformat() if nowy else r_dnia}); wia.zapisz(a[1], d)
    print(f'zdjęcia: {sum(wlasne(w, kat) for w in W)} z {len(W)} wiadomości ma własne, spis {len(S)}, {round(time.time() - start)} s')


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception as e:  # noqa — zdjęcia są dodatkiem: błąd nie zatrzymuje wiadomości
        print(f'::warning title=zdjęcia wiadomości::{type(e).__name__}: {str(e)[:200]}')

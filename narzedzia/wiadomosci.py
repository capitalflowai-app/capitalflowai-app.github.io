#!/usr/bin/env python3
"""v843: „Wiadomości, które ruszają rynki” — samodzielna redakcja na serwerze GitHuba (bez opłat, kont i kluczy; pomysł właściciela z 30.12.2026).
Cztery role, każda sprawdza poprzednią:
  1. zbieracz — tytuły artykułów z otwartej bazy wiadomości świata (nowy plik co 15 minut); treści artykułów i cudzych zdjęć nie pobieramy;
  2. redaktor — łączy tytuły o tym samym zdarzeniu; zostają tylko zdarzenia z kilku niezależnych redakcji i z tematu, który rusza rynki (TEMATY);
  3. autor — otwarty model AI pisze własnymi słowami tytuł i 1–2 zdania po polsku i po angielsku; kod i drugie pytanie do modelu sprawdzają, czy nic nie zmyślił;
  4. analityk — kod (nie AI) liczy z cen notowanych całą dobę, co zrobił rynek od pierwszych doniesień i czy to ruch większy niż zwykle.
Zdania „dlaczego to ważne” są napisane na stałe przy temacie. Wynik: ai/wiadomosci.json (strona kopiuje go jako data/ai-wiad.json).
Użycie: wiadomosci.py plan <plik planu> | pisz <plik planu> | reakcje <plik wyniku>. Zawsze kod 0; powód braku w logu — lepiej brak wiadomości niż zmyślona."""
import collections
import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile

PLIK = os.path.join('ai', 'wiadomosci.json')
PAMIEC = os.path.join('.wiadomosci-pamiec', 'tytuly.json')   # tylko pamięć podręczna GitHuba, nigdy w repozytorium ani na stronie
BAZA = 'https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/'
CENY = 'https://api.hyperliquid.xyz/info'
URL = 'http://127.0.0.1:8080/completion'   # v844: zwykłe dopisywanie tekstu; szablon rozmowy zapisany w pliku modelu serwer odrzucał (każde zapytanie = błąd)
UA = {'User-Agent': 'CapitalFlowAI-collector/1.0 (public data, non-profit project)'}
OKNO_H = 24          # tyle godzin tytułów bierze każdy przebieg; pobiera tylko brakujące pliki (reszta z pamięci podręcznej GitHuba)
ZYCIE_H = 36         # wiadomość starsza znika
MAX_NOWYCH = 8       # nowych tekstów na przebieg
MAX_RAZEM = 24
MIN_REDAKCJI = 3     # różnych redakcji i różnych tytułów
PROBY = 3
WER_TEKSTU = 3       # po zmianie zasad pisania podnieść o 1: stare teksty napiszą się od nowa
PISZ_S = 30 * 60       # po tylu sekundach pisania reszta zdarzeń czeka na następny przebieg
KONIEC_S = 32 * 60     # v856: po tylu przerywa się też zdarzenie w toku (krok ma 34 minuty, a na końcu są jeszcze ceny); przerwany krok tracił wszystkie teksty
UTC = dt.timezone.utc

# rynek: (kontrakt notowany całą dobę, nazwa PL, nazwa EN)
RYNKI = {'spx': ('xyz:SP500', 'Akcje USA', 'US stocks'), 'ndx': ('xyz:XYZ100', 'Spółki technologiczne USA', 'US tech stocks'), 'chipy': ('xyz:SMH', 'Producenci chipów', 'Chipmakers'),
         'nikkei': ('xyz:JP225', 'Akcje Japonii', 'Japanese stocks'), 'kospi': ('xyz:KR200', 'Akcje Korei', 'Korean stocks'), 'nifty': ('xyz:NIFTY', 'Akcje Indii', 'Indian stocks'),
         'zloto': ('xyz:GOLD', 'Złoto', 'Gold'), 'srebro': ('xyz:SILVER', 'Srebro', 'Silver'), 'miedz': ('xyz:COPPER', 'Miedź', 'Copper'), 'ropa': ('xyz:BRENTOIL', 'Ropa Brent', 'Brent oil'),
         'gaz': ('xyz:NATGAS', 'Gaz ziemny (USA)', 'Natural gas (US)'), 'eur': ('xyz:EUR', 'Euro do dolara', 'Euro vs dollar'), 'jpy': ('xyz:JPY', 'Dolar do jena', 'Dollar vs yen'),
         'gbp': ('xyz:GBP', 'Funt do dolara', 'Pound vs dollar'), 'oblig': ('xyz:TLT', 'Obligacje USA', 'US bonds'), 'btc': ('BTC', 'Bitcoin', 'Bitcoin'), 'eth': ('ETH', 'Ether', 'Ether')}

# temat: (id, PL, EN, wzór tytułu, rynki, zdjęcia, waga, dlaczego PL, dlaczego EN) — pierwszy pasujący wygrywa, więc od szczegółu do ogółu
TEMATY = [
    ('ormuz', 'Bliski Wschód', 'Middle East', r'hormuz|persian gulf|\bred sea\b|houthi|\biran|tehran|\birgc\b', ('ropa', 'zloto', 'spx'), ('tankowiec', 'teheran', 'tankowiec-2'), 1.4,
     'Tamtędy płynie duża część światowej ropy. Gdy rośnie ryzyko przerw w dostawach, rynek zwykle płaci za ropę więcej, a kapitał szuka schronienia w złocie i dolarze.',
     'A large share of the world’s oil passes through this region. When the risk to supply rises, oil usually gets dearer and capital looks for shelter in gold and the dollar.'),
    ('fed', 'Fed i stopy w USA', 'Fed and US rates', r'(?-i:\bFed\b)|federal reserve|\bfomc\b|\bpowell\b|\bwarsh\b|\bhassett\b', ('spx', 'oblig', 'zloto', 'eur'), ('fed', 'fed-2'), 1.5,
     'Od decyzji Fed zależy cena pieniądza na całym świecie. Wyższe stopy przyciągają kapitał do dolara i obligacji, niższe pomagają akcjom, złotu i krypto.',
     'Fed decisions set the price of money worldwide. Higher rates pull capital into the dollar and bonds; lower rates help stocks, gold and crypto.'),
    ('hack', 'Bezpieczeństwo krypto', 'Crypto security', r'(?=.*(?:crypto|bitcoin|ethereum|blockchain|defi|token))(?=.*(?:hack|stole|steal|theft|exploit|breach|scam|fraud|launder))', ('btc', 'eth'), ('bitcoin-2', 'bitcoin'), 1.1,
     'Duże kradzieże podważają zaufanie do giełd i protokołów. Część kapitału przenosi się wtedy do bezpieczniejszych miejsc, a urzędy zaostrzają przepisy.',
     'Large thefts hurt trust in exchanges and protocols. Some capital then moves to safer places and regulators tighten the rules.'),
    ('krypto', 'Kryptowaluty', 'Crypto', r'\bbitcoin|\bcrypto|\bethereum|\bether\b|stablecoin|\bbtc\b|\btoken(?:s|ized|ization)\b|\bcoinbase\b|\bbinance\b', ('btc', 'eth'), ('bitcoin', 'bitcoin-2'), 1.2,
     'Krypto szybko reaguje na przepisy, przejęcia i napływy do funduszy. To rynek mniejszy od giełd, więc te same pieniądze poruszają go mocniej.',
     'Crypto reacts quickly to regulation, takeovers and fund flows. It is smaller than stock markets, so the same money moves it more.'),
    ('cla', 'Cła i handel', 'Tariffs and trade', r'\btariffs?\b|trade (?:war|deal|talks|pact|agreement|truce)|export (?:ban|curb|control)s?|import dut(?:y|ies)|rare earths?', ('spx', 'miedz', 'eur'), ('kontenery', 'kontenery-2'), 1.3,
     'Cła podnoszą koszty firm i ceny w sklepach. Kapitał odpływa zwykle z krajów i branż, w które uderzają, a surowce przemysłowe reagują jako pierwsze.',
     'Tariffs raise company costs and shop prices. Capital usually leaves the countries and industries they hit, and industrial metals react first.'),
    ('sankcje', 'Sankcje', 'Sanctions', r'\bsanction', ('ropa', 'zloto', 'gaz'), ('tankowiec-2', 'bruksela'), 1.1,
     'Sankcje zmieniają drogi handlu i pieniędzy: ograniczają podaż surowców i zmuszają kapitał do szukania innych kanałów.',
     'Sanctions reroute trade and money: they limit commodity supply and push capital to look for other channels.'),
    ('ropa', 'Ropa', 'Oil', r'\bopec|crude|\bbrent\b|\boil (?:price|output|supply|market|stock|production|export|demand|giant|field|tanker)|oil (?:rise|fall|jump|slip|gain|drop|climb|slide|settle|surge|edge|stead)s?|\boil\b.*\b(?:barrel|sanction|surplus|glut)', ('ropa', 'spx', 'gaz'), ('ropa-pompa', 'rafineria', 'ropa-pompa-2'), 1.3,
     'Ropa wchodzi w cenę paliw, transportu i niemal każdego towaru. Droższa podbija inflację i zyski eksporterów, tańsza działa odwrotnie.',
     'Oil feeds into the price of fuel, transport and almost every product. Dearer oil lifts inflation and the income of exporters; cheaper oil does the opposite.'),
    ('gaz', 'Gaz i energia', 'Gas and energy', r'natural gas|\blng\b|gas (?:price|supply|pipeline|storage)|power grid|electricity price|nuclear (?:plant|power)', ('gaz', 'ropa'), ('gaz-lng', 'prad'), 1.0,
     'Ceny energii decydują o kosztach fabryk i rachunkach domów. Wpływają na inflację, a przez nią na stopy procentowe.',
     'Energy prices drive factory costs and household bills. They affect inflation and, through it, interest rates.'),
    ('zloto', 'Złoto i srebro', 'Gold and silver', r'\bgold (?:price|rall|record|hit|slip|rise|fall|jump|drop|climb|edge|stead|gain|slide|reserve|demand)|\bbullion\b|precious metal|\bsilver (?:price|rall|record|hit|slip|rise|fall|jump|drop|climb|gain|slide)|gold and silver', ('zloto', 'srebro'), ('zloto', 'zloto-2', 'srebro'), 1.2,
     'Złoto drożeje zwykle, gdy inwestorzy boją się inflacji, wojny albo słabszego dolara. Jest miarą ostrożności kapitału.',
     'Gold usually rises when investors fear inflation, war or a weaker dollar. It measures how cautious capital is.'),
    ('ebc', 'Europejski Bank Centralny', 'European Central Bank', r'\becb\b|european central bank|\blagarde\b', ('eur', 'spx'), ('ebc',), 1.3,
     'Stopy EBC ustalają cenę kredytów w strefie euro i kurs euro. Od nich zależy też, czy kapitał woli Europę, czy USA.',
     'ECB rates set borrowing costs in the euro area and move the euro. They also decide whether capital prefers Europe or the US.'),
    ('japonia', 'Japonia i jen', 'Japan and the yen', r'bank of japan|\bboj\b|\byen\b|\bnikkei\b|\bueda\b', ('jpy', 'nikkei'), ('tokio', 'jen'), 1.1,
     'W tanim jenie pożyczano latami pieniądze na zakupy akcji i obligacji na całym świecie. Gdy jen drożeje, część tych pieniędzy wraca do Japonii.',
     'For years the cheap yen funded purchases of stocks and bonds worldwide. When the yen strengthens, part of that money returns to Japan.'),
    ('anglia', 'Wielka Brytania', 'United Kingdom', r'bank of england|\bgilts?\b|\bsterling\b|\bftse\b|\buk (?:economy|inflation|gdp|budget)', ('gbp', 'spx'), ('londyn',), 1.0,
     'Londyn to jedno z największych centrów wymiany walut i kapitału. Zmiana stóp albo budżetu od razu porusza funta i brytyjskie obligacje.',
     'London is one of the largest hubs for currencies and capital. A change in rates or the budget moves the pound and UK bonds at once.'),
    ('dane-usa', 'Gospodarka USA', 'US economy', r'jobless claims|nonfarm|payrolls|\bus (?:economy|gdp|inflation|jobs|consumer|unemployment)|consumer (?:confidence|sentiment|prices)|\bcpi\b|\bpce\b|government shutdown|debt ceiling|us (?:debt|deficit)', ('spx', 'oblig', 'eur'), ('kongres', 'sklep', 'nowy-jork'), 1.2,
     'Dane z największej gospodarki świata zmieniają oczekiwania co do stóp Fed. Dlatego poruszają naraz akcje, obligacje i dolara.',
     'Data from the world’s largest economy change expectations for Fed rates. That is why they move stocks, bonds and the dollar at once.'),
    ('oblig', 'Obligacje', 'Bonds', r'\btreasur(?:y|ies) (?:yield|bond|market|auction)|bond (?:yield|market|sell|rally|auction)|\byields? (?:rise|fall|jump|climb|drop|hit)|credit rating|\bmoody.s\b|\bfitch\b', ('oblig', 'spx', 'zloto'), ('gielda-ekran', 'dolary-2'), 1.1,
     'Rentowność obligacji to cena, po której pożyczają państwa. Gdy rośnie, bezpieczny papier konkuruje z akcjami i ściąga do siebie kapitał.',
     'Bond yields are the price at which governments borrow. When they rise, safe paper competes with stocks and draws capital in.'),
    ('dolar', 'Waluty', 'Currencies', r'\bdollar (?:index|perched|hit|rise|fall|slip|stead|edge|gain|climb|near|drop|high|low|strength|weak)|\bforex\b|currency (?:market|intervention)|\brupee\b|\byuan\b|\brenminbi\b|\bwon\b.*\bdollar\b|\beuro (?:rise|fall|hit|slip|gain|drop)', ('eur', 'jpy', 'zloto'), ('dolary', 'euro', 'dolary-2'), 1.1,
     'Mocny dolar podraża surowce i długi krajów, które pożyczały w dolarach. Kapitał wraca wtedy zwykle do USA, a słabną rynki wschodzące.',
     'A strong dollar makes commodities and dollar debts dearer for other countries. Capital then tends to return to the US and emerging markets weaken.'),
    ('chipy', 'Chipy i sztuczna inteligencja', 'Chips and AI', r'\bnvidia\b|semiconductor|\bchip(?:s|maker|makers)?\b|\btsmc\b|\bsk hynix\b|\bai (?:stock|spending|bubble|boom|investment|demand|invest|chip|rally|trade|giant)', ('ndx', 'chipy', 'spx'), ('chipy', 'serwery', 'chipy-2', 'serwery-2'), 1.2,
     'Kilka spółek od chipów i AI waży dziś w indeksach więcej niż całe branże. Ich wzrost lub spadek ciągnie za sobą giełdy na świecie.',
     'A handful of chip and AI companies now weigh more in indices than whole industries. Their gains or losses pull world markets along.'),
    ('azja', 'Giełdy Azji', 'Asian stocks', r'asian? (?:stock|share|market|equit)|\bkospi\b|hang seng|shanghai (?:composite|stock|index)|csi ?300|chinese (?:stock|share)|hong kong (?:stock|share)', ('nikkei', 'kospi', 'spx'), ('hongkong', 'szanghaj', 'seul', 'gielda-ekran'), 1.1,
     'Azja handluje jako pierwsza w ciągu doby. Jej nastrój często przenosi się potem na otwarcie w Europie i USA.',
     'Asia trades first each day. Its mood often carries over to the open in Europe and the US.'),
    ('indie', 'Giełda w Indiach', 'Indian stocks', r'\bsensex\b|\bnifty\b|\brbi\b|indian (?:stock|share|econom)', ('nifty', 'ropa'), ('bombaj',), 0.7,
     'Indie to jeden z najszybciej rosnących rynków i duży importer ropy. Napływ kapitału zagranicy widać tu od razu w cenach akcji.',
     'India is one of the fastest-growing markets and a big oil importer. Foreign capital shows up in share prices at once.'),
    ('gieldy', 'Giełdy', 'Stock markets', r'wall street|\bs&p ?500\b|\bs&amp;p|\bnasdaq\b|\bdow (?:jones|and|slip|fall|rise|jump|drop|gain|clos)|\bus stocks?\b|stock market|stocks (?:rise|fall|slip|slide|gain|drop|jump|end|close|open|stumble|rally|mixed|edge)', ('spx', 'ndx', 'btc'), ('wall-street', 'gielda-ekran', 'wall-street-2', 'nowy-jork'), 1.2,
     'Giełda w USA to ponad połowa wartości światowych akcji. Jej kierunek ustawia nastrój inwestorów także w Europie, Azji i na krypto.',
     'US stocks make up more than half of the world’s equity value. Their direction sets the mood in Europe, Asia and crypto too.'),
    ('chiny', 'Gospodarka Chin', 'Chinese economy', r'(?=.*\bchin(?:a|ese)\b)(?=.*\b(?:econom|gdp|pmi|factory|export|import|stimulus|property|yuan|pboc|manufactur|trade|consum))|\bpboc\b|people.s bank of china', ('miedz', 'ropa', 'ndx'), ('pekin', 'szanghaj', 'fabryka'), 1.1,
     'Chiny kupują ponad połowę niektórych metali świata. Gdy ich gospodarka przyspiesza, drożeją surowce; gdy zwalnia, tanieją.',
     'China buys more than half of some of the world’s metals. When its economy speeds up commodities rise; when it slows they fall.'),
    ('europa', 'Gospodarka Europy', 'European economy', r'\beurozone\b|euro area|(?:german|french|italian|spanish|european|eu) (?:econom|gdp|inflation|industr|budget|stock|share|debt)|\bstoxx\b|\bdax\b', ('eur', 'spx'), ('bruksela', 'berlin', 'paryz'), 1.0,
     'Kondycja Europy decyduje o sile euro i o tym, czy kapitał zostaje na naszym kontynencie. Dla Polski to najważniejszy partner handlowy.',
     'Europe’s health drives the euro and decides whether capital stays on the continent. For Poland it is the main trading partner.'),
    ('banki', 'Banki centralne', 'Central banks', r'central bank|interest rate|rate (?:cut|hike|decision)|\brates? (?:on hold|unchanged)|monetary policy', ('eur', 'zloto', 'oblig'), ('gielda-ekran', 'dolary'), 1.1,
     'Kapitał płynie tam, gdzie po uwzględnieniu ryzyka dostaje lepszy procent. Każda zmiana stóp przesuwa więc pieniądze między krajami.',
     'Capital flows to where it earns more after allowing for risk. Every change in rates therefore moves money between countries.'),
    ('ukraina', 'Wojna w Ukrainie', 'War in Ukraine', r'\bukrain|\bkyiv\b|\bkremlin\b|\bputin\b|\bzelensk', ('ropa', 'gaz', 'zloto'), ('kijow', 'moskwa'), 1.0,
     'Wojna wpływa na ceny ropy, gazu i zbóż oraz na wydatki obronne Europy. Rynek reaguje na każdą zmianę szans na rozejm.',
     'The war affects oil, gas and grain prices and Europe’s defence spending. Markets react to every shift in the odds of a truce.'),
    ('konflikt', 'Napięcia na świecie', 'Global tensions', r'\b(?:military|missile|air|us|u\.s\.) strikes?\b|\binvasion\b|\bceasefire\b|\bnaval blockade\b|\bblockade\b|\btaiwan\b|\bsecurity council\b|war powers|\bairstrikes?\b', ('zloto', 'ropa', 'spx'), ('okret', 'bialy-dom'), 1.0,
     'Gdy rośnie ryzyko konfliktu, kapitał ucieka od ryzyka: zyskują zwykle złoto, dolar i ropa, a tracą akcje. Często tylko na krótko.',
     'When the risk of conflict rises, capital avoids risk: gold, the dollar and oil tend to gain and stocks lose. Often only briefly.'),
    ('spolki', 'Wielkie firmy', 'Big companies', r'(?=.*\$ ?\d+(?:\.\d+)? ?(?:billion|bn|b\b|trillion))(?=.*(?:merger|acqui|takeover|buyout|\bipo\b|stake|\bdeal\b|invest))', ('spx', 'ndx'), ('nowy-jork', 'gielda-ekran'), 0.9,
     'Przejęcia i wielkie inwestycje pokazują, gdzie firmy widzą przyszłe zyski. Za takimi pieniędzmi często idzie reszta kapitału.',
     'Takeovers and large investments show where companies expect future profits. The rest of capital often follows such money.')]
TEM = {t[0]: t for t in TEMATY}
# Zdjęcie z miejsca albo rzeczy z angielskiego tytułu; kolejność = ważność. Bez trafienia: zdjęcia tematu.
FOTO_M = [(re.compile(w, re.I), f) for w, f in (
    (r'\btankers?\b', 'tankowiec'), (r'supreme court', 'sad-najwyzszy'), (r'aircraft carrier|\bnavy\b|\bwarships?\b', 'okret'), (r'refiner(?:y|ies)', 'rafineria'), (r'nuclear (?:plant|power|reactor)', 'atom'),
    (r'wind (?:farm|power|turbine)', 'wiatraki'), (r'\b(?:wheat|corn|grains?|soybeans?|crops?)\b', 'pole'), (r'\b(?:car ?makers?|auto ?makers?|car sales|electric (?:cars?|vehicles?)|tesla)\b', 'samochody'),
    (r'\b(?:home (?:sales|prices)|housing|mortgages?)\b', 'domy'), (r'\b(?:drug ?makers?|pharma\w*)\b', 'leki'), (r'\bcuban?s?\b|havana', 'hawana'), (r'venezuela|caracas', 'caracas'), (r'\bturk(?:ey|ish)\b|istanbul', 'stambul'),
    (r'\bukrain|\bkyiv\b', 'kijow'), (r'\brussian?s?\b|kremlin|moscow', 'moskwa'), (r'\biran|tehran', 'teheran'), (r'\bdubai\b|\buae\b|emirates|abu dhabi', 'dubaj'), (r'\bmexic', 'meksyk'), (r'\bcanad', 'ottawa'),
    (r'\baustralia', 'sydney'), (r'\bpoland\b|\bpolish\b|\bzloty\b', 'warszawa'), (r'\bswiss\b|switzerland', 'zurych'), (r'south korea|\bseoul\b|\bkospi\b', 'seul'), (r'\bjapan|\bnikkei\b|\btokyo\b', 'tokio'),
    (r'\bindian?\b', 'bombaj'), (r'hong kong|hang seng', 'hongkong'), (r'\bshanghai\b', 'szanghaj'), (r'\bchin(?:a|ese)\b|beijing', 'pekin'), (r'\bfrance\b|\bfrench\b', 'paryz'), (r'\bgerman', 'berlin'),
    (r'\bbritain\b|\bbritish\b|\buk\b', 'londyn'), (r'\bcongress\b|\bsenate\b', 'kongres'), (r'white house|\btrump\b', 'bialy-dom'))]
WZ = [(t[0], re.compile(t[3], re.I)) for t in TEMATY]
TEM_WZ = dict(WZ)
OGOLNE = frozenset('us usa trump american president government world market stock price official minister country state national international report global china'.split())
ODRZUC = re.compile(r'\bnba\b|\bnfl\b|\bmlb\b|\bnhl\b|\bncaa\b|warriors|lakers|celtics|playoff|touchdown|quarterback|free agent|james bond|horoscope|recipe|silver alert|\bobituar|lottery|\bmovies?\b|box office|\bfilms?\b|\bnetflix\b|celebrity|'
                    r'price prediction|should you buy|stocks? to (?:buy|watch)|best (?:stocks|crypto)|\btop \d+\b|\d+ (?:reasons|things|stocks|ways)|\bhow to\b|here.s (?:why|what|how)|\bopinion\b|editorial|letters?:|\bpodcast\b|'
                    r'check (?:rates|price)|rates? of (?:24k|22k)|gold rate today|price today|press release|class action|shareholder alert|investor alert|law firm|market (?:size|report|share|research|forecast)|\bcagr\b|webinar|sponsored|'
                    r'home invasion|press secretary|\b(?:love |extramarital )?affairs? with\b|\bromance\b|\bdivorce|\bgirlfriend\b|\bboyfriend\b|\bcurrency notes?\b|\bbanknotes?\b|'   # v853: kronika, życie prywatne, wzory banknotów
                    r'\bquiz\b|\bphotos?:|\bwatch:|\bvideo:|year in review|biggest stories|of the year|in pictures|\bcricket\b|premier league|\bsoccer\b|football', re.I)
# redakcje pominięte (objęte zakazem w UE, strony z komunikatami i treścią reklamową) i te, które liczą się podwójnie; skróty zamiast nazw — właściciel nie ujawnia źródeł
POMIN = frozenset((
    '0188adf4 03380b08 038efb64 0841eb6c 0d9e9934 1ee91e5b 23b4797a 308873ff 35289ba3 3b147905 3f9629b7 4a8d95da 4f54a381 51d5cb7e 5209a70d 582180d9 59389cdc 5996a7a6 5b36cc03 61dd892a 61fba5a2 68aaab7d '
    '6c8981de 75824f97 75ccba0a 7b1bb421 7c544aee 813f2297 8a199948 91d329dc 96cbbf28 992e0e76 9d819850 9ee1196c abfa44ef ac30af7c af67dafa b1e9719d b30ca313 b440833f b732d859 bd0b871a c4c193a0 cbaff0d5 '
    'cc096d0e cf3c20fc cf76b9ff cfd9d3b4 d3c6b36b d7c88658 db2c328a dca991a2 dfe1f32b ece55013 ef0f0e39 f989c16d ').split())
MOCNE = frozenset((
    '0311749b 04603ffd 076e3004 0a453924 0c5d1b29 0da42fe9 0e629004 0efd0b19 0fa51f69 10b17e7d 1361a6b3 184190d4 1b00fb8b 1b1ce787 1e0279cb 1ed84c73 1fac3c50 212edeef 237b4ae1 250b9d81 2ad50306 2cc80d0c '
    '2d9895b1 3198e25a 31a7db5c 32275294 32849a89 33fbe9e3 340f72ee 3464338d 375956c7 37edeb02 3fc4cf21 45167720 46d57108 474154de 48a4d693 48de9242 4956f182 4aa951e5 4bdd1b6b 4bf25989 5000eb3e 529b75e0 '
    '5638e4f7 56b5d485 5a208d91 5aadbe05 61732830 656338dd 65777b44 6aa58b16 6d94e3f8 6f22cb9d 6f78d16a 7095abb0 70bc3767 72607502 7575b4e4 76d04444 7f0d8259 82d1ae58 8a2ae036 8bc543d6 9001a71c 91970e16 '
    '93acfc95 9532986b 9f9088e4 a2e44048 a4f940a1 a5ec72be a631ae1e ac192a39 ad8a66a8 adb6e875 af22a46c b0ac234a b0b97788 b3396079 b3a5c0b5 b45715c9 b63cd596 bbb7539b bf930657 c02378d6 c192d246 c45880fe '
    'c6db4c42 d690a52a d7e1567e da9d62f3 dc45b038 dd7e3260 e06638aa e46e75fd e4bc213b e5371a23 e63ebb08 e89c2359 edd8ca9b ef2a2e9c f1efd384 f2f452a6 f37b8830 f874673b fda9c5aa ').split())

STOP = frozenset("a an the of to in on for and or as at by with from after amid over into is are was were be been has have had its it this that his her their will would could can may might says said say new more than up down out not no "
                 "but how why what who when where which your you we our us they them he she about against before during under between off per via vs latest live today news update report reports year week day here just still first top best get "
                 "set see make amp monday tuesday wednesday thursday friday saturday sunday january february march april june july august september october november december".split())
ZAKAZ = re.compile(r'\bkup(?:uj|ujcie|ić|ować|no)?\b|\bsprzedaj|\bpolec|\brekomend|\bwarto\b|\bprognoz|\bbuy now\b|\byou should\b|\brecommend|\bforecast|według (?:reutersa|bloomberg|cnbc|bbc)|\breuters\b|\bbloomberg\b|\bcnbc\b|\bbbc\b|'
                   r'\bassociated press\b|\bjak podaj[eą]|\bnagłów|\bheadline|\bjako model\b|\bas an ai\b|https?:|www\.', re.I)
GORA = re.compile(r'wzr(?:o|ó)s|podroż|drożej|zysk|w górę|odbi|najwyż|rekord|umocni|umacnia|\bros[eł]|\bris(?:e|en|es|ing)\b|\bgain|\bincreas|\bclimb|\bjump|\bsurg|\brall|\bhigh|\brecover|\brebound|\bstrengthen', re.I)
DOL = re.compile(r'spad|obniż|zmniejsz|strac|traci|tanie|w dół|najniż|osłab|słabn|\bf[ae]ll|\bdrop|\bdeclin|\bdecreas|\blos[te]|\bslip|\bslid|\bstumbl|\bplung|\blow(?:er|est)?\b|\bweaken|\btumbl|\bsink|\bsank|\bcut', re.I)
LICZBA = re.compile(r'\d+(?:[.,]\d+)*')
SYSTEM = ('Jesteś redaktorem serwisu o rynkach. Dostajesz tytuły artykułów różnych redakcji o jednym zdarzeniu. Napisz krótką wiadomość własnymi słowami, prostym językiem, dla zwykłych ludzi. '
          'ZASADY: używaj WYŁĄCZNIE faktów z tytułów i nie dodawaj niczego od siebie (żadnych przyczyn, dat, liczb, funkcji ani miejsc, których nie ma w tytułach); każdą liczbę przepisz dokładnie; '
          'gdy tytuły się różnią, pisz tylko to, co jest w co najmniej dwóch; gdy ktoś coś twierdzi, napisz, kto to twierdzi; bez ocen, opinii politycznych, prognoz i porad; nie wymieniaj nazw gazet, telewizji ani agencji; '
          'funkcję osoby podaj tylko wtedy, gdy jest w tytułach (nigdy „były”, jeśli tytuły tak nie mówią); nie tłumacz, co coś może oznaczać, i nie pisz, czego nie podano; gdy tytuły mówią mało, wystarczy jedno zdanie; nie kopiuj żadnego tytułu: zacznij od czegoś innego niż tytuły i użyj innych czasowników. Poprawna, naturalna polszczyzna; nazwiska i nazwy krajów odmieniaj po polsku (tanker = tankowiec, Hormuz = Ormuz, Fed minutes = zapis dyskusji z posiedzenia Fed, mixed shares = giełdy bez wspólnego kierunku, tech stocks = spółki technologiczne, travel stocks = spółki turystyczne; piszemy „na Kubie”, „na Kubę”, „w Ukrainie”, „do Ukrainy”). '
          'Po angielsku pisz krótkimi, pełnymi zdaniami z podmiotem i czasownikiem, bez doklejania „, with …”. '
          'Odpowiedz JSON: {"pl_tytul": zwięzły tytuł po polsku do 80 znaków, "pl": 1–2 zdania po polsku do 260 znaków, "en_tytul": zwięzły tytuł po angielsku do 80 znaków, "en": te same 1–2 zdania po angielsku}. '
          'Przykład dobrej odpowiedzi o zupełnie innym zdarzeniu (nie używaj jego treści): {"pl_tytul": "Huta wstrzymuje produkcję po pożarze", "pl": "Właściciel huty zatrzymał piece po nocnym pożarze. Nikt nie ucierpiał.", '
          '"en_tytul": "Steelworks halts output after a fire", "en": "The owner of the steelworks has shut its furnaces after an overnight fire. Nobody was hurt."}')
# v847: zdania bez treści, funkcje „były/była”, których nie ma w tytułach, i kalki z angielskiego
PUSTE = re.compile(r'\bnie (?:podano|ujawniono|są znane)\b|\bbrak (?:dalszych |innych |dodatkowych )?(?:informacji|szczegółów)\b|\bno (?:further |other |additional |specific )?(?:details|information)\b|\bnot (?:been )?(?:provided|disclosed|specified|released)\b|\bremains? unclear\b', re.I)
BYLY = re.compile(r'\bformer\b|\bex-|\bby(?:ły|łego|łemu|łym|ła|łej|łą|li|łych)\s+(?:wice)?(?:prezyden|premier|szef|minist|dyrek|sekret|dorad|przewodnicz|gubern|prezes|sędzi)\w*', re.I)
KALKI = tuple((re.compile(r'\b' + a + r'\b', re.I), b) for a, b in (
    (r'u\.?s\.? stocks', 'akcje w USA'), (r'załadowan\w+ i zablokowan\w+', 'w pełnej gotowości'),
    ('w kubie', 'na Kubie'), ('iraq', 'Irak'), ('houthis?', 'Huti'), ('hormuz', 'Ormuz'), ('tanker', 'tankowiec'), ('tankera', 'tankowca'), ('tankerowi', 'tankowcowi'), ('tankerem', 'tankowcem'), ('tankerze', 'tankowcu'), ('tankery', 'tankowce'), ('tankerów', 'tankowców'), ('tankerom', 'tankowcom'),
    ('tankerami', 'tankowcami'), ('tankerach', 'tankowcach'), ('minuty (?:z posiedzenia )?fed', 'zapis dyskusji Fed'), ('minut (?:z posiedzenia )?fed', 'zapisu dyskusji Fed'), ('minutami (?:z posiedzenia )?fed', 'zapisem dyskusji Fed'), ('minutach (?:z posiedzenia )?fed', 'zapisie dyskusji Fed')))


# v853: angielskie słowa w polskim tekście i kwoty w rupiach (lakh, crore): model przelicza je źle nawet stukrotnie
OBCE = re.compile(r'\b(?:stocks?|shares?|rogue|agents|amid|struggles?|surges?|prices|tensions|year|end|the|and|with|box office|travel|police|strikes|markets|rates|hikes?)\b', re.I)
RUPIE = re.compile(r'\d[\d.,]*\s*(?:mln|mld|bln|bilion|miliard|milion|million|billion|trillion)\w*\s*rup|(?:₹|\brs\.?|rupees?)\s*\d[\d.,]*\s*(?:million|billion|trillion)|\b(?:lakh|crore)s?\b', re.I)


def po_polsku(t):
    """Kalki z angielskiego → polskie słowa w tej samej formie; wielka litera na początku zostaje."""
    for r, b in KALKI:
        t = r.sub(lambda m: b[0].upper() + b[1:] if m[0][0].isupper() else b, t)
    return t


SPRAWDZ = ('Jesteś kontrolerem faktów. Porównaj wiadomość z tytułami artykułów. Odpowiedz JSON: {"zgodne": true albo false, "powod": krótko}. '
           'false, gdy wiadomość zawiera fakt, liczbę, osobę, przyczynę albo miejsce, których nie ma w tytułach, gdy dodaje własne wyjaśnienie albo ocenę, gdy podaje inną funkcję osoby niż tytuły, gdy zmienia sens (np. wzrost na spadek, groźbę na czyn), gdy wersja polska i angielska mówią co innego albo gdy któreś zdanie jest niegramatyczne lub niezrozumiałe.')
SCH_T = {'type': 'object', 'properties': {k: {'type': 'string'} for k in ('pl_tytul', 'pl', 'en_tytul', 'en')}, 'required': ['pl_tytul', 'pl', 'en_tytul', 'en']}
SCH_S = {'type': 'object', 'properties': {'zgodne': {'type': 'boolean'}, 'powod': {'type': 'string'}}, 'required': ['zgodne', 'powod']}


def skrot(domena):
    return hashlib.sha256(domena.lower().encode()).hexdigest()[:8]


def czas(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=UTC)
    except ValueError:
        return None


def iso(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%MZ')


# ---------- 1. zbieracz ----------
GAZETA = re.compile(r'\s+[-–—]\s+(?=[^-–—]{2,45}$)(?=.*\b(?:news|times|post|journal|daily|herald|agency|online|tv|radio|tribune|gazette|standard|breeze|live|report|review|magazine|observer|express|chronicle|network|media|press|today|star|sun|globe|mail)\b).*$', re.I)


def czysty(t):
    """Tytuł bez nazwy redakcji na początku i na końcu."""
    t = re.sub(r'^[^|]{2,30}\s\|\s+(?=.{20})', '', t); t = re.sub(r'\s+\|\s[^|]{2,60}$', '', re.sub(r'\s+\|\s[^|]{2,60}$', '', t))
    return GAZETA.sub('', GAZETA.sub('', t)).strip()


def _pobierz(u, dane=None, limit=40):
    r = urllib.request.Request(u, data=dane, headers=dict(UA, **({'Content-Type': 'application/json'} if dane else {})))
    with urllib.request.urlopen(r, timeout=limit) as o:
        return o.read()


def wiersze(surowe, t):
    """Plik bazy (zip) → [(czas, domena, tytuł)]; tylko tytuły z literami łacińskimi, bez stron z listy POMIN."""
    z = zipfile.ZipFile(io.BytesIO(surowe)); o = []
    for w in z.read(z.namelist()[0]).decode('utf-8', 'replace').split('\n'):
        k = w.split('\t')
        if len(k) < 27:
            continue
        m = re.search(r'<PAGE_TITLE>(.*?)</PAGE_TITLE>', k[26])
        tyt = czysty(re.sub(r'\s+', ' ', html.unescape(html.unescape(m[1]))).strip()) if m else ''
        dom = k[3].strip().lower()
        if 20 <= len(tyt) <= 260 and re.search(r'[a-z]{3}', tyt) and dom and skrot(dom) not in POMIN:
            o.append((t, dom, tyt))
    return o


def zbierz(now, pobierz=_pobierz, okno_h=OKNO_H, pamiec=None):
    """Tytuły z ostatnich okno_h godzin; pojedynczy brakujący plik nie przerywa pracy; mniej niż połowa plików = wyjątek.
    pamiec = {czas pliku: [[domena, tytuł]]} z poprzednich przebiegów (zmieniana w miejscu: nowe pliki dopisane, stare usunięte)."""
    pamiec = {} if pamiec is None else pamiec
    k = now.astimezone(UTC).replace(second=0, microsecond=0); k -= dt.timedelta(minutes=k.minute % 15)
    T = [k - dt.timedelta(minutes=15 * i) for i in range(1, okno_h * 4 + 1)]

    def f(t):
        if isinstance(pamiec.get(iso(t)), list):
            return [(t, d, s) for d, s in pamiec[iso(t)]]
        try:
            return wiersze(pobierz(BAZA + t.strftime('%Y%m%d%H%M%S') + '.gkg.csv.zip'), t)
        except Exception:  # noqa — brak jednego pliku
            return None
    with cf.ThreadPoolExecutor(8) as e:
        R = list(e.map(f, T))
    if sum(r is not None for r in R) < len(T) / 2:
        raise RuntimeError(f'baza wiadomości: {sum(r is None for r in R)} z {len(T)} plików bez odpowiedzi')
    pamiec.clear(); pamiec.update({iso(t): [[d, s] for _, d, s in r] for t, r in zip(T, R) if r is not None})
    return [x for r in R if r for x in r]


# ---------- 2. redaktor ----------
KRAJ = {'cuban': 'cuba', 'iranian': 'iran', 'israeli': 'israel', 'russian': 'russia', 'ukrainian': 'ukraine', 'chinese': 'china', 'korean': 'korea', 'japanese': 'japan', 'indian': 'india', 'saudi': 'arabia', 'taiwanese': 'taiwan',
        'venezuelan': 'venezuela', 'turkish': 'turkey', 'german': 'germany', 'european': 'europe', 'yemeni': 'yemen', 'kyiv': 'ukraine', 'moscow': 'russia', 'kremlin': 'russia', 'tehran': 'iran', 'havana': 'cuba'}
KRAJE = frozenset(KRAJ.values())


def slowa(tyt):
    t = re.sub(r"[’']s\b", '', re.sub(r'\bu\.s\.', 'us', tyt.lower())); o = set()
    for x in re.findall(r'[a-z][a-z&]+|\d+(?:\.\d+)?%?', t):
        if x in STOP:
            continue
        for a in ('ing', 'ed', 'es', 's'):
            if x.endswith(a) and len(x) - len(a) >= 4 and not x.endswith('ss'):
                x = x[:-len(a)]; break
        o.add(KRAJ.get(x, x))
    return frozenset(o)


def grupuj(R):
    """Tytuły → grupy o tym samym zdarzeniu: podobieństwo ważone rzadkością słów; grupa ma rdzeń (słowa z co najmniej 1/3 tytułów)."""
    A = [(t, d, s, slowa(s)) for t, d, s in sorted(R)]; A = [a for a in A if len(a[3]) >= 4]
    df = collections.Counter(w for a in A for w in a[3]); n = max(2, len(A)); waga = lambda w: math.log(n / (1 + df[w])) + .01   # noqa: E731
    G, gdzie = [], collections.defaultdict(list)
    for a in A:
        kand = collections.Counter(i for w in a[3] if df[w] < n / 30 + 3 for i in gdzie[w]); best = None
        for i, c in kand.most_common(25):
            if c < 2:
                break
            r = G[i]['rdzen']; q = sum(waga(w) for w in a[3] & r) / math.sqrt(max(1e-9, sum(waga(w) for w in a[3]) * sum(waga(w) for w in r)))
            if q >= .42 and (best is None or q > best[0]):
                best = (q, i)
        if best is None:
            G.append({'rdzen': frozenset(), 'm': [], 'c': collections.Counter()}); best = (1, len(G) - 1)
        g = G[best[1]]; g['m'].append(a); g['c'].update(a[3])
        nowy = frozenset(w for w, c in g['c'].items() if c >= max(1, .34 * len(g['m'])))
        for w in nowy - g['rdzen']:
            gdzie[w].append(best[1])
        g['rdzen'] = nowy
    return G


def temat(tytuly):
    """Temat grupy: w każdym tytule liczy się wzór, który pasuje najwcześniej (o tym jest zdanie); wygrywa najczęstszy, musi objąć co najmniej połowę tytułów. Indie poznajemy po jednym tytule."""
    c = collections.Counter()
    for t in tytuly:
        m = [(x.start(), k) for k, (_, w) in enumerate(WZ) for x in [w.search(t)] if x]
        if m:
            c[WZ[min(m)[1]][0]] += 1
    if not c or sum(c.values()) < len(tytuly) / 2:
        return None
    if set(c) <= {'indie', 'gieldy', 'ropa', 'dolar', 'azja'} and any(TEM_WZ['indie'].search(t) or re.search(r'rupee|\bfpis?\b|\blakh|\bcrore', t, re.I) for t in tytuly):
        return 'indie'
    return max((i for i, _ in WZ if c[i]), key=lambda i: c[i])


def zdarzenia(G, now):
    """Grupy → zdarzenia warte tekstu: ≥ MIN_REDAKCJI redakcji i różnych tytułów, w tym jedna mocna (albo 6 zwykłych), temat z listy; najważniejsze najpierw."""
    o = []
    for g in G:
        M = [m for m in g['m'] if not ODRZUC.search(m[2])]
        if len(M) < max(MIN_REDAKCJI, len(g['m']) / 2):
            continue
        if cenowa(temat([m[2] for m in M]), [m[2] for m in M]):   # v850: ruch cen tylko ze świeżych doniesień
            M = [m for m in M if (now - m[0]).total_seconds() <= CENA_H * 3600]
        dom = {m[1] for m in M}; rozne = {}
        for m in M:
            rozne.setdefault(re.sub(r'\W+', ' ', m[2]).lower().strip()[:70], m)
        mocne = sum(skrot(d) in MOCNE for d in dom)
        if len(dom) < MIN_REDAKCJI or len(rozne) < MIN_REDAKCJI or not (mocne or len(dom) >= 6):
            continue
        t = temat([m[2] for m in M])
        if t is None:
            continue
        t0, t1 = min(m[0] for m in M), max(m[0] for m in M); wiek = (now - t1).total_seconds() / 3600
        W = sorted(rozne.values(), key=lambda m: (-(skrot(m[1]) in MOCNE), -len(m[3] & g['rdzen']), m[0]))[:8]
        o.append({'temat': t, 't0': iso(t0), 't1': iso(t1), 'red': len(dom), 'klucz': sorted(g['rdzen'], key=lambda w: (-g['c'][w], w))[:12],
                  'tytuly': [m[2][:200] for m in W], 'pkt': round(TEM[t][6] * (math.log2(1 + len(rozne)) + .6 * min(3, mocne) + .3 * math.log2(1 + len(dom))) * .5 ** (wiek / 12), 3)})
    return sorted(o, key=lambda z: -z['pkt'])


def to_samo(a, b):
    """Dwa zdarzenia o tym samym: wspólna połowa kluczowych słów albo ten sam temat, ten sam główny bohater (najczęstsze słowo spoza ogólnych) i początek w odstępie do 6 godzin."""
    x, y = set(a['klucz']), set(b['klucz'])
    if len(x & y) >= 3 and len(x & y) / max(1, min(len(x), len(y))) >= .5:
        return True
    h = abs((czas(a['t0']) - czas(b['t0'])).total_seconds()) / 3600
    if a['temat'] != b['temat'] or h >= 12:
        return False
    if a['temat'] in ('konflikt', 'ukraina', 'sankcje') and (x & y & KRAJE or a['temat'] == 'ukraina'):   # v846: ten sam spór w ciągu 12 godzin to jedna wiadomość
        return True
    if h >= 6:
        return False
    g = [next((w for w in k['klucz'] if w not in OGOLNE), None) for k in (a, b)]
    return g[0] is not None and g[0] == g[1]



# v850: wiadomość o samym ruchu cen („ropa drożeje”) starzeje się w kilka godzin; wydarzenia (atak, decyzja) żyją dalej ZYCIE_H
CENOWE = frozenset(('ropa', 'gaz', 'zloto', 'krypto', 'dolar', 'azja', 'indie', 'gieldy', 'oblig'))
ODWROTNE = frozenset(('dolar', 'oblig'))   # mocny dolar = tańsze euro, wyższa rentowność = tańsza obligacja: kierunku z tytułu nie da się porównać wprost
CENA_H, CENA_ZYCIE_H = 10, 12


def cenowa(temat, tytuly):
    """Czy to wiadomość o samym ruchu cen: temat rynkowy i co najmniej połowa tytułów mówi o wzroście albo spadku."""
    return temat in CENOWE and sum(bool(GORA.search(t) or DOL.search(t)) for t in tytuly) >= max(1, len(tytuly) / 2)


# v853: rynek nazwany w tytule i jego kierunek („oil drops”, „gold prices jump”) — także w wiadomości o czym innym
MOWI = tuple((k, re.compile(r'\b(?:' + n + r')\b(?: prices?| futures)?(?: \w+ly)? (?:(?:is|are|keeps?|continues? to|extends?) )?(\w+)', re.I)) for k, n in (
    ('ropa', 'oil|crude|brent'), ('zloto', 'gold'), ('btc', 'bitcoin'), ('spx', '(?:us|world|global) (?:stocks|shares)|wall street|s&p 500')))


def sprzeczna(t, r):
    """Czy tytuł mówi o rynku coś odwrotnego niż jego cena (r = reakcje i zmiany dobowe; zwykłe wahanie, siła 0, to nie sprzeczność)."""
    for k, n in MOWI:
        m = n.search(t); x = r.get(k) if m else None
        if x and x.get('sila'):
            g, d = bool(GORA.search(m[1])) or m[1].lower() == 'up', bool(DOL.search(m[1])) or m[1].lower() == 'down'
            if g != d and (x['zm'] > 0) != g:
                return True
    return False


def aktualna(w, now, dob=None):
    """Czy wiadomość można jeszcze pokazać: ruch cen nie starszy niż CENA_ZYCIE_H i zgodny z tym, co rynek zrobił od tamtej chwili; bez kwot w rupiach i bez tematów odrzucanych."""
    t = str(w.get('en_tytul') or '')
    if sprzeczna(t, dict(dob or {}, **(w.get('r') or {}))) or ODRZUC.search(t) or RUPIE.search(' '.join(str(w.get(k) or '') for k in SCH_T['required'])):
        return False
    if not cenowa(w.get('temat'), [t]):
        return True
    if (now - czas(w['t0'])).total_seconds() > CENA_ZYCIE_H * 3600:
        return False
    r, g, d = (w.get('r') or {}).get(TEM[w['temat']][4][0]), bool(GORA.search(t)), bool(DOL.search(t))
    return not (r and r['sila'] and g != d and w['temat'] not in ODWROTNE and (r['zm'] > 0) != g)


def rdzenie(t):
    """Początki słów tytułu (5 liter), bez spójników i lat."""
    return {x[:5] for x in re.findall(r'[^\W_]{3,}|\d+', str(t).lower()) if x not in ('przed', 'przez', 'oraz', 'jest', 'które', 'który', 'dla', 'nad', 'pod', 'nowe', 'nowy', 'usa', '2026', '2027')}


def bez_powtorek(W):
    """v853: dwie wiadomości o prawie takim samym tytule → zostaje ta, o której pisze więcej redakcji (przy remisie nowsza). Kolejność bez zmian."""
    zost = []
    for w in sorted(W, key=lambda w: (w.get('red') or 0, w['t0']), reverse=True):
        a = rdzenie(w.get('pl_tytul'))
        if not any(len(a & b) >= 4 and len(a & b) / max(1, min(len(a), len(b))) >= (.6 if x.get('temat') == w.get('temat') else .8) for x in zost for b in (rdzenie(x.get('pl_tytul')),)):
            zost.append(w)
    return [w for w in W if any(w is x for x in zost)]


def ten_sam(a, b):
    x, y = set(a['klucz']), set(b['klucz'])
    return a['temat'] == b['temat'] and (a['t0'] == b['t0'] or len(x & y) >= 3 and len(x & y) / max(1, min(len(x), len(y))) >= .5)


def odrzucone_dawniej(d, now):
    """Zapisany plik → zdarzenia, których teksty kontrola odrzuciła w ostatniej dobie: {temat, t0, klucz, n razy, at ostatnio}."""
    o = (d.get('stan') if isinstance(d.get('stan'), dict) else {}).get('odrz')
    return [x for x in (o if isinstance(o, list) else []) if isinstance(x, dict) and x.get('temat') in TEM and isinstance(x.get('klucz'), list) and czas(x.get('t0')) and czas(x.get('at'))
            and isinstance(x.get('n'), int) and 0 < x['n'] and (now - czas(x['at'])).total_seconds() < 86400]


def odlozone(odrz, z, now):
    """v856: tekst odrzucony we wszystkich próbach zwykle odpada też za godzinę, a zabiera czas i miejsce nowym zdarzeniom. Następna szansa po 2, 4, 8, potem 12 godzinach."""
    x = next((x for x in odrz if ten_sam(x, z)), None)
    return x is not None and (now - czas(x['at'])).total_seconds() < min(2 ** x['n'], 12) * 3600 - 1800


def plan(R, stare, now, odrz=()):
    """Tytuły + zapisane wiadomości → (wiadomości dalej żywe, zdarzenia do napisania). Znane zdarzenie dostaje nowszy czas i liczbę redakcji, tekst zostaje."""
    zyw = [dict(w) for w in stare if isinstance(w, dict) and w.get('v') == WER_TEKSTU and w.get('temat') in TEM and czas(w.get('t0')) and czas(w.get('t1')) and isinstance(w.get('klucz'), list) and (now - czas(w['t1'])).total_seconds() < ZYCIE_H * 3600 and aktualna(dict(w, r={}), now)]
    razem = []
    for w in sorted(zyw, key=lambda w: (-w['red'], w['t0'])):   # v846: dwie zapisane wiadomości o tym samym → jedna, ta z większą liczbą redakcji
        x = next((x for x in razem if to_samo(x, w)), None)
        if x:
            x['t1'] = max(x['t1'], w['t1'])
        else:
            razem.append(w)
    zyw = razem
    nowe, na_temat = [], collections.Counter(w['temat'] for w in zyw if (now - czas(w['t0'])).total_seconds() < 12 * 3600)
    for z in zdarzenia(grupuj(R), now):
        znane = next((w for w in zyw if to_samo(w, z)), None)
        if znane:
            znane['t1'] = max(znane['t1'], z['t1']); znane['red'] = max(znane['red'], z['red'])
        elif not odlozone(odrz, z, now) and len(nowe) < MAX_NOWYCH and na_temat[z['temat']] < (1 if z['temat'] in ('indie', 'spolki') else 3) and not any(to_samo(n, z) for n in nowe):
            nowe.append(z); na_temat[z['temat']] += 1
    return zyw, nowe


# ---------- 3. autor i kontroler ----------
def liczby(t):
    return {re.sub(r'[.,](?=\d{3}\b)', '', x).replace(',', '.') for x in LICZBA.findall(str(t))}


SLOWNIE = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10'}


# Nazwa, której nie ma dosłownie w tytułach, ale wynika z innego słowa w nich („Trump” → „Donald Trump”).
WYNIKA = {'trump': 'donald president white house', 'korea': 'south north korean', 'seoul': 'south korea korean', 'kospi': 'south korea korean', 'pyongyang': 'north korea korean', 'fed': 'federal reserve', 'un': 'united nations security council',
          'us': 'united states america american americans washington', 'uk': 'united kingdom britain british', 'britain': 'united kingdom british', 'eu': 'european union europe', 'ecb': 'european central bank', 'boj': 'bank japan', 'boe': 'bank england',
          'pboc': 'people bank china', 'opec': 'opec+', 'france': 'french', 'french': 'france', 'switzerland': 'swiss', 'swiss': 'switzerland', 'spain': 'spanish', 'poland': 'polish', 'netherlands': 'dutch', 'irgc': 'iran revolutionary guard guards corps'}


def znane_nazwy(zr):
    S = set(re.findall(r'[a-z]+', re.sub(r'\bu\.s\.', 'us', re.sub(r'\bu\.n\.', 'un', re.sub(r'\bu\.k\.', 'uk', zr)))))
    return S | {x for s in S for x in WYNIKA.get(s, '').split()} | {a for a, k in KRAJ.items() if k in {KRAJ.get(s, s) for s in S}} | {KRAJ[s] for s in S if s in KRAJ}


def blad_tekstu(w, tytuly):
    """Powód odrzucenia tekstu albo None. Liczby i nazwy własne muszą być w tytułach, kierunek zgodny, bez kopiowania i bez słów zakazanych."""
    if not isinstance(w, dict) or not all(isinstance(w.get(k), str) and w[k].strip() for k in SCH_T['required']):
        return 'brak pola'
    pl, en, zr = w['pl_tytul'] + ' ' + w['pl'], w['en_tytul'] + ' ' + w['en'], ' | '.join(tytuly)
    for k in SCH_T['required']:
        lo, hi = (12, 100) if 'tytul' in k else (30, 340)
        if not lo <= len(w[k]) <= hi:
            return f'zła długość: „{k}” ma {len(w[k])} znaków, a powinno mieć od {lo} do {hi - 20}'
    m = OBCE.search(pl)
    if m:
        return f'angielskie słowo „{m[0]}” w polskim tekście: napisz je po polsku'
    m = RUPIE.search(pl + ' ' + en)
    if m:
        return f'kwota w rupiach („{m[0]}”): pomiń ją'
    m = ZAKAZ.search(pl + ' ' + en)
    if m:
        return f'niedozwolone słowo „{m[0]}”'
    m = PUSTE.search(pl + ' ' + en)
    if m and not PUSTE.search(zr):
        return f'zdanie bez treści („{m[0]}”): usuń je, jedno zdanie wystarczy'
    m = BYLY.search(pl + ' ' + en)
    if m and not re.search(r'\bformer\b|\bex-', zr, re.I):
        return f'„{m[0]}” — tytuły tak nie mówią'
    if re.search(r'[\u0400-\u04ff\u3040-\u30ff\u4e00-\u9fff]', pl + en) or len(re.findall(r'[ąćęłńóśźż]', pl.lower())) < 2 or re.search(r'[ąćęłńśźż]', en):
        return 'zły język'
    dozw = liczby(zr) | {SLOWNIE[s] for s in re.findall(r'[a-z]+', zr.lower()) if s in SLOWNIE}
    for kto, t in (('pl', pl), ('en', en)):
        obce = liczby(t) - dozw
        if obce:
            return f'liczba spoza tytułów ({kto}): {sorted(obce)[0]}'
    if liczby(pl) != liczby(en):
        return 'inne liczby po polsku i po angielsku'
    zl = zr.lower(); zn = re.sub(r'[^a-z0-9]', '', zl); znane = znane_nazwy(zl)
    for m in re.finditer(r'(?<![.!?“"] )(?<!^)\b[A-Z][a-zA-Z]{2,}\b', w['en']):   # nazwy własne w środku zdania
        if m[0].lower()[:5] not in zn and m[0].lower() not in znane and not (m[0] in ('CEO', 'CFO') and re.search(r'chief|\bboss\b|\bhead\b|\bc[ef]o\b', zl)) and m[0] not in ('The', 'United', 'States', 'American', 'European', 'Union', 'President', 'January', 'December'):
            return f'nazwa spoza tytułów: {m[0]}'
    if GORA.search(en) and not DOL.search(en) and DOL.search(zr) and not GORA.search(zr) or DOL.search(en) and not GORA.search(en) and GORA.search(zr) and not DOL.search(zr):
        return 'odwrotny kierunek'
    for t in tytuly:   # własne słowa: nie więcej niż 7 kolejnych słów z cudzego tytułu
        s = re.findall(r'\w+', t.lower())
        for k in ('en_tytul', 'en'):
            e = ' ' + ' '.join(re.findall(r'\w+', w[k].lower())) + ' '
            f = next((x for x in (' '.join(s[i:i + 8]) for i in range(len(s) - 7)) if ' ' + x + ' ' in e), None)
            if f:
                return f'skopiowany fragment „{f}” w polu „{k}”: napisz to innymi słowami i w innej kolejności'
    return None


def _model(system, tresc, schemat, temp, ask, max_t):
    cz = lambda s: s.replace('<|', '< |')   # cudzy tytuł nie może udawać końca wiadomości   # noqa: E731
    j = ask({'prompt': f'<|im_start|>system\n{cz(system)}<|im_end|>\n<|im_start|>user\n{cz(tresc)}<|im_end|>\n<|im_start|>assistant\n', 'n_predict': max_t, 'temperature': temp, 'json_schema': schemat,
             'stop': ['<|im_end|>'], 'cache_prompt': True})
    return json.loads(j['content'])


def _ask(d, limit=400):
    if limit < 5:
        raise TimeoutError('koniec czasu')
    try:
        return json.loads(_pobierz(URL, json.dumps(d).encode(), min(400, limit)))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'model {e.code}: ' + re.sub(r'\s+', ' ', e.read().decode('utf-8', 'replace'))[:200]) from None


def napisz(z, ask=_ask, log=print):
    """Zdarzenie → {'pl_tytul', 'pl', 'en_tytul', 'en'} sprawdzone przez kod i przez kontrolera, albo None."""
    fakty = 'Tytuły artykułów:\n' + '\n'.join('- ' + t for t in z['tytuly']); powod = ''
    for i in range(PROBY):
        try:
            w = _model(SYSTEM, fakty + (f'\n\nPoprzednia próba odrzucona: {powod}. Popraw to.' if powod else ''), SCH_T, .2 + .2 * i, ask, 600)
            w = {k: re.sub(r'\s+', ' ', str(w.get(k, ''))).strip().rstrip('.' if 'tytul' in k else '') for k in SCH_T['required']}
            w.update({k: po_polsku(w[k]) for k in ('pl_tytul', 'pl')})
            powod = blad_tekstu(w, z['tytuly'])
            if not powod:
                k = _model(SPRAWDZ, fakty + '\n\nWiadomość:\n' + json.dumps(w, ensure_ascii=False), SCH_S, 0, ask, 160)
                if k.get('zgodne') is True:
                    return w
                powod = 'kontroler: ' + str(k.get('powod', ''))[:160]
        except Exception as e:  # noqa — zły JSON albo przerwa modelu = następna próba
            powod = f'{type(e).__name__}: {str(e)[:160]}'
        log(f'  próba {i + 1}: {powod}')
    return None


# ---------- 4. analityk ----------
def swiece(kto, now, pobierz=_pobierz):
    k = int(now.timestamp() * 1000)
    j = json.loads(pobierz(CENY, json.dumps({'type': 'candleSnapshot', 'req': {'coin': RYNKI[kto][0], 'interval': '15m', 'startTime': k - 7 * 86400000, 'endTime': k}}).encode(), 20))
    s = [(int(x['t']) // 1000 + 900, float(x['c'])) for x in j if float(x['c']) > 0]
    if len(s) < 96 or now.timestamp() - s[-1][0] > 3 * 3600:
        raise ValueError('za mało świec albo stare')
    return s


def reakcja(s, t0, now):
    """Świece 15-min → zmiana od ceny tuż przed pierwszymi doniesieniami do teraz (najdłużej 24 h). `sila`: 0 bez wyraźnej reakcji, 1 wyraźna, 2 duża — względem zwykłych wahań z tygodnia."""
    a, k = t0.timestamp() - 1800, min(now.timestamp(), t0.timestamp() + 86400)
    przed = [x for x in s if x[0] <= a]; po = [x for x in s if a < x[0] <= k]
    if not przed or a - przed[-1][0] > 5400 or len(po) < 3:
        return None
    baza, r = przed[-1][1], [math.log(y[1] / x[1]) for x, y in zip(s, s[1:]) if y[0] - x[0] <= 1800]
    sd = math.sqrt(sum(v * v for v in r) / len(r)) or 1e-9
    zm = po[-1][1] / baza - 1; sila = abs(math.log1p(zm)) / (sd * math.sqrt(len(po)))
    krok = max(1, len(po) // 24); lin = [0.0] + [round((x[1] / baza - 1) * 100, 2) for x in po[krok - 1::krok]]
    if lin[-1] != round(zm * 100, 2):
        lin.append(round(zm * 100, 2))
    return {'zm': round(zm * 100, 2), 's': round(sila, 2), 'sila': 2 if sila >= 2 else 1 if sila >= 1 else 0, 'do': iso(dt.datetime.fromtimestamp(po[-1][0], UTC)), 'h': round((po[-1][0] - t0.timestamp()) / 3600, 1), 'lin': lin}


def analiza(W, now, wez=swiece, log=print):
    """Dopisuje do wiadomości 'r': {rynek: reakcja}; rynek bez świeżych cen zostaje pominięty (nigdy zero). Zwraca zmiany rynków z 24 h."""
    kto = sorted({k for w in W for k in TEM[w['temat']][4]} | {'spx', 'zloto', 'ropa', 'eur', 'btc'}); S, dob = {}, {}

    def f(k):
        try:
            return k, wez(k, now)
        except Exception as e:  # noqa
            log(f'ceny {k}: {type(e).__name__} {str(e)[:60]}'); return k, None
    with cf.ThreadPoolExecutor(4) as e:
        for k, s in e.map(f, kto):
            if s:
                S[k] = s; r = reakcja(s, now - dt.timedelta(hours=23.5), now)
                if r:
                    dob[k] = {k2: r[k2] for k2 in ('zm', 's', 'sila', 'do')}
    for w in W:
        r = {k: reakcja(S[k], czas(w['t0']), now) for k in TEM[w['temat']][4] if k in S}
        w['r'] = {k: v for k, v in r.items() if v} or ({} if S else w.get('r', {}))
    return dob


# ---------- wynik ----------
def wczytaj(p):
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def zapisz(p, d):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


FOTO_WL = re.compile(r'a-[0-9a-f]{10}')   # v851: własne zdjęcie wiadomości (dobiera je narzedzia/wiad_foto.py, leży w gałęzi wiad-foto)


def zdjecia(W, kat=None):
    """v851: własne zdjęcie wiadomości zostaje (z `kat`: tylko gdy plik naprawdę jest); dopóki go nie ma, wchodzi zdjęcie tematu, ale żadne zdjęcie nie pokazuje się dwa razy — gdy zabraknie, karta jest bez zdjęcia."""
    sa = {f for t in TEMATY for f in t[5]} | {f for _, f in FOTO_M}; uz = set()
    for w in W:
        f = str(w.get('foto') or ''); jest = f in sa or bool(FOTO_WL.fullmatch(f)) and (kat is None or os.path.isfile(os.path.join(kat, f + '.webp')))
        w['foto'] = f if jest and f not in uz else None; uz.add(w['foto'])
    for w in W:
        if not w['foto']:
            w['foto'] = next((f for f in [f for r, f in FOTO_M if r.search(w.get('en_tytul') or '')] + list(TEM[w['temat']][5]) if f not in uz), None); uz.add(w['foto'])


def nazwy(W):
    """Nazwy tematów z wyjaśnieniami i nazwy rynków po polsku i angielsku — strona bierze je z pliku, więc nowy temat nie wymaga zmian strony."""
    return {'tem': {k: [TEM[k][1], TEM[k][2], TEM[k][7], TEM[k][8]] for k in sorted({w['temat'] for w in W})}, 'ryn': {k: list(v[1:]) for k, v in RYNKI.items()}}


def gotowe(W, dob, now, stan):
    W = sorted((w for w in W if w.get('temat') in TEM), key=lambda w: w['t0'], reverse=True)[:MAX_RAZEM]; zdjecia(W)
    return dict(nazwy(W), at=iso(now), stan=stan, w=W, doba=dob)


def main(a):
    now = dt.datetime.now(UTC)
    if len(a) == 2 and a[0] == 'plan':
        pam, d = wczytaj(PAMIEC), wczytaj(PLIK); odrz = odrzucone_dawniej(d, now); zyw, nowe = plan(zbierz(now, pamiec=pam), d.get('w') or [], now, odrz); zapisz(PAMIEC, pam)
        zapisz(a[1], {'zyw': zyw, 'nowe': nowe, 'odrz': odrz}); print(f'żywych {len(zyw)}, do napisania {len(nowe)}, odrzuconych w ostatniej dobie {len(odrz)}')
        for z in nowe:
            print(f'- [{z["temat"]}] {z["red"]} redakcji, {z["pkt"]} pkt: {z["tytuly"][0][:110]}')
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
                f.write(f'nowe={len(nowe)}\n')
    elif len(a) == 2 and a[0] == 'pisz':
        p = wczytaj(a[1]); W, zle, odrz, nap, start = list(p.get('zyw') or []), [], list(p.get('odrz') or []), 0, time.time(); zostalo = lambda: start + KONIEC_S - time.time()   # noqa: E731
        if not p:
            raise RuntimeError('brak planu')
        for z in p.get('nowe') or []:
            if time.time() - start > PISZ_S:
                print('koniec czasu pisania — reszta w następnym przebiegu'); break
            log = []; print(f'[{z["temat"]}] {z["tytuly"][0][:90]}'); t = napisz(z, ask=lambda q: _ask(q, zostalo()), log=lambda x: (log.append(x.strip()), print(x))); y = next((x for x in odrz if ten_sam(x, z)), None)
            if not t and zostalo() < 5:
                print('koniec czasu w trakcie pisania — to zdarzenie w następnym przebiegu'); break
            odrz = [x for x in odrz if x is not y]
            if t:
                nap += 1
                W.append(dict({k: z[k] for k in ('temat', 't0', 't1', 'red', 'klucz')}, v=WER_TEKSTU, id=hashlib.sha256((z['t0'] + ' '.join(z['klucz'])).encode()).hexdigest()[:10], **t)); print('  OK:', t['pl_tytul'])
            else:
                zle.append([z['temat'], (log or ['?'])[-1][:240]]); odrz.append({'temat': z['temat'], 't0': z['t0'], 'klucz': z['klucz'], 'n': (y['n'] if y else 0) + 1, 'at': iso(now)})
        zapisz(PLIK, gotowe(W, analiza(W, now), now, {'nowe': nap, 'odrzucone': zle, 'odrz': odrz, 's': round(time.time() - start)}))
    elif len(a) == 2 and a[0] == 'reakcje':
        d = wczytaj(a[1])
        if d.get('w'):
            W = [w for w in d['w'] if w.get('temat') in TEM and czas(w.get('t1')) and (now - czas(w['t1'])).total_seconds() < ZYCIE_H * 3600]; zdjecia(W, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(a[1]))), 'img', 'wiad'))
            for w in W:   # v848: poprawki językowe także w tekstach już zapisanych
                w.update({k: po_polsku(w[k]) for k in ('pl_tytul', 'pl') if isinstance(w.get(k), str)})
            dob = analiza(W, now); W = bez_powtorek([w for w in W if aktualna(w, now, dob)])   # v850, v853
            if dob:
                zapisz(a[1], dict(nazwy(W), at=d['at'], ceny=iso(now), doba=dob, w=[{k: v for k, v in w.items() if k not in ('klucz', 'fp')} for w in W])); print(f'reakcje: {len(W)} wiadomości, {len(dob)} rynków')
    else:
        print(__doc__)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception as e:  # noqa — strona zostaje przy poprzednim pliku
        print(f'::warning title=wiadomości::{type(e).__name__}: {str(e)[:200]}')

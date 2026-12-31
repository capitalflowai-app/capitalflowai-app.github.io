"""Teksty wspolne dla wszystkich portali: co dana liczba znaczy dla pieniedzy czytelnika i jakie hashtagi dostaje temat.

SENS to wyjasnienie, nigdy porada, prognoza ani obietnica zysku. HASZ: najwyzej 5 (limit Instagrama), na X ida pierwsze dwa.
"""
import re
NAGL = ('What it means for your money', 'Co to znaczy dla Twoich pieniędzy')
DISCORD = 'discord.gg/Tf5AcJsfjF'  # stale zaproszenie na serwer projektu (Peter, 29.12.2026)
# na Discordzie te posty oznaczaja wszystkich (@everyone): cala grupa „krypto” i te tematy; wiadomosci: krypto albo pole „wszyscy” (decyzja Petera, 29.12.2026)
WSZYSCY = {'stopy', 'inflacja', 'zaklady-waluty', 'zaklady-surowce'}
KRYPTO = {'bitcoin', 'btc', 'crypto', 'krypto', 'kryptowaluty', 'ethereum', 'eth', 'stablecoin', 'stablecoins', 'altcoins'}
# dzial w rogu relacji na Instagramie: po nim Peter odklada relacje do wyroznionych
DZIALY = {'krypto': ('Crypto', 'Krypto'), 'akcje': ('Stocks', 'Giełdy'), 'przeplywy': ('Stocks', 'Giełdy'), 'waluty': ('Markets', 'Rynki'), 'obligacje': ('Markets', 'Rynki'), 'surowce': ('Markets', 'Rynki'),
          'stopy': ('Economy', 'Gospodarka'), 'gospodarka': ('Economy', 'Gospodarka'), 'kalendarz': ('Economy', 'Gospodarka'), 'nauka': ('Learn', 'Nauka'), 'kanaly': ('Learn', 'Nauka'), 'nowina': ('News', 'Wiadomości')}
KANALY = f'Instagram · X · Telegram: @capitalflowia · {DISCORD}'
# polecenie pozostalych kanalow na koncu posta (na X nie ma na to miejsca, tam robi to temat „kanaly”)
INNE = {'telegram': '🌐 CapitalFlowAI\nInstagram | X | Discord',  # nazwy zamienia w linki uklad.html_telegram (Peter, 29.12.2026)
        'instagram': f'📲 X + Telegram: @capitalflowia · Discord: {DISCORD}',
        'discord': '📲 instagram.com/capitalflowia · x.com/capitalflowia · t.me/capitalflowia'}

SENS = {
    'gieldy': ('If all your money is in one market, its bad week is your bad week too.', 'Gdy wszystkie pieniądze są na jednej giełdzie, jej zły tydzień jest też Twoim złym tygodniem.'),
    'waluty': ('When your currency weakens, fuel, imports and trips cost more, and the dollars you hold are worth more.', 'Gdy Twoja waluta słabnie, drożeją paliwo, import i wyjazdy, a posiadane dolary są warte więcej.'),
    'obligacje': ('This number moves loan prices worldwide. When it rises, borrowing costs more and stocks often struggle.', 'Ta liczba wpływa na cenę kredytów na świecie. Gdy rośnie, kredyty drożeją, a akcjom bywa trudniej.'),
    'stopy': ('High rates: deposits pay more, loans cost more. Low rates: the other way round.', 'Wysokie stopy: lokaty dają więcej, a kredyty kosztują więcej. Niskie stopy: odwrotnie.'),
    'inflacja': ('Savings that grow more slowly than prices buy less every year.', 'Oszczędności, które rosną wolniej niż ceny, co roku kupują mniej.'),
    'rezerwy': ('Big reserves help a country defend its currency in a crisis, and with it the savings people hold in it.', 'Duże rezerwy pomagają bronić waluty w kryzysie, a razem z nią oszczędności, które ludzie w niej trzymają.'),
    'sektory': ('This shows where investors put money now. It does not promise that prices there will rise.', 'Widać, gdzie inwestorzy wpłacają pieniądze teraz. To nie obietnica, że ceny tam wzrosną.'),
    'regiony': ('When money leaves a region, its stocks and currency often come under pressure.', 'Gdy pieniądze odpływają z regionu, jego akcje i waluta często są pod presją.'),
    'gotowka': ('When cash pays well, many investors prefer to wait instead of taking risk.', 'Gdy gotówka dobrze zarabia, wielu inwestorów woli czekać, niż ryzykować.'),
    'zagranica-usa': ('Foreign money supports the dollar and US markets. When it leaves, both can weaken.', 'Pieniądze z zagranicy wspierają dolara i rynki w USA. Gdy odpływają, jedno i drugie może osłabnąć.'),
    'etf-krypto': ('These funds buy coins when money comes in and sell them when it leaves. Big flows can move the price.', 'Te fundusze kupują monety, gdy pieniądze napływają, i sprzedają je, gdy odpływają. To może ruszyć ceną.'),
    'strach': ('Many people buy when everyone is greedy and sell in a panic. That is how money is often lost.', 'Wielu ludzi kupuje, gdy wszyscy są chciwi, a sprzedaje w panice. Tak często traci się pieniądze.'),
    'btc-gieldy': ('Coins on exchanges are easy to sell fast. When there are more of them, selling pressure can grow.', 'Monety na giełdzie łatwo szybko sprzedać. Gdy ich przybywa, presja na sprzedaż może rosnąć.'),
    'rezerwy-walut': ('The bigger the dollar’s share, the more its swings affect prices, loans and savings everywhere.', 'Im większy udział dolara, tym mocniej jego wahania wpływają na ceny, kredyty i oszczędności na świecie.'),
    'dlug-usa': ('If big holders sell US debt, its yield can rise, and loans can get dearer far beyond the US.', 'Gdy wielcy posiadacze sprzedają dług USA, jego rentowność może rosnąć, a kredyty drożeć także poza USA.'),
    'etf-btc': ('Steady inflows mean steady buying. When they stop, the price loses that support.', 'Stały napływ to stałe zakupy. Gdy ustaje, cena traci to wsparcie.'),
    'btc-strefy': ('Many orders often wait in such zones, so the price can slow down or speed up there. Not a forecast.', 'W takich strefach często czeka dużo zleceń, więc cena może tam zwolnić albo przyspieszyć. To nie prognoza.'),
    'btc-likwidacje': ('With borrowed money, even a small move against you can wipe out the whole position.', 'Gdy gra się na kredyt, nawet mały ruch ceny w złą stronę może wyzerować całą pozycję.'),
    'btc-zakres': ('A broken range shows what happened, not what comes next. In our tests such signals were no better than guessing.', 'Wyjście z zakresu mówi, co się stało, a nie co będzie. W naszych testach takie sygnały nie były lepsze niż zgadywanie.'),
    'kalendarz': ('Prices can jump at these hours. If you know the date, the move is less of a surprise.', 'W tych godzinach ceny potrafią skoczyć. Kto zna datę, tego taki ruch rzadziej zaskoczy.'),
    'ropa': ('Dearer oil raises the price of fuel and transport, and with time also of food and other goods.', 'Droższa ropa podnosi ceny paliwa i transportu, a z czasem także jedzenia i innych towarów.'),
    'zaklady-surowce': ('When almost everyone bets the same way, one surprise can turn the price sharply.', 'Gdy prawie wszyscy stawiają na to samo, jedna niespodzianka może gwałtownie odwrócić cenę.'),
    'zaklady-waluty': ('Big funds are often wrong too. Their bets show the mood, not the future.', 'Duże fundusze też często się mylą. Ich zakłady pokazują nastrój, a nie przyszłość.'),
    'indeks-dolara': ('A strong dollar makes fuel, electronics and trips dearer for people who earn in other currencies.', 'Silny dolar oznacza droższe paliwo, elektronikę i wyjazdy dla osób zarabiających w innych walutach.'),
    'fed-bilans': ('When the Fed buys assets, more money reaches the markets. When it cuts them, money gets scarcer.', 'Gdy Fed kupuje aktywa, na rynki trafia więcej pieniędzy. Gdy je zmniejsza, pieniędzy jest mniej.'),
    'stable': ('More stablecoins usually mean more cash ready to buy crypto. Fewer mean money is leaving.', 'Więcej stablecoinów to zwykle więcej gotówki na zakup krypto. Mniej oznacza, że pieniądze odpływają.'),
    'firmy-btc': ('Such a stock is partly a bet on bitcoin: when the coin falls, the stock often falls even more.', 'Akcje takiej firmy to częściowo zakład o bitcoina: gdy on tanieje, one często tanieją jeszcze mocniej.'),
    'kredyty': ('Over 25 years even one percentage point makes a loan much more expensive.', 'Przez 25 lat nawet jeden punkt procentowy mocno podnosi koszt całego kredytu.'),
    'lokaty': ('If a deposit pays less than inflation, the amount grows, but it buys less and less.', 'Gdy lokata daje mniej niż inflacja, kwota rośnie, ale można za nią kupić coraz mniej.'),
    'mieszkania': ('Home prices do not always rise. When they grow more slowly than other prices, a home also loses real value.', 'Ceny mieszkań nie zawsze rosną. Gdy rosną wolniej niż inne ceny, mieszkanie też realnie traci na wartości.'),
    'bezrobocie': ('Low unemployment makes a raise easier to get. When it grows, people spend less and companies earn less.', 'Przy niskim bezrobociu łatwiej o podwyżkę. Gdy rośnie, ludzie wydają mniej, a firmy mniej zarabiają.'),
    'pkb': ('In a growing economy companies usually earn more and work is easier to find. Stocks can still fall.', 'Gdy gospodarka rośnie, firmy zwykle zarabiają więcej i łatwiej o pracę. Akcje i tak mogą spadać.'),
    'dlug-panstw': ('The bigger the debt, the more tax money goes on interest and the less on everything else.', 'Im większy dług, tym więcej podatków idzie na odsetki, a mniej na wszystko inne.'),
    'oszczednosci': ('Savings give you time: you do not have to sell anything or borrow at the worst moment.', 'Oszczędności dają czas: nie trzeba niczego sprzedawać ani pożyczać w najgorszym momencie.'),
    'place': ('A raise smaller than inflation means you can really buy less than a year ago.', 'Podwyżka niższa niż inflacja oznacza, że naprawdę można kupić mniej niż rok temu.'),
    'kraj': ('Compare the interest rate with inflation. When prices rise faster, money in the bank loses value.', 'Porównaj stopę procentową z inflacją. Gdy ceny rosną szybciej, pieniądze w banku tracą na wartości.'),
    'slowko': ('Knowing the words makes it harder to fall for empty promises.', 'Kto zna te słowa, ten trudniej nabiera się na puste obietnice.'),
    'kanaly': ('Free, short and in pictures. Real numbers with a date, no promises of profit.', 'Za darmo, krótko i w obrazkach. Prawdziwe liczby z datą, bez obietnic zysku.'),
}

HASZ = {
    'gieldy': 'StockMarket Giełda Investing Inwestowanie Stocks',
    'waluty': 'Forex Waluty Dollar Złoty Finance',
    'obligacje': 'Bonds Obligacje Investing Finanse Economy',
    'stopy': 'InterestRates StopyProcentowe CentralBanks Kredyt Economy',
    'inflacja': 'Inflation Inflacja Savings Oszczędzanie Economy',
    'rezerwy': 'CentralBanks Gospodarka Gold Waluty Economy',
    'sektory': 'WallStreet Giełda ETF Investing Inwestowanie',
    'regiony': 'ETF Inwestowanie Investing Giełda StockMarket',
    'gotowka': 'Savings Oszczędzanie WallStreet Investing Finanse',
    'zagranica-usa': 'WallStreet Dolar Investing Economy Finanse',
    'etf-krypto': 'Crypto Kryptowaluty Bitcoin ETF Ethereum',
    'strach': 'Crypto Kryptowaluty Bitcoin FearAndGreed Investing',
    'btc-gieldy': 'Bitcoin Kryptowaluty BTC Crypto OnChain',
    'rezerwy-walut': 'Dollar Waluty CentralBanks Economy Finanse',
    'dlug-usa': 'Bonds Obligacje Economy Finanse WallStreet',
    'etf-btc': 'Bitcoin Kryptowaluty BitcoinETF Crypto Investing',
    'btc-strefy': 'Bitcoin Kryptowaluty BTC Trading Crypto',
    'btc-likwidacje': 'Bitcoin Kryptowaluty BTC Trading Crypto',
    'btc-wykres': 'Bitcoin Kryptowaluty BTC Trading Crypto',
    'eth-wykres': 'Ethereum Kryptowaluty ETH Trading Crypto',
    'sol-wykres': 'Solana Kryptowaluty SOL Trading Crypto',
    'btc-zakres': 'Bitcoin Kryptowaluty BTC Trading Crypto',
    'kalendarz': 'EconomicCalendar Giełda Fed Investing Finanse',
    'ropa': 'Oil Ropa Energy Paliwo Economy',
    'zaklady-surowce': 'Gold Złoto Commodities Surowce Investing',
    'zaklady-waluty': 'Forex Waluty Trading HedgeFunds Dollar',
    'indeks-dolara': 'Dollar Dolar Forex Waluty Economy',
    'fed-bilans': 'Fed Gospodarka CentralBanks Finanse Economy',
    'stable': 'Stablecoins Kryptowaluty Crypto USDT USDC',
    'firmy-btc': 'Bitcoin Kryptowaluty BTC Stocks Giełda',
    'kredyty': 'Mortgage KredytHipoteczny InterestRates Mieszkanie Finanse',
    'lokaty': 'Savings Lokata Inflation Oszczędzanie Finanse',
    'mieszkania': 'RealEstate Nieruchomości Housing Mieszkanie Economy',
    'bezrobocie': 'Jobs Praca Economy Gospodarka Unemployment',
    'pkb': 'Economy Gospodarka GDP PKB Finance',
    'dlug-panstw': 'PublicDebt Gospodarka Economy Obligacje Finanse',
    'oszczednosci': 'Savings Oszczędzanie MoneyTips Finanse Economy',
    'place': 'Wages Zarobki Inflation Praca Economy',
    'kraj': 'Economy Gospodarka Inflation Finanse Investing',
    'slowko': 'FinancialLiteracy EdukacjaFinansowa Investing Finanse MoneyTips',
    'kanaly': 'Investing Inwestowanie Finance Finanse Crypto',
    'wiadomosci': 'News Gospodarka Economy Finanse Investing',
}
HASZ = {k: ['#' + x for x in v.split()] for k, v in HASZ.items()}
assert all(len(v) == 5 for v in HASZ.values())


def ramka(temat, jezyk, tresc=None):
    """Pasek „co to znaczy dla Twoich pieniedzy" na grafike. tresc: zdanie dla tej jednej karty zamiast stalego."""
    i = jezyk == 'pl'
    t = tresc or (SENS[temat][i] if temat in SENS else '')
    return f'<div class="sens"><b>{NAGL[i]}</b>{t}</div>' if t else ''


STYL = """
.sens{border-left:6px solid #0A84FF;padding:2px 0 2px 26px;font-size:31px;line-height:1.3;color:#f5f5f7;margin-bottom:22px;font-weight:500}.sens b{display:block;color:#0A84FF;font-size:25px;margin-bottom:4px;font-weight:600}
.kan{font-size:25px;color:#a1a1a6;margin-top:12px;font-weight:500}
"""


# Nazw zrodel nie pokazujemy (Peter, 30.12.2026). Wyjatek: drobny podpis na grafice tam, gdzie kaze licencja albo gdzie warunkow nie udalo sie sprawdzic.
PODPIS = ('Binance Vision', 'CC BY', 'Alternative.me', 'European Central Bank', 'Europejski Bank Centralny', 'ECB', 'Eurostat', 'OECD', 'BIS', 'IMF', 'MFW', 'CoinGecko', 'ICI', 'TradingView', 'GDELT')


def podpis(t):
    """Podpis pod grafika bez nazw zrodel, ktore nie musza tam byc. Reszta zdania (np. „US: middle of the range”) zostaje."""
    def f(m):
        z = [x for x in m[2].split(', ') if any(w in x for w in PODPIS)]
        return f'{m[1]}: {", ".join(z)}{m[3]}' if z else ''
    return re.sub(r'\b(Data|Dane|Prices|Sources|Źródła): (.+?)(\. |\.?$)', f, t).strip()

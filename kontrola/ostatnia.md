# Kontrola strony — 20.12.2026, 13:59 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- USDT skarbiec: brak odczytu sieci Ethereum (źródło nie odpowiada od ponad 6 godz.)
- źródła bez odpowiedzi w ostatnim przebiegu: europa_fundusze_ivf, kli_ms, obce_th, polska2_knf, prad_uk, usdt_eth
- błąd zbieracza: Polska 2 (depozyty i kredyty banków): <urlopen error timed out>
- błąd zbieracza: Pogoda i klimat: ms: <urlopen error [Errno 104] Connection reset by peer>
- błąd zbieracza: USDT skarbiec eth: HTTP Error 403: Forbidden
- błąd zbieracza: Europa fundusze napływy do funduszy: The read operation timed out
- błąd zbieracza: surowce (prąd i CO2) uk: HTTP Error 500: Internal Server Error
- obce.json: części bez odpowiedzi: th
- strach-hist.json: HTTP 404 (brak pliku)
- polska-2.json: części bez odpowiedzi: knf
- prad.json: części bez odpowiedzi: uk
- usdt-skarbiec.json: części bez odpowiedzi: eth
- europa-fundusze.json: części bez odpowiedzi: ivf
- klimat.json: części bez odpowiedzi: ms
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 53 d 12 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 384 d 12 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 30 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 54 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 29,0 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1191) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- USDT skarbiec — odczyt sieci Ethereum: brak tej części w pliku (źródło nie odpowiada od ponad 6 h)
- Prąd w Wielkiej Brytanii: miks i emisyjność (co 30 min): dane z 2026-12-19T18:03:00+00:00 — 18 h 56 min temu (dane pobrane dawniej niż 3 h — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- Interwencje i rezerwy: oczekiwania w Brazylii (rytm publikacji): dane z 2026-12-11 — 8 d 12 h temu (ostatni odczyt 2026-12-11 sprzed 8 d 12 h (próg 8 dób z testu wstecznego rytmu publikacji))
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa: zmiana 7 dni produktów z listy — własna -3.11% vs źródło -1.90% (różnica 1.21 pkt proc., próg 1); źródło liczy od punktu godzinowego sprzed 168 h, my od dziennego zapisu z chwili pobrania — sprawdzić, czy różnica się utrzymuje
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 4.37 mln USD (0.358% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 4 kolejnych dniach kontroli (Polska 2 (depozyty i kredyty banków): <urlopen error timed out>; Pogoda i klimat: ms: <urlopen error [Errno 104] Connection reset by peer>) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

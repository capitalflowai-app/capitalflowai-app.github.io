# Kontrola strony — 19.12.2026, 08:12 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (27 dni 18 godz., nieudanych przebiegów z rzędu: 2999) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: lng_dz, obce_th, polska2_knf, usdt_eth
- błąd zbieracza: USDT skarbiec eth: HTTP Error 500: Internal Server Error
- obce.json: części bez odpowiedzi: th
- lng.json: części bez odpowiedzi: dz
- kursy-pln.json: HTTP 404 (brak pliku)
- polska-2.json: części bez odpowiedzi: knf
- usdt-skarbiec.json: części bez odpowiedzi: eth
- nastroje.json: części bez odpowiedzi: alt
- wiadomosci.json: części bez odpowiedzi: gospodarka
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 52 d 7 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 383 d 7 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 19.12.2026, 17:04; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 27,5 d (trwa)
- nagły skok liczby (3; sprawdzone szeregi: 1188) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: ucits-przeplywy/seria/g/ew/rows[2] 2026-12-18: 0.981 → 0.609 (12.4× największej wcześniejszej zmiany); ucits-przeplywy/seria/g/usa/rows[2] 2026-12-18: 0.954 → 0.702 (4.6× największej wcześniejszej zmiany); wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Prąd w Europie: miks produkcji Niemiec, Polski i Francji (co 2 h na kraj): dane z 2026-12-18T09:45:00+00:00 — 21 h 27 min temu (dane pobrane dawniej niż 8 h: DE, FR, PL — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- zgodność kapitalizacji: brak odczytu (HTTP Error 429: Too Many Requests)
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 1.14 mln USD (0.094% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 3 kolejnych dniach kontroli (USDT skarbiec eth: HTTP Error 500: Internal Server Error) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

# Kontrola strony — 19.12.2026, 14:11 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (28 dni 0 godz., nieudanych przebiegów z rzędu: 3026) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, surowce_ceny
- błąd zbieracza: surowce eia: HTTP Error 403: Forbidden
- surowce.json: części bez odpowiedzi: ceny
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- wieloryby-plany.json: HTTP 404 (brak pliku)
- wieloryby-plany-stan.json: HTTP 404 (brak pliku)
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 52 d 13 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 383 d 13 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 19.12.2026, 17:04; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 28,0 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1188) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Ethereum i L2 (eth-lancuch.json): kolejki: głowa łańcucha odległa od chwili odczytu o więcej niż 25 min
- Prąd w Europie: miks produkcji Niemiec, Polski i Francji (co 2 h na kraj): dane z 2026-12-18T15:15:00+00:00 — 21 h 56 min temu (dane pobrane dawniej niż 8 h: DE — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- zgodność kapitalizacji: brak odczytu (HTTP Error 429: Too Many Requests)
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 1.16 mln USD (0.095% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 3 kolejnych dniach kontroli (surowce eia: HTTP Error 403: Forbidden) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

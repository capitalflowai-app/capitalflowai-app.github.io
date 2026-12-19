# Kontrola strony — 20.12.2026, 00:53 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (28 dni 11 godz., nieudanych przebiegów z rzędu: 3072) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, prad_uk, usda_eksport
- błąd zbieracza: Eksport zbóż USA: HTTP Error 503: Service Temporarily Unavailable
- błąd zbieracza: surowce (prąd i CO2) uk: zły kształt miksu
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- prad.json: części bez odpowiedzi: uk
- usda-eksport.json: części bez odpowiedzi: eksport
- nastroje.json: części bez odpowiedzi: alt
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 52 d 23 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 383 d 23 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 28,5 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1188) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Prąd w Polsce: cena w kwadransach, dziś i jutro (dziennie): dane z 2026-12-20 — 0 h 00 min temu (jutrzejsza doba (2026-12-21) jeszcze nie opublikowana po godzinie publikacji (ok. 13:45 czasu polskiego; sprawdzenie po 15:00 UTC) — najwyżej uwaga)
- Prąd w Europie: ceny w 15 strefach (dziś i jutro): dane z 2026-12-20 — 0 h 00 min temu (dzisiejszą dobę ma 6 z 15 stref (próg 10); jutrzejszą dobę ma 0 z 15 stref po 18:00 UTC (próg 8) — najwyżej uwaga (limit zapytań źródła: jedna strefa na przebieg))
- Prąd w Europie: miks produkcji Niemiec, Polski i Francji (co 2 h na kraj): dane z 2026-12-19T10:45:00+00:00 — 13 h 08 min temu (dane pobrane dawniej niż 8 h: DE, FR — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- Prąd w Wielkiej Brytanii: miks i emisyjność (co 30 min): dane z 2026-12-19T18:03:00+00:00 — 5 h 50 min temu (dane pobrane dawniej niż 3 h — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 4.37 mln USD (0.373% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 3 kolejnych dniach kontroli (Eksport zbóż USA: HTTP Error 503: Service Temporarily Unavailable; surowce (prąd i CO2) uk: zły kształt miksu) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

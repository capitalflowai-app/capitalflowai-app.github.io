# Kontrola strony — 19.12.2026, 20:53 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (28 dni 7 godz., nieudanych przebiegów z rzędu: 3055) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, prad_uk, rwa-emitenci
- błąd zbieracza: Tokenizowane aktywa — dane emitentów: xStocks: ValueError: krok przetwarzanie: górna granica reszty listy poza stroną 0: 6,572,088 USD ponad 0.5% sumy (tn=1554,
- błąd zbieracza: surowce (prąd i CO2) uk: zły kształt miksu
- część automatu „rwa-emitenci” nie działa od 19.12.2026, 17:09 (3 godz., nieudanych przebiegów z rzędu: 16) — automat ponawia sam; dane tej części mają swój wiek na stronie
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- prad.json: części bez odpowiedzi: uk
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 52 d 19 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 383 d 19 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 28,3 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1188) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Prąd w Europie: ceny w 15 strefach (dziś i jutro): dane z 2026-12-20 — 0 h 00 min temu (jutrzejszą dobę ma 2 z 15 stref po 18:00 UTC (próg 8) — najwyżej uwaga (limit zapytań źródła: jedna strefa na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 1.16 mln USD (0.095% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- tokenizowane aktywa (dane emitentów): ostatni odczyt niepełny — Ondo Global Markets: wykres emitenta stoi od 2026-12-16 — w sumach liczba z nagłówka jego strony (zmieniona po 2026-12-18T12:10); xStocks: ValueError: krok przetwarzanie: górna granica reszty listy poza stroną 0: 6,572,088 USD ponad 0.5% sumy (tn=1554, N=1000, med=5,931, max=23,696 REGNx); (poprzednie odczyty z ich stanem; tylko uwaga)
- zbieracz zgłasza błędy w 3 kolejnych dniach kontroli (Tokenizowane aktywa — dane emitentów: xStocks: ValueError: krok przetwarzanie: górna granica reszty listy poza stroną 0: 6,572,088 USD ponad 0.5% sumy (tn=1554,; surowce (prąd i CO2) uk: zły kształt miksu) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

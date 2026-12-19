# Kontrola strony — 19.12.2026, 18:35 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (28 dni 5 godz., nieudanych przebiegów z rzędu: 3046) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — stan bloku się nie zmienił po kliknięciu
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- kontrola zakładek CRYPTO: Wieloryby: co robią i co planują na bieżąco (blok) — blok nie wrócił do stanu wyjściowego
- źródła bez odpowiedzi w ostatnim przebiegu: interw_br, interw_focus, obce_th, polska2_knf, rwa-emitenci, surowce_ceny
- błąd zbieracza: surowce eia: HTTP Error 403: Forbidden
- błąd zbieracza: Tokenizowane aktywa — dane emitentów: xStocks: ValueError: krok przetwarzanie: tokenów z rezerwą bez ceny 14 (np. COLMx) najwyżej 7,339,486 USD (akcje × 514) + 
- błąd zbieracza: Interwencje i rezerwy Brazylia: HTTP Error 403: Forbidden
- błąd zbieracza: Interwencje i rezerwy oczekiwania w Brazylii: HTTP Error 403: Forbidden
- surowce.json: części bez odpowiedzi: ceny
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- interwencje.json: części bez odpowiedzi: br, focus
- wiadomosci.json: części bez odpowiedzi: krypto
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 52 d 17 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 383 d 17 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 28,2 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1188) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 1.16 mln USD (0.095% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- tokenizowane aktywa (dane emitentów): ostatni odczyt niepełny — Ondo Global Markets: wykres emitenta stoi od 2026-12-16 — w sumach liczba z nagłówka jego strony (zmieniona po 2026-12-18T12:10); xStocks: ValueError: krok przetwarzanie: tokenów z rezerwą bez ceny 14 (np. COLMx) najwyżej 7,339,486 USD (akcje × 514) + reszta listy 5,519,759 — ponad 0.5% su (poprzednie odczyty z ich stanem; tylko uwaga)
- zbieracz zgłasza błędy w 3 kolejnych dniach kontroli (surowce eia: HTTP Error 403: Forbidden; Tokenizowane aktywa — dane emitentów: xStocks: ValueError: krok przetwarzanie: tokenów z rezerwą bez ceny 14 (np. COLMx) najwyżej 7,339,486 USD (akcje × 514) + ) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

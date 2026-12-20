# Kontrola strony — 20.12.2026, 21:11 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (29 dni 7 godz., nieudanych przebiegów z rzędu: 3156) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, polska2_wibor, polska2_wiron, premie_fx, surowce_ceny, wiadomosci
- błąd zbieracza: surowce eia: HTTP Error 403: Forbidden
- surowce.json: części bez odpowiedzi: ceny
- premie.json: części bez odpowiedzi: fx
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf, wibor, wiron
- usdt-skarbiec.json: części bez odpowiedzi: tron
- wiadomosci.json: części bez odpowiedzi: gospodarka
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 53 d 20 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 384 d 20 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 21.12.2026, 17:20; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 30 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 54 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 29,3 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1192) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Prąd w Polsce 2026-12-21: RCE 192.5 €/MWh a strefa Polska 178.0 €/MWh — różnica 8.2% (próg 5%; różne miary RDN, średnie arytmetyczne doby; kurs orientacyjny z ceny CO2 z 2026-12-20; rozbieżność do sprawdzenia, sama nie dowodzi błędu danych)
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- Interwencje i rezerwy: oczekiwania w Brazylii (rytm publikacji): dane z 2026-12-11 — 8 d 20 h temu (ostatni odczyt 2026-12-11 sprzed 8 d 20 h (próg 8 dób z testu wstecznego rytmu publikacji))
- zgodność kapitalizacji: brak odczytu (HTTP Error 429: Too Many Requests)
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 9.09 mln USD (0.746% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 4 kolejnych dniach kontroli (surowce eia: HTTP Error 403: Forbidden) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

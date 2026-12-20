# Kontrola strony — 20.12.2026, 17:10 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, surowce_ceny
- błąd zbieracza: surowce eia: HTTP Error 403: Forbidden
- błąd zbieracza: Polska 2 (depozyty i kredyty banków): <urlopen error timed out>
- surowce.json: części bez odpowiedzi: ceny
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- wiadomosci.json: części bez odpowiedzi: krypto
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 53 d 16 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 384 d 16 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 30 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 54 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 29,2 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1192) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- Interwencje i rezerwy: oczekiwania w Brazylii (rytm publikacji): dane z 2026-12-11 — 8 d 16 h temu (ostatni odczyt 2026-12-11 sprzed 8 d 16 h (próg 8 dób z testu wstecznego rytmu publikacji))
- zgodność kapitalizacji: brak odczytu (HTTP Error 429: Too Many Requests)
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 6.76 mln USD (0.556% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 4 kolejnych dniach kontroli (surowce eia: HTTP Error 403: Forbidden; Polska 2 (depozyty i kredyty banków): <urlopen error timed out>) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną

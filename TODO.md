# TODO — Telegram Social Media Downloader

Aktywny backlog forka. Numery w nawiasach wskazują ustalenia z [AUDIT.md](AUDIT.md). [ROADMAP.md](ROADMAP.md) opisuje plan historycznej integracji i wdrożenia trybu lokalnego.

## P0 — dostępność i bezpieczeństwo

- [ ] **Ujednolicić politykę sieciową Mastodona i Misskey (1).** Użyć wspólnego transportu łączącego się ze sprawdzonym adresem. Zamknięcie: testy offline sprawdzają GET i JSON POST, politykę celu oraz poprawne odpowiedzi bez zmiany obsługi wątków.
- [ ] **Ograniczyć czas żądań X, Demotywatorów i TikToka (2).** Dodać timeouty połączenia i odczytu. Zamknięcie: test offline każdego przypadku pokazuje, że błąd wraca do ścieżki obsługi, zamiast trzymać worker.

## P1 — przed kolejnym wydaniem

- [ ] **Podnieść bazową wersję Pythona i zapewnić EJS (3, 9).** Zmienić CI, Docker, skrypt budowania paczki, launchery i dokumentację. Zamknięcie: świeża instalacja i migracja starszego venv przechodzą, CI używa tej samej bazy, a YouTube działa z EJS i obsługiwanym runtime JS na wspieranych ścieżkach instalacji.
- [ ] **Uzgodnić checkout i domyślny obraz z opublikowanym stanem (4).** Porównanie już wykazało, że kod limitów i regresja są na `master` w `3d13ac4`, `v1.0.2` jest tylko lokalny, a GHCR oferuje publiczne `v1.0.1` na x64 i ARM64. Zamknięcie: zachowane są poprawka nazwy `demotywatory` i dokumenty audytu, wybrany commit bazuje na aktualnym `master`, a udostępniany Compose wskazuje faktycznie dostępny obraz.
- [ ] **Zachować wiadomość przy częściowej wysyłce (5).** Przenieść decyzję o usunięciu źródła na koniec żądania. Zamknięcie: dwa linki z późniejszą awarią i udany przodek przed błędem postu głównego zachowują źródło. Przy pełnym sukcesie źródło usuwa się najwyżej raz.
- [ ] **Sprawdzać cały routing w `--check` (6).** Użyć wspólnego parsera przed startem klientów. Zamknięcie: prawidłowa starsza konfiguracja nadal działa, a zły moduł, błędne ID grupy i wadliwa allowlista kończą się kodem niezerowym i nazwą ustawienia bez sekretów.
- [ ] **Obsłużyć niepełne linki X (7).** Sprawdzić kształt ścieżki przed odczytem statusu. Zamknięcie: link do profilu lub link bez ID nie powoduje wyjątku i poprawny kolejny link z wiadomości jest przetwarzany.
- [x] **Obsłużyć digest ZIP-a Deno (8).** Wydanie weryfikuje SHA-256 właściwego zasobu i nadal obsługuje osobny plik sum. Testy offline obejmują obie postacie. Aktualizator podmienia istniejącą binarkę dopiero po sprawdzeniu sumy i wykonaniu `--version`.
- [ ] **Potwierdzić konfigurację i wersję na `V:`.** Wymaga dostępu do hosta. Odczytać wskazania launcherów i wersję aktywnego procesu. Uzgodnić listę modułów grupy, w której końcowa lista nie obejmowała TikToka i Demotywatorów. Zamknięcie: aktywny build obsługuje zamówiony routing i `max_duration_minutes = 0`, a limity uploadu i downloadu wynoszą 1999 MB.
- [ ] **Zamknąć weryfikację lokalnego wdrożenia.** Na osobnym bocie sprawdzić publiczny upload, lokalny upload ponad 50 MB, album, ścieżkę ze spacjami, odmowę po przekroczeniu limitu i rollback Windows. Dla zgłoszenia długiego wideo potwierdzić pełny transfer lub odnotować konkretny wynik odmowy. Potwierdzić dostępność paczek i obu obrazów GHCR przed użyciem danego wydania.

## P2 — zachowanie w błędach i porządki

- [ ] **Ograniczyć łączny rozmiar i czas obsługi mediów (2, 10).** Zamknięcie: izolowany test albumu przekracza limit sumy przy poprawnych rozmiarach pojedynczych plików, a przerwanie pozostawia katalog tymczasowy posprzątany.
- [ ] **Dostosować długi tekst do limitów Telegrama (11).** Zamknięcie: opis powyżej 4096 znaków, podpis albumu i opis z Markdown nie kończą się odrzuceniem, zachowują link i mają przewidywalną kolejność.
- [ ] **Jawnie obsłużyć nieudane pobieranie (12).** Zamknięcie: rozpoznany link bez wyniku i niesprawna playlista Bluesky zwracają informację o błędzie oraz zachowują źródło, a nieobsługiwane linki nadal pozostają bez odpowiedzi w grupach.
- [ ] **Poprawić decyzję o rozmiarze i liczbę ekstrakcji yt-dlp (13).** Zamknięcie: obcy format nie wpływa na odmowę, zachowane są kontrola długości, sumowanie wybranych strumieni i limit rzeczywistych danych. Zarówno YouTube, jak i Streamable używają wspólnej ścieżki sprawdzonej testem.
- [ ] **Ograniczyć rozwiązywanie długich wątków (14).** Zamknięcie: test długiego wątku wykazuje ograniczoną pracę i notkę z linkiem, a dla krótszego wątku zachowane są kolejność i wykrywanie cykli.
- [ ] **Ustalić retencję plików wdrożeniowych Windows (15).** Zamknięcie: test retencji ogranicza logi i usuwa wyłącznie przeznaczone do sprzątania nieaktywne katalogi, zachowując dane, aktywną wersję i rollback.
- [ ] **Zawęzić uprawnienia CI (16).** Zamknięcie: testy gałęzi nie mają uprawnień publikacyjnych, a każdy job wydawniczy nadal może niezależnie dostarczyć paczkę lub obraz po własnej weryfikacji.
- [ ] **Usunąć pusty handler i nieużywaną gałąź WebM (17).** Zamknięcie: nie ma referencji do usuniętego konwertera, routing i aktualna wysyłka Booru przechodzą testy.

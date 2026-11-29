# Audyt Telegram Social Media Downloader Bot

**Co robi repozytorium.** Bot przyjmuje linki z Telegrama, pobiera dane i media z obsługiwanych serwisów oraz odsyła je do czatu. Może korzystać z publicznego Bot API lub uruchomić własny serwer Bot API na tym samym hoście. Przyjąłem jedną instancję, kilka aktywnych czatów, dwa domyślne workery i okazjonalne równoległe transfery dużych plików.

**Punkt odniesienia.** Przegląd z 29 listopada 2026 r. dotyczy checkoutu publikacyjnego na `d8e471a` wraz z lokalnymi zmianami. Bazowy klon ma przedintegracyjną `beta`, więc posłużył wyłącznie do określenia zakresu. Stan po publikacji ustalono przez odczyt zdalnych referencji i pobranie commita do tymczasowego repo.

| Obszar | Główne punkty wejścia |
| --- | --- |
| Konfiguracja, dostęp i routing | [run_bot.py](run_bot.py), [bot.py](bot.py), [telegram_routes.py](telegram_routes.py), [registry.py](handlers/registry.py) |
| Metadane, powiązania i wysyłka | [handlers](handlers), [post_orchestrator.py](post_orchestrator.py), [related_post_resolver.py](related_post_resolver.py), [post_data_sender.py](post_data_sender.py) |
| Sieć, pobieranie i pliki tymczasowe | [outbound_http.py](outbound_http.py), [file_downloader.py](file_downloader.py), [yt_dlp_wrapper.py](yt_dlp_wrapper.py), [media_policy.py](media_policy.py) |
| Instalacja i kontrola procesów | [start_bot.bat](start_bot.bat), [start_bot.sh](start_bot.sh), [run_bot.py](run_bot.py), [native_release.py](native_release.py), [deploy_windows.py](scripts/deploy_windows.py) |
| Wydanie i CI | [ci.yml](.github/workflows/ci.yml), [package_release.py](scripts/package_release.py), [Dockerfile](Dockerfile), [compose.yaml](compose.yaml), [tests](tests) |

## Do naprawy

### 1. Metadane Mastodona i Misskey omijają spójną kontrolę celu HTTP

- **Co działa.** Handler kontaktuje się z instancjami federacyjnymi. Wspólny downloader łączy się z konkretnym adresem IP po jego zatwierdzeniu.
- **Problem.** Handler sprawdza adresy hosta, po czym przekazuje nazwę do klienta, który rozwiązuje ją przy połączeniu. Zmieniająca się odpowiedź DNS oznacza, że poprzednia decyzja nie obejmuje faktycznego celu.
- **Najmniejsza poprawka.** Obsłużyć oba wywołania przez wspólny transport. Dodać obsługę JSON POST dla Misskey, zachować brak przekierowań i pokryć wybór celu testem offline.
- **Skutek.** Polityka połączeń publicznych jest słabsza dla metadanych niż dla pobieranych plików. [Handler federacyjny](handlers/mastodon_handler.py#L17) · [Wspólny klient](outbound_http.py#L62)

### 2. Żądania upstreamu mogą zająć oba workery

- **Co działa.** Wiadomości są obsługiwane przez domyślną pulę TeleBot, a handler wykonuje żądanie synchronicznie.
- **Problem.** X, Demotywatory i TikTok nie ustawiają timeoutu. Dwie odpowiedzi, które przestaną nadchodzić, zajmą oba workery. Zwykły timeout odczytu daje przerwę między bajtami, więc dla dłuższych pobrań trzeba też uwzględnić całkowity czas pracy.
- **Najmniejsza poprawka.** Ustawić timeout połączenia i odczytu w tych trzech handlerach. Pokryć powrót po timeoutach. Całkowity budżet dużych operacji dobrać razem z limitem dysku z punktu 10.
- **Skutek.** Nawet `/help` może czekać za niedziałającym zewnętrznym serwisem. [Pula](bot.py#L45) · [X](handlers/twitter_handler.py#L46) · [Demotywatory](handlers/demoty_handler.py#L34) · [TikTok](handlers/tiktok_handler.py#L25)

### 3. Python 3.10 utrzymuje starszą wersję yt-dlp

- **Co działa.** CI, Docker, część skryptów i dokumentacja używają Pythona 3.10. Audytowany venv ma Pythona 3.10.7 i yt-dlp `2026.10.21`.
- **Problem.** Od wydania `2026.10.26` yt-dlp wymaga co najmniej 3.11. Instalowanie „najnowszego zgodnego” pakietu na 3.10 zostawia starszy ekstraktor, choć testy nadal przechodzą.
- **Najmniejsza poprawka.** Zmienić bazę jednocześnie w CI, Dockerze, PowerShellu, launcherach i dokumentacji. Sprawdzić też odtworzenie istniejącego venv oraz ponowną kontrolę zgodności przy starcie.
- **Skutek.** Nowe poprawki ekstrakcji omijają domyślną ścieżkę instalacji. [CI](.github/workflows/ci.yml#L45) · [Dockerfile](Dockerfile#L1) · [Windows](start_bot.bat#L5) · [Build Windows](scripts/build_bot_api_windows.ps1#L112) · [Wydanie yt-dlp](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.10.26)

### 4. Domyślny Compose wskazuje obraz z nieopublikowanej wersji

- **Co działa.** Lokalny `d8e471a` przygotowuje `v1.0.2` i ustawia tę wersję jako domyślną w Compose.
- **Problem.** `v1.0.2` istnieje lokalnie. Zdalnie są tagi `v1.0.0` i `v1.0.1`, a publiczny GHCR wskazuje obrazy `v1.0.1` dla x64 i ARM64. Wersja przygotowywana lokalnie nie ma jeszcze potwierdzonego obrazu.
- **Najmniejsza poprawka.** Dla konfiguracji udostępnianej teraz wskazać opublikowany tag. Aktualizować domyślny tag wydawanego Compose razem ze sprawdzonym obrazem. Dodać kontrolę obu architektur przy wydaniu.
- **Skutek.** Użycie lokalnego szablonu bez `BOT_IMAGE` wskazuje niegotowy artefakt. [Compose](compose.yaml#L3) · [Publiczny GHCR](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/pkgs/container/telegramsocialmediadownloaderbot)

### 5. Częściowy sukces może usunąć wiadomość z niedostarczonymi linkami

- **Co działa.** Routing obsługuje kolejne linki, a orkiestrator dostarcza kolejno elementy wątku.
- **Problem.** Sender próbuje skasować źródło po swoim pojedynczym sukcesie. Jeśli bot ma prawo usuwania, pierwszy z dwóch poprawnie rozpoznanych linków lub pierwszy przodek wątku może usunąć źródło przed niepowodzeniem reszty.
- **Najmniejsza poprawka.** Podjąć decyzję o usunięciu raz na końcu obsługi wiadomości. Przekazywać wynik pełny, częściowy lub niepewny tak, by komunikat błędu nie liczył się jako dostarczenie materiału.
- **Skutek.** Oryginalny link może zniknąć z czatu, choć materiału nie dostarczono. [Pętla](telegram_routes.py#L71) · [Wątek](post_orchestrator.py#L69) · [Usunięcie](post_data_sender.py#L161)

### 6. Walidacja przed startem akceptuje konfigurację odrzucaną przez proces bota

- **Co działa.** `run_bot.py --check` weryfikuje token, ustawienia runtime, limity mediów i lokalny serwer.
- **Problem.** Routing i allowlisty są parsowane później przez bota. Próbka offline z nieznanym modułem przeszła `--check` z kodem 0. Przy normalnym starcie rejestr odrzuci tę konfigurację.
- **Najmniejsza poprawka.** Współdzielić bezskutkowe parsowanie konfiguracji dostępu i nazw modułów. Uruchomić je także przed startem i w `--check`, przed inicjalizacją klientów. Błąd powinien wskazać klucz, bez wartości poświadczeń.
- **Skutek.** Instalator może zatwierdzić konfigurację, która później blokuje start. [Preflight](run_bot.py#L240) · [Rejestr](handlers/registry.py#L32) · [Start bota](bot.py#L87)

### 7. Niepełny link X przerywa obsługę pozostałych linków

- **Co działa.** Regex kieruje link domeny X do handlera, a orkiestrator obsługuje linki kolejno.
- **Problem.** Parser szuka segmentu `status` i identyfikatora poza blokiem obsługi błędów. Próba offline z linkiem do profilu i linkiem bez identyfikatora dała odpowiednio `ValueError` i `IndexError`.
- **Najmniejsza poprawka.** Rozpoznawać pełny kształt ścieżki posta przed wywołaniem API. Odrzuconą ścieżkę przekazać istniejącej obsłudze wyniku i kontynuować pozostałe linki.
- **Skutek.** Zwykły link do profilu może wykluczyć prawidłowy link z tej samej wiadomości. [Parser X](handlers/twitter_handler.py#L14) · [Orkiestrator](post_orchestrator.py#L23)

## Warto poprawić

### 8. Deno nie aktualizuje się, gdy metadane wydania zawierają wyłącznie digest archiwum

- **Co działa.** Aktualizator Windows pobiera archiwum i sprawdza jego SHA-256 przed podmianą binarki.
- **Problem.** Próba offline z udostępnionym digestem ZIP-a i bez dodatkowego pliku sum zwraca 404. Kod ignoruje bezpośredni digest i wymaga pliku `.zip.sha256sum`. Aktualna sprawdzona lista aktywów v2.9.8 zawiera plik sum, więc ten wynik potwierdza lukę kompatybilności, a nie aktualną awarię wydania v2.9.8.
- **Najmniejsza poprawka.** Rozpoznawać digest dokładnego zasobu ZIP z metadanych, z dotychczasową ścieżką jako fallbackiem. Zachować wymóg zgodnej sumy oraz działającą binarkę w razie błędu.
- **Skutek.** Kolejne wydanie w innym formacie może zatrzymać automatyczną aktualizację lub pozostawić świeżą instalację bez Deno. [Aktualizator](scripts/update_media_tools.py#L36) · [Aktywa Deno](https://github.com/denoland/deno/releases/expanded_assets/v2.9.8)

### 9. Docker i natywny Unix nie przygotowują pełnego stosu EJS

- **Co działa.** Launcher Windows aktualizuje `yt-dlp[default]` oraz Deno. Pozostałe ścieżki korzystają z samego `yt-dlp` w podstawowych wymaganiach.
- **Problem.** Świeży kontener nie instaluje Deno ani pakietu EJS, a launcher uniksowy zakłada zależności spoza obecnej konfiguracji. Wymagający JS materiał YouTube może zachowywać się inaczej niż na Windows.
- **Najmniejsza poprawka.** Uzgodnić pakiet EJS z wersją yt-dlp i zapewnić obsługiwane środowisko JS w obrazie. Dla natywnych instalacji udokumentować i sprawdzać zależność hosta, jeśli ma nią pozostać.
- **Skutek.** Zielony test uruchomienia `--help` kontenera nie potwierdza obsługi YouTube. [Wymagania](requirements.txt) · [Dockerfile](Dockerfile#L7) · [Start Unix](start_bot.sh) · [Instrukcja EJS](https://github.com/yt-dlp/yt-dlp/wiki/EJS)

### 10. Limit pojedynczego pliku nie ogranicza dysku zajętego przez żądanie

- **Co działa.** Sender sprawdza rozmiar każdego pliku, pobiera całą kolekcję do katalogu tymczasowego i dopiero wtedy zaczyna wysyłkę.
- **Problem.** Teoretyczna granica dziesięciu lokalnych plików o rozmiarze zbliżonym do 1999 MB to około 20 GB dla jednego albumu. Dwa równoległe żądania mogą przekroczyć wolne miejsce na małym wolumenie. Wyliczenie wynika z kodu i limitów, bez pomiaru dużych transferów.
- **Najmniejsza poprawka.** Ograniczyć łączną ilość danych przygotowywanych w jednym żądaniu i zwalniać ukończone partie, gdy jest to zgodne z wynikiem dostarczenia. Przetestować na małym sztucznym limicie.
- **Skutek.** Przekroczenie miejsca może zakończyć także inne pobrania. [Przygotowanie albumu](post_data_sender.py#L114) · [Limity](media_policy.py#L7)

### 11. Długi opis może zostać odrzucony już po wysłaniu mediów

- **Co działa.** Dłuższy podpis przechodzi w osobną wiadomość. Tekstowy post również wysyłany jest przez `send_message`.
- **Problem.** Obie ścieżki wysyłają cały tekst bez kontroli granicy 4096 znaków po parsowaniu encji. W próbie offline tekst 4100 znaków dotarł w całości do atrapy metody. W ścieżce albumu prawdziwy błąd mógłby wystąpić dopiero po wysłaniu części materiału.
- **Najmniejsza poprawka.** Podzielić treść przed escapowaniem albo skrócić zgodnie z ustaloną polityką, zachowując link i kolejność. Uwzględnić Markdown, podpis i komentarze do wątku.
- **Skutek.** Dłuższy post nie ma pełnej odpowiedzi, a część mediów może już pozostać w czacie. [Wysyłka tekstu](post_data_sender.py#L220) · [Limit Telegrama](https://core.telegram.org/bots/api#sendmessage)

### 12. Błąd pobierania daje ciszę lub pozorny sukces

- **Co działa.** Gdy główny handler niczego nie zwraca, orkiestrator próbuje fallbacku. Bluesky potrafi zwrócić tekst posta bez mediów.
- **Problem.** Symulowany wyjątek ekstrakcji YouTube nie wywołał sendra ani odpowiedzi. Symulowana awaria playlisty Bluesky dała `post_type="text"` bez wideo, co z kolei wygląda dla sendra jak sukces.
- **Najmniejsza poprawka.** Zwrócić istniejący komunikat przy nieudanym pobraniu rozpoznanego posta. Dla Bluesky odróżniać post tekstowy od utraconego wideo. Powiązać status z decyzją o usunięciu źródła z punktu 5.
- **Skutek.** Użytkownik nie wie, czy bot podjął próbę albo czy odpowiedź tekstowa oznacza problem z mediami. [YouTube](handlers/youtube_handler.py#L33) · [Fallback](post_orchestrator.py#L23) · [Bluesky](handlers/bluesky_handler.py#L151)

### 13. Preflight yt-dlp używa rozmiaru z innego formatu i powtarza ekstrakcję

- **Co działa.** YouTube i Streamable robią osobny odczyt metadanych, a wrapper ponownie wywołuje ekstrakcję przy właściwym pobraniu.
- **Problem.** Bez informacji o wybranych strumieniach helper bierze pierwszy rozmiar z całej listy formatów. Próbka offline z pierwszym formatem 200 B, kolejnym 50 B i limitem 100 B dała odmowę bez powiązania z wyborem właściwego formatu. Drugi odczyt metadanych powtarza pracę na każdym zaakceptowanym pobraniu.
- **Najmniejsza poprawka.** Używać tylko rozmiaru wybranego formatu lub sumy wybranych strumieni. Nieznany rozmiar obsłużyć limitem pobierania. Ustalić długość i wybrany format w ramach jednej ekstrakcji, jeśli zachowa to obecne zachowanie obu handlerów.
- **Skutek.** Pobranie może zostać odrzucone przedwcześnie, a poprawne linki ponoszą koszt dodatkowej ekstrakcji. [Limit](yt_dlp_wrapper.py#L58) · [YouTube](handlers/youtube_handler.py#L33) · [Streamable](handlers/streamable_handler.py#L23)

### 14. Rozwiązywanie przodków zbyt długo blokuje pierwszą odpowiedź

- **Co działa.** Resolver buduje pełny łańcuch przed pierwszą wysyłką, a Mastodon rozwiązuje go także w dozwolonych grupach.
- **Problem.** Limit 512 przodków oznacza setki sekwencyjnych żądań. Kilka wolnych odpowiedzi już przesuwa wysyłkę, a długi łańcuch przez cały czas zajmuje ten sam worker.
- **Najmniejsza poprawka.** Obniżyć limit, dodać mały budżet czasu i podlinkować dalszą część istniejącą notką. Zachować kolejność i wykrywanie cykli.
- **Skutek.** Kilka długich wątków może zatrzymać obsługę innych czatów na długo. [Resolver](related_post_resolver.py#L62) · [Mastodon](handlers/mastodon_handler.py#L14)

### 15. Zarządzany Windows nie ogranicza retencji logów i pozostałości instalacji

- **Co działa.** Każdy zarządzany proces zapisuje do odrębnego `process.log`. Niepełne wydanie może zostać odsunięte do katalogu `.incomplete-…`.
- **Problem.** W przejrzanym kodzie wdrożeniowym nie ma retencji logów, katalogów instancji i nieudanych prób. Długi proces może rozbudowywać własny log, a kolejne nieudane instalacje zostawiają następne katalogi.
- **Najmniejsza poprawka.** Zapewnić limit lub rotację logów w miejscu, które zarządza procesem. Ustalić jawne sprzątanie nieaktywnych katalogów, z zachowaniem aktywnej i poprzedniej wersji.
- **Skutek.** Historia prób może zużyć miejsce potrzebne następnym pobraniom. [Niepełne wydania](scripts/deploy_windows.py#L223) · [Log procesu](scripts/deploy_windows.py#L290)

### 16. Zwykły CI ma uprawnienia do publikacji

- **Co działa.** Wspólna macierz testuje zmiany i, dla taga, publikuje paczki oraz obrazy.
- **Problem.** Job ma `contents: write` i `packages: write` również przy zwykłym pushu do `beta` lub `master`, choć kroki publikacji wtedy się nie wykonują.
- **Najmniejsza poprawka.** Oddzielić zakres uprawnień joba testowego od publikacji, zachowując niezależność platform i testy przed wydaniem.
- **Skutek.** Błąd lub przejęty skrypt w zwykłym CI ma szerszy zakres działania niż potrzebuje. [Uprawnienia workflow](.github/workflows/ci.yml#L10)

## Porządki

### 17. Dwie nieużywane ścieżki komplikują routing i obsługę plików

- **Co działa.** Bot rejestruje handler `test`, a w Booru istnieje opcjonalna gałąź konwersji WebM.
- **Problem.** Handler wykonuje tylko `pass`. Konwersję chroni stała ustawiona na `False`, bez konfiguracji i bez innych wywołań konwertera w repo. Gdyby tę gałąź włączyć, korzystałaby ze współdzielonego katalogu poza mechanizmem sprzątania yt-dlp.
- **Najmniejsza poprawka.** Usunąć oba nieużywane punkty i `file_converter.py`. Zachować dotychczasowe wysyłanie WebM i obsługę Booru. Sprawdzić referencje w kodzie i testach przed usunięciem.
- **Skutek.** Repo utrzymuje dodatkową rejestrację i obsługę plików bez aktywnego użytkownika. Szacunek po uwzględnieniu gałęzi uproszczonej to około 45–50 linii mniej, bez usuwania zależności. [Handler testowy](telegram_routes.py#L94) · [Gałąź WebM](handlers/booru_handler.py#L115) · [Konwerter](file_converter.py)

## Stan publikacji i zakres weryfikacji

- `origin/master` wskazuje `3d13ac4`, a `origin/beta` wskazuje `9195650` według `git ls-remote`. Porównanie treści wykazało zgodność lokalnych `media_policy.py` i `tests/test_media_delivery.py` ze zdalną poprawką. Różnice w dwóch pozostałych plikach dotyczą przykładowego taga w README i nazwy `demotywatory` w szablonie. Przy porządkowaniu gałęzi zachować lokalne dokumenty i te różnice, bez ponownego publikowania poprawki limitów. [Commit limitów](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/commit/3d13ac4d9ddaeb7df07a6a6d024bc7a9fe1ac3b3)
- **Wydanie `v1.0.1`** ma zakończony sukcesem workflow z pięcioma jobami i siedmioma artefaktami. GHCR pokazuje publiczne obrazy x64 i ARM64. Lokalny `v1.0.2` wskazuje `d8e471a` i nie ma odpowiadającego zdalnego taga. [GitHub Actions](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/actions/runs/46025541580) · [GHCR](https://github.com/McKeyPL/TelegramSocialMediaDownloaderBot/pkgs/container/telegramsocialmediadownloaderbot)
- **Testy offline:** 76/76 w istniejącym venv sąsiedniego klonu, obejmujące routing, media, outbound, start procesów, paczki i zarządzane wdrożenie. `pip check` przeszedł. Dodatkowe próby offline obejmowały wadliwą konfigurację, parser X, długi tekst, błąd pobrania YouTube i Bluesky, szacunek niepowiązanego formatu i wariant metadanych Deno.
- **Próby przed wydaniem:** świeża instalacja i migracja venv na Windows, testowy bot public/local, wideo lokalne powyżej 50 MB, album, ograniczenie czasu i rozmiaru, pliki po błędzie, ścieżka ze spacjami, rollback Windows oraz pobranie i start obu obrazów. Po zaliczeniu zapisać wyniki osobno dla każdej platformy i dokładnego SHA.
- **Poza weryfikacją:** live API Telegrama i serwisów społecznościowych, pełny transfer na produkcji, nowy build natywny, wykonanie Dockera oraz proces na `V:`. Udział `V:` nie był widoczny. Stan GHCR ustalono z publicznej strony wersji, bez wykonania `docker pull`.

**Werdykt.** Najpierw granica połączeń wychodzących i timeouty, następnie wspierany runtime, działający domyślny Compose i poprawna obsługa częściowego wyniku. [Priorytety i kryteria zamknięcia](TODO.md)

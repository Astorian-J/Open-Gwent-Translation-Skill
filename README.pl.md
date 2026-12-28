# Gwent Translation Skill

**[English](README.md)** | [中文](README.zh-CN.md) | **[Polski](README.pl.md)** | [Русский](README.ru.md)

> **Uwaga:** To jest polskie tłumaczenie dokumentacji, wygenerowane maszynowo i **wymagające korekty przez native speakera języka polskiego**. Narzędzie tłumaczy wyłącznie **angielski ↔ chiński** (EN↔CN) — nie obsługuje języka polskiego jako języka źródłowego ani docelowego. Najbardziej aktualna jest [wersja angielska](README.md).

> Dokładne dwukierunkowe tłumaczenie treści *Gwent: The Witcher Card Game* między angielskim a chińskim — oficjalna terminologia kart, nazwy talii społeczności, slang i naturalny ton graczy Bilibili. Działa z dowolnym agentem AI lub tłumaczem.
>
> **Nieoficjalne dzieło fanowskie — niezależne od CD PROJEKT RED, bez ich oficjalnego poparcia.** Teksty kart są pobierane w czasie budowy z publicznego api.gwent.one i nie są commitowane do tego repozytorium; pełne informacje o prawach autorskich/licencji — w [NOTICE](NOTICE).

Tłumaczenie maszynowe treści o Gwincie zawodzi w przewidywalny sposób: oficjalne nazwy kart są tłumaczone dosłownie, przydomki talii społeczności stają się nonsensem, angielski slang typu "on steroids" czy "sweet spot" zamienia się w bełkot, a cały tekst brzmi sztywno. Ten zestaw narzędzi rozwiązuje to trzywarstwowym potokiem, który blokuje dane kart, prowadzi retorykę i wyłapuje resztki.

## Możliwości

- **Dwukierunkowe i świadome kierunku** — EN→CN z tonem społeczności graczy Bilibili (krótkie, dosadne zdania, strona czynna); CN→EN w naturalny angielski zachowujący terminy społeczności i nie oflagujący angielskich nazw kart we własnym wyniku jako resztek. Kierunek to wymagany argument każdej komendy potoku (`--direction encn` / `cnen`); od niego zależą pakiet tłumaczenia, blokada terminów i bramka. Skrypty nie zgadują kierunku po tekście.
- **1381 kart zablokowanych dosłownie** — Oficjalna nazwa EN/CN każdej karty, kategoria, atrybuty (rzadkość / frakcja) i tekst zdolności są ładowane z oficjalnych danych CDPR i egzekwowane dosłownie. Dane kart nigdy nie są ponownie tłumaczone. Dane kart są pobierane w czasie instalacji (uruchom `install.sh` lub `scripts/build_effect_reference.py --fetch`); nie są commitowane do repozytorium — patrz NOTICE.
- **57 nazw talii społeczności + 197 terminów turniejowych** — Przydomki, których faktycznie używają chińscy gracze (大金北, 孽鬼跳松, 赤诚骑士北, 状态帝国...), nie tłumaczenia dosłowne.
- **Nieprzetłumaczone wyniki są blokowane** — `finish` odrzuca wynik, który nie jest tłumaczeniem: chiński tekst zostawiony w tłumaczeniu CN→EN, wynik EN→CN, który w większości pozostaje angielski (oceniane proporcjonalnie; znane luki patrz [AGENTS.md](AGENTS.md)), albo dosłowna kopia źródła. Sprawdzają to pełna bramka i bramka lite.
- **Wstrzykiwanie slangu i żargonu** — Angielski slang (op, brick, tutor, mulligan, on steroids, sweet spot...) jest wykrywany w źródle i wstępnie wstrzykiwany z docelowym tłumaczeniem, więc przestaje być bełkotem.
- **Zachowanie retoryki i tonu** — Metafory, hiperbola i sarkazm są tłumaczone przez *intencję*, nie słowo w słowo. "Loud design" nie stanie się "zbyt głośnym". Pakiet każe też tłumaczowi przeczytać cały tekst, zanim zacznie pisać, wyjaśnić, do czego odnosi się każda wzmianka, i pisać dla czytelnika w języku docelowym.
- **Trójwarstwowa obrona** — Warstwa twarda egzekwuje dane kart dosłownie; warstwa miękka prowadzi retorykę i styl; warstwa detekcji wyłapuje resztki i pominięte terminy na końcu.
- **Niezależne od agenta** — Każdy skrypt poza trzema skryptami budowania danych kart ma flagę `--json` z ujednoliconą kopertą `{success, exit_code, data, errors}` (`translate.py run` też jej nie ma). Działa z Claude Code, OpenClaw, Hermes lub dowolnym agentem. Tylko biblioteka standardowa Python 3.10+, zero zależności.

## Przed / Po

| Tekst źródłowy | Zwykłe tłumaczenie maszynowe | To narzędzie |
|---|---|---|
| This build's sweet spot is at 8 provisions — loud design, on steroids. | 这个构建在8人口有甜点位置——大声的设计，在类固醇上。 | 这套的**甜点位**就在 8 人口——**存在感太强**，简直**打了鸡血**。 |
| Devotion Knights is the meta pick, but it bricks without a tutor. | 奉献骑士是元选择，但没有家庭教师它会变砖。 | **赤诚骑士北**是版本答案，没**检索**就会**卡手**。 |

(Przykłady pokazują EN→CN, ponieważ narzędzie obsługuje angielski ↔ chiński.)

## Jak to działa

Deterministyczny potok dwuetapowy — `translate.py` — otacza każdy zautomatyzowany krok wokół jednego kroku tłumaczenia LLM, więc preprocessing i ostateczna bramka nie mogą zostać pominięte:

| Krok | Co się dzieje | Kto uruchamia |
|---|---|---|
| 1. Prepare | Ładuje referencje, blokuje terminy kart, wstrzykuje oficjalne efekty + podpowiedzi slangu, wyodrębnia szkielet formatu → tworzy pakiet tłumaczenia i wypisuje go | `translate.py prepare` (deterministyczne) |
| 2. Tłumaczenie | Ty lub Twój agent tłumaczycie, prowadzeni tabelą terminów z pakietu | Jedyny krok LLM |
| 3. Finish | Twarda bramka: resztki / nieprzetłumaczony wynik / autorytet terminów / Phase C / kompletność ponownie weryfikowane; BLOCKED = nie finalizuj | `translate.py finish` (deterministyczne) |

`auto_pipeline.py`, `phase_c_check.py`, `term_enforcer.py` i `completeness_guard.py` są teraz **wewnętrznymi krokami** `translate.py` — nie uruchamiaj ich ręcznie.

**Kierunek jest podawany jawnie, nie zgadywany.** Każda komenda potoku przyjmuje `--direction`: `encn` dla EN→CN, `cnen` dla CN→EN. Bez niej komenda kończy się kodem 2 (błąd argumentów, bez koperty JSON). `finish` odrzuca też pakiet przygotowany dla innego kierunku — przekazuj tę samą wartość obu komendom.

Dane kart są **zablokowane, nie sugerowane**: jeśli nazwa karty lub oficjalny efekt pojawia się w źródle, tłumaczenie musi użyć oficjalnej formy chińskiej. Nowe terminy społeczności przechodzą przez bufor weryfikacji (`pending_terms.md`) przed trwałym przyjęciem. Bufor to lokalne dane użytkownika: instalacja lub aktualizacja skillu nigdy go nie resetuje.

## Trzy poziomy: Pro / Lite / Flash

Umiejętność jest dostarczana w trzech poziomach, instalowanych razem przez `install.sh`.

W przypadku **krótkich treści czatu** — wiadomości grupowych, komentarzy na Discord / QQ / Kook, pojedynczych zdań — pełny potok to przesada. Umiejętność **lite** (`gwent-translation-lite`) uruchamia ten sam potok w wersji czatowej: **dwa polecenia wokół jednego przebiegu tłumaczenia**.

1. **`prepare --lite`** — zapisuje źródło i buduje pakiet wersji czatowej (blokady terminów oraz wskazówki dotyczące niejednoznaczności i slangu; sekcje artykułowe usunięte). `prepare` wypisuje pakiet (razem z tabelą blokad) bezpośrednio w wyniku polecenia.
2. **Tłumaczenie** — ten sam ton graczy Bilibili / native-player, oficjalne renderowanie kart i terminów. Najpierw przeczytaj całą wiadomość, pisz dla czytelnika w języku docelowym.
3. **`finish --lite`** — zapisuje tłumaczenie i uruchamia bramkę: tylko terminy / pozostałości / nieprzetłumaczony wynik / autorytet terminów. Naruszenia terminologiczne zawierają oficjalny rendering; naruszenie `untranslated` oznacza: przetłumacz od nowa.

Źródło bez podejrzanych nazw własnych ("gg wp") może pominąć prepare i przejść od razu do `finish --lite`. Obie komendy, tak jak pełny potok, wymagają `--direction`. Lite ponownie wykorzystuje `scripts/` i `references/` głównej umiejętności (zero duplikacji danych), więc działa w Claude Code, opencode i innych agentach.

| Treść | Umiejętność |
|---------|-------|
| Długie artykuły (raporty meta, propozycje BC, analizy kart) | `gwent-translation-pro` (pełny potok) |
| Wiadomości czatu, komentarze, pojedyncze zdania | `gwent-translation-lite` (bramka czatowa) |
| Czat na żywo, pełna prędkość — jedno przejście, samokontrola w turze, bez bramki maszynowej | `gwent-translation-flash` (kierunek z prośby użytkownika lub z języka zdań; odpowiedź tylko w języku docelowym; najpierw tabela; twarde wyzwalacze wymuszają lookup pełnego korpusu) |

**flash** nie ma własnej bramki: model stosuje reguły i w tej samej turze sprawdza własny szkic. Kierunek bierze z prośby użytkownika ("翻成英文") albo, gdy nie została podana, z języka, w którym napisane są zdania — nigdy z nazw kart; odpowiedź jest wyłącznie w języku docelowym, nawet jeśli pisano po chińsku. Nazwy kart, nazwy talii, terminy i slang spoza tabeli są przed użyciem sprawdzane w pełnym korpusie (`lookup.py`): w CN→EN (nazwy już zapisane po angielsku w źródle są kopiowane bez zmian), w EN→CN — po trafieniu w twardy wyzwalacz. Ta samokontrola to dyscyplina modelu, nie bramka maszynowa: gdy tłumaczenie ma znaczenie, użyj lite lub pro.

Wszystkie trzy poziomy instalują się razem przez `install.sh`. Interfejs agenta Lite: [`lite/AGENTS.md`](lite/AGENTS.md).

## Uwaga o zużyciu tokenów

Narzędzie wstrzykuje zablokowaną tabelę terminów, oficjalne efekty kart i podpowiedzi slangu, aby zapewnić dokładność. Pełny przebieg (prepare → tłumaczenie → finish) przetwarza około **30–60K tokenów** w zależności od długości artykułu — około **3× zwykłego tłumaczenia** (zmierzone ~31K na średnim artykule BC; sama tabela terminów to ~6K, większość to artykuł + dokumenty referencyjne). Ponieważ większość potoku jest mechaniczna (blokowanie terminów, detekcja resztek, sprawdzanie formatu), działa dobrze na **tańszych modelach lub w darmowym pakiecie** (Claude Haiku/Sonnet, GPT-4o-mini, DeepSeek itd.) lub dowolnym agencie z darmowym limitem — nie potrzebujesz najdroższego modelu.

*Liczba tokenów na podstawie pomiaru wstrzykiwania w fazie pre na rzeczywistym artykule BC; rzeczywiste użycie zależy od długości artykułu.*

## Szybka instalacja

```bash
curl -fsSL https://raw.githubusercontent.com/Astorian-J/Open-Gwent-Translation-Skill/main/install.sh | bash
```

Lub sklonuj ręcznie — po tym MUSISZ uruchomić `install.sh`. Baza danych kart (`card_names_4lang.json`, `effect_text.json`) to dane chronione prawem autorskim CDPR i **nie znajdują się w repozytorium**; `install.sh` buduje je lokalnie. Bez tego skill nie może blokować nazw kart:

```bash
git clone --depth 1 https://github.com/Astorian-J/Open-Gwent-Translation-Skill.git
cd Open-Gwent-Translation-Skill
bash install.sh
```

Wymaga Python 3.10+. Brak zewnętrznych zależności.

## Aktualizacja

Samego `git pull` nie wystarczy: aktualizuje tylko **pro**. Lite i flash to zwykłe kopie `lite/*.md` i `flash/*.md`, a reguły flash zależą od bieżącego `lookup.py` — dlatego pro trzeba zaktualizować jako pierwsze.

Najprostszy sposób to ponowne uruchomienie `install.sh` (ta sama komenda co wyżej): robi fast-forward istniejącego klonu pro, przebudowuje dane kart i odświeża kopie lite / flash. Twój bufor weryfikacji `pending_terms.md` zostaje. Przed ponownym uruchomieniem przeczytaj poniższą uwagę o kopiach zapasowych.

Ręcznie:

```bash
cd ~/.claude/skills/gwent-translation-pro     # lub użyty wcześniej INSTALL_DIR
git pull --ff-only                            # 1. najpierw pro: skrypty, dokumentacja, lookup.py
mkdir -p ../gwent-translation-lite ../gwent-translation-flash
cp lite/*.md ../gwent-translation-lite/       # 2. lite
cp flash/*.md ../gwent-translation-flash/     # 3. flash
```

Te kroki nie przebudowują danych kart. Po aktualizacji gry z nowymi kartami uruchom ponownie `install.sh` albo wykonaj `python3 scripts/build_card_names_reference.py` i `python3 scripts/build_effect_reference.py` (czytają lokalną bazę kart; dodaj `--fetch`, aby pobrać dane z api.gwent.one).

Jeśli fast-forward się nie powiedzie (albo katalog nie jest klonem gita), `install.sh` usuwa katalog pro i klonuje go ponownie z GitHuba. Przenoszone są tylko `pending_terms.md` i `pending_terms.auto.md` — inne lokalne zmiany wcześniej skopiuj w bezpieczne miejsce. Trzymaj tę kopię poza katalogiem skills albo przynajmniej nie pod nazwą zaczynającą się od `gwent-translation-`: przy każdym uruchomieniu `install.sh` usuwane są sąsiednie katalogi z tym prefiksem, które nie są jednym z trzech poziomów.

## Co nowego

Aktualna wersja: **v1.0.8** (2026-12-28). Co się zmieniło od v1.0.7: w chińskim oryginale nazwa, która występuje tylko wewnątrz dłuższej nazwy, nie jest już blokowana osobno — 狮鹫学派猎魔人 blokował też Cat Witcher, a stara nazwa 雷吉斯的鸣镝动怒 blokowała Patricidal Fury — a nazwa karty z literówką (尖瞟女海妖) blokowała też Little Havfrue i Siren, które w niej leżą — więc poprawne tłumaczenie na angielski nie jest odrzucane z powodu jej braku. Nazwa karty złożona wyłącznie ze znaków chińskich, o długości siedmiu znaków lub więcej, z literówką jest teraz również znajdowana. W v1.0.7 Melitele deck i Temple deck to dwie różne talie. Melitele deck to 女神北, talia zbudowana na jednostce 梅里泰莉; Temple deck to 神庙北, talia zbudowana na artefakcie 梅里泰莉神庙. W tabeli slangu obie były jednym wierszem (神庙北 dla obu), więc bramka blokowała poprawne 女神北 dla talii Melitele i w ogóle nie znała Temple deck. Karta o podobnej nazwie jest blokowana też wtedy, gdy źródło pisze ją małymi literami (melitele is so strong), tak samo jak przy zapisie z tabeli: wymagana jest oficjalna nazwa chińska, a napisanie drugiej karty jest zgłaszane jako wrong card (wcześniej obie sytuacje przechodziły). Dotyczy to 15 nazw własnych gry oraz kart i talii nazwanych od nich; zwykłe słowo małymi literami (scout, siege) nadal jest słowem. Po aktualizacji pro skopiuj pliki lite i flash. W v1.0.6 karty o nazwach zawierających te same słowa przestały być mylone: Melitele to jednostka 梅里泰莉, a Temple of Melitele to artefakt 梅里泰莉神庙, dwie różne karty; paczka tłumaczeniowa (pro i lite) ma sekcję Look-alike Card Names, a tabela skrócona we flash ma taką samą; bramka zgłasza wrong card w obu kierunkach; gdy chińskie źródło podaje 梅里泰莉神庙 bez wersji, po angielsku trzeba napisać pełną nazwę wersji. W v1.0.5 tabele terminów podają dwa zapisy, które bramka przyjmuje (thin to 抽滤 / 压缩, cost/fee (SY Tribute) to 献金), a bramka zgłasza mniej (dosłownie kopiowany oficjalny tekst zdolności; 抽滤牌组). W v1.0.4 bramka zaczęła zgłaszać dwukropek ASCII zaraz po znakach chińskich oraz dwukropek o pełnej szerokości w tłumaczeniu na angielski (ten drugi tylko w pełnej bramce); w v1.0.3 bramka przestała zgłaszać 力量 w oficjalnej nazwie karty 巨人力量腰带 jako zabroniony termin; w v1.0.2 reguła o myślnikach i dwukropkach dostała wyjątki; w v1.0.1 naprawiono błąd składni, przez który testy regresyjne nie uruchamiały się w Pythonie 3.10 i 3.11. Najważniejsze zmiany w v1.0.0 (pierwsza wersja z numerem):

- `prepare` od razu wyświetla pakiet tłumaczenia; pakiet ma nową sekcję „Context & Expression”: najpierw przeczytaj cały tekst i używaj tych samych nazw.
- Naprawiona grupa fałszywych blokad bramki w obu kierunkach (liczba mnoga nazw kart, `no-unit`, wyrażenia będące nazwami talii, skróty frakcji w nazwach talii, chińskie pseudonimy talii przy tłumaczeniu na angielski).
- Nowe blokady: nieprzetłumaczone skróty kart i frakcji (`GN`, `NR`, `SK` …) w tłumaczeniu oraz krótkie pseudonimy talii niezgodne z tabelą terminów.
- Usunięto opcje `--date` / `--type` i część nieużywanych skryptów — stare polecenia z tymi opcjami teraz kończą się błędem; wszystkie polecenia używają `python3`.

Notatki o każdej wersji: [RELEASE_NOTES.md](RELEASE_NOTES.md) i strona [Releases](https://github.com/Astorian-J/Open-Gwent-Translation-Skill/releases). Szczegóły każdej zmiany są w [references/changelog.md](references/changelog.md) (po chińsku).
Zainstalowaną wersję sprawdzisz poleceniem `git -C ~/.claude/skills/gwent-translation-pro describe --tags`. Wynik dokładnie `v1.0.8` oznacza tę wersję; przyrostek taki jak `-3-g1a2b3c4` oznacza, że w klonie są nowsze commity.

## Użycie

```bash
# Kierunek jest wymagany: encn = EN→CN, cnen = CN→EN.
# 1. Prepare — zbuduj pakiet tłumaczenia (zablokowane terminy, oficjalne efekty, reguły stylu)
python3 scripts/translate.py prepare source.md --direction encn

# 2. Przetłumacz używając wygenerowanego source.pack.md (jedyny krok LLM), zapisz do translated.txt

# 3. Finish — twarda bramka; tłumaczenie nie jest ostateczne, dopóki to nie przejdzie (PASS)
python3 scripts/translate.py finish translated.txt --source source.md --direction encn

# Ponowne sprawdzenie gotowego tłumaczenia: prepare + finish jedną komendą
python3 scripts/translate.py run source.md --translated translated.txt --direction encn
```

Dla CN→EN przekaż `--direction cnen` obu komendom. Komenda bez `--direction` kończy się kodem 2 i nie wypisuje koperty JSON. Dodaj `--json` do `prepare` lub `finish`, aby uzyskać wyjście czytelne maszynowo (`run` nie ma `--json`). Pełny interfejs agenta: [AGENTS.md](AGENTS.md).

## Struktura plików

```
gwent-translation-pro/
├── SKILL.md                 # Claude Code workflow + constraints
├── AGENTS.md                # Agent-agnostic interface (commands / JSON / exit codes)
├── install.sh               # One-line installer
├── RELEASE_NOTES.md         # Co się zmieniło w każdej wersji (dla użytkowników)
├── references/              # 24 reference & data files
│   ├── card_overrides.md       # Hand-maintained card aliases / renamed (committed)
│   ├── card_names_4lang.json   # Card names EN<->CN (build-time, gitignored)
│   ├── card_meta.json          # Card type / leader metadata (committed)
│   ├── terminology_map.md       # EN->CN terminology
│   ├── reverse_terminology_map.md  # CN->EN terminology
│   ├── keywords_map.md          # Keyword translations
│   ├── category_map.md          # Card categories (relict, construct...)
│   ├── card_attributes_map.md   # Rarity + faction names / aliases
│   ├── competitive_terms.md     # 57 deck names + 197 competitive terms / slang
│   ├── slang_map.md             # Slang / jargon hints (op, brick, tutor...)
│   ├── effect_text.json         # official ability text (build-time, fetched; see NOTICE)
│   ├── cn_fuzzy_fixes.md        # Chinese typo / abbreviation fixes
│   ├── correction_guide.md      # Translation rules
│   ├── common_pitfalls.md       # Common mistakes
│   ├── style_reference.md       # Style + rhetoric guidelines
│   ├── style_fingerprint.md     # Author style markers
│   ├── ambiguous_names.md       # Disambiguation (63 groups, machine-verified)
│   ├── version_map.md           # Version-specific terms
│   ├── phase_c_checklist.md     # Self-check rules
│   ├── translation_workflow.md  # Optional workflow background
│   ├── term_decisions.md        # Terminology ruling log
│   ├── pending_terms.md         # Terms awaiting review (runtime data, gitignored)
│   ├── pending_terms.template.md # Tracked template; installs seed the buffer from it
│   └── changelog.md             # Update history
├── lite/                    # Wersja lite — tłumaczenie czatu
│   ├── SKILL.md                 # Umiejętność lite (tłumaczenie czatu)
│   └── AGENTS.md                # Interfejs niezależny od agenta
├── flash/                   # Wersja flash — czat na żywo (jedno przejście)
│   └── SKILL.md                 # Umiejętność flash
└── scripts/                 # 15 scripts + shared core
    ├── translate.py             # Main entry: prepare→translate→finish pipeline
    ├── auto_pipeline.py         # Pre-processing (internal to translate.py)
    ├── check_translation.py     # Residue + untranslated output + slang + structure checks
    ├── completeness_guard.py    # Final gate
    ├── phase_c_check.py         # Self-check
    ├── term_enforcer.py         # Card data verification
    ├── context_lock.py          # Context / abbreviation lock
    ├── effect_verifier.py       # Official effect text check
    ├── build_effect_reference.py      # Build effect_text.json (fetch-at-build: online/offline)
    ├── build_card_names_reference.py  # Build card_names_4lang.json (--check: patch diff mode)
    ├── build_card_meta.py       # Build card_meta.json (reproducible, byte-identical)
    ├── lookup.py                # Term + card lookup (md tables + full 1381-card corpus)
    ├── learn.py                 # Learn new terms
    ├── health_check.py          # Integrity check (129 PASS)
    ├── test_rebuild.py          # Behavior regression suite (77 tests)
    └── _shared.py               # Shared logic (TermAuthority, run_utf8)
```

## Najważniejsze terminy

Mała próbka — pełny zestaw znajduje się w `references/`.

**Nazwy talii** (rozpoznawane przez społeczność):

| Angielski | Chiński |
|---|---|
| Devotion Knights | 赤诚骑士北 |
| GN Movement | 孽鬼跳松 |
| Aristocrats | 状态帝国 |
| Lined Pockets Crimes | 罪行迪迦 |
| Blaze of Glory Eist Warriors | 荣耀圣焰征战 |

**Aliasy frakcji**: Northern Realms → 北, Skellige → 岛, Monsters → 怪, Nilfgaard → 帝, Scoia'tael → 松, Syndicate → 迪迦.

## Użytkownicy Claude Code

Zainstaluj w `~/.claude/skills/gwent-translation-pro/` i uruchom ponownie Claude Code. Wyzwalacze: `/gwent-translation-pro`, "Gwent translation", "昆特牌翻译", "meta report translation", "平衡委员会". Jak zaktualizować zainstalowaną kopię — patrz [Aktualizacja](#aktualizacja).

Skrypt `install.sh` instaluje **jednocześnie wszystkie trzy poziomy**: umiejętność główną (`gwent-translation-pro`), `gwent-translation-lite` i `gwent-translation-flash`. Wersja lite uruchamia się przy tłumaczeniu czatu / krótkich treści ("昆特聊天翻译", "Gwent chat translation" — np. prośby w stylu "翻一下这句"); wersja flash — gdy liczy się szybkość czatu na żywo ("昆特秒翻", "gwent flash translate").

## Współtworzenie

1. Sforkuj repozytorium
2. Dodaj lub zaktualizuj terminy w `references/`
3. Nowe terminy społeczności muszą przejść przez `pending_terms.md`
4. Uruchom `python3 scripts/health_check.py` przed przesłaniem
5. Otwórz pull request

## Licencja

Zobacz [LICENSE](LICENSE).

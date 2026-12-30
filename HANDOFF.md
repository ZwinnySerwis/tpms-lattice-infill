# Handoff

## 2026-12-28

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Zaprojektowanie i wygenerowanie w 100% samonośnej, łatwej w druku 3D struktury wypełnienia bryły (FDM: `sheet`, SLA/SLS: `lattice`) bez mostków wewnętrznych, bez kątów `<45°` względem podłoża i bez ścian wertykalnych.

### Closed decisions
- Przestrzeń robocza: `C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill` (lokalne repo Git, gałąź `master`).
- Podział technologiczny: FDM → `sheet`, SLA/SLS → `lattice`.
- Kryteria drukowalności: 100% samonośne, brak mostków wewnętrznych, brak kątów `<45°` względem podłoża, ściany wertykalne nieakceptowalne (wymaga doprecyzowania, czy chodzi dosłownie o zakaz pionu `90°`, czy o ściany poziome `0°`).
- Zainstalowano wtyczkę **CAD and Simulation** (`v0.6.20`); kernele open-source (Build123d/OCCT) i sidecar viewer nie są jeszcze zainstalowane.
- 3 koncepcje startowe Michała: `tpms_Woven.step`, `tpms_X.step` (oba na Pulpicie, eksport z SolidCraft, ~12.5 MB, ok. 40×40×40 mm) oraz spirala Archimedesa startująca od wartości ujemnej przy pierwszym przecięciu z dodatnią, wyciągnięta z obrotem pod kątem 45° (stałe 45° na skrzydłach, uwaga na mały poziomy grzbiet i pionowy skręcony rdzeń na osi Z).

### Done
- Utworzono strukturę katalogów i repozytorium Git (`README.md`, `.gitignore`, `docs/`, `src/`, `input/`, `output/`, `tests/`).
- Sprawdzono gotowość wtyczki CAD (`gemcad_status`) i zlokalizowano `C:\Users\Kleszcz\Desktop\tpms_Woven.step` oraz `C:\Users\Kleszcz\Desktop\tpms_X.step`.
- Przeprowadzono wstępną burzę mózgów: zdiagnozowano czemu klasyczne TPMS łamią regułę 45° oraz zaproponowano kierunki dla SLA/SLS (rozciągnięty w Z Diamond / BCC / Rhombic Dodecahedron / Cubic `[111]` pod 45°–50°, podwójna helisa) i FDM (kafelkowana przeciwbieżna helikoida stożkowa, powłoki `{111}` / Miura-ori / 3D Chevron pod 54.7°, gotycki TPMS).

### Next
- Doprecyzować kryterium „ścian wertykalnych” (zakaz pionu `90°` vs poziom `0°`) oraz cel mechaniczny wypełnienia (sztywność/masa, elastyczność/TPU, przepływ/ciepło, szybkość druku).
- Wybrać stos narzędziowy (open-source Build123d/OCCT + Python/trimesh przez `gemcad_setup` vs lokalny CAD komercyjny / SolidCraft).
- Przenieść/skopiować `tpms_Woven.step` i `tpms_X.step` do `input/` i policzyć analizę kątów ścianek (histogram zwisów).
- Zbudować pierwszy parametryczny prototyp generatora w `src/` z weryfikacją geometrii w `tests/`.

### Read next
- `README.md` — struktura katalogów projektu.
- `C:\Users\Kleszcz\Desktop\tpms_Woven.step` — pierwszy referencyjny model lattice Michała (SolidCraft, ~12.5 MB).
- `C:\Users\Kleszcz\Desktop\tpms_X.step` — drugi referencyjny model lattice Michała (SolidCraft, ~12.5 MB).

### Git
- Branch: `master`
- Last commit: `a335599 Add initial handoff briefing for next agent` (kolejny commit dopisuje URL zdalnego repo)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: doprecyzowania kryterium ścian wertykalnych i celu mechanicznego, wyboru stosu CAD/Python oraz analizy tpms_Woven.step i tpms_X.step.

---

## 2026-12-29

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Zaprojektowanie i zoptymalizowanie w 100% samonośnego metamateriału wypełnienia 3D (FDM: `sheet`, metal SLM / SLA / SLS: `lattice`) pod **maksymalizację sprężystości i udarności** w materiałach kruchych przy udarze (**PETG** oraz **metal SLM**) — bez mostków wewnętrznych, bez zwisów `<45°` (`∧` zamiast `∩`), z eliminacją/minimalizacją ścian pionowych `90°`.

### Closed decisions
- Cel mechaniczny: **sprężystość i wysoka udarność (odporność na mikrowady)**, nie sztywność. Materiały docelowe: **PETG (FDM)** i **metal SLM** (stąd rygorystyczne kryteria `<45°` bez podpór wewnętrznych).
- **Korekta mechaniki pękania (twarda reguła):** nie wystarczy duże pole pod wykresem $\int\sigma\,\mathrm{d}\varepsilon$ — dla kruchych druków PETG/SLM z mikroporami kluczowy jest **łagodny, płaski początek krzywej $\sigma(\varepsilon)$** (niski $E^*$, „miękkie wejście”), długie rozpiętości między węzłami i brak ostrych karbów (zaokrąglenia wewnętrzne).
- Zaakceptowane kierunki geometryczne dla kratownic: **rozciągnięcie w osi Z** (`α ≈ 1.5–1.7`, bo przekątna sześcianu to tylko `35.26°`), **przekrój rombowy/łzowy `◇`/`∧`** z łagodnym promieniem (usuwa brzuch `<45°` i pionowe boki `90°`) oraz **pary komórek prawo/lewoskrętnych** (znoszą moment globalny, pozwalają na *chiral twist buckling*, Fang et al. *Nature* 2025 `10.1038/s41586-025-08658-z`).
- Zainstalowano lokalny stos open-source w `${GEMCAD_DATA_DIR}/venv` (`C:\Users\Kleszcz\.gemini\antigravity\plugin_data\cad\venv`): `build123d 0.12.0`, `cadquery-ocp 7.9.3.1.1`, `trimesh 5.1.1`, `manifold3d 3.5.4`, `numpy`, `scipy`, `matplotlib`, `ezdxf`.
- Duże binarne eksporty `output/**/*.stl`, `output/**/*.step`, `output/**/*.3mf` są ignorowane w `.gitignore` (odtwarzalne ze skryptów w `src/`), bo `04_lattice_chiral_x_diamond.stl` miał `104 MB` (> limit 100 MB GitHub).

### Done
- Skopiowano i zbadano bazowe modele Michała z SolidCraft: `input/tpms_Woven.step` i `input/tpms_X.step` (oba to chiralne `lattice` z ramionami S-kształtnymi; w `tpms_Woven.step` wykryto pozostały sześcian `Solid_46` `64 000 mm³`; oba miały ~`34%` zwisów w dół w paśmie `30–45°`, `p5 ≈ 33°` przez kąt przekątnej sześcianu `35.26°`).
- Wygenerowano 4 prototypy 3D (`src/generate_sheet_prototypes.py`, `src/generate_chiral_x_diamond.py`) + raporty kątów (`output/prototypes/sheet_stats.json`, `chiral_x_stats.json`) + podglądy PNG (`01..04_preview.png`):
  - `01_sheet_tiled_helicoid`: gęstość `29.6%`, `45–75° = 87.4%`, `85–90° = 1.7%`, zwis dół `<45° = 7.1%` (`p5 = 40.1°`)
  - `02_sheet_miura_accordion`: gęstość `19.9%`, `45–75° = 84.3%`, `85–90° = 2.4%`, zwis dół `<45° = 11.5%` (`p5 = 29.8°`, watertight)
  - `03_sheet_gothic_tpms`: gęstość `16.8%`, `45–75° = 52.9%`, `85–90° = 13.6%`, zwis dół `<45° = 8.1%` (watertight)
  - `04_lattice_chiral_x_diamond`: gęstość `4.6%`, `45–75° = 89.9%`, `85–90° = 2.2%`, zwis dół `<45° = 4.1%` (`p5 = 47.1°`!)
- Zbudowano działającą 100% offline przeglądarkę 3D WebGL (`viewer/lattice_viewer.html` + `viewer/viewer_data.js`, `9.09 MB`, zero CDN) z mapą kątów (`<45°` czerwony, `45–75°` zielony, `75–90°` niebieski) i suwakiem cięcia warstwowego Z.

### Next
- Zebrać feedback Michała po obejrzeniu 4 prototypów w `viewer/lattice_viewer.html` — wybrać 1–2 faworytów (osobno pod FDM `sheet` i SLM `lattice`).
- Dopracować wybrane geometrie pod realne parametry PETG (dysza `0.4 mm`, ściana `0.8–1.2 mm`) i SLM metal:
  - w `04_lattice_chiral_x_diamond`: zastąpić kuliste węzły (`Sphere`) węzłami stożkowo-rombowymi `◇` (zbije zwis `<45°` z `4.1%` do ~`0%`) i naprawić czystą unię siatki (obecny STL po `manifold3d` ma mikroszczeliny siatki; zrobić czystą 1-bryłową siatkę watertight).
  - w `01_sheet_tiled_helicoid`: rozrzedzić gęstość (`~12–18%`, większy skok `lam`) i domknąć 1 mikroszczelinę na szwie `r=0`.
  - w `02_sheet_miura_accordion`: zaostrzyć lekko grzbiety fałd lub wydłużyć `Lz`, aby zbić zwis `<45°` poniżej `3%`.
- Wygenerować testowe kostki gotowe do druku (PETG / SLM) i opcjonalnie uruchomić porównawczą symulację FEA (ugięcie, początkowy moduł $E^*$, koncentracja naprężeń von Misesa).

### Read next
- `viewer/lattice_viewer.html` — interaktywny podgląd 3D wszystkich 4 prototypów (offline).
- `output/prototypes/sheet_stats.json` i `output/prototypes/chiral_x_stats.json` — pełne metryki kątowe i gęstości.
- `src/generate_sheet_prototypes.py` — generator 3 powłok `sheet` (Marching Tetrahedra w NumPy).
- `src/generate_chiral_x_diamond.py` — generator kratownicy `04 Chiral X-Lattice v2` w Build123d.

### Git
- Branch: `master`
- Last commit: `e857d4d Add STEP analysis, 4 elastic lattice/sheet prototypes, and offline 3D viewer` (kolejny commit dodaje wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-29) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: omówienia mojego wyboru 1–2 faworytów po obejrzeniu viewer/lattice_viewer.html i dopracowania ich parametrów pod PETG (FDM) oraz metal SLM.

---

## 2026-12-29 16:53

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Dokończenie fazy doboru i parametryzacji w 100% samonośnych, wysoce sprężystych i udaroodpornych struktur wypełnienia 3D dla **PETG (FDM)** i **metalu SLM** (bez mostków `<45°`, minimalizacja pionu `90°`, płaski początek krzywej $\sigma(\varepsilon)$) oraz przejście do generowania produkcyjnych próbek STL/STEP i weryfikacji FEA.

### Closed decisions
- **Zatwierdzone parametry 4 obecnych rodzin (Michał uznał je za wystarczająco dopracowane na tym etapie):**
  1. **OGD v2 (`Sheet` i `Skeletal`):** 2-członowy przekątny Schwarz-D $C_k(x-y)S_k(z)+S_k(x+y)C_k(z)$, **`2×2`, `α_z = 1.50×`, `k = 1.00`, `gothic = 0.00`, `thick = 2.7 mm`** (2 niezależne otwarte labirynty `50/50`). *(Uwaga: w `parametric_studio.html` zapisać te zaktualizowane defaults z ostatniego zrzutu — obecnie w pliku są jeszcze `α_z=1.75, gothic=0.55, thick=3.0`.)*
  2. **Voronoi D1/D2 — WYŁĄCZNIE `Skeletal`** (`Sheet` odrzucony przez Michała!): baza **`Pręty D1/D2`**, metryka **`L2 (gładka)`**, **`wz = 0.80`, `α_z = 1.75×`, `thick = 3.0 mm`**. *(Zaktualizować defaults w `parametric_studio.html`, gdzie jeszcze jest `Sheet` + `Stożek`.)*
  3. **Chiral X:** `Romb ◇`, `2×2` przeciwbieżne, **`α_z = 1.50×`, `swirl = 4.2 mm`, `w = 2.5 mm`, `h = 2.8 mm`, `smin = 1.6 mm`**.
  4. **Chiral Woven (Faworyt #1 Michała — „woven całkowicie wymiata”):** prawdziwa topologia z naprawionego `input/tpms_Woven.step` (`142 KB`, 36 czystych łuków toroidalnych — 4 łuki na komórkę omijające środek **bez węzła centralnego**, 2× dłuższa swobodna droga ugięcia). Zapisane parametry: `Romb ◇`, `2×2` przeciwbieżne, **`α_z = 1.50×`, `bow = 10.0 mm`, `w = 2.5 mm`, `h = 2.8 mm`**.
- **Odkryty nowy kandydat TPMS (#1 w benchmarku 12 rodzin): Oktaedryczny / Ostry Schwarz-P (`Tri-Schwarz-P`: $T(x)+T(y)+T(z)=0$, orientacja `[001]`)** — bez rozciągania (`α_z = 1.00`) 100% faset ma `54.7°`, a przy lekkim `α_z = 1.20` osiąga **`91.8%` (`Sheet`) / `95.9%` (`Skeletal`) w `45–75°`**, tylko **`0.8–1.4%` pionu `85–90°`**, **`0.9–3.5%` zwisów `<45°`** (`p5 = 50.0°`) i **2 niezależne labirynty `50/50`**!
- **Odrzucone kierunki TPMS (przetestowane numerycznie, nie wracać):** obrócony `[111]` `Tri-P` (`16.2%` poziomych sufitów `0°`), `Tri-I-WP`, `Tri-Split-P`, `Tri-FRD`, `Tri-Lidinoid`, `Tri-Neovius [111]`, `Twisted Tri-P`.

### Done
- Zaktualizowano `viewer/lattice_viewer.html` o przełącznik **Perspektywa / Ortogonalny** oraz interaktywny **ViewCube** (`3×3` strefy na ścianach/krawędziach/narożnikach) i dodano 5. model (`viewer_data.js`, `10.38 MB`).
- Zbudowano 100% offline **Parametryczne Studio 3D** (`viewer/parametric_studio.html`) z przeliczaniem Marching Tetrahedra na żywo w JS, suwakami parametrów, `ViewCube`, rzutem ortogonalnym, mapą kątów, suwakiem cięcia Z oraz przyciskiem **`⬇ Pobierz aktualny STL`**.
- Naprawiono `Chiral X` (`04`) i zbudowano czysty 1-bryłowy SDF (`src/generate_chiral_lattices.py`, `watertight = True`, `components = 1`).
- Zbadano naprawiony `input/tpms_Woven.step` (`142 KB`, 36 czystych łuków `TORUS` `R=56 mm, r=3.75 mm`, otwór centralny `Ø 16.5 mm`, zero węzła centralnego) i odwzorowano dokładnie tę topologię w `Chiral Woven` w `parametric_studio.html`.
- Przebudowano `OGD` na 2-członowy przekątny Schwarz-D (spadek zwisów `<45°` z `9.7%` → `4.5%`, `p5 = 46.5°`) i `Voronoi` na `Pręty D1/D2` (usunięcie poziomych czerwonych poprzeczek; `d<45° = 3.9%`, `p5 = 47.7°`).
- Przeprowadzono benchmark numeryczny 12 nowych rodzin TPMS — wyłoniono **faworyta `Tri-Schwarz-P`** (plus opcjonalnie `Tri-Gyroid` i `Tri-Fischer-Koch S`).

### Next
- Potwierdzić z Michałem dodanie **`Tri-Schwarz-P`** (oraz opcjonalnie **`Tri-Gyroid`**) jako nowych zakładek z suwakami do `viewer/parametric_studio.html`.
- Zaktualizować w `viewer/parametric_studio.html` zapisane domyślne presety z ostatnich zrzutów Michała:
  - `OGD`: `az = 1.50`, `k = 1.00`, `gothic = 0.00`, `thick = 2.7`
  - `Voronoi D1/D2`: `base = "struts"`, `metric = "l2"`, `mode = "skel"`, `wz = 0.80`, `az = 1.75`, `thick = 3.0` (usunąć lub ukryć nielubiany `Sheet` jeśli Michał potwierdzi)
- Przejść do generowania produkcyjnych próbek testowych wysokiej rozdzielczości (`.STL`/`.STEP`) dla faworytów (**`Chiral Woven`**, **`Tri-Schwarz-P`**, **`OGD v2`**, **`Voronoi Skeletal`**) wyskalowanych pod realne PETG (dysza `0.4 mm`) i metal SLM, oraz uruchomić porównawcze testy ugięcia/naprężeń w FEA (CalculiX).

### Read next
- `viewer/parametric_studio.html` — interaktywne studio 3D z suwakami (główne narzędzie pracy).
- `input/tpms_Woven.step` — naprawiony referencyjny model Michała (36 łuków toroidalnych bez węzła centralnego).
- `src/generate_sheet_prototypes.py` i `src/generate_chiral_lattices.py` — generatory wysokiej rozdzielczości (Python + NumPy + Marching Tetrahedra).
- `output/prototypes/03_ogd_v2_diamond_preview.png`, `06_strut_voronoi_diamond_preview.png`, `05_preview.png` — podglądy kontrolne.

### Git
- Branch: `master`
- Last commit: `1a4a7ad Add parametric 3D studio, OGD v2, Strut-Voronoi, clean Chiral X/Woven, and fixed tpms_Woven` (kolejny commit dopisuje ten wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-29 16:53) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: dodania Tri-Schwarz-P (i opcjonalnie Tri-Gyroid) do viewer/parametric_studio.html, zapisania zaktualizowanych presetów OGD i Voronoi Skeletal oraz przejścia do próbek pod PETG i SLM.

---

## 2026-12-30

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Dokończenie dostrajania w 100% samonośnych, sprężystych i udaroodpornych struktur wypełnienia 3D (`40×40×40 mm` + opcjonalny `baseplate 4 mm` → `40×40×44 mm`) dla **PETG (FDM)** i **metalu SLM**, wyeksportowanie produkcyjnych próbek STL i przeprowadzenie porównawczych testów druku / FEA (płaski początek $\sigma(\varepsilon)$, minimalna koncentracja naprężeń, brak dużych czerwonych pól mostków `<45°`).

### Closed decisions
- **7 rodzin parametrycznych w `viewer/parametric_studio.html`**, wszystkie kafelkowane w stałej bryle testowej **`40×40×40 mm`** (`1×1 / 2×2 / 3×3`, `X,Y ∈ [-20, 20]`, `Z ∈ [0, 40]`):
  1. **Ostry Schwarz-P (`tri_p`)**
  2. **Ostry Diament (`ogd`)** *(przemianowany z `OGD · Diament TPMS` dla spójności nazw)*
  3. **Ostry Gyroid (`tri_gyroid`)** — z tłumieniem członów Z (`γ_z`, dom. `0.55`) i ostrzeniem kalenic (`1 − 0.85·gothic`, dom. `gothic = 0.85`, `k = 0.00`)
  4. **Ostry Fischer-Koch S (`tri_fks`)** — z tłumieniem członu `C_k(2k_z z)` (`γ_z`, dom. `0.35`) i ostrzeniem kalenic (`1 − 0.85·gothic`, dom. `gothic = 0.80`, `k = 0.00`)
  5. **Voronoi D1/D2 (`l1`)** — okresowo prekomputowany (`D1` + przesunięcie `(½,½,½)`), domyślnie `Skeletal`, `Pręty D1/D2`, `L2`, `wz = 0.80`, `α_z = 1.75`, `t = 3.0 mm`
  6. **Chiral X (`chiral_x`)** — przekrój romb `◇` / koło, `swirl` w `%` rozstawu komórki (`10.5%`), przeciwbieżne XY
  7. **Chiral Woven (`chiral_woven`)** — czysta translacja w XY (zgodnie z `input/tpms_Woven.step`, zero zderzeń sąsiednich komórek w `3×3`), odbicie lustrzane co warstwę Z (`(-1)^iz`), `bow` w `%` rozstawu (`25%`), skalowany `kBlend = min(0.35·w, 0.05·pitch)`
- **Kluczowe kryterium drukowalności (doprecyzowane przez Michała):** nie wystarczy sam łączny `%` zwisu `<45°` — krytyczne jest **pole powierzchni pojedynczego ciągłego czerwonego mostka** (np. `8%` zwisu skupione w dużych płatach w `F-KS` uniemożliwiało druk).
- **Standard eksportu próbek:** bryła `40×40×40 mm` bez podstawki lub **`40×40×44 mm`** z opcjonalnym **baseplate `4 mm`** (domyślnie WYŁ, po włączeniu eksportowany jako jedna szczelna bryła STL `*_40x40x44_bp4mm.stl`, nie zafałszowuje metryk siatki).
- **Ustalenia UI `viewer/parametric_studio.html`:**
  - Domyślna szerokość panelu bocznego `480px` z płynną regulacją uchwytem (`340–760 px`, dwuklik = `480px`, `localStorage`) i skalowaniem pionowym na `100vh`.
  - Domyślny rzut: **Ortogonalny**; pan pod **MMB** (bez Shift); blok `Kamera (Reset / Auto-obrót)` usunięty.
  - Rozdzielczości: **Szybka (`48³`, domyślna)** i **Wysoka (`80³`)**.
  - **Pomiary na żywo** nad **Parametrami geometrii**, dolny wiersz w kolejności paska procentowego (`Zwis dół <45°` · `Pasmo 45–75°` · `Pion 85–90° / ≥75°`), górny (`Gęstość wzgl.` · `Wymiary [mm]` · `Czas generacji`).
  - **Domyślne (dla wzoru):** `Zapisz domyślne` nadpisuje punkt powrotu dla przycisku `Przywróć` (`localStorage`); `Shift+klik` na `Przywróć` resetuje do ustawień pierwotnych.
  - **Opisy techniczne (bez ciekawostek):** domyślnie zwinięte (tylko pełna nazwa + opis słowny geometrii); po rozwinięciu widać wzór matematyczny i objaśnienie każdego parametru.

### Done
- Przebudowano kompletnie `viewer/parametric_studio.html` (100% offline, brak zewnętrznych zasobów):
  - Dodano 3 nowe rodziny TPMS (`Ostry Schwarz-P`, `Ostry Gyroid`, `Ostry Fischer-Koch S`) + kafelkowanie wszystkich 7 rodzin do stałego `40×40×40 mm` + opcjonalny `Baseplate 4 mm` (`40×40×44 mm`).
  - Naprawiono dziurawe ściany w `Ostry Schwarz-P` (i cienkich powłokach TPMS) przez dokładny ekstraktor `extractSheetIsosurface` z rozcinaniem czworościanów w `sd = 0` — zweryfikowane `open = 0` nawet przy ściance `0.6 mm` na `48³`.
  - Zredukowano duże czerwone mostki w `Ostry Gyroid` (`d<45: 9.3% → 4.6%`, maks. płat `19 → 4.9 mm²`) i `Ostry Fischer-Koch S` (`d<45: 10.8% → 5.2%`, maks. płat `90 → 8.6 mm²`).
  - Naprawiono `Chiral Woven` (odbicie lustrzane w Z + brak kolizji w XY w `3×3`, `dens 3×3: 48.4% → 19.2–30.6%`, `vert: 4.1–4.7%`, symetria `meanZ = 19.997 mm`).
  - Przyspieszono `Voronoi D1/D2` (periodyczna komórka `D1` + trilinear) i `Chiral X/Woven` (siatka koszykowa `8×8×8`) pod płynną pracę na `48³` i `80³`.
  - Przeprojektowano UI (panel `480px` z resizerem, 4 podpisane karty, zwijane opisy techniczne, domyślny rzut ortogonalny, MMB pan, zapisywanie domyślnych per wzór).
- Zweryfikowano wszystkie zmiany w Node (`node --check`, komplet ID DOM, testy szczelności `open = 0`, dokładne bbox `40×40×40` i `40×40×44`, symetria `Chiral Woven`).

### Next
- Przetestować w przeglądarce po ostatnich poprawkach `Ostry Gyroid`, `Ostry Fischer-Koch S`, `Chiral Woven (3×3)` oraz `Ostry Schwarz-P` (z `Baseplate 4 mm` i przy `Wysoka 80³`) i zebrać finalne dopracowania / zapisane przez Michała presety.
- Wyeksportować finalny zestaw próbek STL `40×40×40` / `40×40×44 mm` (w `80³` z `parametric_studio.html` lub w jeszcze wyższej rozdzielczości ze skryptów Python) pod druk testowy PETG (FDM) i metal SLM.
- Opcjonalnie: dodać metrykę największego pojedynczego czerwonego mostka (jeśli będzie potrzebna na żywo) oraz uruchomić porównawczą symulację FEA (CalculiX) wybranych 3–4 faworytów pod kątem płaskiego początku krzywej $\sigma(\varepsilon)$ i udarności.

### Read next
- `viewer/parametric_studio.html` — główne interaktywne studio 3D (wszystkie 7 rodzin, ekstraktor `extractSheetIsosurface`, `baseplate 4 mm`, UI).
- `input/tpms_Woven.step` — naprawiony referencyjny model Michała (36 łuków toroidalnych bez węzła centralnego, translacja XY).
- `src/generate_sheet_prototypes.py` i `src/generate_chiral_lattices.py` — starsze generatory Python/NumPy (do ew. synchronizacji z finalnymi wzorami ze studia przy eksporcie ultra-high-res lub FEA).

### Git
- Branch: `master`
- Last commit: `4275ee8 Upgrade parametric studio to 7 tiled 40mm families, pinhole-free sheets, baseplate, and resizable UI` (kolejny commit dopisuje ten wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-30) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: przeglądu poprawionych wzorów w viewer/parametric_studio.html (Gyroid, F-KS, Chiral Woven 3×3, Ostry Schwarz-P, baseplate 4 mm) i przygotowania finalnych próbek STL pod druk testowy PETG/SLM oraz ewentualne porównanie FEA.

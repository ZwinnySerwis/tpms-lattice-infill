# TPMS Lattice Infill

Projekt poświęcony generowaniu i analizie struktur wypełnienia brył dla druku 3D opartych o siatki TPMS (*Triply Periodic Minimal Surfaces*).

## Struktura katalogów

- `docs/` — dokumentacja, założenia projektowe, równania TPMS i parametry druku 3D
- `src/` — kod generatora struktur lattice / TPMS
- `input/` — wejściowe bryły (`STL`, `STEP`, `3MF`)
- `output/` — wygenerowane siatki/bryły gotowe do slicera (`STL`, `3MF`)
- `tests/` — testy geometrii (`watertight`/`manifold`, grubość ścianek, gęstość względna)

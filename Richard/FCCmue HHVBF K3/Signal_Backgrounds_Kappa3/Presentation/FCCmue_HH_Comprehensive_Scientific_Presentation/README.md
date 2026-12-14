# FCC–μe Higgs-pair production: AGH scientific presentation

**Release:** FCCmue_HH_Comprehensive_Scientific_Presentation_P0_E1_AGH_v1.0

**Author on slides:** Hamzeh Khanpour, Faculty of Physics and Applied Computer Science, AGH University of Krakow.

## Start here

Open the top-level PDF for the formal talk. Frame 3 provides clickable links to the twelve scientific sections, the appendix and references. All 60 original HTML scientific frame identifiers are retained; complex physics and figures have been split into separate frames to avoid overcrowding. The appendix is deliberately extensive for collaboration questions. The original HTML companion (`interactive/index.html`) can be opened in a current desktop browser for dynamic exploration of the same P0 data.

## Contents

- 144 logical frames: 83 main scientific, 55 backup, 3 front matter, 2 bibliography, 1 closing. No overlays inflate the count.
- 32 diagram variants in the deck, representing all 26 original topology views and two additional bottom-Yukawa radiation examples. All four CC stable-HH production graphs and their decay-augmented counterparts are present. The package contains 36 vector diagrams and their editable TikZ sources (four additional NC stable-HH variants in the gallery).
- 69 scientific plot PDF files included in the deck; 196 numerical/illustrative plot PDFs in the package, each with a PNG preview. The slide deck covers 59 distinct original 1D and 9 original 2D definitions; all 82+30 are in the full gallery. Mass-sliced views and coupling/selection study plots are additional.
- 21 native LaTeX tabular tables, including all seven P0 reference configurations, normalization, cutflows, MC/integration errors, candidate studies and historical scan information.
- Original AGH theme, original closing image, modular Beamer sources, verified P0 numerical payload and reproducible builders.

## Scientific scope

The main differential plots use E1, unpolarized P0, 1 TeV, PL00, LO parton level. Candidate and cutflow slides use the named parent selections and are labeled separately. The historical stable-HH coupling scan is clearly distinguished from the current million-event-per-configuration SM analysis. The four background families are introduced, but only retained CC samples have validated production-level numerical results here. A01/A02 contain HH amplitudes; the resonance-rich templates overlap. The A05 issue, native generator matching and NC rates remain unresolved. No new event generation, detector simulation or final coupling sensitivity is claimed.

## Documentation

- `BUILD_INSTRUCTIONS.md`: compilation, optional asset regeneration and checksum verification.
- `SLIDE_INVENTORY.csv`: slide identifiers, titles, sections and visual assets.
- `OBSERVABLE_COVERAGE.csv`: main/backup/gallery coverage of all 112 definitions.
- `DIAGRAM_VALIDATION.csv`: diagram variants, checked vertices and source files.
- `FIGURE_PROVENANCE.csv`: numerical source, normalization, sample and selection for every plot.
- `PRESENTATION_VALIDATION.json`: actual numerical and compilation QA outcomes.
- `SCIENTIFIC_ISSUE_REGISTER.md`: scientific caveats and remaining tasks.

The original large analysis archives are not duplicated here. All assets needed for compiling the PDF and regenerating the figures from the verified numerical payload are included. The source-preparation audit requires the original archives if it is run again.

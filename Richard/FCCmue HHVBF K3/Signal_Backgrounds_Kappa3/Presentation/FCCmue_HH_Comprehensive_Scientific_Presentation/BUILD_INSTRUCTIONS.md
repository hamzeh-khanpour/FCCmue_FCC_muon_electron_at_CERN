# Compilation and reproducibility

This package contains a native LaTeX Beamer presentation, using the supplied AGH theme files without modification. The included PDF is the precompiled presentation. No CERN connection, shell escape, online resources or event generation are needed to compile it.

## Build the slides

Use a current TeX Live or MiKTeX installation with Beamer, PGF/TikZ, PGFPlots, Latin Modern, babel (English), booktabs, adjustbox, ragged2e, etoolbox, xpatch, and the AMS mathematics packages. From the extracted package's top-level directory:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error FCCmue_HH_Comprehensive_Scientific_Presentation_P0_E1_AGH_v1.0.tex
```

Alternatively, run this command three times (or until the navigation/auxiliary information has converged):

```bash
pdflatex -interaction=nonstopmode -halt-on-error FCCmue_HH_Comprehensive_Scientific_Presentation_P0_E1_AGH_v1.0.tex
```

The `sections/`, `figures/`, `diagrams/`, theme files and thank-you image must remain alongside the main source. The main `.tex` is a modular root document, not a standalone single-file presentation. The final slide includes the original thank-you image with the requested maximum 0.85 paper dimensions, centered on the full page.

## Regenerate visual assets and slide source

The already included numerical payload contains the verified original P0 PL00 bin contents, bin edges and uncertainties, all mass slices, rates, cutflows and candidate studies. Python 3.11+ with NumPy, Matplotlib, and PyMuPDF is sufficient to recreate the assets from the packaged payload. The diagram builder also invokes `pdflatex` and uses the packaged original UFO field definitions. With the package folder name unchanged, execute from the top-level directory:

```bash
python scripts/make_figures.py
python scripts/make_diagrams.py
python scripts/make_slides.py
latexmk -pdf -interaction=nonstopmode -halt-on-error FCCmue_HH_Comprehensive_Scientific_Presentation_P0_E1_AGH_v1.0.tex
```

The builders regenerate the respective figure/diagram/slide registers. The release-specific coverage and validation reports must be refreshed after changes; do not treat the supplied validation report as a test of modified files. `scripts/verify_inputs.py` is the input-provenance audit from preparation, and requires the original large input archives and extracted source directories as arguments. It is not required for compilation or regeneration of the packaged figures. Those large original event-analysis archives are intentionally not duplicated in this ZIP.

## Verify release integrity

Linux/macOS (GNU-compatible `sha256sum`): `sha256sum -c SHA256SUMS`. The external ZIP SHA-256 sidecar can be checked before extraction. On Windows, use PowerShell `Get-FileHash -Algorithm SHA256 <file>` and compare the reported hash to the sidecar. Hashes refer to the delivered release bytes, not necessarily byte-identical recompilations (PDF creation timestamps and TeX versions can differ).

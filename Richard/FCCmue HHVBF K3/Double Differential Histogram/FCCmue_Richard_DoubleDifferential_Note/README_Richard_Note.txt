FCC-mue double-differential discussion note | 8 December 2026

INSTALLATION
Extract this ZIP into the existing "Double Differential Histogram" directory
(the folder containing FCCmue_2D_P80_Final). Merge directories, do not replace
or delete your original data. The main TeX and compiled PDF are at that level.

Compile from the same directory:
  pdflatex -interaction=nonstopmode -halt-on-error FCCmue_HH_DoubleDifferential_Plots_1TeV_for_Richard.tex
  pdflatex -interaction=nonstopmode -halt-on-error FCCmue_HH_DoubleDifferential_Plots_1TeV_for_Richard.tex

The seven figure PDFs are referenced by the relative path
  FCCmue_2D_P80_Final/Richard_Note_Figures/
PNG copies are provided for convenience. These composites did not exist in
the uploaded archive as individual files; they were regenerated from the
existing exported CSV data and diagnostics, not from new event generation.
The original source directories and figures remain unchanged.

OPTIONAL FIGURE REPRODUCTION
From "Double Differential Histogram", with Python, numpy, pandas and matplotlib:
  python make_richard_note_figures.py
Default inputs: FCCmue_2D_P80_Final/P80_Main_Physics_Plots
Default outputs: FCCmue_2D_P80_Final/Richard_Note_Figures
The script overwrites only the seven named composites if run again.

VALIDATION
From the user-provided Double Differential Histogram.zip:
- nested final statistics manifest: COMPLETE; 46 unique job records
- all 46 NPZ SHA-256 values match manifest
- all 46 NPZ metadata status PASS and archived_1d_closure True
- total recorded event count: 4,600,000
- repeated coupling histograms agree across input plotting groups;
  mass projections and mass-slice integrals checked.
- all mass-matched densities used in the figure integrate to unity;
  minimum retained SM mass fraction 0.9999213691385964.
- all seven figure PDFs included; LaTeX compiled twice, six pages,
  no undefined references or overfull boxes in final log.
- rendered pages visually checked.

Limitations: archived closure flags verified, not a new event-by-event LHE audit.
Mass matching does not imply equal total rates. Exact fitted alternative
couplings not independently generated; uncertainty propagation and detector/
background studies remain outstanding. No experimental sensitivity claim.

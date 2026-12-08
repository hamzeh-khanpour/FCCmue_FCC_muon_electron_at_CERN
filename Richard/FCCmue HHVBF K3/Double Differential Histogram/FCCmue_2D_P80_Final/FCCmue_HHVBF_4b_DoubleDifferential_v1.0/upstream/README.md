# FCC-μe HH → 4b differential framework, v1.1

**Research scope:** Richard Ruiz's Task 2, LO production with the previously validated HHVBF UFO and independent scalar Higgs decays. Hamzeh Khanpour, CERN LHeC/uLHC project.

**Status:** corrected release incorporating the three compatibility fixes demonstrated on CERN v1.0. All 15 local tests pass; real archived stable-HH samples were revalidated. The four historical patched v1.0 SM pilots completed at CERN (cluster 13646652). No new v1.1 CERN jobs have been run; fresh pilot validation is mandatory. See `CERN_V1_0_VALIDATION_REPORT.md`.

## Quick entry points

- [CERN_EXECUTION_GUIDE.md](CERN_EXECUTION_GUIDE.md): complete Windows PowerShell / LXPLUS walkthrough.
- [PHYSICS_CONFIGURATION.md](PHYSICS_CONFIGURATION.md): conventions, Lagrangian, selections, normalization, errors.
- [VALIDATION.md](VALIDATION.md): tests, scope, and gated production criteria.
- `python3 run.py --help`: all supported commands.
- `python3 run.py grid`: exactly 552 configurations and 55,200,000 requested events.
- `python3 run.py verify`: distributed SHA-256 verification, run before changing config.
- `python3 -m unittest discover -s tests -v`: no CERN or MadGraph required.

The 552 points are 23 κ3 values × 6 antimuon polarizations × 2 energies × 2 channels. The baseline has 100,000 events per point. There are separately labelled 8 small production pilots, 2 direct-decay pilots and an optional **96-point** supplementary grid (energy/polarization-dependent minimum and rate degeneracy plus −0.71 and 6.1). Four full-statistics SM pilots are part of—not added to—the baseline grid. The base campaign cannot be prepared until all pilot gates pass.

## Architecture

The single `run.py` CLI prepares immutable submission tags; the researcher explicitly executes `condor_submit`. Production archives on EOS contain stable and decayed compressed LHE files and scientific metadata. Each transfer has a receipt and SHA. Analysis is independent and can rerun over the same events with changed cuts. A separate optional batch plotting workflow takes histogram CSVs only. Final delivery archives contain compact statistics, plots, sources and manifests, never the complete LHE dataset.

Configuration files are ordinary JSON (no PyYAML dependency). Python >=3.9; NumPy and Matplotlib. The CERN default is `/usr/bin/python3` with `PYTHONNOUSERSITE=1` and clean login `PYTHONPATH`; the historically successful CERN versions are Python 3.9.25, NumPy 1.23.5, Matplotlib 3.4.3. Worker-local package imports are explicit. `requirements.txt` is for offline compatible environments, not CERN system installations. All fresh CERN execution, dependency and transfer checks remain mandatory.

The original UFO tarball and its corrected named restriction, run cards and reference tables are copied from the supplied research archives; provenance in `manifests/source_manifest.json`. Old results are not modified.

The default AFS software directory is `$HOME/FCCmue_HHVBF_4b_Differential_v1.1`; EOS is `/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1_1`. ClassAds, receipts, templates, plot batches and gates identify that namespace. Deterministic seeds are retained to reproduce the prior setup, not to imply independent samples across versions. Do not merge or double count old and new events.

## CLI model

Global options `--eos PATH --mg5 PATH` precede the subcommand and default to config/cern_paths.json. New output directory/tag names are exclusive, never silently overwritten. AFS hosts only the small code/submission directories and short logs. EOS hosts templates, job output archives, analyses, exports, plot batches and deliveries. Large process and event files go through CERN's documented XRootD transfer plugin. See execution guide for precise commands.

Changing a cut or binning file creates a new analysis signature and permits reanalysis without regenerating the production events. Do not change physics/grid/model or source code midway through a campaign; create a new project root and version first. The production signature includes the matching physics/card/model/reference/validation source.

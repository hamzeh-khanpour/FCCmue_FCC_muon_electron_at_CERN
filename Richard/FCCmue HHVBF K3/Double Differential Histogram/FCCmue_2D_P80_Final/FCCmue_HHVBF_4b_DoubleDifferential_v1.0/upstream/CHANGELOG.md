# Changelog

## v1.1 — 2026-11-29

- Use CERN system Python, disable user-site imports, limit numerical threads, diagnose worker dependency versions; keep worker-local package imports.
- Make heatmap tick labels compatible with Matplotlib 3.4.3.
- Accept only an optional terminal numeric MadGraph process label in stable matrix headers; retain exact process, coupling orders, four-diagram and trilinear-coupling checks. Validate combined channel exports and preserve failed-export diagnostics.
- Isolate new campaign root, ClassAds, template and job manifests, receipt collection, plot batches and pilot approval gate from v1.0. Retain reproducible seeds and all scientific settings.
- Add regression tests and preserve the successful historical CERN SM pilot evidence; no new v1.1 CERN execution claimed.

## v1.0 — 2026-11-29

- Retains 552 validated prior coupling/polarization/channel/energy configurations and expands to 100k stable/decayed events per baseline configuration.
- Adds CC/NC and combined template export checks, explicit MadSpin decay step, direct decay validation pilots.
- Independent analysis, truth and reconstructed pairing, five selections, nine principal observables and four folded variants.
- Positive-weight moments and covariance, physical branching normalization, matched SM ratios, cutflow and pairing diagnostics.
- CERN XRootD transfer receipts with separate immutable attempts, selective retry, gated production, analysis and optional plotting batches.
- Windows PowerShell upload/download and offline plotting.
- Actual local validation of archived stable-HH LHEs; toy-only tests of the new decay-analysis workflow. CERN pilots remain pending.

# Quickstart

Read CERN_EXECUTION_GUIDE.md before executing. Do not submit the full grid first.

Use the new v1.1 AFS/EOS directories; preserve the existing v1.0 package and events. On CERN use `/usr/bin/python3` with `PYTHONNOUSERSITE=1` and `unset PYTHONPATH` (see guide). The three confirmed v1.0 compatibility patches are already in this release.

1. Download the package and verify SHA-256; upload the ZIP to your EOS root using SCP.
2. Extract the small package to AFS; verify checksums and run the unit tests.
3. Check the CERN environment, quota, MG5 version and create stable and direct templates.
4. Submit and collect SM, BSM and direct-decay pilots. Run analysis for all three.
5. Generate 100k-event SM pilots, collect and analyze them; review timing, disk, memory, closure and EOS headroom.
6. Approve only if the automated gate and your resource review pass.
7. Submit the remaining baseline, analyze, export, plot and create final results ZIP.
8. Download results ZIP and its SHA-256 sidecar to Windows. Raw LHE remains on EOS.

No command submits a job implicitly. The only submission step is a deliberate CERN `condor_submit ...`.

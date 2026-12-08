# Validation and acceptance record

## Scope and tested evidence

This is corrected release v1.1, not a completed CERN event campaign. The archived November stable-HH closure was independently re-read again; the new 4b analysis is tested using explicitly synthetic, kinematically consistent two-body decays. Synthetic results are not FCC-mue physics predictions. Patched v1.0 successfully completed four actual CERN SM pilot production jobs; see `CERN_V1_0_VALIDATION_REPORT.md`. No new v1.1 CERN jobs were executed here.

| Component | Test evidence |
|---|---|
| Grid | 552 unique baseline jobs, 55,200,000 events; independent production/decay seeds; full-pilot identity matches baseline; 96 separate optional supplementary jobs |
| Cards | All 552 NEW-block settings, beam/polarization transformations on four preserved run-card schemas; source checksums |
| Actual archived LHE | Four stable-HH samples, 30k each; exact checksums, beam/order, weights, invariant masses, event count, total momentum closure, banner and cross sections; validation/archived_lhe_validation.json |
| New LHE parser | Gzip streaming, correct PDG/mother identity and structural truncation errors |
| Angular mathematics | Test boost, invariant mass, raw-normal identities, sign reversal, undefined directions, ancestry rejection, scalar arcsine closure |
| Event analysis | Synthetic 4b events with exact conservation; truth/reco pairing, S0/S1/S2 analysis, histogram integral including undefined/tails |
| Statistics | Multinomial covariance, separate integration uncertainty, unit-area covariance, SM/SM identity and channel sums |
| Workflow | Synthetic local analysis worker, simulated production/analysis receipt, verified transfer hash, export CSV/NPZ, offline and optional plot worker output, corrupt transfer rejection |
| CERN submit syntax | Rendered submit text inspected and unit-tested, documented XRootD transfer pattern; no actual Condor dry run available locally |

See `validation/local_tests_v1_1.txt` for the updated 15-test log, `validation/local_tests.txt` for the original historical log, and `validation/archived_lhe_validation_v1_1.json` for the repeated real archived sample inspection. Added tests cover terminal MadGraph labels and incorrect headers, namespace isolation, signature-matched approval gates, and actual shell wrapper environment with a stand-in CLI. The synthetic plotting test enforces the historical single-positional-argument tick API. The exact CERN Python/NumPy/Matplotlib stack is unavailable locally; the new release must be tested on LXPLUS.

Reference production cross sections (fb, P=0, κ3=1) independently read again from the four archived files:

| E | CC | NC |
|---|---:|---:|
| E1 | 0.0742573 | 0.00963590 |
| E2 | 0.419742 | 0.0547123 |

Do not interpret these as newly generated 4b rates.

## What remains to be tested for v1.1 at CERN

1. Actual installation and version of MG5 on EOS, Fortran compiler, worker python/numpy/matplotlib and MG5 executable access.
2. Model import and actual stable template and combined subprocess export. The new exporter refuses incorrect diagram counts, process headers/order, missing NEW entries or C3 vertex.
3. Actual direct-decay template export and decay-chain mass/weight conventions.
4. Actual MadEvent and MadSpin interface, two H→bb decays, decay seed card/banner, stable and decayed sample weight conventions, event order, parent/recoil closure; errors fail closed.
5. HTCondor dry run, resource measurements, XRootD transfer and receipt validation. New workers do not assume EOS can serve as normal Condor initialdir.
6. Direct vs factorized validation, actual pilot bin distributions, physical normalization, all 552 production/analysis results.

If the actual MG5/MadSpin behavior differs (for example event output names, error messages, card formatting, decay weights or direct decay record), stop and inspect the returned logs. Do not relax checks or silently reinterpret events merely to make a job pass.

## Required gates

- Small SM pilots: 4 × 3,000 events, E1/E2 CC/NC, P=0, κ3=1.
- Small polarized BSM pilots: 4 × 3,000 events, E1 κ3=0 and E2 κ3=2, P=80%, CC/NC.
- Independent direct-decay pilots: 2 × 3,000, E1 SM P=0 CC/NC. They use historical generator rate only.
- All three pilot categories must be collected and analyzed successfully. For each: positive equal weights consistent with IDWTUP, exact event count, valid topology, masses, mother pairs and lab/rest momentum checks. Stable integrated cross sections within 5 combined integration standard deviations of reference. Direct rates vs raw MadSpin within max(5 combined integration errors, 5% raw MadSpin rate); normalized binned CDF distance for O_Phi, O_Theta, cosPhi and mHH ≤ 2 sqrt(1/n1+1/n2). Raw generator rate comparison deliberately separate from physical BR normalization. Arcsine chi2/dof ≤ 3 for pre-cut cosPhi (a conservative pilot guard, not a claim of sensitivity). Direct rate if disagreement: investigate historical width/branch conventions.
- 4 × 100,000 full-stat SM pilots are baseline jobs. They are not submitted until the above gate passes. They must also be analyzed and satisfy the checks.
- Review Condor history resource usage, inspect actual EOS receipts/plots, check AFS and EOS quota. `run.py approve` requires explicit operator resource confirmation and current EOS free logical GB. It calculates 1.25×largest full-stat payload×remaining 548 baseline points +20 GB headroom; operator should additionally consider supplementary/plot/covariance budget.
- `prepare-jobs --stage baseline` and supplementary are blocked unless the approved signature-matched gate exists. After approval, baseline excludes validated full-pilot samples and live jobs.
- Every result has immutable attempt path. Complete status derives from accepted EOS receipts, actual transferred payload SHA and counts, not Condor queue departure. No duplicate success is automatically accepted; use explicit choose-attempt only after inspecting both.

## Sources

Official CERN transfer guidance (XRootD input URLs and output_destination, optional directory creation):

- https://indico.cern.ch/event/1580446/contributions/6661081/attachments/3167378/5629564/csc_it_2025_batch.pdf
- https://indico.cern.ch/event/1174979/contributions/5056701/attachments/2527969/4348788/cerncondoreu22.pdf
- https://htcondor.readthedocs.io/en/lts/users-manual/file-transfer.html

Official MadSpin documentation: https://cp3.irmp.ucl.ac.be/projects/madgraph/wiki/MadSpin

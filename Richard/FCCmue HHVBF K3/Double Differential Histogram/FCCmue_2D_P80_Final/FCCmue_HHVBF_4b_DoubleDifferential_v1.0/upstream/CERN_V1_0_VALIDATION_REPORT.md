# Historical CERN validation — patched v1.0

Date: 29 November 2026. Source: researcher-supplied LXPLUS terminal output and collector summary. This is historical evidence, not a claim of new v1.1 generation.

## Compatibility corrections demonstrated on LXPLUS

1. User-site NumPy 2.0.2 was incompatible with CERN system Matplotlib; system `/usr/bin/python3` with `PYTHONNOUSERSITE=1` and clean `PYTHONPATH` resolved the import issue. Observed Python 3.9.25, NumPy 1.23.5, Matplotlib 3.4.3.
2. Matplotlib 3.4.3 rejected the second positional argument to `set_yticks`. Separating position and label calls resolved it. All 11 original tests passed (6.757 s).
3. MG5 3.6.4 generated a terminal process identifier, e.g. `C2V<=1 C3<=1 CV<=2 QCD=0 QED<=4 @1`. The strict validator erroneously counted `@1` as a coupling order. Ignoring only the terminal numeric identifier preserved the exact order checks. CC and NC stable templates and combined export succeeded; direct templates were also prepared. Direct-decay generation itself was not demonstrated by these records.

## Actual SM pilot generation

Cluster `13646652`: all four jobs had JobStatus 4, ExitCode 0, walltime 61–99 s; reported memory 74 MB and DiskUsage 75000 (raw Condor field). The collector reported expected=4, validated=4, COMPLETE, missing=failed=active=duplicates=0. Each configuration requested and validated 3,000 events. Stable and decayed samples transferred to EOS. Production signature of the patched v1.0 campaign: `20ae63a87a0ee4cc66a363704fbc2179ef07cacf05afc9876ceccebccdd831d5`.

| Benchmark | Stable HH (fb) | Physical HH→4b (fb) | Reference HH (fb) | Closure pull | Status |
|---|---:|---:|---:|---:|---|
| E1_CC_P000_kp1 | 0.0746994 | 0.0253024795656 | 0.0742573 | 0.864565 | PASS |
| E1_NC_P000_kp1 | 0.00965697 | 0.00327104750628 | 0.0096359 | 0.460429 | PASS |
| E2_CC_P000_kp1 | 0.421816 | 0.142879202784 | 0.419742 | 1.129455 | PASS |
| E2_NC_P000_kp1 | 0.0549064 | 0.0185981154336 | 0.0547123 | 0.767129 | PASS |

The physical normalization is σ(HH) × 0.582². Summed CC+NC physical cross sections: E1 0.02857352707188 fb; E2 0.1614773182176 fb. These are prior pilot estimates, not final statistics or new v1.1 predictions. All pulls fall below the existing five-combined-standard-deviation gate.

The user supplied no actual BSM pilot, direct-decay pilot, small-pilot differential-analysis, or full-statistics output for this historical campaign. No such claims are made. The successful v1.0 SM pilot does not authorize full v1.1 production.

## Release provenance and independent campaign

The fresh v1.1 signature is computed from the actual updated files (see `manifests/source_manifest.json`). It necessarily differs from the historical signature because the release version and source have changed. The scientific input files and deterministic seed policy are retained. v1.0 EOS and AFS must remain untouched. v1.1 repeats the same seeds for reproducibility, and neither campaign should be combined as independent statistical samples.

# CERN LXPLUS — complete execution guide, v1.3

**Status: pilot-gated release candidate. Stop on any error. Do not submit production until the CERN validation gates pass.** The current signal jobs and their output namespace are not touched. Commands below correspond to implemented CLI options. Shell code assumes Bash on LXPLUS and PowerShell on Windows.

## 1. Download, verify and upload (Windows PowerShell)

Download the ZIP and its `.zip.sha256` sidecar into Downloads, then:

```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_CC_4b_Irreducible_Backgrounds_E1_P0_P80_1M_MG373_v1.3'
$Expected = (((Get-Content "$N.zip.sha256" -Raw).Trim()) -split '\s+')[0].ToLower()
$Actual = (Get-FileHash "$N.zip" -Algorithm SHA256).Hash.ToLower()
if ($Actual -ne $Expected) { throw 'SHA256 mismatch: stop' }
Write-Host "SHA256 verified: $Actual"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh hakhanpo@lxplus.cern.ch
```

On Linux Mint, alternatively `sha256sum -c "$N.zip.sha256"` then the same SCP/SSH commands with N set in Bash.

## 2. Verify and extract on CERN

```bash
cd "$HOME"
N=FCCmue_CC_4b_Irreducible_Backgrounds_E1_P0_P80_1M_MG373_v1.3
sha256sum -c "$N.zip.sha256"
unzip -t "$N.zip"
fs listquota "$HOME"
# Do not extract over an existing directory.
if test -e "$N"; then echo 'STOP: existing directory'; else unzip -q "$N.zip"; fi
```

Only enter a newly extracted verified directory. If already present, preserve existing state and inspect it rather than overwriting.

```bash
cd "$HOME/$N"
sha256sum -c SHA256SUMS
cat README.md KNOWN_LIMITATIONS.md
```

## 3. Initialize the independent runtime in every new SSH shell

```bash
N=FCCmue_CC_4b_Irreducible_Backgrounds_E1_P0_P80_1M_MG373_v1.3
cd "$HOME/$N"
export FCC_MG_ROOT=/eos/user/h/hakhanpo/MG5_aMC_v3_7_3
export FCC_EOS=/eos/user/h/hakhanpo/$N
export FCC_LCG=/cvmfs/sft.cern.ch/lcg/views/LCG_107/x86_64-el9-gcc13-opt
source config/environment.sh
PY="$FCC_PYTHON"
"$PY" --version
"$PY" -c 'import sys,numpy,matplotlib; print(sys.executable); print(numpy.__version__,matplotlib.__version__)'
cat "$FCC_MG_ROOT/VERSION"
command -v gcc g++ gfortran xrdcp xrdfs condor_submit eos
condor_version
"$PY" run.py runtime-check
```

Expected Python 3.11.9, MG 3.7.3. The runtime probe imports packages and compiles/runs tiny C/C++/Fortran programs. It does NOT compile a physics matrix element. Do not reinstall the shared MG or use system Python to bypass a version error. The analysis uses NumPy and Matplotlib from LCG. If missing, investigate the approved LCG environment before changing anything. Explicitly reset FCC_EOS to the background namespace; do not inherit the signal namespace.

## 4. Review the configuration and run the actual test suite

```bash
cat config/physics.json config/resources.json config/param_overrides.json
cat cards/A01.mg5 cards/A02.mg5 cards/A03.mg5 cards/A04.mg5
"$PY" run.py manifest
head -n 8 manifests/production_jobs.csv
"$PY" run.py test
cat state/tests.json
```

Baseline: 1 environment job, 18 physics pilots (9 positive channels × 2 polarizations × 20k = 360k events), 21 performance pilots (7 channels × 1/4/8 CPUs, P80, 20k each = 420k), 140 ordinary production jobs (7×2×10, 100k each = 14M). A04 is a signed-difference analysis, not an ordinary event-producing job. V01 and V02 are closure pilots only. Tests are local synthetic/mocked software checks, not physics validation.

## 5. EOS capacity, local preflight and worker validation

```bash
export EOS_MGM_URL=root://eosuser.cern.ch
eos quota /eos/user/h/hakhanpo
"$PY" run.py quota
"$PY" run.py preflight
cat state/preflight.json
"$PY" run.py submit environment --dry-run
find submissions -name jobs.sub -print
```

Review generated descriptor. Preflight checks actual environment, EOS logical quota/inodes and a byte-for-byte XRootD round trip. Parser intentionally fails on an unrecognized or unhealthy quota row. Do not override it with guessed free capacity. `aval logib` in the supported table is the logical limit; remaining = limit − used. Submit one environment-only worker after reviewing:

```bash
"$PY" run.py submit environment
"$PY" run.py status environment
condor_q
condor_q -hold
```

Once complete:

```bash
"$PY" run.py validate-environment
cat state/environment.json
```

Worker validation requires actual LCG runtime, child Python/compiler tests, MG VERSION/executable hash checks via XRootD, and an independent EOS round trip. No physics events are generated in this stage. Inspect stdout/stderr and the EOS receipt if it fails.

## 6. Prepare all matrix elements in isolated runtime

The preparation step exports nine ordinary matrix-element definitions and attempts the A04 standalone export, without changing your shared MadGraph installation. It copies the runtime into a private temporary directory, skips only explicitly scoped optional dangling links, archives actual generated source files and publishes prepared archives to EOS. A FULL six-particle final state can be much more expensive to export than stable HH; use an approved compute allocation if needed, not a long uncontrolled login-node job.

```bash
"$PY" run.py prepare
ls -lh "$FCC_EOS/prepared"
cat "$FCC_EOS/prepared/runtime_staging.json"
cat state/prepared.json
less "$FCC_EOS/prepared/manifest.json"
```

Inspect native and effective cards and all logs, e.g.:

```bash
for P in A01 A02 A03 A05 A06 A07 A08 V01 V02; do
  echo "===== $P ====="
  cat "$FCC_EOS/prepared/${P}_card_delta.json"
  grep -Ei 'diagram|process|error' "$FCC_EOS/prepared/${P}_export.log" | tail -30
  tar -tzf "$FCC_EOS/prepared/${P}.tar.gz" | grep -E 'matrix.*\.f|diagrams.*\.ps|process.*\.html' | head -30
done
less "$FCC_EOS/prepared/A01_effective_run_card.dat"
less "$FCC_EOS/prepared/A01_effective_param_card.dat"
less "$FCC_EOS/prepared/A04_export.log"
```

A04 standalone failure is recorded, not silently hidden. The subtraction fallback does not require successful standalone export. Extract an individual prepared process archive into a fresh scratch directory to inspect actual HTML/PostScript diagrams and generated code; do not modify the archived inputs. Audit the amplitude orders and physical interactions in the native `sm-full` source; document diagram counts rather than assuming them from topology sketches. Perform independent gauge/finite-width scheme consistency checks as appropriate with the actual installed generator; no automatic standalone gauge comparison is claimed in this release.

Inspect every effective cut, including unknown new run-card options; for G0 confirm no explicit phase-space selection. Decay-chain BW windows (15 widths) remain intrinsic in A05–A08/V02. A01/A02/A03 must share all cut and scale conventions.

If preparation fails, inspect `state/prepare_diagnostics/`. Partial prepared archives are never overwritten. Preserve the failed namespace and use a fresh, reviewed EOS suffix containing the package name if retry requires new preparation. Clear stale state only by making a new clean local package copy. Re-run preflight and worker validation for the new namespace.

## 7. Reference parameter card and model audit

The actual previous signal ZIP could not be retrieved during development. Obtain an effective SM signal parameter card (from κ3=1, not κ3=0 or 5). One way is to extract the actual `<slha>` block from a completed SM signal LHE.

```bash
SIG_EOS=/eos/user/h/hakhanpo/FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3
find "$SIG_EOS/physics" -name '*.lhe.gz' -print | head -30
# Select a validated SM κ3=1 LHE from the printed paths; confirm its receipt/benchmark.
read -r -p 'Absolute path to validated SM signal LHE: ' SIG_LHE
"$PY" -c 'import sys; from fccmue.lhe import block; print(block(sys.argv[1],"slha"))' "$SIG_LHE" > state/SM_signal_reference.slha
"$PY" run.py compare-reference state/SM_signal_reference.slha
```

Compare EW inputs, masses, bottom Yukawa mass, widths and CKM. The new common fixed scale 125 GeV is a proposed choice. Validate BR(H→bb̄) and the finite-width scheme. If an input must change, use `config/param_overrides.json` BEFORE a new preflight/preparation (keys such as `YUKAWA:5`, `DECAY:25`, `SMINPUTS:1`). Do not blindly copy model-dependent parameters or tune them to force agreement. An input/configuration change invalidates prior gates, requires a fresh prepared namespace and new validation.

Only after inspecting all actual cards, model, diagrams, applicable gauge tests and normalization scheme, record the review. The note must describe actual findings; it is not a substitute for them.

```bash
read -r -p 'Document actual model, gauge, normalization and G0 card-review findings: ' MODEL_NOTE
"$PY" run.py review-cards --confirm-inclusive --reference-param-card state/SM_signal_reference.slha --model-note "$MODEL_NOTE"
cat state/cards.json
```

## 8. Physics-pilot submission

```bash
"$PY" run.py submit physics --dry-run
find submissions -name jobs.sub -print
"$PY" run.py submit physics
"$PY" run.py status physics
condor_q -hold
```

The 18 pilots produce 20k events per configuration. Each worker verifies staged file hashes, the effective LHE cards, beam PDGs and momenta, final-state particle content, b mass, four-momentum conservation, event count and weights. Resonance-specific samples use decay-chain matrix elements with spin correlations and no extra BR multiplication. Real output is an LHE, effective cards, generator log, analysis moments, receipt and completion marker.

For live queue monitoring, use the actual campaign attribute (works across cluster IDs for this campaign):

```bash
watch -n 10 'condor_q -constraint '\''FCCmueCampaign == "FCCmue_CC_4b_Irreducible_Backgrounds_E1_P0_P80_1M_MG373_v1.3"'\'' -af ClusterId ProcId FCCmueJobId JobStatus'
```

Or `watch -n 30 'find "$FCC_EOS/physics" -name COMPLETE.json | wc -l'`. The marker count is not a full checksum revalidation. `run.py status physics` reports campaign receipts and active IDs.

## 9. Physics closure and pilot analysis

After all 18 physics receipts are complete:

```bash
"$PY" run.py validate-physics
cat state/physics_validation_report.json
```

This first invocation deliberately stops before the PASS gate unless the signed-subtraction fallback has been explicitly accepted. The JSON reports actual numerical tests. If any numerical check is FAIL, resolve the model/physics/MC issue and do not proceed. LOW_STATISTICS means not enough selected events/bins for a useful test; review and increase pilot statistics if essential. The A04 identity is NOT independent closure.

Only after reviewing the limitations and accepting the signed-difference alternative for ordinary production:

```bash
"$PY" run.py validate-physics --accept-subtraction-fallback
cat state/physics.json
"$PY" run.py collect physics --no-plots
```

The pilot collector produces combined rates, actual histogram moments and closure tables in a new EOS collected directory. Omit `--no-plots` to generate full CSV/PDF/PNG and overlays. Verify stable HH closure against 0.074613±0.000505 fb and 0.133552±0.000597 fb (historical pilots), decay-chain vs NWA compatibility, and polarization ratio ~1.8. Do not treat A04 signed subtraction as a separately generated event file. Independent gauge and signed integration checks remain required for a final publication-level claim.

## 10. Performance and storage validation

```bash
"$PY" run.py submit performance --dry-run
"$PY" run.py submit performance
"$PY" run.py status performance
```

These are 21 P80 benchmarks (seven categories × 1/4/8 CPUs), 20k events each. Record the numeric cluster ID reported by submission and inspect history, replacing the value by the actual ID:

```bash
read -r -p 'Actual performance cluster ID: ' CLUSTER
condor_history "$CLUSTER" -af:h ClusterId ProcId FCCmueJobId JobStatus ExitCode RequestCpus RequestMemory RemoteWallClockTime MemoryUsage DiskUsage
"$PY" run.py validate-pilots
cat state/pilots.json
"$PY" run.py quota
```

Projected storage uses maximum payload bytes/event per process and a 50% margin, with an inode check. Final scratch usage and child maximum RSS are not true aggregate peaks. Inspect Condor peak memory/disk/wall time and transfer success, including P0 physics-pilot behavior. Default resource proposal is 8 CPUs, 24 GB RAM, 30 GB disk, `tomorrow`. The workflow blocks an extrapolated wall time above 80% of the job flavour. A 20k pilot extrapolation is uncertain; if necessary, use a larger benchmark and update configuration in a fresh validated campaign. Reserve extra storage/inodes for final plots and ongoing independent signal production. No signal-performance estimates are reused as background measurements.

## 11. Optional generation-cut stability studies

Default G0 has no explicit analysis cuts. If G0 cannot converge, investigate G1/G2 only in independent, newly prepared namespaces. Do not silently change a running campaign. Set `generation_profile` in a clean package copy and set `FCC_EOS` to a new suffix such as `${N}_G1`; repeat tests, preflight, environment, prepare, review and pilots. Use `review-cards --confirm-profile G1` (or G2) with the actual model note/reference. Collect each study then compare actual combined JSON files:

```bash
# Replace with the actual completed collected JSON paths; these variables must be set by you.
read -r -p 'G0 combined.json: ' G0JSON
read -r -p 'G1 combined.json: ' G1JSON
read -r -p 'G2 combined.json: ' G2JSON
"$PY" run.py compare-profiles "$G0JSON" "$G1JSON" "$G2JSON" --out state/generation_cut_comparison.csv
```

Compare selection cross sections and inspect differential output, especially S2_requested. If G0 is unavailable, you cannot establish that tighter cuts recover the cut-free selected rate. Do not authorize a supposedly inclusive production using G1/G2. Explicitly document any common phase-space restriction.

## 12. Authorize and submit the ordinary production (140 jobs)

**Proceed only when real model/card, physics, worker and resource reviews are satisfactory.** Authorization does not submit. It checks signatures, pilots, quota and no active campaign jobs. The `review-note` must record actual evidence and acknowledgement of low-statistic/independent-interference limitations.

```bash
read -r -p 'Document actual pilot, physics, memory/disk/wall-time and EOS review findings: ' REVIEW_NOTE
"$PY" run.py authorize --confirm-production --review-note "$REVIEW_NOTE"
"$PY" run.py submit production --dry-run
find submissions -name jobs.sub -print
# Inspect the latest generated descriptor and expected 140 jobs.
"$PY" run.py submit production
```

Record the actual numeric cluster ID printed by HTCondor. There are 14M requested ordinary records; A04 has no independent event campaign, and validation jobs are additional. A05–A08 remain overlapping diagnostics. Do not alter source/configuration while jobs are active. Submitted jobs run independently of your SSH connection.

## 13. Monitor, diagnose and recover safely

```bash
"$PY" run.py status production
condor_q -hold
condor_q -global -constraint 'FCCmueCampaign == "FCCmue_CC_4b_Irreducible_Backgrounds_E1_P0_P80_1M_MG373_v1.3"' -af:h ClusterId ProcId FCCmueJobId JobStatus HoldReason
watch -n 30 'find "$FCC_EOS/production" -name COMPLETE.json | wc -l'
```

Use a separate terminal for status while watching. After jobs finish:

```bash
read -r -p 'Actual production cluster ID: ' CLUSTER
condor_history "$CLUSTER" -af:h ClusterId ProcId FCCmueJobId JobStatus ExitCode ExitBySignal RemoteWallClockTime MemoryUsage DiskUsage
find submissions -path '*/logs/*' -type f | tail -30
```

JobStatus 4 and ExitCode 0 alone are insufficient; valid EOS receipts and all hashes are required. No empty-queue success assumption. Missing outputs without COMPLETE are incomplete attempts. Review `.err`, `.out`, generation-log tail and EOS data. Do not resubmit active idle/running/held jobs. The retry logic queries global schedds and fails if queue evidence is unavailable.

```bash
"$PY" run.py submit production --retry --dry-run
"$PY" run.py submit production --retry
```

For pilots replace `production` by the applicable stage. A retry replaces the same chunk (same seed), not additional statistics. If an attempt with COMPLETE is corrupt or ambiguous, inspect and quarantine only that exact attempt, preserving bytes:

```bash
read -r -p 'Exact job ID from manifest: ' JOB_ID
read -r -p 'Exact attempt_<32 hex> directory: ' ATTEMPT
read -r -p 'Document verified reason for quarantine: ' REASON
"$PY" run.py quarantine production "$JOB_ID" "$ATTEMPT" --reason "$REASON"
```

If interrupted during `condor_submit`, an intent may remain SUBMITTING. Do not retry until you have checked global queue and history for that campaign and resolved the ambiguity. Then:

```bash
find state -name '*submitted_*.json' -print
read -r -p 'Exact ambiguous state intent JSON path: ' INTENT
read -r -p 'Record scheduler/history evidence and resolution: ' NOTE
"$PY" run.py resolve-submission "$INTENT" --note "$NOTE"
```

A stale `state/submit.lock` after abrupt termination requires manual inspection of all concurrent submission sessions; remove only the empty lock after verifying no other submission is running. Never bypass gates or fabricate receipt files. If source or resource changes are needed, create a new clean reviewed campaign namespace.

## 14. Collect cross sections and differential distributions

After all 140 valid markers exist, collect on a CERN resource with EOS mounted and adequate CPU/IO allowance; avoid heavy full-campaign analysis on shared login nodes. Worker-level histograms already exist, so collection combines summaries and verifies archive hashes without rereading every event unless a signal map is supplied. The full plotting mode may create many files and take significant compute time.

```bash
"$PY" run.py collect production --no-plots
ls -lht "$FCC_EOS/collected"
# Full PDF/PNG/CSV plots and overlays in a new, non-overwriting results directory:
"$PY" run.py collect production
```

Each collection reports its actual output path. `cross_sections.csv`, `cutflow.csv`, `ew_qcd_closure.csv`, `polarization_closure.csv`, `combined.json`, per-sample histograms and `collection_receipt.json` are produced (cutflow/plots require full mode). `model_closure.csv` appears in physics-pilot collection. A04 is signed; closure residual is an algebraic identity. S2_requested and S2_legacy_reco are kept separate. The final collector must have all 140 valid receipts; otherwise it stops. Inspect missing/overflow counts and finite MC precision.

## 15. Optional actual signal comparison and background-plus-interference remainder

Supply a JSON map of the existing validated κ3=1 decayed LHE chunks for each polarization. Each record must give absolute `path`, `sha256`, `events`, `kappa3`, `polarization`, `sigma_fb`, `error_fb`. Rates must be the full per-configuration independent chunk estimate including the forced-decay BR exactly once (not a chunk-apportioned share). Retrieve from existing validated signal receipts/normalization metadata. Do not use the historical pilot numbers in place of actual production chunk rates. Both beam order and polarization must match this background analysis; do not silently flip the lab frame. A JSON map with fabricated entries is not supplied.

```bash
read -r -p 'Path to your actual validated signal-map JSON: ' SIGMAP
"$PY" run.py collect production --signal-map "$SIGMAP"
```

This produces `SIGNAL_NWA` and signed `REMAINDER` in common reconstructed selections, plus signal/full overlays. It does not combine them into an independent positive background. For signal truth-pairing results, use S0_truth only as a separate diagnostic. Exact reference code equivalence remains to be validated.

## 16. Package and download actual results

Select the real collection path printed by the successful collector. Package on an appropriate CERN resource; outputs may be large. Keep original EOS LHEs and do not tar all production data into AFS.

```bash
read -r -p 'Actual successful EOS collected result directory: ' RESULT
case "$RESULT" in "$FCC_EOS"/collected/*) ;; *) echo 'STOP: wrong namespace'; return 1 2>/dev/null || exit 1 ;; esac
test -f "$RESULT/collection_receipt.json" || { echo 'STOP: no receipt'; return 1 2>/dev/null || exit 1; }
BASE=$(basename "$RESULT")
ARCHIVE="$FCC_EOS/${BASE}_results.tar.gz"
test ! -e "$ARCHIVE" && tar -czf "$ARCHIVE" -C "$(dirname "$RESULT")" "$BASE"
sha256sum "$ARCHIVE" > "$ARCHIVE.sha256"
ls -lh "$ARCHIVE" "$ARCHIVE.sha256"
```

On Windows PowerShell, download the real archive path printed above (SCP may be slow for large data; use approved CERN transfer tools):

```powershell
$RemoteArchive = Read-Host 'Absolute EOS result archive path printed on CERN'
scp "hakhanpo@lxplus.cern.ch:$RemoteArchive" .
scp "hakhanpo@lxplus.cern.ch:$RemoteArchive.sha256" .
Get-FileHash (Split-Path $RemoteArchive -Leaf) -Algorithm SHA256
```

Compare against the sidecar. Retain the package, exact cards, config, state receipts and final collection provenance together. No publication claims until the actual CERN physics and independent-interference/model checks are complete.

# FCC-μe CC backgrounds v1.5 — CERN LXPLUS execution guide

**Pilot-gated release candidate.** Follow the sequence, stop on every error. No command in this guide automatically submits the production campaign before explicit authorization. A local test result is not native MadGraph or CERN physics approval. This release has a new v1.5 namespace; keep all signal and previous background directories intact. v1.4 historical pilots and recovery remain valid only for their own signature. Do not launch duplicate v1.4/v1.5 production of identical seeds or combine them as independent data. No automatic migration is supported.

## 1. Download, integrity and transfer

Windows PowerShell, in Downloads:

```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_CC_4b_Irreducible_CC_Backgrounds_E1_P0_P80_1M_MG373_v1.5'
$Expected = ((Get-Content "$N.zip.sha256" -Raw).Trim() -split '\s+')[0]
$Actual = (Get-FileHash "$N.zip" -Algorithm SHA256).Hash
if ($Actual -ne $Expected) { throw 'SHA256 mismatch' }
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
if ($LASTEXITCODE -ne 0) { throw 'SCP failed' }
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```

Linux Mint:

```bash
cd ~/Downloads
N=FCCmue_CC_4b_Irreducible_CC_Backgrounds_E1_P0_P80_1M_MG373_v1.5
sha256sum -c "$N.zip.sha256" && scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```

## 2. CERN safe extraction and namespace

```bash
cd "$HOME"
N=FCCmue_CC_4b_Irreducible_CC_Backgrounds_E1_P0_P80_1M_MG373_v1.5
export EOS_MGM_URL=root://eosuser.cern.ch
fs listquota "$HOME"
df -h "${TMPDIR:-/tmp}"
eos quota /eos/user/h/hakhanpo
sha256sum -c "$N.zip.sha256" && unzip -t "$N.zip" && test ! -e "$N" && unzip -q "$N.zip"
```

If the directory already exists, stop and inspect it rather than extracting over it. If the archive check fails, stop. Do not remove any older package. Then:

```bash
cd "$HOME/$N"
sha256sum -c SHA256SUMS
cat config/paths.json config/runtime.json config/physics.json config/resources.json
source config/environment.sh
PY="$FCC_PYTHON"
echo "$FCC_MG_ROOT"
echo "$FCC_EOS"
```

The reference-derived bootstrap selects the LCG interpreter before any Python is executed and resets incompatible inherited environment variables. `config/paths.json` is authoritative, not manually exported stale paths. Expected MG path `/eos/user/h/hakhanpo/MG5_aMC_v3_7_3`, EOS `/eos/user/h/hakhanpo/$N`, Python `/cvmfs/sft.cern.ch/lcg/views/LCG_107/x86_64-el9-gcc13-opt/bin/python3`. Every fresh SSH login: return to the package and repeat `source config/environment.sh; PY="$FCC_PYTHON"`. Stop if initialization fails. Do not use system Python or install additional HEPTools.

## 3. Runtime, tests, static model, manifest, quota, preflight

```bash
"$PY" --version
cat "$FCC_MG_ROOT/VERSION"
command -v gcc g++ gfortran
condor_version
"$PY" run.py runtime-check
"$PY" run.py test
cat state/tests.json
# Expect 256 tests, OK; stop on error.
"$PY" run.py model-check --installed
"$PY" run.py manifest
"$PY" run.py quota
"$PY" run.py preflight
cat state/preflight.json
```

Expected LCG_107 EL9, Python 3.11.9, NumPy 1.26.4, GCC 13.1.0, MadGraph 3.7.3. Static model check verifies presence and hashes of required SM source and all ten cards; it is not gauge or matrix-element validation. Manifest: 1 environment, 18 physics, 21 performance, 140 production; total 14,780,000 requested ordinary/pilot events. Frozen manifests are checked, not regenerated. Preflight checks runtime, model-source presence, installed executable/version identity, applicable quota and real XRootD round trip. Stop unless tests and preflight PASS. Actual quota is measured, not copied from the old campaign.

## 4. Environment-only worker pilot

```bash
"$PY" run.py status environment
"$PY" run.py submit environment --dry-run
find submissions -name jobs.sub -print
```

Inspect the newest descriptor. Then submit once:

```bash
"$PY" run.py submit environment
"$PY" run.py status environment
condor_q
```

Monitor with `watch -n 10 condor_q`; Ctrl+C exits watch. Record the printed cluster. After it completes:

```bash
find "$FCC_EOS/environment" -name COMPLETE.json -print
"$PY" run.py validate-environment
cat state/environment.json
```

This worker checks the same runtime identity and actual EOS access. It does not generate events. Do not proceed without PASS. For a failed job, inspect `submissions/*/logs` and `$FCC_EOS/failures`; Use the explicit retry procedure in §10 for environment as well, only after no active job remains and cause is fixed. Global queue errors must never be treated as an empty queue.

## 5. Private preparation — verified v1.5 transaction

Check available local scratch (`df -h /tmp`); preparation exports and compresses nine processes in private temporary space and may require significant CPU/disk. Follow CERN login-node usage policy; if heavy, run in an appropriate allocated CERN session with the same environment and AFS/EOS access.

```bash
set -o pipefail
"$PY" run.py prepare 2>&1 | tee prepare_v1.5.log
```

Stop on error. Local diagnostics survive failure under `state/prepare_diagnostics/attempt_*`, including raw native cards and generator logs. Check `cat state/latest_prepare_attempt.json`. A successful preparation stages the selective reference runtime (not HEPTools), verifies required exporter templates, exports nine ordinary/closure candidates and attempts A04 standalone export, audits native/effective cards, and publishes a unique immutable prepared attempt with a root manifest last. It does not generate events. Check the actual results:

```bash
cat state/prepared.json
cat state/latest_prepare_attempt.json
"$PY" run.py prepare-status
ART=$("$PY" -c 'import json,os; from pathlib import Path; p=Path(os.environ["FCC_EOS"])/"prepared"; print(p/json.loads((p/"manifest.json").read_text())["artifact_dir"])')
ls -lh "$ART"
cat "$ART/runtime_staging.json"
less "$FCC_EOS/prepared/manifest.json"
less "$ART/A01_export.log"
less "$ART/A01_native_run_card.dat"
less "$ART/A01_effective_run_card.dat"
less "$ART/A01_effective_param_card.dat"
cat "$ART/A01_matching_audit.json"
cat "$ART/A01_run_card_audit.json"
```

Repeat the inspection for A02,A03,A05–A08,V01,V02. Check actual diagram content and coupling orders (generated matrix-source hashes are recorded). Counts from log regex are only candidates; inspect source/diagrams. Inspect A04 standalone attempt status, not independent integration. Review every unmodified field, finite widths, effective electroweak and QCD parameters, all disabled cuts, beam order and helicities. Native `RunCardLO` is used on both edited card and generated LHE banner. Historical v1.4 native compatibility was established for the nine ordinary/closure exports. v1.5 must repeat those gates. A04 is a candidate, not independently integrated. Inspect `A04_export.log`, `A04_packaging_audit.json` if present, and the manifest report. The transaction verifies remote archives/diagnostics and final XRootD manifest, then waits for mounted visibility before writing the local gate.

If preparation fails or is interrupted, **do not simply rerun it**. First:

```bash
"$PY" run.py prepare-status
cat state/latest_prepare_attempt.json
ls -ld state/submit.lock
xrdfs root://eosuser.cern.ch ls -l "$FCC_EOS/prepared"
"$PY" run.py recover-prepared --check
```

For a published, verified attempt (explicit commit required):

```bash
"$PY" run.py recover-prepared --commit
cat state/prepared.json
cat state/prepared_recovery_audit.json
```

For an unpublished complete attempt or missing archives with compatible original-host cache, use the separate explicit resume path after inspecting the evidence, not both commit and resume indiscriminately:

```bash
"$PY" run.py prepare --resume
cat state/prepared.json
```

If several candidates exist, specify `--attempt` and the exact UUID from prepare-status for either command. Existing matching gate is preserved. If the remote bytes differ, the cache is missing with incomplete uploads, a lock is abandoned/ambiguous, or the signature changed, stop for review. The historical external v1.4 recovery utility is not used on v1.5. See `PREPARATION_RECOVERY_GUIDE.md` and `PREPARATION_RESUME_GUIDE.md` for exact alternatives and stop conditions. A temporary mount delay is retried; persistent mount failure is recoverable, not permission to forge a PASS. Before the complete archive checkpoint, partial export resume is not implemented. Check quota and private cache disk usage.

## 6. Review actual signal and SM model conventions

`reference/signal_param_card_SM.dat` is an exact copied signal package reference, not a measured LHE receipt. Prefer an actual validated SM signal LHE from the independent campaign (not a failed attempt). Extract its SLHA as follows:

```bash
SIG_EOS=/eos/user/h/hakhanpo/FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3
find "$SIG_EOS" -name COMPLETE.json -print | head -20
read -r -p 'Absolute path to validated SM signal LHE (kappa3=1): ' SIG_LHE
"$PY" -c 'import sys; from fccmue.lhe import block; print(block(sys.argv[1],"slha"))' "$SIG_LHE" > state/SM_signal_reference.slha
"$PY" run.py compare-reference state/SM_signal_reference.slha
```

If actual validated signal events are unavailable, review the bundled source reference explicitly as *configuration provenance only* (`run.py compare-reference reference/signal_param_card_SM.dat`); historical rate comparison is provisional and cannot certify a completed signal sample. The original signal model has an external BR of 0.582; its tree-level Yukawa/width convention gives a different value. Review the actual background V01 parameter card, especially bottom Yukawa mass, widths and EW scheme. Do not force agreement by scaling direct-decay samples or altering widths without independent physical justification. Complete the gauge and model review and record the actual evidence in the note. For G0:

```bash
read -r -p 'Detailed model/coupling-order/cut review note: ' MODEL_NOTE
"$PY" run.py review-cards --confirm-inclusive --reference-param-card state/SM_signal_reference.slha --model-note "$MODEL_NOTE"
```

If it stops because the native analytic tree BR differs from the external 0.582, inspect the reported convention. Only after explicitly accepting the actual tree-level complete SM convention for the background, rerun with `--accept-native-br` appended. If using the bundled reference instead, replace the path with `reference/signal_param_card_SM.dat` and record that limitation in the note. This acceptance is not permission to label a mismatched external signal subtraction as a matched remainder. Any scientifically justified input overrides must be made before preflight in a separate reviewed namespace.

## 7. Physics pilots

18 jobs, 20,000 each, nine candidate categories × P0/P80. These are the first actual event-generating jobs; do not jump to full production.

```bash
"$PY" run.py submit physics --dry-run
"$PY" run.py submit physics
"$PY" run.py status physics
"$PY" run.py monitor physics
condor_q -hold
```

For live progress, run `"$PY" run.py monitor physics --watch 30` (Ctrl+C to stop); `--deep` is one-shot. After all 18 complete, inspect actual logs and LHE/banner receipts. For the actual printed numeric cluster ID (enter at prompt):

```bash
read -r -p 'Physics cluster ID: ' CL
condor_history "$CL" -af ClusterId ProcId JobStatus ExitCode RemoteWallClockTime MemoryUsage DiskUsage
find "$FCC_EOS/physics" -name COMPLETE.json | wc -l
"$PY" run.py validate-physics
cat state/physics_validation_report.json
```

The first validation intentionally stops if the independent interference integration is unavailable. It writes the report. If any numerical check FAILs, diagnose; do not accept fallback as a way to bypass failed physics. If numerical gates pass, review the derived signed difference, low-statistics flags and actual native-tree BR, then explicitly accept the documented A04 limitation for ordinary production:

```bash
"$PY" run.py validate-physics --accept-subtraction-fallback
"$PY" run.py collect physics --no-plots
```

Inspect `resonance_diagnostic` in the report: an A05 > FULL excess beyond three combined marginal errors requires scientific review before full production. The historical v1.4 anomaly may be due to overlapping decay-chain assignments; the cause is not established. Do not add these diagnostics to FULL. Stable HH closure uses historical signal pilot rates (not completed signal records). Direct-decay closure uses native tree BR squared, with a provisional finite-window tolerance; this is not a higher-order BR prediction. Review fiducial/shape statistics separately. `collect physics` without `--no-plots` produces the corresponding plots. Coherent FULL is the physical exact-final-state prediction, not a background to add to HH.

## 8. Performance pilots and storage

```bash
"$PY" run.py submit performance --dry-run
"$PY" run.py submit performance
"$PY" run.py status performance
"$PY" run.py monitor performance --watch 30
```

21 jobs: each of the seven ordinary categories at P80, 20,000 events on 1,4,8 cores. After completion:

```bash
read -r -p 'Performance cluster ID: ' CL
condor_history "$CL" -af ClusterId ProcId JobStatus ExitCode RequestCpus RequestMemory RemoteWallClockTime RemoteUserCpu RemoteSysCpu MemoryUsage DiskUsage
"$PY" run.py validate-pilots
cat state/pilots.json
"$PY" run.py quota
```

Review actual peak aggregate memory and disk as reported by Condor, CPU efficiency, transfer overhead and time limits. Projection from 20k to 100k is not guaranteed linear. New remote read-back adds I/O and disk usage not included in the before-transfer timing; use actual Condor history and peak measurements. Required disk/CPU may need revision. Changing resources or event targets invalidates signatures and requires a separately reviewed derivative with matching frozen manifests, not an edit to a running campaign. Storage margin 1.5; shared EOS quota may change as signal jobs run.

## 9. Explicit production authorization

Only after all prior gates pass and the resource/physics review is satisfactory:

```bash
read -r -p 'Detailed resource/physics review note: ' REVIEW_NOTE
"$PY" run.py authorize --confirm-production --review-note "$REVIEW_NOTE"
# Only after authorization passes:
"$PY" run.py submit production --dry-run
```

If the authorization stops at an A05 warning, inspect the pilot A05 normalization, identical-H assignment, and overlap. Only if proceeding with A05 **as a diagnostic-only sample** is scientifically acceptable, record the actual review in a note containing A05 and explicitly acknowledge the limitation:

```bash
read -r -p 'Detailed A05 diagnostic-only and resource review note: ' REVIEW_NOTE
"$PY" run.py authorize --confirm-production --review-note "$REVIEW_NOTE" --acknowledge-a05-diagnostic
"$PY" run.py submit production --dry-run
```

If gauge/model/normalization risks invalidate a required calculation, stop rather than accept a warning. Acknowledgement is not proof of gauge consistency. Review the descriptor: exactly 140 jobs initially, 100,000 events each, 14M requested. Then:

```bash
"$PY" run.py submit production
"$PY" run.py status production
"$PY" run.py monitor production --watch 30
```

## 10. Monitoring, retry and recovery

```bash
"$PY" run.py status production
condor_q -hold
condor_q -global -constraint "FCCmueCampaign == \"$FCC_PROJECT\"" -af ClusterId ProcId JobStatus FCCmueJobId HoldReason
find "$FCC_EOS/production" -name COMPLETE.json | wc -l
```

Status and fast monitor are lightweight inspection, not deep full-payload verification. `"$PY" run.py monitor production --deep` checks remote marker reconciliation and hashes of currently completed receipts. The monitor distinguishes provisional rates and event counts. See `PRODUCTION_MONITORING_GUIDE.md`. A marker alone is not final validation. Inspect job stdout/stderr, actual `generation.log`, matching/card audit JSON and EOS `failures` logs. Avoid printing credentials. Correct the cause before retry. Use `--retry` to select missing inactive jobs only, not duplicating existing complete chunks:

```bash
read -r -p 'Document verified scheduler/history and remote-output reconciliation: ' RETRY_NOTE
"$PY" run.py submit production --retry --retry-note "$RETRY_NOTE" --dry-run
"$PY" run.py submit production --retry --retry-note "$RETRY_NOTE"
```

Replace stage with `physics`, `performance` or `environment` as applicable. A held job is active; do not duplicate it. Removing a specific held job is a separate operator action after inspecting its identity. If the submission intent is ambiguous, examine scheduler and Condor history, then use:

```bash
"$PY" run.py resolve-submission --help
"$PY" run.py quarantine --help
```

For explicit quarantine provide stage, exact manifest job_id, exact `attempt_<32 hex>` and meaningful `--reason`; for resolve-submission provide actual intent path and `--note`. Both preserve records. Never select between duplicate valid outputs automatically, never copy old state, never delete an EOS namespace. The canonical shared AFS lock prevents cooperating concurrent operations across hosts; it records owner metadata. Remote/mounted completion inventory and missing remote attempt checks block ambiguous retries. Do not use a duplicate tree or remove a stale lock without confirming its owner is no longer active on the recorded host. An unexplained partial attempt is not automatically discarded; inspect and explicitly quarantine only confirmed invalid output. Never treat a successful exit without visible receipts as proof the output is missing.

## 11. Collection and plots

Once all 140 markers exist, run on an appropriate allocated node (plots and deep SHA checks can be substantial):

```bash
"$PY" run.py collect production --no-plots
"$PY" run.py collect production
ls -lt "$FCC_EOS/collected"
```

Run either mode, or both if separate numerical and full-plot collections are desired. Each makes a new output directory. The full command produces differential CSV/PDF/PNG and overlays. `--no-plots` now also produces `cutflow.csv`. Collection uses fresh output directories and validates all original payload hashes, event counts, prepared manifest identity and independent chunk rate consistency. The full command produces differential CSV/PDF/PNG and overlays. Signed A04 is derived, not independent. Inspect `collection_receipt.json`, `cross_sections.csv`, `cutflow.csv`, `ew_qcd_closure.csv`, `polarization_closure.csv`, and `histogram_missing.csv` in the output directory (the `--no-plots` mode writes combined/rate/cutflow/closure data; histogram_missing is full-plot only). Verify the exact printed collection directory, rather than automatically guessing from the newest file:

```bash
read -r -p 'Absolute path to the completed production collection directory: ' OUT
"$PY" run.py verify-collection "$OUT"
cat "$OUT/collection_receipt.json"
column -s, -t < "$OUT/cross_sections.csv"
column -s, -t < "$OUT/cutflow.csv"
```

Expected verified production count: 140 chunks and 14,000,000 events. The receipt includes output hashes and original receipt identities. This establishes software/data completion, not final phenomenological approval. No fake results are shipped. Do not add resonance diagnostics to FULL.

For signal overlays, prepare a JSON map as documented in `SIGNAL_BACKGROUND_COMBINATION_PROTOCOL.md` containing actual validated SM signal paths, hashes, rates and counts for P0/P80. Then:

```bash
read -r -p 'Absolute path to reviewed signal-map JSON: ' SIGMAP
"$PY" run.py collect production --signal-map "$SIGMAP"
```

External NWA normalization is shown as a comparison; the signed remainder is produced only with an explicitly attested matched native normalization. No automatic non-SM coherent extrapolation.

## 12. Independent backup

Use an authorized compute/workstation environment with EOS mounted and a genuinely independent backup filesystem. It must not be another directory in the same EOS quota or AFS. After final validation:

```bash
read -r -p 'Existing independent backup filesystem directory: ' BACKUP
bash scripts/backup_results.sh "$BACKUP" --confirm-independent
```

The script requires a verified production collection, refuses overwrites, checks independent device/path, copies by rsync, and deep-verifies all 140 production payloads, prepared archives/diagnostics and production collection inventories. Keep the release ZIP and its checksum separately, as well as Condor history. Failed backup attempts are preserved for review.

## 13. Optional generation-profile comparison

G0 is the default. Do not activate G1/G2 to make a difficult integral silently converge. In a separate clean copy, explicitly edit `config/physics.json` generation_profile and `config/paths.json` project suffix (`_G1` or `_G2`), review and regenerate that derivative's checksum inventory; source a fresh environment. The HTCondor campaign identifier follows the configured versioned project. Repeat all gates, use `review-cards --confirm-profile G1` (or G2) with the reference and note, then compare actual common-phase-space results using `run.py compare-profiles --help`. G0 remains the authoritative inclusive target. No auto fallback.

## 14. Export and preserve final deliverables

The collection path printed by `collect` is a directory of numerical and graphical results, not an archive of every event. On an appropriate allocated node, with sufficient independent local scratch, use the exact verified collection path `$OUT` and create an archive of the collected outputs (not the 14M raw event LHE files; those are protected by independent backup):

```bash
"$PY" run.py verify-collection "$OUT"
EXPORT_DIR=$(mktemp -d "${TMPDIR:-/tmp}/fccmue_collection_XXXXXX")
TAR="$EXPORT_DIR/$(basename "$OUT").tar.gz"
tar -C "$(dirname "$OUT")" -czf "$TAR" "$(basename "$OUT")"
tar -tzf "$TAR" > "$EXPORT_DIR/archive_members.txt"
head -20 "$EXPORT_DIR/archive_members.txt"
(cd "$EXPORT_DIR" && sha256sum "$(basename "$TAR")" > "$(basename "$TAR").sha256")
printf 'Copy these two files from the current host: %s and %s.sha256\n' "$TAR" "$TAR"
hostname -f
```

Transfer from that specific host while scratch remains available, using Windows PowerShell or Linux terminal (enter actual host and exact printed file path):

```powershell
$CernHost = Read-Host 'Specific LXPLUS or allocated host with archive access'
$RemoteTar = Read-Host 'Absolute remote .tar.gz path'
scp "hakhanpo@${CernHost}:${RemoteTar}" "hakhanpo@${CernHost}:${RemoteTar}.sha256" .
$LocalTar = Split-Path -Leaf $RemoteTar
$Expected = ((Get-Content "$LocalTar.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash $LocalTar -Algorithm SHA256).Hash -ne $Expected) { throw 'Checksum mismatch' }
```

```bash
read -r -p 'Actual host: ' CERN_HOST
read -r -p 'Absolute remote .tar.gz path: ' REMOTE_TAR
scp "hakhanpo@$CERN_HOST:$REMOTE_TAR" "hakhanpo@$CERN_HOST:$REMOTE_TAR.sha256" .
sha256sum -c "$(basename "$REMOTE_TAR").sha256"
```

If direct SSH to an allocated host is unavailable, first copy the archive into an accessible authorized transfer location with sufficient quota. Retain the source ZIP/checksum, independent verified backup, prepared manifest, cards, generation logs, all 140 LHE samples, collection receipt, scientific notes and actual Condor history. Final scientific work still includes gauge checks, A05 resonance normalization, interference precision and matched branching conventions. Existing v1.4 is a separate functioning campaign: continue it using its own guide/receipt/signature if already in production. Do not import its PASS receipts or identical-seed samples into v1.5. No artifact migration implemented.

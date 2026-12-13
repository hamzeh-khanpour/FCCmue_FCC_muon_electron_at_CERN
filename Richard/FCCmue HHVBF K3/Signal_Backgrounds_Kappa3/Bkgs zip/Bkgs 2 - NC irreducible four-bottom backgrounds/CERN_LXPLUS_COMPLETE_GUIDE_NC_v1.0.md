# CERN LXPLUS complete guide — Task 3: NC irreducible four-bottom framework

**Stop on any unexpected nonzero exit, invalid receipt, incorrect job inventory or failed numerical gate.** Commands are sequential, not a script to submit everything automatically. Native CERN tests must run anew. 1 environment job, 63 physics jobs (1,260,000 events), 21 performance jobs (420,000 events), 140 ordinary production jobs (14,000,000 events). Total 225 jobs, 15,680,000 requested events. N04 is signed subtraction; NV01/NV02 pilot-only.

## 1. Download, integrity, upload and environment
Windows PowerShell (Downloads):
```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_NC_4b_Backgrounds_E1_P0_P80_1M_MG373_v1.0'
Get-FileHash "$N.zip" -Algorithm SHA256
Get-Content "$N.zip.sha256"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```
Compare both SHA values before SCP. On Linux set N to archive stem, use `sha256sum -c "$N.zip.sha256"` and equivalent SCP/SSH. On CERN:
```bash
cd "$HOME"
N=FCCmue_NC_4b_Backgrounds_E1_P0_P80_1M_MG373_v1.0
fs listquota
eos quota /eos/user/h/hakhanpo
df -h /tmp
sha256sum -c "$N.zip.sha256"
unzip -t "$N.zip"
test ! -e "$N" && unzip -q "$N.zip"
```
Stop if directory exists or extraction fails. Do not overwrite any CC or signal campaign. After fresh extraction verify `sha256sum -c SHA256SUMS` from inside package. On every reconnect:
```bash
cd "$HOME/FCCmue_NC_4b_Backgrounds_E1_P0_P80_1M_MG373_v1.0"
source config/environment.sh && PY="$FCC_PYTHON"
"$PY" --version
cat "$FCC_MG_ROOT/VERSION"
echo "$FCC_EOS"
"$PY" run.py runtime-check
```
Expected Python 3.11.9, MG 3.7.3, exact new EOS namespace. Stop if sourcing fails; never reuse stale environment variables.

## 2. NC initial manifest
```bash
"$PY" run.py manifest
```
Expected: environment 1, physics 63, performance 21, production 140. Review exact native card candidates; no native NC PASS shipped.

## 3. Software, model and environment gates
```bash
"$PY" run.py test
"$PY" run.py model-check --installed
"$PY" run.py manifest
"$PY" run.py quota
"$PY" run.py preflight
cat state/preflight.json
"$PY" run.py submit environment --dry-run
"$PY" run.py submit environment
"$PY" run.py monitor environment --watch 30
```
After worker completion Ctrl+C to exit monitor:
```bash
"$PY" run.py validate-environment
cat state/environment.json
```
Require fresh PASS receipts bound to this signature. No historical CC receipts accepted.

## 4. Preparation and recovery
```bash
set -o pipefail
"$PY" run.py prepare 2>&1 | tee prepare_v1.0.log
"$PY" run.py prepare-status
cat state/prepared.json
find state/prepare_diagnostics -type f
```
Inspect logs, native and effective cards and remote archive evidence. For interrupted successful remote commit use `"$PY" run.py recover-prepared --check` then `"$PY" run.py recover-prepared --commit` only after successful read-only check. For compatible persistent archive checkpoint use `"$PY" run.py prepare --resume`. No rerun after success. Never delete locks without proving no owner or operation remains.

## 5. Scientific review
Bundled `reference/signal_param_card_SM.dat` is historical CC provenance, not matched NC reference. Supply compatible signal parameter card if available. Compare actual masses, native widths, Yukawas and generation/matching cuts:
```bash
REF=reference/signal_param_card_SM.dat
"$PY" run.py compare-reference "$REF"
read -r -p 'Actual scientific model and card review (80+ characters): ' MODEL_NOTE
"$PY" run.py review-cards --confirm-inclusive --model-note "$MODEL_NOTE" --reference-param-card "$REF"
```
If only remaining stop is documented native BR convention, explicitly accept only after review by repeating with `--accept-native-br` appended. Verify `cat state/cards.json`.
Run native order/gauge/Lorentz audit and inspect all logs:
```bash
"$PY" run.py audit-nc
cat state/nc_native_audit.json
find state/nc_native_audit -type f
```
Wide-order diagram counts must close. Gauge and Lorentz outputs require scientific review; tests may be inapplicable or use model defaults rather than matched production parameters. Count PASS is not gauge proof.
## 6. Physics pilots
```bash
"$PY" run.py submit physics --dry-run
"$PY" run.py submit physics
"$PY" run.py monitor physics --watch 30
```
After all verified, Ctrl+C and run:
```bash
"$PY" run.py monitor physics --deep
"$PY" run.py validate-physics
cat state/physics_validation_report.json
```
First validation may stop for missing explicit review. If all numeric criteria pass, review actual cut convergence, helicity, forward region, statistics and native audit. Only if scientifically acceptable:
```bash
read -r -p 'Actual NC physics and native audit review (80+ characters): ' NC_NOTE
"$PY" run.py validate-physics --accept-subtraction-fallback --nc-review-note "$NC_NOTE"
cat state/physics.json
"$PY" run.py collect physics --no-plots
```
Low statistics remain limitations; no automatic production approval.

## 7. Performance pilots and resource approval
```bash
"$PY" run.py submit performance --dry-run
"$PY" run.py submit performance
"$PY" run.py monitor performance --watch 30
```
After all verified:
```bash
"$PY" run.py validate-pilots
cat state/pilots.json
"$PY" run.py quota
```
Inspect actual cluster history, memory/disk peaks and transfer/read-back time. Baseline 8 cores, 24 GB memory, 30 GB disk, tomorrow flavour, performance pilots 1/4/8 cores. Linear estimates are not actual run time or peak resources. Review physics, resources and known limitations:
```bash
read -r -p 'Actual production and resource review (80+ characters): ' REVIEW_NOTE
"$PY" run.py authorize --confirm-production --review-note "$REVIEW_NOTE"
```
If N05 diagnostic is flagged, only after investigation and explicit acceptance use `--acknowledge-n05-diagnostic` with meaningful note containing N05. It remains overlapping, not additive.
Verify `cat state/authorization.json` before production.

## 8. Production, recovery and collection
```bash
"$PY" run.py submit production --dry-run
"$PY" run.py submit production
"$PY" run.py monitor production --watch 30
```
Record cluster ID and verify jobs against frozen manifest. `watch -n 10 condor_q` supplementary. Check history by actual cluster ID. If job fails inspect logs under `$FCC_EOS/failures/production/`. Confirm inactive original job and no recoverable remote output. Retain seed and config, retry only missing chunks:
```bash
read -r -p 'Actual failure and reconciliation review: ' RETRY_NOTE
"$PY" run.py submit production --retry --retry-note "$RETRY_NOTE" --dry-run
```
Only if missing-job count exactly expected, repeat without `--dry-run`. No automatic repeated retry. If `results.dat` missing inspect debug diagnostics; repeated failure may require controlled separate configuration. Never fabricate results.
Read-only numerical summary while incomplete:
```bash
"$PY" run.py summary production --deep 2>&1 | tee provisional_results.txt
```
Only after all expected receipts and events verified:
```bash
"$PY" run.py monitor production --deep
"$PY" run.py collect production
```
Use `--no-plots` instead for numbers only. Final collection stops on missing chunks. Use actual printed directory:
```bash
read -r -p 'Absolute collection directory printed above: ' OUT
if [ -n "$OUT" ] && [ -f "$OUT/collection_receipt.json" ]; then
    "$PY" run.py verify-collection "$OUT" && cat "$OUT/FINAL_RESULTS.txt" | tee FINAL_RESULTS.txt
else
    echo 'STOP: no valid collection directory'
fi
```
Download FINAL_RESULTS.txt, cross_sections.csv, cutflow.csv, combined.json, collection_receipt.json and closure CSVs using SCP with actual path. Preserve LHEs and provenance. Independent backup only to reviewed destination with space:
```bash
read -r -p 'Independent backup destination: ' BACKUP
bash scripts/backup_results.sh "$BACKUP" --confirm-independent
```
Review checksum/receipt. Do not delete EOS originals.



## Remaining scientific limitations
G0 may be numerically unstable in the forward region; finite masses alone do not prove numerical convergence. F2/F3 restrict lepton pT and eta; Q² is monitored, not independently cut in this release. Native wide-order export and gauge/Lorentz diagnostics pending. Independent N04 integration and full gauge-choice comparison NOT_TESTED. No compatible NC HH reference supplied; external closure NOT_TESTED. N05–N08 overlap N01; no matched signal subtraction approved.

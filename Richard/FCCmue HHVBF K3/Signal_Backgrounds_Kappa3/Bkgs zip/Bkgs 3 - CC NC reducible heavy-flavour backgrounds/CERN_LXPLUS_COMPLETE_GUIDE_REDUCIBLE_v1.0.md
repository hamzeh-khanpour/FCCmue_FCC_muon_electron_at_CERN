# CERN LXPLUS complete guide — Task 4: discovery-first resolved CC/NC reducible flavour framework

**Stop on any unexpected nonzero exit, invalid receipt, incorrect job inventory or failed numerical gate.** Commands are sequential, not a script to submit everything automatically. Native CERN tests must run anew. Initially 1 environment job and no physics/performance/production jobs. Native discovery must freeze C exclusive nonempty classes; 6C physics jobs (120,000C events), 3C performance jobs (60,000C events), 2C*(events_per_class/100000) production jobs. Total production 2C*events_per_class. One million per class/polarization is proposed only.

## 1. Download, integrity, upload and environment
Windows PowerShell (Downloads):
```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_CC_NC_Reducible_HeavyFlavour_E1_P0_P80_MG373_v1.0'
Get-FileHash "$N.zip" -Algorithm SHA256
Get-Content "$N.zip.sha256"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```
Compare both SHA values before SCP. On Linux set N to archive stem, use `sha256sum -c "$N.zip.sha256"` and equivalent SCP/SSH. On CERN:
```bash
cd "$HOME"
N=FCCmue_CC_NC_Reducible_HeavyFlavour_E1_P0_P80_MG373_v1.0
fs listquota
eos quota /eos/user/h/hakhanpo
df -h /tmp
sha256sum -c "$N.zip.sha256"
unzip -t "$N.zip"
test ! -e "$N" && unzip -q "$N.zip"
```
Stop if directory exists or extraction fails. Do not overwrite any CC or signal campaign. After fresh extraction verify `sha256sum -c SHA256SUMS` from inside package. On every reconnect:
```bash
cd "$HOME/FCCmue_CC_NC_Reducible_HeavyFlavour_E1_P0_P80_MG373_v1.0"
source config/environment.sh && PY="$FCC_PYTHON"
"$PY" --version
cat "$FCC_MG_ROOT/VERSION"
echo "$FCC_EOS"
"$PY" run.py runtime-check
```
Expected Python 3.11.9, MG 3.7.3, exact new EOS namespace. Stop if sourcing fails; never reuse stale environment variables.

## 2. Native flavour discovery — required before preflight
Use an approved compute allocation with adequate scratch. Each bounded batch exports candidate amplitudes; it may be expensive. Do not submit production yet.
```bash
"$PY" run.py candidate-inventory > candidates.json
"$PY" run.py discover-flavours --channel CC --limit 10
"$PY" run.py discover-flavours --channel NC --limit 10
```
Repeat each bounded batch until it prints `No outstanding candidates`. Inspect `state/flavour_discovery/*.json` and corresponding logs; failures must be resolved, no-diagram evidence explicitly reviewed. Do not edit evidence to force success. When both channels complete, choose statistics and review actual exclusive grouping, finite masses, cut strategy and amplitude evidence:
```bash
read -r -p 'Actual discovery and generation-profile review (80+ characters): ' INVENTORY_NOTE
read -r -p 'Approved events per class per polarization (multiple of 100000): ' EVENTS
"$PY" run.py freeze-inventory --review-note "$INVENTORY_NOTE" --events-per-class "$EVENTS"
sha256sum -c SHA256SUMS
"$PY" run.py manifest
```
Freeze changes the deployed signature and manifests; initial ZIP checksum describes original distribution. If interrupted before config commit, inspect state and repeat freeze. If interrupted after config commit before checksum regeneration, stop and audit derived inventory; do not refreeze or manually write PASS receipts. Existing remote campaign or preflight blocks freeze. One million events is a proposal only.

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
"$PY" run.py review-cards --confirm-profile R0 --model-note "$MODEL_NOTE" --reference-param-card "$REF"
```
If only remaining stop is documented native BR convention, explicitly accept only after review by repeating with `--accept-native-br` appended. Verify `cat state/cards.json`.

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
read -r -p 'Actual IR, forward-region and amplitude review (80+ characters): ' IR_NOTE
"$PY" run.py validate-physics --review-note "$IR_NOTE"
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

## 9. Optional tagged reanalysis
Prepare own JSON map per FLAVOUR_TAGGING_FRAMEWORK.md. USER_APPROVED status, real provenance and nominal scenario required.
```bash
read -r -p 'Path to approved efficiency JSON: ' MAP
"$PY" run.py collect-tagged "$MAP" --stage production
```
Preserve printed directory, tagging_receipt.json, configuration, tagged cross-section/systematic/effective-statistics CSVs and combined JSON. Separate from untagged collection. No detector simulation claim.

## Remaining scientific limitations
No native amplitude inventory frozen yet; 188 candidates (94/channel), 36 potential classes are combinatorial, not nonzero amplitudes. No independent EW/QCD separation or resonance-specific diagnostics in this first reducible release. No official detector tagging map, full covariance or shower/detector validation. Exact helicity endpoints may be inefficient or forbidden in CC; stop if native generation fails and review the manifest rather than invent events.

# CERN LXPLUS complete guide — Task 5: mixed-current backgrounds — discovery-first

**Stop on any unexpected nonzero exit, invalid receipt, incorrect job inventory or failed numerical gate.** Commands are sequential, not a script to submit everything automatically. Native CERN tests must run anew. Initially the archive contains one environment descriptor and zero physics, performance or production jobs. Native discovery and freeze are mandatory **before preflight**. There are 120 charge/baryon-balanced final-state candidates (60/channel), 32 possible grouped FULL classes and 360 candidate FULL/EW/QCD discovery records. These are combinatorial counts, not nonzero amplitudes. After freeze, let C be the number of nonempty ordinary production groups (FULL plus existing EW/QCD sectors), and D=10 the resonance/stable validation process candidates. A single target E events per ordinary group per polarization is selected explicitly; E must be a positive multiple of 100,000. The default recommendation is E=1,000,000. Ordinary jobs = 2 C E/100000; production events = 2 C E. Physics jobs = 6 per MCPLUS process and 7 per MCMINUS process, including the diagnostic candidates. Performance = 3C jobs. Native MadGraph and CERN execution have not been performed for this release. All resource choices require fresh pilots.

## 1. Download, integrity, upload and environment
Windows PowerShell (Downloads):
```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0'
Get-FileHash "$N.zip" -Algorithm SHA256
Get-Content "$N.zip.sha256"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```
Compare both SHA values before SCP. On Linux Mint, execute:
```bash
cd "$HOME/Downloads"
N=FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0
sha256sum -c "$N.zip.sha256" && scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```
On CERN:
```bash
cd "$HOME"
N=FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0
fs listquota
eos quota /eos/user/h/hakhanpo
df -h /tmp
sha256sum -c "$N.zip.sha256"
unzip -t "$N.zip"
test ! -e "$N" && unzip -q "$N.zip"
```
Stop if directory exists or extraction fails. Do not overwrite any CC or signal campaign. After fresh extraction verify `sha256sum -c SHA256SUMS` from inside package. Compare the external hash before transfer; never extract over an existing directory. On every reconnect:
```bash
cd "$HOME/FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0"
source config/environment.sh && PY="$FCC_PYTHON"
"$PY" --version
cat "$FCC_MG_ROOT/VERSION"
echo "$FCC_EOS"
"$PY" run.py runtime-check
```
After extraction, execute `sha256sum -c SHA256SUMS` in the project directory. Verify `echo "$FCC_PROJECT"` and `echo "$FCC_EOS"`. Repeat the environment initialization after every reconnect. If runtime setup fails, stop. No local MadGraph installation or HEPTools is required beyond the approved installed MG3.7.3.

Run the initial test suite before discovery: `"$PY" run.py test` (223 tests expected). The freeze invalidates the initial test receipt; rerun the tests after freeze. `model-check --installed` intentionally stops until native discovery is frozen.
Expected Python 3.11.9, MG 3.7.3, exact new EOS namespace. Stop if sourcing fails; never reuse stale environment variables.

## 2. Native flavour discovery — required before preflight
Use an approved compute allocation with adequate scratch. Each bounded batch exports candidate amplitudes; it may be expensive. Do not submit production yet.
```bash
"$PY" run.py candidate-inventory > candidates.json
"$PY" run.py discover-flavours --channel MCPLUS --limit 10
"$PY" run.py discover-flavours --channel MCMINUS --limit 10
```
Each channel has 180 discovery records: FULL (broad order bounds), pure EW and QCD for each of 60 candidates. Repeat each bounded batch until it prints `No outstanding candidates`. The commands are resumable; repeated valid evidence is not regenerated. Inspect `state/flavour_discovery/*.json` and corresponding logs; failure/timeout/ambiguous native total count is a stop, never an excluded zero. Verify native log counts FULL = EW + QCD for each candidate and review all no-tree exclusions. The count check is not independent gauge proof. Inspect the 10 candidate resonance cards in `reference/mixed_candidate_cards/`; their actual MadEvent exports occur during preparation. The W decay labels include u,c and d,s,b; actual CKM support must be reviewed. Use `find state/flavour_discovery -name '*.json' | wc -l` (360 expected). Do not use any command to fake evidence. The proposal R0 has ptb=ptj=2 GeV, drbb=drbj=drjj=.05, no lepton cut; R1 uses 5 GeV and .10, F1 uses R0 plus ptl=.1 GeV, etal=9. These proposed regulators must be reviewed, not assumed approved. Do not edit evidence to force success. When both channels complete, choose statistics and review actual exclusive grouping, finite masses, cut strategy and amplitude evidence:
```bash
read -r -p 'Actual discovery and generation-profile review (80+ characters): ' INVENTORY_NOTE
read -r -p 'Approved events per ordinary group per polarization (multiple of 100000): ' EVENTS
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
Bundled `reference/signal_param_card_SM.dat` is historical CC provenance, not a matched mixed-current resonance reference. Supply compatible signal parameter card if available. Compare actual masses, native widths, Yukawas and generation/matching cuts:
```bash
REF=reference/signal_param_card_SM.dat
"$PY" run.py compare-reference "$REF"
read -r -p 'Actual scientific model and card review (80+ characters): ' MODEL_NOTE
"$PY" run.py review-cards --confirm-profile R0 --model-note "$MODEL_NOTE" --reference-param-card "$REF"
```
If only remaining stop is documented native BR convention, explicitly accept only after review by repeating with `--accept-native-br` appended. Verify `cat state/cards.json`. Then execute the mandatory native mixed-current audit on a suitable allocated node:
```bash
"$PY" run.py audit-mixed
cat state/mixed_native_audit.json
find state/mixed_native_audit -type f
```
Inspect the printed report and every referenced log. It records actual prepared masses, Hbb analytic tree convention, W/Z/top/H total widths, raw CKM inputs, native W decay amplitude evidence for 12 charge/flavour combinations and representative gauge/Lorentz diagnostics. The latter use native default parameters; they are not a full matched-parameter gauge-choice test. An explicit numerical failure blocks further submission. An unavailable check is a limitation requiring review, not a gauge PASS. Actual native W/Z branching partial widths and matched NWA closure are not implemented. Do not approve a different CKM scenario by editing this frozen package. If a heavy-flavour transition is absent, a separately reviewed physical-CKM derivative with consistent widths is required. Native W/H/Z/top decay exports are candidates; if any fail, stop and inspect, not skip mandatory diagnostics.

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
read -r -p 'Actual IR, forward-region, amplitudes, CKM, statistics and signed subtraction review (80+ characters): ' IR_NOTE
"$PY" run.py validate-physics --review-note "$IR_NOTE" --accept-subtraction-fallback
cat state/physics.json
"$PY" run.py collect physics --no-plots
```
The report compares MCPLUS P0/P80 to the +100 endpoint in the pure-CC approximation; MCPLUS −100 is not forced to generate events and remains NOT_TESTED. MCMINUS has both endpoints and the general helicity-mixture closure. Independent R0 repeats and R1/F1 cut sensitivity are separate configurations. R1 common resolved S1/S2, F1 common tagged S2 are compared; F1 removes some lost-lepton phase space, so its inclusive rate is only diagnostic. Low-statistics comparisons remain limitations: when flagged, explicitly include “low statistics” in the genuine review note only if the residual uncertainty is scientifically acceptable. Independent signed integration is NOT_TESTED; approve the subtraction fallback only after reviewing the numerical/gauge/order evidence. If a physical or numerical problem invalidates the target, stop; no acknowledgement overrides a numerical FAIL. No automatic production approval.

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

## 9. Optional tagging and category reanalysis
Prepare own JSON map per FLAVOUR_TAGGING_FRAMEWORK.md. USER_APPROVED status, real provenance and nominal scenario required.
```bash
read -r -p 'Path to approved efficiency JSON: ' MAP
"$PY" run.py collect-tagged "$MAP" --stage production
```
Preserve printed directory, tagging_receipt.json, configuration, tagged cross-section/systematic/effective-statistics CSVs and combined JSON. Separate from untagged collection. No detector simulation claim.

For the combined four-tag and lepton-category analysis, prepare a separate approved map (format in `LEPTON_ACCEPTANCE_AND_VETO_FRAMEWORK.md`):
```bash
read -r -p 'Path to approved jet+lepton efficiency JSON: ' CATEGORY_MAP
"$PY" run.py collect-categories "$CATEGORY_MAP" --stage production
```
This streams verified FULL samples only and writes separate weighted rates and covariance JSON in the printed `categories/` directory. No detector assumptions are embedded. Both map analyses require all receipts for the requested stage. Do not add EW/QCD or resonance rates to FULL. Geometry-only tags in ordinary collection are a separate parton-level diagnostic. The CC-like lost category uses missing momentum including the charged lepton; the one-lepton tagged category uses the neutrino only. Two-lepton NC migration is outside this fixed-order topology.

## 10. Download and reference export

Use the exact verified `$OUT`, not an empty variable or a guessed newest directory:
```bash
"$PY" run.py verify-collection "$OUT"
cat "$OUT/FINAL_RESULTS.txt" | tee MIXED_CURRENT_FINAL_RESULTS.txt
```
Download this from AFS using Windows PowerShell, after returning to your local terminal:
```powershell
$N = 'FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0'
Set-Location $HOME\Downloads
scp "hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/$N/MIXED_CURRENT_FINAL_RESULTS.txt" .
```
Upload the resulting text here. The verified collection also includes CSVs, combined JSON and differential plots when not using `--no-plots`. For separate archive export, make a tar.gz of the actual collection directory on sufficient approved scratch, compute SHA256, transfer from the actual host, and independently verify. Preserve production LHEs, prepared archives, native discovery evidence, pilot report, actual Condor history and independent backup. Never treat a summary of incomplete verified chunks as the final collection.

## 11. Remaining scientific and implementation limitations

- Native MG3.7.3, LCG_107 runtime, HTCondor and EOS checks for Task 5 have not been executed here. Candidate process counts do not prove amplitudes. Production is blocked until discovery, freeze, tests, native preparation, audit, numerical/resource reviews and explicit authorization.
- R0/R1/F1 and the 20 GeV resolved analysis threshold are proposed choices; no unrestricted massless multijet rate is claimed. Independent Q² generation-cut scans are not implemented. Common tagged-region convergence does not establish convergence of the lepton-lost region.
- Full native W/Z partial widths, matched NWA comparison, physical-CKM alternative, independent signed-interference integration, fully matched gauge-choice checks and zero-helicity cross-section-only integration are not implemented. MCPLUS −100 is deliberately omitted from unweighted generation. Top diagnostic cards M05/M06 still require native decay-export confirmation. Other resonances remain in FULL amplitudes; no dedicated separate cards for every possible W+jet resonance.
- Full detector response, fake/secondary leptons, shower/hadronization, detector efficiency covariance and detector-level NC double-tag migration are outside scope. Weighted category analysis exports rates and covariance, not separate weighted-category 1D/2D histograms. Untagged geometric categories and jet-tag-only analysis retain histograms. The reduced unweighted zero-selected upper bounds are conditional on generator normalization and do not include detector-systematic uncertainties.
- The package is a locally tested discovery-first framework, not a frozen production inventory. All native and scientific decisions remain with the operator.

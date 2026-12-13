# Quick start — v1.5 (full guide is authoritative)

Verify the downloaded ZIP SHA256 and upload it plus its sidecar; preserve all v1.4 data. Run blocks sequentially; stop on error. Do not blindly paste submission/approval steps before inspecting each prior stage. See the complete guide for exact PowerShell/Linux transfer, recovery, model/card review and final collection.

```bash
cd "$HOME"
N=FCCmue_CC_4b_Irreducible_CC_Backgrounds_E1_P0_P80_1M_MG373_v1.5
sha256sum -c "$N.zip.sha256" && unzip -t "$N.zip" && test ! -e "$N" && unzip -q "$N.zip"
cd "$HOME/$N"
sha256sum -c SHA256SUMS
source config/environment.sh
PY="$FCC_PYTHON"
"$PY" run.py runtime-check
"$PY" run.py test
"$PY" run.py model-check --installed
"$PY" run.py manifest
"$PY" run.py quota
"$PY" run.py preflight
cat state/preflight.json
"$PY" run.py submit environment --dry-run
```

Inspect descriptor, submit environment, monitor, then validate environment. Prepare, inspect or recover/resume if interrupted. Review cards and native BR. Physics: 18 jobs/360k, explicit A04 fallback review. Performance: 21 jobs/420k, resource review. Production: only after authorization, 140 jobs/14M. `run.py monitor <stage> --watch 30` gives rates and actual receipts. `collect production`, `verify-collection <directory>` and `scripts/backup_results.sh` preserve final results. All supported commands and stop conditions in `CERN_LXPLUS_COMPLETE_GUIDE.md`.

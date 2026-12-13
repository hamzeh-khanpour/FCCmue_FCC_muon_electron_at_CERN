# Mixed-current v1.0 — quick start
See the complete guide before executing. Stop on failure; no automatic production submission.

```bash
cd "$HOME"
N=FCCmue_MixedCurrent_Backgrounds_E1_P0_P80_MG373_v1.0
sha256sum -c "$N.zip.sha256" && unzip -t "$N.zip" && test ! -e "$N" && unzip -q "$N.zip"
cd "$HOME/$N"
sha256sum -c SHA256SUMS
source config/environment.sh && PY="$FCC_PYTHON"
"$PY" run.py runtime-check
"$PY" run.py test
"$PY" run.py candidate-inventory > candidates.json
"$PY" run.py discover-flavours --channel MCPLUS --limit 10
"$PY" run.py discover-flavours --channel MCMINUS --limit 10
```
Repeat bounded batches and review 360 discovery records before freeze. Use the complete guide for `freeze-inventory`, rerun tests, installed model check, manifest, quota, preflight, environment, prepare, review-cards, audit-mixed, physics pilots, validate-physics with explicit fallback review, performance, authorize, production dry run, submit, monitoring, final collection, verification and backup. No guessed final event count. `summary production --deep` prints available verified rates; it does not create a final receipt.

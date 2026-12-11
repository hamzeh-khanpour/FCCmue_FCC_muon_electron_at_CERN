# CERN LXPLUS — complete execution guide

**Status: pilot-stage package. Do not submit production until the pilot gates pass.** Run commands in order, and stop on any error. The package does not submit automatically. All commands below refer to included files or standard CERN tools.

## 1. Download, verify, upload

Download the ZIP and its `.zip.sha256` sidecar from the ChatGPT response. On Linux Mint, open a terminal in Downloads:

```bash
cd ~/Downloads
N=FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3
sha256sum -c "$N.zip.sha256"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh hakhanpo@lxplus.cern.ch
```

Windows PowerShell (from Downloads):

```powershell
Set-Location $HOME\Downloads
$N = 'FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3'
Get-FileHash "$N.zip" -Algorithm SHA256
Get-Content "$N.zip.sha256"
scp "$N.zip" "$N.zip.sha256" hakhanpo@lxplus.cern.ch:/afs/cern.ch/user/h/hakhanpo/
ssh hakhanpo@lxplus.cern.ch
```

Compare the hash manually in PowerShell. Ensure valid CERN credentials and sufficient AFS space before transfer; the archive is small, not the produced data.

## 2. On LXPLUS: storage and extraction

```bash
cd /afs/cern.ch/user/h/hakhanpo
export EOS_MGM_URL=root://eosuser.cern.ch
eos quota /eos/user/h/hakhanpo
fs listquota "$HOME"
N=FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3
sha256sum -c "$N.zip.sha256"
unzip -t "$N.zip"
# Preserve any existing project; stop if it already exists.
test ! -e "$N" && unzip -q "$N.zip"
# Stop if the previous command failed.
cd "$N"
sha256sum -c SHA256SUMS
source config/environment.sh
cat config/paths.json config/physics.json config/resources.json config/runtime.json
```

If the `test ! -e` check fails, do not extract over the old folder. Use a fresh project namespace only after reviewing paths and signatures; archive old state rather than deleting it.

## 3. Validate Python 3.11, LCG_107 and MadGraph on LXPLUS

The package explicitly initializes the LCG view on every shell and worker. Stop if `source config/environment.sh` fails; do not use system Python or change the shared software installation. Every fresh SSH login requires reinitialization from the new package directory.

```bash
source config/environment.sh
PY="$FCC_PYTHON"
"$PY" --version
"$PY" -c 'import sys,numpy,encodings; print(sys.executable); print(sys.version); print(numpy.__version__); print(numpy.__file__); print(encodings.__file__)'
command -v gcc g++ gfortran
gcc --version | head -1
gfortran --version | head -1
ls -l "$FCC_MG_ROOT/bin/mg5_aMC"
cat "$FCC_MG_ROOT/VERSION"
condor_version
"$PY" run.py runtime-check
```

Expected: LCG_107 x86_64-el9-gcc13-opt; Python 3.11.9, NumPy 1.26.4, GCC/G++/GFortran 13.1.0, MadGraph 3.7.3. The runtime-check verifies actual executable/import locations, child Python calls, compiler invocation and a tiny C/C++/Fortran compile-and-run probe. This is not a MadGraph matrix-element compilation. No new Python packages should be installed for this release. The system Python conflict is documented in `PYTHON311_RUNTIME_GUIDE.md`.

```bash
"$PY" -m unittest discover -s tests -v
# Expect 122 tests, all OK; stop on failure.
"$PY" run.py model-check
"$PY" run.py manifest
"$PY" -c 'from run import quota; print("Available logical GB:", quota())'
"$PY" run.py preflight
cat state/preflight.json
```

Expected manifest: 46 configurations, 460 production jobs, 46,000,000 events, 938 unique explicit seeds including nine event-generating pilots. Preflight must print status PASS; it checks live quota and an XRootD round trip as well as runtime and source signatures. The original seed manifests are checked, not regenerated. An environment-only pilot is not an event-generating job and has no seed.

## 4. Submit and validate the environment-only HTCondor pilot

Only after preflight PASS. One worker, 1 CPU/3 GiB, `microcentury` flavour, no physical events. Same wrapper, runtime bootstrap and immutable worker source bundle as physics production. The submit file uses `getenv = False` and CERN `+WantOS = "el9"`; actual OS and CVMFS access are tested inside the worker. No user login-shell PYTHONHOME or PYTHONPATH is transferred.

```bash
"$PY" run.py submit environment --dry-run
find submissions -name jobs.sub -print
# Inspect the environment descriptor, then submit exactly one environment job.
"$PY" run.py submit environment
"$PY" run.py status environment
condor_q
condor_q -hold
```

Once the job finishes, inspect the scheduler `.out/.err/.log` files and EOS result. A successful worker downloads MG VERSION and executable through XRootD, compares their SHA-256 with the submit node, compiles and executes tiny C/C++/Fortran programs, verifies child Python, round-trips a uniquely named EOS transfer probe with SHA-256, removes the probe and publishes the checksum-bound environment receipt. It does NOT run the generator. The full runtime export is checked separately in preparation.

```bash
find submissions -path '*/logs/*' -type f | tail -20
find "$FCC_EOS/environment" -name receipt.json -print
"$PY" run.py validate-environment
cat state/worker_environment_validation.json
```

Proceed only on PASS. Missing, stale, corrupted or duplicate environment reports block preparation and subsequent submission. If the job fails, inspect the log, resolve the cause and, when no active environment job remains, use `"$PY" run.py submit environment --retry --dry-run` then `"$PY" run.py submit environment --retry`. Do not bypass the worker gate or manually forge a receipt. A completed invalid environment receipt requires manual investigation and preservation under a separately reviewed path before retry; automatic `quarantine` applies to event-generating jobs only. CERN site-managed credentials must work on the worker; the real probe is the deciding check. No credential values are printed in the runtime report.

## 5. Prepare the isolated model and process

```bash
"$PY" run.py prepare
# Stop on any error; inspect state/prepare_diagnostics/runtime_staging.json.
cat "$FCC_EOS/prepared/runtime_staging.json"
ls -lh "$FCC_EOS/prepared"
cat "$FCC_EOS/prepared/card_delta.json"
less "$FCC_EOS/prepared/native_run_card.dat"
less "$FCC_EOS/prepared/native_param_card.dat"
less "$FCC_EOS/prepared/effective_example_run_card.dat"
less "$FCC_EOS/prepared/prepare.log"
```

Preparation installs the restricted UFO into a private copy of the actual v3.7.3 runtime, not into the user's shared generator. It exports CC only and validates four diagrams plus the generated trilinear coupling. A successful export creates an EOS prepared manifest. If anything fails, inspect `state/prepare_diagnostics/prepare.log`. No physics or production job can launch until the environment gate, prepare manifest and operator card-review attestation exist.

Inspect all new or changed run-card options for cuts. Historical matching values will be applied to common fields; known disabled cuts are explicitly enforced by workers. In particular check that all kinematic acceptance restrictions for the stable HH plus neutrinos are absent, all other relevant physics settings remain consistent, and MadSpin is not enabled at generation. Only after reviewing those files:

```bash
"$PY" run.py review-cards --confirm-inclusive
```

## 6. Submit the small physics pilots (six jobs)

```bash
"$PY" run.py submit physics --dry-run
find submissions -name jobs.sub -print
# Inspect the most recent generated descriptor, then submit:
"$PY" run.py submit physics
condor_q
condor_q -hold
"$PY" run.py status physics
```

Dry-run creates a descriptor but does not call condor_submit. The real submit creates a separate unique submission directory. Six pilots: κ=0,1,5 × P0/P80, 3,000 events each, 8 cores each. Use the printed cluster ID. For completed jobs:

```bash
condor_history <CLUSTER_ID> -af ClusterId ProcId JobStatus ExitCode RemoteWallClockTime RemoteUserCpu RemoteSysCpu MemoryUsage DiskUsage
find submissions -path '*/logs/*' -type f | tail -20
find "$FCC_EOS/physics" -name receipt.json -print
find "$FCC_EOS/physics" -name COMPLETE.json | wc -l
```

Replace `<CLUSTER_ID>` with actual numeric cluster ID (do not type angle brackets). Review `.out`, `.err`, `.log`, `receipt.json`, `run_card_audit.json`, `native_card_delta.json`, `production.log`, `madspin.log`. Physics closure references are in `reference/scan_points.csv`. Expect P0/P80 ratio ~1.8. Check that the stable and decayed event counts agree and the seed/card/coupling/version checks pass. No physics pilot results are precomputed in this package.

## 7. Submit performance pilots (three jobs)

Only after six successful physics pilot markers and inspection of logs:

```bash
"$PY" run.py submit performance --dry-run
"$PY" run.py submit performance
"$PY" run.py status performance
condor_q -hold
```

Three 100k SM P80 jobs at 1/4/8 cores and 3/12/24 GiB. Keep resource records:

```bash
condor_history <PERFORMANCE_CLUSTER_ID> -af ClusterId ProcId JobStatus ExitCode RequestCpus RequestMemory RemoteWallClockTime RemoteUserCpu RemoteSysCpu MemoryUsage DiskUsage
find "$FCC_EOS/performance" -name COMPLETE.json | wc -l
```

Once all nine event-generating pilots complete and the environment report remains valid, run:

```bash
"$PY" run.py validate-pilots
cat state/pilot_validation.json
```

This validates EOS payload SHA checksums, rate closures, polarization scaling, shape comparisons, S2 efficiency stability, and calculates projected logical storage. Compare actual CPU utilization, wall times, aggregate memory and disk usage from Condor history. The requested 8 cores are an initial proposal. If they perform poorly or resource requests must change, stop and review; changes to resources invalidate existing signatures. Preserve old EOS `prepared/` and state; use a newly versioned project and redo the pilots, rather than editing a running campaign.

## 8. Authorize and submit the full production (460 jobs)

**Do not run the following commands until validation reports PASS and the performance/resource review is satisfactory.** Authorization checks pilot evidence and live quota; it does not submit jobs.

```bash
"$PY" run.py authorize --confirm-production
"$PY" run.py submit production --dry-run
"$PY" run.py submit production
```

There are 460 production chunks: 46 configurations × ten chunks × 100,000 events. The one environment-only pilot and nine event-generating pilots are not counted. Record the production cluster ID. Do not duplicate submission from another LXPLUS schedd. Retry checks the global queue for this campaign; if global queue access fails, stop rather than bypass it.

## 9. Monitor and recover

```bash
"$PY" run.py status production
condor_q -hold
condor_q -constraint 'FCCmueCampaign == "FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3"' -af ClusterId ProcId FCCmueJobId JobStatus HoldReason
condor_history <PRODUCTION_CLUSTER_ID> -af ClusterId ProcId FCCmueJobId JobStatus ExitCode RemoteWallClockTime MemoryUsage DiskUsage
```

The status command reports complete marker count, missing chunks, active jobs, events, remaining events, and completion percentage, plus scheduler view. A complete marker is not a full checksum revalidation; collection performs it. Inspect logs under AFS `submissions/*/logs` and optional EOS `failures/`.

If a job is held, inspect its exact `HoldReason`, `.err`, and `.out`. Fix the cause first. Do not resubmit jobs while they are idle/running/held. For a held job that you choose to abandon, after checking the ID, use `condor_rm CLUSTER.PROC`; this is an explicit user action, not part of automated scripts. Use `--retry` to submit only missing and inactive chunks:

```bash
"$PY" run.py submit production --retry --dry-run
"$PY" run.py submit production --retry
```

For event-generating pilots, replace `production` with `physics` or `performance`. For environment-only retry, follow Section 4. A failed attempt retains the same seed on retry because it replaces that chunk, not adds statistics. Incomplete EOS attempt folders lack COMPLETE and are ignored. If a complete attempt fails deep verification, the workflow stops. Investigate then explicitly quarantine that invalid attempt (preserves bytes, never deletes):

```bash
# Replace these placeholders with the actual manifest ID and attempt directory name.
"$PY" run.py quarantine production JOB_ID attempt_ACTUAL_32_HEX_DIGITS
"$PY" run.py submit production --retry
```

Two valid completed attempts for the same chunk are a duplicate ambiguity, not an automatic choice. Inspect both and preserve an audit trail; never count both. Do not alter validated outputs. Stale AFS `state/submit.lock` after a crash must be inspected; remove only that empty lock directory after verifying no concurrent submission is occurring.

## 10. Collect and validate full production

When all 460 complete markers exist:

```bash
"$PY" run.py summarize
cat "$FCC_EOS/collected/validation_summary.json"
head "$FCC_EOS/collected/cross_sections_all.csv"
cat "$FCC_EOS/collected/rate_fits.json"
ls -lh "$FCC_EOS/collected"
```

If some chunks are missing, `summarize` writes `collection_progress/` and exits nonzero; it does not publish final rates. If rate/shape provenance or fit validation fails, inspect the candidate or error and resolve. Final successful collection has 460 chunks, 46M stable records and their corresponding 46M decayed records, 1M per config, 46 rate rows. Cross-section fits, covariance, minimum, alternate solution, P0/P80 scaling and pooled event normalizations are produced automatically. A repeated collection preserves existing final results rather than overwriting them.

## 11. Optional compact event-level extraction

Extract one chunk at a time (avoid heavy full-campaign processing on LXPLUS; use an appropriate allocated worker for bulk analysis):

```bash
"$PY" run.py extract production_P080_kp1_c001
ls -lh "$FCC_EOS/derived/P080/kappa_p1"
```

The NPZ holds double-precision (E,px,py,pz) in GeV, PDG, status, mother indices, event index and raw weights. `collected/normalization.csv` is authoritative for physical event weights. Original LHEs always retained.

## 12. Independent backup

From an authorized workstation or compute node with EOS mounted and a genuinely independent backup filesystem mounted at `/independent/backup`, run:

```bash
bash scripts/backup_results.sh /independent/backup
```

The destination is a placeholder for your actual independent mount. Do not back up to AFS or the same EOS quota. The script sources the same LCG runtime (use a compatible CERN-accessible host); it uses rsync and checks the full payload SHA inventory of all 460 complete chunks in the backup. Alternatively, copy from a local machine with adequate disk using rsync over SSH, subject to CERN access policy:

```bash
N=FCCmue_CC_HH_4b_Signal_E1_P0_P80_1M_PY3.11_EOS_MG373_v1.3
rsync -av --checksum --info=progress2 "hakhanpo@lxplus.cern.ch:/eos/user/h/hakhanpo/$N/" "$HOME/$N/"
```

After an independent copy, verify receipt and payload hashes (the verification Python code in `scripts/backup_results.sh` is reusable with the local path). Retain package ZIP, original SHA, AFS submission descriptors, state/pilot reports and Condor history with the data.

## 13. Phase II handover

Use the SM signal κ=1 at both polarizations for non-HH background comparison and cut optimization. Apply the same validated selections to all 23 coupling hypotheses. Generate irreducible backgrounds and full coherent 4b separately in a validated model; this package does not claim that a restricted HH UFO is suitable for the full background. Never sum the full coherent process with its constituent resonant diagrams.

This EOS-integrated release includes the correction internally. Do not apply a separate hotfix. See `EOS_QUOTA_CORRECTION.md` for the parser rationale and diagnostic steps. All prior validation state belongs to another namespace and must not be copied.

## v1.2 exporter template check (optional read-only diagnostic)
Before repeating gates, verify the existing source installation has nonempty `models/template_files/fortran/{printout.f,formats.inc,rw_para.f,testprog.f,lha_read.f,makefile_madevent,makefile_standalone}`. The new stage enforces this automatically and records hashes under `required_model_templates`. If missing, inspect the original generator installation; never fabricate templates. No extra HEPTools are required.

## v1.3 MadSpin correction
The card uses only `set spinmode none`, `set seed <frozen decay seed>`, `decay h > b b~`, `launch`. Do not add `set nb_core` to it. MadEvent multicore unchanged. All prior v1.2 validation is historical; complete new six physics pilots before performance pilots. If a failure occurs, retain and inspect the `.err` file and EOS `failures/` log directory if present. See `MADSPIN_COMPATIBILITY_CORRECTION.md`.

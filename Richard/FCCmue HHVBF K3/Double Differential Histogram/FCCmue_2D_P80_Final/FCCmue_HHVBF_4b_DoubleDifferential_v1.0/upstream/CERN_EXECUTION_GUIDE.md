# End-to-end Windows PowerShell / CERN LXPLUS execution

**Do not run every block at once.** Stop after each pilot until its outputs have been inspected, and do not bypass the built-in production gate. Commands below are implemented in `run.py`. No authorization, secret or password is stored by the package. SSH may prompt for CERN 2FA.

This is a fresh v1.1 campaign. Keep the v1.0 AFS directory, EOS campaign, templates and successful pilot data unchanged. The same deterministic seeds reproduce the original setup rather than provide statistically independent replicas. Never combine the two campaigns as independent samples. All new jobs, receipts, manifests and gates are scoped to the v1.1 EOS namespace.

## 1. Windows PowerShell — upload

Download this exact release into Downloads. Compare the printed SHA-256 with the release checksum provided with your ZIP.

```powershell
$zip = Join-Path $env:USERPROFILE 'Downloads\FCCmue_HHVBF_4b_Differential_v1.1.zip'
Get-Item $zip
Get-FileHash -Algorithm SHA256 $zip
ssh hakhanpo@lxplus.cern.ch "ls -ld /eos/user/h/hakhanpo; test ! -e /eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1.1.zip"
if ($LASTEXITCODE -ne 0) { throw 'Remote archive exists or SSH check failed; stop' }
scp $zip 'hakhanpo@lxplus.cern.ch:/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1.1.zip'
ssh -o ServerAliveInterval=30 hakhanpo@lxplus.cern.ch
```

If reconnecting, only repeat the SSH command. Never rerun an already submitted batch file merely because the connection dropped.

## 2. LXPLUS — quotas, extraction and preflight

```bash
export EOS_MGM_URL=root://eosuser.cern.ch
eos quota /eos/user/h/hakhanpo
fs listquota "$HOME"
pkg=/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1.1.zip
ls -lh "$pkg"
sha256sum "$pkg"
# Compare to the release digest before extraction.
if [ ! -e "$HOME/FCCmue_HHVBF_4b_Differential_v1.1" ]; then
    unzip "$pkg" -d "$HOME"
else
    echo "Package directory already exists; preserving it."
fi
cd "$HOME/FCCmue_HHVBF_4b_Differential_v1.1"
chmod +x condor/worker.sh condor/plot_worker.sh
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
unset PYTHONPATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
EOS=/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1_1
/usr/bin/python3 run.py verify
/usr/bin/python3 run.py preflight
/usr/bin/python3 -m unittest discover -s tests -v
/usr/bin/python3 run.py grid
/usr/bin/python3 run.py grid --stage supplementary
```

Expected: checksums match, preflight passes, 15 tests pass, baseline 552 configurations / 55,200,000 events, supplementary 96 / 9,600,000 events. The latest reported historical AFS free space was 4.204 GiB, and EOS logical free capacity approximately 241.16 GB; recheck immediately. Do not clean previous work or installed packages without explicit review. The successful historical CERN combination was system Python 3.9.25, NumPy 1.23.5 and Matplotlib 3.4.3. No pip install is necessary at CERN. If imports or gfortran fail, stop and diagnose the runtime; do not mix user-site packages with system libraries. The package verification checks original files before intentional configuration changes. Each submit command below assumes the immediately preceding preparation and dry run succeeded; stop otherwise.

## 3. LXPLUS — prepare MG5 templates

```bash
/usr/bin/python3 run.py prepare-templates
/usr/bin/python3 run.py prepare-templates --direct
ls -lh "$EOS/templates/stable" "$EOS/templates/direct"
```

Both steps create new named EOS directories (refuse an existing destination). The stable preparation also exports and inspects the combined CC/NC process. If the model is already present in the installation, all bundled files must match; a missing model may be installed as a new named directory only. No existing model is overwritten. This is process export, not integration. Direct validation templates are separate.

Expect status PREPARED for both manifests; stable `combined_verified=true`, direct `direct=true`. If export fails, inspect the printed diagnostics path under `$EOS/diagnostics`. Do not skip the matrix-element checks.

## 4. LXPLUS — submit *small* pilots

```bash
/usr/bin/python3 run.py prepare-jobs --stage pilot-sm --tag sm_pilot01
condor_submit -dry-run submissions/sm_pilot01/dryrun.classad submissions/sm_pilot01/jobs.sub
condor_submit submissions/sm_pilot01/jobs.sub
```

Check the returned cluster ID. After observing successful transfer for these jobs, submit the representative BSM and direct-decay pilots:

```bash
/usr/bin/python3 run.py prepare-jobs --stage pilot-bsm --tag bsm_pilot01
condor_submit -dry-run submissions/bsm_pilot01/dryrun.classad submissions/bsm_pilot01/jobs.sub
condor_submit submissions/bsm_pilot01/jobs.sub
/usr/bin/python3 run.py prepare-jobs --stage direct-pilot --tag direct_pilot01
condor_submit -dry-run submissions/direct_pilot01/dryrun.classad submissions/direct_pilot01/jobs.sub
condor_submit submissions/direct_pilot01/jobs.sub
```

There are 4 SM, 4 BSM, 2 direct pilots. Small jobs use 3,000 events. A preparation command that says "No eligible missing jobs" deliberately creates no submit file; do not run a stale file.

## 5. LXPLUS — monitor, diagnose and collect

```bash
condor_q "$USER"
condor_q -hold
watch -n 30 'condor_q "$USER"'
```

Exit watch with Ctrl+C (does not stop jobs). Use the actual cluster number:

```bash
read -r -p 'Cluster ID returned by condor_submit: ' CLUSTER
condor_q "$CLUSTER"
condor_history "$CLUSTER" -af ClusterId ProcId JobStatus ExitCode RemoteWallClockTime MemoryUsage DiskUsage
condor_q "$CLUSTER" -better-analyze
ls -lh submissions/sm_pilot01/logs
/usr/bin/python3 run.py collect --stage pilot-sm --queue
/usr/bin/python3 run.py collect --stage pilot-bsm --queue
/usr/bin/python3 run.py collect --stage direct-pilot --queue
```

The collector writes compact reports under EOS/manifests. It checks receipt/payload SHA, identity, recorded LHE counts and file members. Use `--deep` to force a new checksum read (large full campaign costs I/O). Failed attempt artifacts, if transferred, include exception, production and MadSpin logs inside job_output.tar. Example inspect one returned file without extraction:

```bash
find "$EOS/pilot-sm" -name 'receipt.json' -print
read -r -p 'Full path to a job_output.tar to inspect: ' artifact
tar -tf "$artifact"
tar -xOf "$artifact" exception.txt
```

Only request exception.txt if the tar listing shows it. Inspect relevant logs using tar -xOf with member name. A held job may have failed before worker receipt creation; inspect Condor hold reason. Do not submit the same existing *.sub twice. After a resolved failure, rerun preparation with a fresh tag, for example:

```bash
/usr/bin/python3 run.py prepare-jobs --stage pilot-sm --tag sm_retry02
# Only if new jobs.sub is created:
condor_submit -dry-run submissions/sm_retry02/dryrun.classad submissions/sm_retry02/jobs.sub
condor_submit submissions/sm_retry02/jobs.sub
```

Preparation skips validated receipts and any matching active idle/running/held jobs. Held jobs require authorized operator diagnosis/resolution; no automatic removal. For one explicitly selected benchmark add `--only E1_CC_P000_kp1`. If duplicate successful attempts exist, inspect both and use `run.py choose-attempt --stage pilot-sm --job-id E1_CC_P000_kp1 --receipt FULL_RECEIPT_PATH` with the exact selected receipt from the report.

## 6. LXPLUS — pilot analyses

After the corresponding production report is COMPLETE:

```bash
/usr/bin/python3 run.py prepare-analysis --stage pilot-sm --tag sm_analysis01
condor_submit -dry-run submissions/sm_analysis01/dryrun.classad submissions/sm_analysis01/jobs.sub
condor_submit submissions/sm_analysis01/jobs.sub
/usr/bin/python3 run.py prepare-analysis --stage pilot-bsm --tag bsm_analysis01
condor_submit -dry-run submissions/bsm_analysis01/dryrun.classad submissions/bsm_analysis01/jobs.sub
condor_submit submissions/bsm_analysis01/jobs.sub
/usr/bin/python3 run.py prepare-analysis --stage direct-pilot --tag direct_analysis01
condor_submit -dry-run submissions/direct_analysis01/dryrun.classad submissions/direct_analysis01/jobs.sub
condor_submit submissions/direct_analysis01/jobs.sub
```

After the queue drains:

```bash
/usr/bin/python3 run.py collect-analysis --stage pilot-sm --queue
/usr/bin/python3 run.py collect-analysis --stage pilot-bsm --queue
/usr/bin/python3 run.py collect-analysis --stage direct-pilot --queue
/usr/bin/python3 run.py export --stage pilot-sm --out "$EOS/results/pilot_sm_v1_1" --covariance
/usr/bin/python3 run.py plot --data "$EOS/results/pilot_sm_v1_1" --out "$EOS/results/pilot_sm_plots_v1_1" --observables O_Phi O_Theta cosPhi cosTheta mHH --selections S0 --channels CC NC TOTAL --energies E1 E2
```

Inspect the actual plots and validation checks before proceeding. BSM pilot ratios at P=80 may be absent because this deliberately small pilot has no matching SM P=80 file. This is not a failure; the full scan will supply references. For BSM/direct pilot diagnostics export to separate names.

## 7. LXPLUS — full-statistics pilots and resource gate

```bash
/usr/bin/python3 run.py prepare-jobs --stage full-pilot --tag full_pilot01
condor_submit -dry-run submissions/full_pilot01/dryrun.classad submissions/full_pilot01/jobs.sub
condor_submit submissions/full_pilot01/jobs.sub
```

The command refuses execution unless the three small pilot production and analysis categories passed, including independent direct-decay comparison.

```bash
/usr/bin/python3 run.py collect --stage full-pilot --queue
/usr/bin/python3 run.py prepare-analysis --stage full-pilot --tag full_pilot_analysis01
condor_submit -dry-run submissions/full_pilot_analysis01/dryrun.classad submissions/full_pilot_analysis01/jobs.sub
condor_submit submissions/full_pilot_analysis01/jobs.sub
# After completion:
/usr/bin/python3 run.py collect-analysis --stage full-pilot --queue
eos quota /eos/user/h/hakhanpo
fs listquota "$HOME"
read -r -p 'Current free logical EOS GB (quota minus logi bytes): ' FREE_GB
/usr/bin/python3 run.py approve --free-eos-gb "$FREE_GB" --confirm-resources
```

Before approval check full-pilot history for CPU/wallclock, memory and disk usage. Adjust resources only when justified and recheck the worker environment. Approval calculates conservative remaining storage from actual output size and requires all acceptance criteria. Keep the 4 full-SM pilots as baseline data.

## 8. LXPLUS — remaining baseline generation

```bash
/usr/bin/python3 run.py prepare-jobs --stage baseline --tag baseline01
condor_submit -dry-run submissions/baseline01/dryrun.classad submissions/baseline01/jobs.sub
condor_submit submissions/baseline01/jobs.sub
condor_q "$USER"
/usr/bin/python3 run.py collect --stage baseline --queue
```

Expected 548 newly submitted configurations if exactly four full-pilot jobs are already complete and there are no other active/validated inputs. Use the collector and fresh retry tags until validated=552, COMPLETE. A 100k pilot already validated is not repeated. For final integrity, use:

```bash
/usr/bin/python3 run.py collect --stage baseline --deep
```

Optional supplementary96 grid: check additional disk/resource headroom, then use `prepare-jobs --stage supplementary --tag supp01` and normal dry-run/submit. These are separate from baseline. They include exact (rounded to 8 decimals in manifest) energy/polarization-dependent interference minimum and SM-degenerate κ, plus endpoints. They do not replace any baseline point.

## 9. LXPLUS — full analysis and export

```bash
/usr/bin/python3 run.py prepare-analysis --stage baseline --tag baseline_analysis01
condor_submit -dry-run submissions/baseline_analysis01/dryrun.classad submissions/baseline_analysis01/jobs.sub
condor_submit submissions/baseline_analysis01/jobs.sub
/usr/bin/python3 run.py collect-analysis --stage baseline --queue
```

After all 552 analyzed, export compact numerical data:

```bash
/usr/bin/python3 run.py collect-analysis --stage baseline --deep
/usr/bin/python3 run.py export --stage baseline --out "$EOS/results/baseline_v1_1"
```

This exports all nine observables plus folded variants, all five defined selections, all couplings and polarizations, channel and summed rates, cutflows and sufficient statistics. Optional `--covariance` on export produces all dense matrices (significantly more data). The compact default retains the numerical moments needed to reconstruct any matrix using the covariance command locally. For supplementary runs, use the same analysis/export stage; export automatically joins the matching baseline SM reference.

## 10. LXPLUS — optional full plotting as a batch job

For larger production figure collections, use Condor rather than a long plotting command on the login node.

```bash
/usr/bin/python3 run.py prepare-plots --data "$EOS/results/baseline_v1_1" --tag baseline_plots01 --mode focused
condor_submit -dry-run submissions/baseline_plots01/dryrun.classad submissions/baseline_plots01/jobs.sub
condor_submit submissions/baseline_plots01/jobs.sub
# After the plot batch completes:
/usr/bin/python3 run.py collect-plots --tag baseline_plots01 --out "$EOS/results/baseline_plots_v1_1"
```

Focused output contains all nine observables and default S0/S1/S2, heatmaps covering all 23 values and all six polarizations, plus selected detailed overlays with ratio panels. Complete mode groups all coupling curves into smaller readable sets and all polarizations at every coupling; it is much larger. All numerical data are exported in either mode. Use optional --observables, --selections, --channels, --energies to reduce a plotting batch. For additional cuts/folded variants create new plot tags. Failed/duplicate plot batches require a fresh tag; no overwrite.

## 11. LXPLUS — delivery ZIP

```bash
/usr/bin/python3 run.py delivery --data "$EOS/results/baseline_v1_1" --plots "$EOS/results/baseline_plots_v1_1" --out "$EOS/deliveries/FCCmue_HHVBF_4b_Differential_Results_v1.1.zip"
ls -lh "$EOS/deliveries"
sha256sum "$EOS/deliveries/FCCmue_HHVBF_4b_Differential_Results_v1.1.zip"
```

The routine delivery contains compact tables, statistical moments, chosen final figures, captions, configuration, analysis code, validation, campaign manifests and per-file checksum inventory. It does not include raw LHEs. The archive must match the exported data and plot provenance and be complete. A pilot delivery is separate; explicit --allow-partial only where intended.

## 12. Windows PowerShell — download and reproduce

Open a separate PowerShell session, not LXPLUS.

```powershell
$dest = Join-Path $env:USERPROFILE 'Downloads'
$remote = 'hakhanpo@lxplus.cern.ch:/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1_1/deliveries'
$name = 'FCCmue_HHVBF_4b_Differential_Results_v1.1.zip'
scp "${remote}/$name" $dest
scp "${remote}/$name.sha256" $dest
$file = Join-Path $dest $name
$expected = ((Get-Content "$file.sha256").Split(' ')[0]).ToUpper()
$actual = (Get-FileHash -Algorithm SHA256 $file).Hash.ToUpper()
if ($actual -ne $expected) { throw 'Download checksum mismatch' }
$folder = Join-Path $dest 'FCCmue_HHVBF_4b_Differential_Results_v1.1'
if (Test-Path $folder) { throw 'Choose a new output folder; existing files preserved' }
Expand-Archive -LiteralPath $file -DestinationPath $folder
Set-Location $folder
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r software\requirements.txt
& .\.venv\Scripts\python.exe software\run.py plot --data results --out regenerated_plots --mode focused
```

For all detailed coupling groups, use --mode complete with a different output folder. Covariance example, offline:

```powershell
& .\.venv\Scripts\python.exe software\run.py covariance --data results --energy E1 --channel TOTAL --selection S0 --observable O_Phi
```

## 13. Optional single LHE extraction

LXPLUS:

```bash
/usr/bin/python3 run.py extract-lhe --stage baseline --job-id E1_CC_P000_kp1 --out "$EOS/deliveries/E1_CC_P000_kp1_decayed.lhe.gz"
```

This verifies the embedded SHA. Add --stable for the stable file with a different output filename. A sample is then downloadable by SCP from PowerShell, if needed. Do not download all raw files routinely.

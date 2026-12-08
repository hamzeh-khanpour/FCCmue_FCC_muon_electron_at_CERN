# CERN execution guide — analysis only

Do not start any new MadGraph production. Do not modify the old AFS or EOS campaign. Do not skip the pilot. Commands use actual implemented CLIs. CERN XRootD transfer and live archive availability are not verified locally. If a command fails, stop and inspect before continuing. Tags and output folders are immutable; use a new tag for a deliberate retry. No automatic duplicate-attempt selection. The pilot and full batch are isolated; full batch rereads four pilot inputs, not new event generation.

## 1. Windows PowerShell
Download this ZIP and its checksum to Downloads.

```powershell
$zip = Join-Path $env:USERPROFILE 'Downloads\FCCmue_HHVBF_4b_DoubleDifferential_v1.0.zip'
Get-FileHash -Algorithm SHA256 $zip
scp $zip 'hakhanpo@lxplus.cern.ch:/eos/user/h/hakhanpo/'
ssh -o ServerAliveInterval=30 hakhanpo@lxplus.cern.ch
```
Compare the displayed digest to the provided SHA256 before uploading. `scp` can overwrite an identically named remote file: first check if one already exists; preserve any previous release and use a new remote filename if needed.

## 2. LXPLUS environment and read-only inventory

```bash
export EOS_MGM_URL=root://eosuser.cern.ch
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONPATH
SRC=/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_Differential_v1_1
DST=/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_DoubleDifferential_v1_0
PKG=$HOME/FCCmue_HHVBF_4b_DoubleDifferential_v1.0
ZIP=/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_DoubleDifferential_v1.0.zip
ls -ld "$SRC"
eos quota /eos/user/h/hakhanpo
fs listquota "$HOME"
sha256sum "$ZIP"
# Compare SHA256 to the supplied digest, then extract once.
test ! -e "$PKG" && unzip "$ZIP" -d "$HOME"
cd "$PKG" || exit 1
sha256sum -c SHA256SUMS
chmod +x worker.sh
/usr/bin/python3 -c 'import sys,numpy,matplotlib; print(sys.version,numpy.__version__,matplotlib.__version__)'
/usr/bin/python3 -m unittest discover -s tests -v
/usr/bin/python3 workflow2d.py inventory --source "$SRC" --energy E1 --pols 80 --group pilot
/usr/bin/python3 workflow2d.py inventory --source "$SRC" --energy E1 --pols 80 --group all --supplementary
```
Inventory checks metadata, paths, source signatures, payload sizes and receipt uniqueness; content hashes are verified by the worker after transfer. Expected 4 pilot entries and 46 primary entries, optionally 4 supplementary entries. Missing baseline items cause a nonzero exit; do not regenerate. Recover missing receipt/archive first. `--allow-no-old` explicitly permits baseline files lacking an original analysis receipt, but those lose archived closure and must not be used for final results until independently cross-checked. Optional supplementary samples may not have original 1D analysis; metadata records that fact.

## 3. Four-job pilot

```bash
/usr/bin/python3 workflow2d.py prepare --source "$SRC" --destination "$DST/batches" --tag pilot01 --energy E1 --pols 80 --group pilot
condor_submit -dry-run batches/pilot01/dryrun.classad batches/pilot01/jobs.sub
condor_submit batches/pilot01/jobs.sub
condor_q "$USER"
```
4 existing samples, two channels × κ3=1,2. Check stdout/stderr and cluster history. XRootD archive transfer, embedded LHE digest, old-analysis digest, physical rates, event weights, event count, topology, old projections/cutflow and joint signatures all checked. If worker failure inspect `batches/pilot01/logs/` and EOS receipts. After completion:

```bash
/usr/bin/python3 workflow2d.py collect --manifest batches/pilot01/jobs.json --out "$DST/collected/pilot01"
```
Expected validated 4/4; collector refuses incomplete or duplicate batches. Check `metadata` in each NPZ for archived_1d_closure=true and original hash. To plot pilot locally, first use `plot2d.py` with `--groups richard --observables O_Phi O_Theta cosTheta abs_cosChi --selections S0 S2`; use the Windows transfer procedure below, substituting pilot01.

## 4. Full P80 analysis after pilot approval

```bash
/usr/bin/python3 workflow2d.py prepare --source "$SRC" --destination "$DST/batches" --tag p80_all01 --energy E1 --pols 80 --group all --supplementary
condor_submit -dry-run batches/p80_all01/dryrun.classad batches/p80_all01/jobs.sub
condor_submit batches/p80_all01/jobs.sub
condor_q "$USER"
```
46 baseline samples plus only complete optional CC/NC pairs for fit benchmarks. These are analysis-only jobs. A failed/incomplete batch can be rerun under a fresh tag after diagnosis; old output is never overwritten. No direct automatic retry/merge. After jobs complete:

```bash
/usr/bin/python3 workflow2d.py collect --manifest batches/p80_all01/jobs.json --out "$DST/collected/p80_all01"
```
The output manifest contains all original input provenance and validated hashes. Use a fresh tag for optional subsequent runs at 0/100% or all six polarizations; same command with `--pols 0 20 40 60 80 100` and new tag. For 2 TeV use `--energy E2`. Plotting on Windows is preferred to avoid heavy work on login nodes. The software loads the requested polarization data in memory; for large runs plot one polarization at a time.

## 5. Archive only compact statistics (no LHE) on LXPLUS

```bash
mkdir -p "$DST/deliveries"
cd "$DST/collected" || exit 1
test ! -e "$DST/deliveries/p80_all01_statistics.tar.gz" && tar -czf "$DST/deliveries/p80_all01_statistics.tar.gz" p80_all01
cd "$DST/deliveries" || exit 1
sha256sum p80_all01_statistics.tar.gz > p80_all01_statistics.tar.gz.sha256
ls -lh p80_all01_statistics.tar.gz*
```

## 6. Windows PowerShell — download & plot
Open a new PowerShell window; keep source ZIP and extracted package. The package can also be extracted into Downloads if not already done. Use Python 3.9+ (original CERN stack: Python 3.9, NumPy 1.23.5, Matplotlib 3.4.3; local smoke used the installed environment).

```powershell
Set-Location "$env:USERPROFILE\Downloads"
$remote = 'hakhanpo@lxplus.cern.ch:/eos/user/h/hakhanpo/FCCmue_HHVBF_4b_DoubleDifferential_v1_0/deliveries'
scp "${remote}/p80_all01_statistics.tar.gz" .
scp "${remote}/p80_all01_statistics.tar.gz.sha256" .
$expected = (Get-Content p80_all01_statistics.tar.gz.sha256).Split(' ')[0].ToUpper()
if ((Get-FileHash p80_all01_statistics.tar.gz -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
if (Test-Path p80_all01) { throw 'Existing extraction; preserve it' }
tar -xzf p80_all01_statistics.tar.gz
if (!(Test-Path FCCmue_HHVBF_4b_DoubleDifferential_v1.0)) { Expand-Archive FCCmue_HHVBF_4b_DoubleDifferential_v1.0.zip -DestinationPath . }
Set-Location FCCmue_HHVBF_4b_DoubleDifferential_v1.0
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe plot2d.py --data ..\p80_all01 --out ..\p80_main_plots --pols 80 --channels TOTAL --selections S0 S2 --observables O_Phi O_Theta cosTheta cosChi abs_cosChi cosPhi --groups richard near matched
```
For separate CC, NC and S1 use a fresh `--out` and `--channels CC NC --selections S0 S1 S2`. For folded observables use `--observables abs_O_Phi abs_O_Theta abs_cosTheta abs_cosChi abs_cosPhi`. The complete histograms are in the NPZ files; no need to reprocess LHEs for plotting. `diagnostics.json` contains fitted selected-rate roots and signal-only diagnostics. Plotting with toy data was tested locally; actual CERN plots require the validated statistics.

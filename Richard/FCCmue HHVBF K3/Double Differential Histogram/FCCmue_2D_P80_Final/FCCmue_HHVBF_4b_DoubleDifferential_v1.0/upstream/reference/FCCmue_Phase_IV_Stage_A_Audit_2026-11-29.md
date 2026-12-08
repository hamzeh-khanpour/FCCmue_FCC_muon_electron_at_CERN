# FCC-μ⁺e⁻ double-Higgs production — Phase IV
## Stage A: Scientific and computational continuity audit

**Date:** 29 November 2026 · **Project:** CERN kick-off Meeting LHeC/uLHC  
**Researcher:** Hamzeh Khanpour (AGH University of Krakow)  
**Scope:** Audit of the supplied Richard.zip and Phase IV master research command. No new matrix elements, MadGraph integrations, Higgs decays, CERN jobs or angular distributions have been generated.

## 1. Executive decision

The inclusive HH production calculation should not be restarted. The validated HHVBF model, stable-Higgs production templates, electroweak input card, run cards, rate tables and CERN submission framework are available. Four actual SM stable-HH LHE samples (120,000 events in total) are present in the corrected local SM-closure archive; they can seed the later narrow-width, independent scalar-decay pilot. They do not yet contain bottom quarks.

The 88 unpolarized and 460 additional polarized CERN jobs are reported COMPLETE by the later collectors, with no event shortfalls. Their complete job archives are referenced by exact relative paths, but are absent from the supplied scan directories. Check availability on lxplus or the original Windows backups before regenerating anything.

Stage A is complete for the supplied files. The live CERN file inventory is outstanding. Stage B (combined-channel process verification), Stage C (analysis implementation) and all subsequent execution remain pending.

## 2. Primary evidence and archive hierarchy

All paths in this table are relative to the extracted Richard.zip, unless nested ZIP contents are explicitly described.

| Archive or directory | Primary evidence and intended reuse |
|---|---|
| Richard/FCCmue HHVBF K3/FCCmue_CERN_Workflow_Backup_2026-11-11.zip | Historical CERN runbook, model source, source packages, archived rate export, original downloads and checksums |
| Richard/FCCmue HHVBF K3/FCCmue_HHVBF_ModelValidation_v1.zip | Original and modified UFO, SM card, restriction, preparation script, matrix-element checks |
| Richard/FCCmue HHVBF K3/FCCmue_HHVBF_SMClosure_v1_1.zip | Corrected runtime card, four actual successful local LHE archives, closure comparison and reference cards |
| Richard/FCCmue HHVBF K3/Kappa_3_Scan/FCCmue_HHVBF_Kappa3Scan_P000_v1.zip | Unpolarized scan generator, grid definition, validation and collector |
| Richard/FCCmue HHVBF K3/Kappa_3_Scan/FCCmue_HHVBF_Kappa3PolarizationScan_v1.zip | Polarized scan generator, model_setup, references, collector, worker and plotting utilities |
| Richard/FCCmue HHVBF K3/Kappa_3_Scan/FCCmue_HH_plot_and_logs_results/ | Later, more complete output: both scan folders, reports/scan_points.csv, scan_totals.csv, scan_report.json, run_manifest.json, scan_jobs.csv, Condor logs, plots and fit JSON |
| Richard/MG5_FCCmue_Diagrams_Verified/ | Original stable-SM process cards, real matrix diagrams and diagram identifications |
| Richard/FCCmue HHVBF K3/FCCmue_Continuity_Source_Bundle_2026-11-10.zip | Original Richard email in 00_Handoff, previous 48-run SM rate evidence and historical studies |

Prior handover dated November 10 and runbook dated November 11 are useful, but the later collector results supersede their incomplete status. Richard's original email is preserved as 00_Handoff/Richard_Ruiz_2026-11-10_Original_Email.txt within the continuity ZIP.

### Integrity checks performed

- SHA256SUMS validation: CERN workflow backup, 34/34; polarized source package, 43/43; corrected closure package, 20/20; model validation package, 54/54. No mismatches.
- Original UFO source SHA-256: `afe36ce9cc12008247d9147aeb93cbecfe7696f073f0b6725d2a649b70eb9599`, matching the historical CERN checksum.
- The two later run_manifest.json files match their collectors' reported hashes: P000 `81bfa349c0b447b41b98ed2a7f57dfb742ba1e3203003a381c1949592397e67c`; polarized `5f94a0d3b1e95e39d78e9c6a7676055c079dac572b11f1f5b8d87cd2dc018b47`.
- Verified all four compressed closure LHE payload hashes against their per-job result.json. Independently counted events, final-state PDG IDs and event weights across all 120,000 events.

## 3. Production setup to preserve

The corrected closure banner explicitly states MG5_aMC@NLO **3.6.4**. The CERN installation in the runbook is /eos/user/h/hakhanpo/MG5_aMC_v3_6_4.

| Setting | E1 | E2 |
|---|---:|---:|
| Nominal √s | 1000 GeV | 2000 GeV |
| Beam 1: electron (PDG 11) | 125 GeV | 200 GeV |
| Beam 2: antimuon (PDG −13) | 2000 GeV | 5000 GeV |
| polbeam1 | 0 | 0 |
| polbeam2 | 0, 20, 40, 60, 80, 100 | 0, 20, 40, 60, 80, 100 |

The inspected LHE records place e− along **+z**, μ+ along **−z**. In this coordinate convention, the CM boost rapidity is (1/2) ln(E_e/E_μ), negative: approximately −1.3863 and −1.6094. Report yHH in that convention, or explicitly transform to μ+ along +z. Never mix the old 120/2000 and 183/5000 GeV design-like configurations with E1/E2.

The historical exact-SM and new HHVBF production are stable-Higgs, inclusive LO. Use 100% reconstruction and tagging for the first angular pilot and no imposed acceptance selection initially. Older η_b/m_bb windows are separate fiducial studies.

### Exact model and processes

Original source came from /cvmfs/atlas.cern.ch/repo/sw/Generators/madgraph/models/latest/Higgs/HHVBF_UFO. Use the archived source rather than CVMFS latest, which may change.

The prepared copy is HHVBF_UFO_FCCmue with the extra restrict_fccmue.dat file. Import-time placeholders (CV,C2V,C3)=(1.1,1.2,1.3) preserve independent parameters; these are not physical run values. The source UFO defaults are not SM.

```text
set automatic_html_opening False
set group_subprocesses False
set gauge unitary
import model HHVBF_UFO_FCCmue-fccmue
generate e- mu+ > ve vm~ h h QCD=0 QED=4 CV=2 C2V=1 C3=1
```

The independent NC template uses instead:

```text
generate e- mu+ > e- mu+ h h QCD=0 QED=4 CV=2 C2V=1 C3=1
```

Each template has four production diagrams: contact HHVV, two sequential HVV exchange diagrams and the s-channel trilinear contribution. The earlier validation checked 40 deterministic phase-space points; the SM squared matrix elements agreed to printed precision. The generation-order token C3=1 is an upper bound on trilinear insertions, not the numerical coupling. The runtime NEW block is the relevant setting:

```text
Block NEW
  1 1.000000000000e+00  # CV
  2 1.000000000000e+00  # C2V
  3 1.000000000000e+00  # C3 = kappa3 (vary only this entry)
```

The model's hhh vertex is GC_89 = −6 i C3 λ v = −i C3 3 m_H²/v. Other couplings are fixed. This is a phenomenological LO κ3 slice, not a fully validated SMEFT or higher-order deformation.

### Runtime card inputs

Use the corrected param_card_SM.dat in v1.1 or the scan package, not the older v1 card missing mass 24.

| Input | Value |
|---|---:|
| α_EW⁻¹, G_F [GeV⁻²], α_s | 132.507, 1.16639×10⁻⁵, 0.118 |
| m_H, m_Z, m_W [GeV] | 125, 91.188, 80.41900244576 |
| m_b, m_t, m_τ [GeV] | 4.7, 173, 1.777 |
| m_e, m_μ, m_u,d,s,c | 0 |
| ymb, ymt, ymtau card mass inputs [GeV] | 4.7, 173, 1.777 |
| light quark and e/μ Yukawa card inputs | 0 |
| cabi | 0 |
| Γ_H, Γ_W, Γ_Z, Γ_t [GeV] | 0.006382339, 2.0476, 2.441404, 1.4915 |

The historical Higgs width and b Yukawa convention was chosen for stable-HH reproducibility and is not a recommendation for the physical BR. Do not use the old BR=0.844640 as the physical branching fraction without discussion.

Reference/E{1,2}_{CC,NC}_HH_run_card.dat in the scan package supplies exact settings:

- nevents=30000; worker installs unique per-job seed (MadEvent can reset iseed to zero after generation, so use the verified log/banner seed).
- lpp1=lpp2=0; pdlabel1=pdlabel2=none; fixed_ren_scale=True, scale=125 GeV; fixed_fac_scale1/2=False, dsqrt_q2fact1/2=91.188 GeV, dynamical_scale_choice=−1, scalefact=1.
- event_norm=average, nhel=0, sde_strategy=2, bwcutoff=15, no gridpack or systematics weights.
- No generation cuts: enabled lower cuts are zero, upper cuts disabled (−1), generic PDG cut dictionaries empty. NC explicitly has ptl=0, etal=−1, drll=0, mmll=0. Do not force optional ptl into CC; that caused an older preparation failure.

## 4. Richard's Task 0: inclusive subprocesses and interference

CC and NC have distinct external recoil states, and quantum probabilities add incoherently. Within each external state the four diagrams are coherently evaluated, including interference. The existing separate integrations are therefore suitable for a combined prediction as an incoherent differential sum. No arbitrary diagram removal or diagram-specific rate subtraction is needed.

The exact proposed Stage B multiprocess command sequence is:

```text
set automatic_html_opening False
set group_subprocesses False
set gauge unitary
import model HHVBF_UFO_FCCmue-fccmue
generate e- mu+ > ve vm~ h h QCD=0 QED=4 CV=2 C2V=1 C3=1 @1
add process e- mu+ > e- mu+ h h QCD=0 QED=4 CV=2 C2V=1 C3=1 @2
```

This command sequence is a proposal for the next stage, not an executed export. Verify diagram counts and channel identity, compare summed independent rates, and document channel separation. Richard's placeholder xx is not a declared MG5 multiparticle label; explicit final states avoid unintended extra subprocesses. Maintain separate templates for precision per-channel statistics.

## 5. SM closure and full rate grids

The v1 CERN closure failed: the collector's missing-seed message followed the underlying missing W mass entry in the runtime card. Corrected v1.1 produced four real local MadEvent results (not four confirmed CERN jobs).

| Energy/channel | σ corrected [fb] | σ prior CERN [fb] | Pull | Events |
|---|---:|---:|---:|---:|
| E1 CC | 0.0742573 ± 0.0001341 | 0.0743838 | −0.684 | 30000 |
| E1 NC | 0.00963590 ± 0.00001504 | 0.00962012 | +0.754 | 30000 |
| E2 CC | 0.419742 ± 0.0006546 | 0.418510 | +1.329 | 30000 |
| E2 NC | 0.0547123 ± 0.00008026 | 0.0547116 | +0.006 | 30000 |

Largest discrepancy is within 1.33 combined MC integration standard deviations. Source: local_validation/reports/closure_comparison.csv. The closure validates the old settings, not experimental precision or full perturbative convergence.

| Later archived collector | New accepted jobs | Reused points | Channel points | CC+NC sums | Missing, duplicates, event shortfalls |
|---|---:|---:|---:|---:|---|
| κ3 scan, P=0 | 88 | 4 closure | 92 | 46 | 0 |
| Joint κ3–polarization scan | 460 | 92 P=0 | 552 | 276 | 0 |

All rows record 30,000 events. Both reports say COMPLETE. The later accepted-archive names contain clusters 13397304 (unpolarized) and 13397305 (polarized); rely on the actual per-job mappings rather than guessing names from older runbook submission IDs. Collector-level completion is verified; direct revalidation of the 548 absent CERN event payloads awaits recovery.

The previous grid consists of κ3 = −10, −5, −3, −2, −1, 0, 0.1, 0.5, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3, 1.5, 1.9, 2, 3, 4, 5, 7, 10.

## 6. Benchmarks derived from the archived joint fits

The direct fit coefficients in the later plots/surface_fits.json are in fb with p=Pμ+/100. At fixed p, σ=A(p)+B(p)κ3+C(p)κ3², where (A,B,C)=(a+pd,b+pe,c+pf).

| Energy | (a,b,c) at p=0 | (d,e,f) multiplying p |
|---|---|---|
| E1 CC+NC | (0.2734153792, −0.2791140091, 0.0895613947) | (0.2511524274, −0.2579915983, 0.0831471439) |
| E2 CC+NC | (1.1360823024, −0.9524464804, 0.2906461613) | (1.0395417643, −0.8777782160, 0.2692531848) |

For positive curvature κmin=−B/(2C). The nontrivial solution of σ(κalt)=σ(1) is κalt=−B/C−1=2κmin−1. The following values are calculated from the actual fit coefficients, not independent simulations:

| Pμ+ [%] | E1 κmin | E1 κalt | E2 κmin | E2 κalt |
|---:|---:|---:|---:|---:|
| 0 | 1.55823 | 2.11645 | 1.63850 | 2.27700 |
| 20 | 1.55716 | 2.11432 | 1.63717 | 2.27435 |
| 40 | 1.55638 | 2.11277 | 1.63621 | 2.27241 |
| 60 | 1.55579 | 2.11158 | 1.63547 | 2.27094 |
| 80 | 1.55532 | 2.11065 | 1.63489 | 2.26978 |
| 100 | 1.55495 | 2.10990 | 1.63442 | 2.26885 |

Recommendation: use six coupling hypotheses per energy, fixed across polarizations for direct polarization comparisons: E1 [−0.71,0,1,1.55823,2.11645,6.1]; E2 [−0.71,0,1,1.63850,2.27700,6.1]. If exact rate degeneracy at each p is itself a requirement, use the table's p-dependent κalt separately and label that hypothesis. CC+NC degeneracy is not necessarily individual CC/NC degeneracy. These six values are a proposal pending pilot; the two external interval endpoints are the archived reference benchmarks, not FCC-μe exclusion limits.

144 configurations would result (6 couplings × 6 polarizations × 2 energies × 2 channels), of which 48 stable-HH rate-grid configurations at κ3=0,1 already exist: four local SM closure files and 44 direct CERN scan references. The other 96 exact benchmark configurations are new unless a validated event reweighting approach is demonstrated. A near-grid point is not an exact benchmark. Do not submit all 144 before pilot validation.

## 7. LHE inventory and reusable pilot

The exact location inside FCCmue_HHVBF_SMClosure_v1_1.zip is FCCmue_HHVBF_SMClosure_v1_1/local_validation/results/:

| File | Seed | Verified final-state PDG IDs | Event count |
|---|---:|---|---:|
| smclosure_v1_1_E1_CC_HH_P000.tar.gz | 64110037 | 12, −14, 25, 25 | 30000 |
| smclosure_v1_1_E1_NC_HH_P000.tar.gz | 64120037 | 11, −13, 25, 25 | 30000 |
| smclosure_v1_1_E2_CC_HH_P000.tar.gz | 64210037 | 12, −14, 25, 25 | 30000 |
| smclosure_v1_1_E2_NC_HH_P000.tar.gz | 64220037 | 11, −13, 25, 25 | 30000 |

Each contains process/Events/run_01/unweighted_events.lhe.gz, process/Events/run_01/run_01_tag_1_banner.txt, result.json, snapshots, Cards and logs. All 120,000 events have exactly two stable PDG-25 Higgs bosons and correct recoil states. The LHE <init> blocks report IDWTUP=−4, one subprocess, positive equal event weights and XSECUP in pb. For these unweighted samples, histogram contribution per event is σ/N (converted pb→fb once). Do not sum raw average-normalized event weights as though they were summed-normalized; that would introduce an N factor. Check event normalization anew in decorated/decayed samples.

The four v1 smclosure tarballs outside the corrected archive are failed diagnostics and have no LHE. The supplied historical SM review has no full LHE. The historical source bundles include two μ+μ− ZH→4b LHEs; their different initial state and resonance are irrelevant to the target pilot. No FCC-μe HH→4b LHE was found in the supplied sources. The later scan directories include logs, manifests, reports and fits, but no results/main/*.tar.gz or LHE payload. Their exact names can be recovered from accepted_archives in each report.

## 8. Recommended later decay strategy and scientific guardrails

- First pilot: reuse E1 CC, κ3=1, P=0, then the three remaining closure anchors. Under the narrow-width approximation, independent spin-zero H→bb decays can be attached to the exact stable-H four-vectors with an isotropic two-body distribution in each parent rest frame, preserving the old production settings. Use physical daughter masses consistent with the declared card. A separately validated MadSpin/explicit-decay-chain comparison is desirable; any new decay-chain QED order/cuts must be explicitly checked (do not blindly reuse the production QED=4 restriction on the full decay process).
- Keep the two parent identities and label b first, anti-b second; choose and document a deterministic Higgs label (e.g. descending lab energy, exact tie by original event index), rather than silently using input order that has no physical meaning. Keep parent indices in derived records and add charge-blind/sign-folded variants for later reconstruction.
- Construct P4b in the laboratory, then boost all daughters into the same 4b rest frame with a rotation-free boost. The laboratory flight reference is its unit three-direction expressed in the unchanged Cartesian basis, not the zero spatial momentum of the boosted 4b system. Count and flag undefined directions and degenerate plane normals.
- Compute both Richard's q12=(p_b1×p_b2)/(|p_b1||p_b2|), q34 and unit n12,n34. OΦ=q12·q34=sinα12 sinα34 cosΦ; OΘ=q12·P4bHat=sinα12 cosΘ. Conventional cosΦ=n12·n34, cosΘ=n12·P4bHat. Keep the original and normalized versions separate. For independent scalar decays at ideal acceptance, relative oriented plane azimuth is uniform, so the normalized cosine follows the arcsine distribution 1/[π√(1−x²)], not a flat cosine distribution. Raw observables retain opening-angle, boost and production-kinematics dependence. A shape difference is a hypothesis to test, not a result.
- Other required observables: α12, α34, mHH, pT(HH), yHH in declared frames. Produce σ differential, unit-area shapes, BSM/SM ratios and bin-level MC uncertainty, with separate CC/NC and their sum. Normalize the sum from absolute channel distributions; never average two normalized shapes with equal weights.
- Forced decays with 100% tagging/reconstruction do not imply BR(H→bb)=1. For a factorized narrow-width pilot multiply the stable-HH production cross section by the chosen consistent physical BR² exactly once (and selections if later used). Also publish conditional normalized shapes independently of BR. If explicit decayed-event cross sections already include branching fractions, do not rescale again. Preserve and document the historical width for production closure; select a physical branching convention separately before quoting absolute 4b predictions.
- A fixed number of decayed copies per production event creates correlated Monte Carlo samples; track parent IDs and account for correlations. Separate finite-sample shape errors from integration errors and never claim efficiencies or sensitivities without a detector/background study.

## 9. Exact next terminal commands — read-only live CERN preflight

These commands are for Hamzeh to execute on lxplus; no live CERN commands were executed during this audit. Do not regenerate templates, run scan.py prepare, submit jobs, delete or move old results before inventory.

From a local Linux terminal or Windows PowerShell:

```bash
ssh -o ServerAliveInterval=15 hakhanpo@lxplus.cern.ch
```

On lxplus:

```bash
printf 'User: %s  Working directory: %s\n' "$USER" "$PWD"
mg5=/eos/user/h/hakhanpo/MG5_aMC_v3_6_4
ls -ld "$mg5" "$mg5/bin/mg5_aMC"
ls -l "$mg5/VERSION"
test ! -f "$mg5/VERSION" || head -20 "$mg5/VERSION"
command -v python3
python3 --version
command -v gfortran
gfortran --version | head -1
command -v condor_submit
for d in \
  "$HOME/FCCmue_HHVBF_ModelValidation_v1/prepared" \
  "$HOME/FCCmue_HHVBF_Kappa3Scan_P000_v1" \
  "$HOME/FCCmue_HHVBF_Kappa3PolarizationScan_v1" \
  "$HOME/FCCmue_Higgs_PolScan_v1_1_CERN_PTL_FIX_AFS"; do
  if test -d "$d"; then
    printf '\n%s\n' "$d"
    ls -ld "$d" "$d"/reports "$d"/results "$d"/templates 2>/dev/null
    find "$d" -type f \( -name '*.lhe' -o -name '*.lhe.gz' \
      -o -name '*.tar.gz' \) -printf '%p\n' | head -40
  else
    printf 'MISSING directory: %s\n' "$d"
  fi
done
```

Now use the completed collectors to inventory exactly the archived job outputs, without opening/modifying any results. This script prints the count plus a targeted probe for our existing κ3=0,1 benchmarks:

```bash
python3 - <<'PY'
from pathlib import Path
import csv, json

for name in (
    "FCCmue_HHVBF_Kappa3Scan_P000_v1",
    "FCCmue_HHVBF_Kappa3PolarizationScan_v1",
):
    d = Path.home() / name
    report = d / "reports" / "scan_report.json"
    points = d / "reports" / "scan_points.csv"
    print("\n", d)
    if not report.is_file() or not points.is_file():
        print("MISSING report or point table")
        continue
    r = json.loads(report.read_text())
    mapping = r["accepted_archives"]
    missing = [j for j, a in mapping.items() if not (d/a).is_file()]
    print("Collector:", r["status"], "accepted:", len(mapping),
          "archives available:", len(mapping)-len(missing),
          "missing:", len(missing))
    with points.open() as f:
        for row in csv.DictReader(f):
            if float(row["kappa3"]) not in (0., 1.):
                continue
            job = row["job_id"]
            if job not in mapping:
                continue  # reused closure/P=0, handled separately
            a = d / mapping[job]
            print(job, "FOUND" if a.is_file() else "MISSING", a)
PY
```

Inspect one available archive by copying the printed absolute path into the variable; use the known first unpolarized κ3=0 E1 CC accepted path as a concrete example:

```bash
archive="$HOME/FCCmue_HHVBF_Kappa3Scan_P000_v1/results/main/kappa3_E1_CC_HH_kp000.13397304.tar.gz"
if test -f "$archive"; then
  tar -tzf "$archive" | grep -E '(result.json$|banner.txt$|\.lhe(\.gz)?$|snapshots/)'
  tar -xOzf "$archive" result.json
fi
```

If expected files are missing, search only the known project locations and the original downloaded Windows directories; do not infer missing events can be reproduced from CSV rates.

```bash
for root in "$HOME" /eos/user/h/hakhanpo; do
  test -d "$root" || continue
  find "$root" -maxdepth 5 -type f \
    \( -name 'kappa3_E1_CC_HH_kp000.*.tar.gz' \
    -o -name 'polscan_E1_CC_HH_P080_kp010.*.tar.gz' \) -print
done
```

Bring the inventory output back to this discussion before proceeding. Work in a separate Phase IV directory, not the old scan roots. Use AFS as the HTCondor IWD, as the earlier EOS IWD failed. After stage B/C validation, create a new versioned submission and independently document its source hashes, runtime cards, weights, event count and seeds.

## 10. Stage A exit checklist

| Item | Status |
|---|---|
| Source UFO and model integrity | Verified in archive |
| MG5 version, runtime parameters and energies | Verified from cards/banners/runbook |
| Separate coherent CC/NC processes | Verified archived diagrams/code; combined multiprocess export pending Stage B |
| SM closure | Verified four local event files and archival comparison |
| 552-point rate grid | Complete according to later collector; raw CERN LHE availability unresolved |
| True SM pilot input | Available locally, 120k stable-HH events |
| Actual HH→4b events | Not found in supplied sources; must be produced/decayed and validated |
| Physical branching fraction definition, event labeling, frame conventions | Recommendations recorded; finalize in Stage C/E |
| Exact new κ3 benchmark values | Derived from archived fit; no new events generated |
| Live lxplus raw/archive inventory | Pending terminal output from user |

**The next task is not a full event-generation campaign. Recover the existing stable-HH LHE archive paths, then verify the unified subprocess definition in a separate workspace and develop and validate the scalar-decay/angle pipeline using the real closure pilot.**

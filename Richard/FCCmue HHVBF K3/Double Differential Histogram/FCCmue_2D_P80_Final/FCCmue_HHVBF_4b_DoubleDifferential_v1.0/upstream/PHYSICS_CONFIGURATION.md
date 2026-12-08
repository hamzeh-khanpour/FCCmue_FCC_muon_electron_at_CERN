# Scientific configuration

Release v1.1 applies software compatibility and campaign-isolation fixes only. The scientific model, cards, grid, cut definitions, bins, observables, normalization and deterministic seed mapping are unchanged from v1.0. Treat historical v1.0 event samples as a separate campaign, not additional independent statistics.

## Model, couplings and matrix elements

The archived FCCmue restriction of HHVBF_UFO has independent external NEW entries 1, 2, 3. Import with `HHVBF_UFO_FCCmue-fccmue`; use unitary gauge, ungrouped subprocesses. Restriction placeholders 1.1, 1.2, 1.3 are import-time values only; runtime card fixes CV=C2V=1 and C3=κ3. SM C3=1 uses exactly the same model as all BSM hypotheses. The archive's earlier matrix-element and integrated closure tests are prior results; new template export audits run at CERN.

Relevant physical vertices follow from:

\[
\mathcal L_{\rm int}=
\left(2 C_V H/v+C_{2V}H^2/v^2\right)
\left(m_W^2 W^+_\mu W^{-\mu}+\tfrac12m_Z^2Z_\mu Z^\mu\right)
-\kappa_3\frac{m_H^2}{2v}H^3-\frac{m_b^{\rm Yuk}}{v}H\bar b b.
\]

GC_89 = -6 i C3 λ v, λ=m_H²/(2v²), so the HHH vertex is -i κ3 3 m_H²/v. The hbb coupling is unchanged. This is the isolated LO trilinear-deformation slice, not a complete SMEFT fit or NLO electroweak prediction. The production amplitude is M0+κ3 M1, so inclusive and fixed-bin rates are quadratic.

Process cards (full tree amplitudes, four diagrams each):

```
generate e- mu+ > ve vm~ h h QCD=0 QED=4 CV=2 C2V=1 C3=1
generate e- mu+ > e- mu+ h h QCD=0 QED=4 CV=2 C2V=1 C3=1
```

C3=1 in process syntax limits insertions, not runtime coupling. Separate channel production and incoherent CC+NC differential sum. The combined card uses @1/@2 and checks two subprocesses, each with four diagrams. Direct-decay validation appends `, h > b b~` to the core process. Finite-width direct pilot is strictly distinct from the physical factorized campaign.

## Beams and runtime card

Beam 1 e− (PDG 11), +z, energies 125/200 GeV. Beam 2 μ+ (PDG −13), −z, energies 2000/5000 GeV. sqrt(s)=1/2 TeV. polbeam1=0; polbeam2=0,20,40,60,80,100 (%). lpp1=lpp2=0, no PDFs, fixed renormalization scale 125 GeV, event_norm=average. Archive's matched electroweak inputs: αEW⁻¹=132.507, GF=1.16639e−5 GeV⁻², αs=0.118, mH=125, mZ=91.188, mW=80.41900244576, mb=ymb=4.7, mt=173, mτ=1.777 GeV. Original width WH=0.006382339 GeV retained for production reproducibility, not interpreted as contemporary physical SM width. Cards and ancestry are preserved.

## Decays & normalization

Stable-HH MadEvent then MadSpin `spinmode none` (on-shell, independent scalar decays), explicit seed, `decay h > b b~`. No shower or intrinsic acceptance. The production worker verifies event count, stable/decayed parent momenta and recoil, raw cross sections and weights, and records the decay seed in the actual card (banner verification flagged only if it contains the seed). A direct finite-width sample validates normalized shapes and raw generator rates using historical width/Yukawa convention. No direct pilot rate is used as a physical result.

For the baseline use PDG 2025 Table 11.2 BR(H→bb)=0.582 at 125 GeV, squared = 0.338724. The raw MadSpin LHE is preserved. Absolute physical rates use stable XSECUP×1000 (pb→fb)×BR² exactly once, then relative bin weights from the decayed sample. Raw MadSpin/stable rate ratio stored separately (its square root is an effective generator branching fraction when both identical decays are factorized). BR uncertainty and higher-order κ3 corrections to branching fractions are not included. See https://pdg.lbl.gov/2025/reviews/rpp2025-rev-higgs-boson.pdf.

## Event reconstruction

Only final-state PDG ±5 entries with direct PDG 25 mother indices are the four truth partons. Require two parents, each one b and one bbar; preserve b-first ordering. Label H1 by descending reconstructed lab energy (tie: smallest original index). Reco mode tests all three disjoint charge-blind pairings and minimizes summed squared mass residuals with σ_m=10 GeV, deterministic tie-break. Truth and reco outputs separate. If a reco pair lacks opposite-sign b/bbar, signed normals depending on that pair are undefined; absolute folded versions remain meaningful. Pairing correctness and ambiguity recorded.

P4b=sum of four-vectors in lab, mHH²=P4b², pT=√(Px²+Py²), y=1/2 ln[(E+Pz)/(E−Pz)] in the declared beam convention. Save F=P4b_vec/|P4b_vec|, then boost all daughters by β=P4b_vec/E to common rest frame without rotation. For a daughter

\[
E^*=\gamma(E-\boldsymbol\beta\cdot\mathbf p),\qquad
\mathbf p^*=\mathbf p+[(\gamma-1)(\boldsymbol\beta\cdot\mathbf p)/\beta^2-\gamma E]\boldsymbol\beta.
\]

q12=p1*×p2*/(|p1*||p2*|), q34 likewise; Richard O_Phi=q12·q34, O_Theta=q12·F. n12=q12/|q12| etc; cosPhi=n12·n34 and cosTheta=n12·F. O_Phi=sinα12 sinα34 cosPhi; O_Theta=sinα12 cosTheta. α12,α34 are opening angles in the common rest frame (radians). Zero q is a valid raw zero if both momentum unit vectors exist, but the *unit normal* is undefined; zero lab flight direction invalidates polar observables, not azimuthal ones. Undefined observables are never silently replaced by zero.

For independent scalar decays before acceptance, Φ uniform on [0,π], cosΦ density 1/(π√(1−x²)). The analysis compares counts to bin-integrated arcsine probabilities. The normalized polar distribution depends on the projection of F onto the plane transverse to the Higgs axis; it does not have a universally flat expectation. Do not interpret toy plots or pure scalar shapes as evidence of κ3 sensitivity.

## Selections (lab frame for acceptance)

S0 inclusive truth, no cuts. S1 truth |η_b|<5 and both mass windows 110<m_bb<130 GeV. S2 reconstructed pairing, pT>20 GeV, |η_b|<5, ΔR>0.4 for all six pairs, same windows. S2_truth same cuts but truth pairing; S2_central reconstructed and |η|<2.5. These are parton-level feasibility selections, no detector response. At on-shell truth level the mass windows are mainly consistency checks.

All five selections use the same events. Cutflow sequential enter→pT→η→ΔR→mass. Plot defaults S0/S1/S2; others available via explicit flags. 100% reconstruction and tagging in initial idealized signal analysis.

## Statistical conventions

Each bin keeps count n_i, W_i=sum w_i, Q_i=sum w_i², total n,W,Q. For positive event weights f_i=W_i/W, rate R_i=σ_ref f_i. For N independent events:

\[
\mathrm{Cov}(f_i,f_j)=\frac{N}{N-1}\frac{\delta_{ij}Q_i-f_jQ_i-f_iQ_j+f_if_jQ}{W^2}.
\]

Equal weights reduce to unbiased sample multinomial covariance; heterogeneous positive weights use delta-method approximation. Negative-weight NLO samples are not supported by this LO package. Integration uncertainty treated as separate rank-one covariance f_i f_j δσ²; independent CC/NC contributions added in absolute space. Finite-sample and integration uncertainties treated as independent for presentation (explicit approximation). Full covariance functions and sufficient numerical statistics preserved. Normalize valid in-range bins to unit area using J_ij=(δ_ij−f_i)/sum R. Integrated absolute bins + undefined + underflow + overflow equal selected cross section. Do not renormalize lost angular events into absolute rates.

Relative BSM/SM numerator/denominator independent unless identical sample (SM/SM=1 exactly in nonzero bins). Denominator zero masked. Individual ratio covariance computed by delta method. Different BSM ratios share SM covariance; reconstruct cross-hypothesis correlations from the common denominator covariance and numerator bin vectors; do not treat different ratios as independent in a fit.

The same bins apply for every SM/BSM comparison. CSVs provide both rates and all errors; covariance matrices optionally exported with --covariance or recomputed from compact per-job sufficient statistics (offline covariance command). Branching-fraction, model/truncation and detector systematic uncertainties are outside this initial calculation.

## References

- Bundled original model audit and historical Stage A source provenance.
- MG5 MadSpin documentation: https://cp3.irmp.ucl.ac.be/projects/madgraph/wiki/MadSpin
- MG5 decay-chain syntax: https://cp3.irmp.ucl.ac.be/projects/madgraph/wiki/InputEx
- PDG 2025 Higgs review: https://pdg.lbl.gov/2025/reviews/rpp2025-rev-higgs-boson.pdf

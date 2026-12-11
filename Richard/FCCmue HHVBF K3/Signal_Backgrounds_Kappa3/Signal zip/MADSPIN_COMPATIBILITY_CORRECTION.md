# MG373 v1.3: MadSpin card compatibility

Actual CERN v1.2: 119/119 tests, preflight, worker environment 13829826, 5154 staged files, 2 optional dangling links omitted, native export PREPARED and card review completed. All six physics jobs in cluster 13829828 generated 3000 stable HH events each and reached MadSpin after stable LHE/header and historical-rate closure checks. All then failed on `set nb_core 8` with `InvalidCmd : Unknown options nb_core`; no validated complete physics chunks exist. Rates in `validation/cern_v1_2_log_evidence.json` come from rounded console output, not independently retained LHE or published receipts.

## Targeted changes
- Remove `set nb_core @NCORES@` from `cards/madspin_card.template`. Keep `set spinmode none`, the frozen decay seed, `decay h > b b~`, and `launch`.
- `fccmue/generation.py` uses `render_madspin_card(job)` to substitute only the decay seed. No changes to stable generation command, physics checks, model, event weights, normalization, or resources.
- Fix shell failure token: `tr -d -- '-\n'` rather than `tr -d '-\n'`. The former terminates option parsing, allowing the best-effort failure log upload to run. This does not publish failed events or a COMPLETE marker. Actual EOS failure-path transfer is still unverified.
- New namespace and signature. Keep the proven v1.2 runtime staging unchanged. All mandatory validation gates remain in force.

Official MG 3.7.3 MadSpin option source: https://raw.githubusercontent.com/mg5amcnlo/mg5amcnlo/3.7.3/MadSpin/interface_madspin.py (`MadSpinOptions.default_setup`). No `nb_core` option exists there. MadEvent still receives its validated core count; MadSpin uses native defaults. Do not infer the decay phase's multicore efficiency from the stable generation phase. New tests verify the exact card, every frozen job's decay seed, and the actual shell UUID filtering command. They do not execute native MadSpin.

Repeat the signature-bound preflight, environment pilot, prepare, review and six physics pilots. Do not delete the previous namespace or submit production until the complete nine-pilot validation passes. No changes to installed MadGraph.

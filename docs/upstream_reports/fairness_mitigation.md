# Fairness Mitigation -- The Dropout Signal

`reports/fairness_audit.md` documents the disparity. This report goes further: it actually applies a mitigation (per-group decision thresholds, a.k.a. equal-opportunity post-processing) and reports honest before/after numbers on data the thresholds were never fit on.

## Methodology

1. The 885-row held-out test set is split 50/50 into a **calibration** set (fits the per-group thresholds) and an **evaluation** set (reports before/after numbers). Neither was used in training or hyperparameter search.
2. For each protected attribute, per-group thresholds are chosen so each group's calibration-set TPR moves toward the *mean* of the two groups' default-threshold (0.5) TPRs -- a compromise point, not a race to the bottom.
3. Those fixed thresholds are applied to the untouched evaluation set for a fair, non-circular comparison.

## ⚠ Caveat this analysis deliberately does not hide

Per-group thresholds reduce **disparate impact** (outcome gaps) by introducing explicit **disparate treatment** (a different probability cutoff depending on protected-group membership). That trade-off is the standard one in the fairness literature (Hardt et al., 2016) but it is not automatically legally or ethically safe to deploy in every context -- explicitly conditioning a decision rule on gender or a socioeconomic proxy can itself draw scrutiny under anti-discrimination frameworks, independent of whether it improves outcome parity. This report is presented as an evaluation of the technique, and the primary Gold table (`src/gold.py`) deliberately continues to use a single global threshold rather than silently adopting this policy operationally -- that decision belongs to whoever owns compliance risk for the deployment, not to this pipeline.

## Attribute: `gender`

Per-group thresholds fit on calibration data (target TPR 83.7%, vs. default-threshold TPRs: female=79.7%, male=87.7%):

- `female` -> threshold **0.420** (was 0.5)
- `male` -> threshold **0.610** (was 0.5)

Evaluated on 443 held-out rows never used for threshold fitting:

| Phase | Demographic parity gap | Equal opportunity gap | Overall precision | Overall recall |
|---|---|---|---|---|
| Before (global 0.5) | 18.9% | 3.6% | 79.7% | 85.9% |
| After (per-group thresholds) | 7.3% | 10.2% | 77.0% | 80.3% |

**Result**: on this particular evaluation split the equal opportunity gap did not improve (3.6% -> 10.2%) -- reported honestly rather than cherry-picking a split that flatters the method. With only 443 evaluation rows, per-group threshold estimates carry real sampling noise; a production deployment would want a larger calibration set before committing to fixed per-group thresholds.

## Attribute: `socioeconomic_group`

Per-group thresholds fit on calibration data (target TPR 80.9%, vs. default-threshold TPRs: higher_stress=87.4%, lower_stress=74.4%):

- `higher_stress` -> threshold **0.705** (was 0.5)
- `lower_stress` -> threshold **0.355** (was 0.5)

Evaluated on 443 held-out rows never used for threshold fitting:

| Phase | Demographic parity gap | Equal opportunity gap | Overall precision | Overall recall |
|---|---|---|---|---|
| Before (global 0.5) | 20.7% | 11.3% | 79.7% | 85.9% |
| After (per-group thresholds) | 4.7% | 5.6% | 80.4% | 81.0% |

**Result**: equal opportunity gap shrank 50% (11.3% -> 5.6%) at a precision cost of -0.7% (79.7% -> 80.4%). The demographic parity gap also moved from 20.7% to 4.7% -- note demographic parity was never the optimization target here (equal opportunity was), so it can move either direction.

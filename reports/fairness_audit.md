# Fairness Audit -- The Dropout Signal

Computed on the held-out test set (never seen during training) using the champion model registered in MLflow. "Flagged" = model predicts dropout=1 at the default 0.5 probability threshold.

- **Demographic parity**: are students flagged at-risk at similar rates across groups, regardless of whether they actually drop out?
- **Equal opportunity**: among students who *actually* drop out, are they *caught* (true positive rate) at similar rates across groups?
- Disparate impact is flagged when the demographic parity ratio (min rate / max rate) falls below the four-fifths rule threshold of 0.8.

## Attribute: `gender`

| Group | n | Actual dropout rate | Predicted positive rate | TPR (equal opp.) | FPR | Precision |
|---|---|---|---|---|---|---|
| female | 564 | 24.5% | 26.1% | 81.9% | 8.0% | 76.9% |
| male | 321 | 45.5% | 48.6% | 87.7% | 16.0% | 82.0% |

- Actual dropout base-rate ratio across groups: 0.54 (min actual rate / max actual rate -- context for the gaps below)
- Demographic parity gap: **22.5%** (ratio 0.54) -- FAILS the four-fifths rule
- Equal opportunity gap: **5.8%** (ratio 0.93) -- PASSES the four-fifths rule

## Attribute: `socioeconomic_group`

| Group | n | Actual dropout rate | Predicted positive rate | TPR (equal opp.) | FPR | Precision |
|---|---|---|---|---|---|---|
| higher_stress | 462 | 43.1% | 46.5% | 88.4% | 14.8% | 81.9% |
| lower_stress | 423 | 20.1% | 20.8% | 76.5% | 6.8% | 73.9% |

- Actual dropout base-rate ratio across groups: 0.47 (min actual rate / max actual rate -- context for the gaps below)
- Demographic parity gap: **25.7%** (ratio 0.45) -- FAILS the four-fifths rule
- Equal opportunity gap: **12.0%** (ratio 0.86) -- PASSES the four-fifths rule

## Honest findings

- **`gender`**: demographic parity **FAILS** (gap 22.5%, ratio well below the 0.8 four-fifths threshold) while equal opportunity is comparatively closer (gap 5.8%, PASSES four-fifths). The demographic parity gap is largely explained by a real difference in actual dropout base rates across groups (base-rate ratio 0.54) -- the model is not inventing the disparity, it is reflecting a genuine prevalence gap in who drops out. That is a mitigating factor, **not an excuse**: flagging groups at systematically different rates still means downstream interventions (advisor time, financial aid outreach) will be allocated unevenly by `gender`. The equal opportunity gap is the sharper concern -- students who actually drop out in the `female` group are caught less often (lower recall) than those in `male`, i.e. the model is comparatively under-protective for at-risk `female` students. Recommended follow-up before any real-world rollout: per-group threshold calibration or re-weighting so recall is equalized across groups, and a human-in-the-loop review of any intervention triggered primarily by this attribute.
- **`socioeconomic_group`**: demographic parity **FAILS** (gap 25.7%, ratio well below the 0.8 four-fifths threshold) while equal opportunity is comparatively closer (gap 12.0%, PASSES four-fifths). The demographic parity gap is largely explained by a real difference in actual dropout base rates across groups (base-rate ratio 0.47) -- the model is not inventing the disparity, it is reflecting a genuine prevalence gap in who drops out. That is a mitigating factor, **not an excuse**: flagging groups at systematically different rates still means downstream interventions (advisor time, financial aid outreach) will be allocated unevenly by `socioeconomic_group`. The equal opportunity gap is the sharper concern -- students who actually drop out in the `lower_stress` group are caught less often (lower recall) than those in `higher_stress`, i.e. the model is comparatively under-protective for at-risk `lower_stress` students. Recommended follow-up before any real-world rollout: per-group threshold calibration or re-weighting so recall is equalized across groups, and a human-in-the-loop review of any intervention triggered primarily by this attribute.

No disparity is hidden or smoothed over in this report -- the raw per-group table above is the full picture, gaps included.
# Release 2.1 | Study notes
## Data and question
2,086 source rows from 25 systems, 2,013 usable. The 20 additions are selected single-series examples from Stefano Meschiari's Systemic2 datafiles (manifest.json), one per target. All new units are m/s except GJ674, where both values and errors were multiplied by 1,000. These archived series are partial, not complete observation histories. The first five systems are development examples only. See data/SOURCES.md. Timing is retrospective, not a blind recreation.

We compare two fixed forecasts across two evaluation windows. The event is a strict sign change in their log score difference, not a false planet. The baseline uses negative absolute middle difference. The original scaling divides by the root sum of squared changes in the difference when omitting each day in turn. The 2.1 partial variant divides by the square root of that scale instead. Full normalization can suppress the amplitude information in a strong signal because large signals may also produce large deletion effects. This is a possible explanation, not a demonstrated mechanism.

## Additional stars only
| Assumption | Events / 20 | Margin AUC | Full scaling | Partial scaling | Paired 95% interval for partial minus margin |
|---|---:|---:|---:|---:|---:|
| White | 9 | .677 | .788 | .737 | −.020 to .152 |
| Red | 6 | .690 | .679 | .714 | −.119 to .179 |
| Rotation | 5 | .640 | .587 | .640 | −.147 to .187 |

Within each kernel, 5,000 paired percentile bootstrap draws resample event and non-event systems separately. Small convenience sample, common systems, no population inference. No interval excludes zero. All 6,321 full and reduced middle scores in 75 runs passed direct verification with absolute tolerance 1e−8. See replay.csv for each run and history.json for single-day diagnostics.

## Fresh synthetic trials
Five irregular cadences with 10,000 draws each per scenario, 150,000 new trials. Same test period and dimensions as the original controlled protocol. Cadences and errors are randomized once per seed and shared across regimes. Average within-cadence AUC follows.

| Scenario | Margin | Full scaling | Partial scaling |
|---|---:|---:|---:|
| Null | .580 | .630 | .612 |
| Injected sinusoid | .757 | .680 | .744 |
| Damped activity | .576 | .588 | .587 |

The partial variant recovers some lost discrimination for sinusoidal injections but still trails the unscaled margin. These comparisons test known periods, unlike the grid search used for the real data. The original 155,000 simulations remain separate. No simulation count represents independent astronomical discoveries.

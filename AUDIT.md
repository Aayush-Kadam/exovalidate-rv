# ExoValidate RV | 2.1.0
Which observing groups change the ranking of two frozen forecasts?

Open report.html offline for the bundled K2-24 case. For other data use the command below. This is a Python research tool. No web service or network access is required during analysis. This independent project has no NASA endorsement.

## Quick start
Extract the complete archive. From its root in a Python 3.12 environment run

    python -m pip install -r requirements.txt
    python -m exovalidate forecast.json observations.csv --verify --output audit.json

The output must be a new file. Omit --output for stdout. Expected delta is about +4.29 nats. The only reversing pair is 2429 and 2432, yielding about −2.36. The bundled wheel in dist/ can also be installed with pip for use outside this folder. On Windows use py -3.12 in place of python as needed.

## Bring your own forecasts
Copy forecast.json as a schema example. Use a single time system in days and velocities in m/s. ids must be unique strings. Each corresponding entry in time_days must strictly follow training_end. groups assigns each row one prespecified block (for instance a night or instrument). For baseline and candidate, mean is an n-vector and covariance is the n × n total predictive covariance in squared m/s in exactly the same ID order. Include measurement errors, parameter uncertainty, correlated noise and instrument calibration uncertainty as appropriate, without double counting. Matrices must be symmetric positive definite with condition number at most 1e10. No artificial diagonal noise is added by the auditor.

Archive the forecast JSON and its hash with an independent timestamp before revealing observations. Keep units, model versions, group definitions and selection rules with it. Supply observations.csv with columns id,rv. Order can differ. The program requires an exact ID match and reports SHA-256 digests of both inputs. These checks cannot prove forecasts were fixed in advance. Predictions are supplied by the analyst. No arbitrary orbit fit is inferred from a CSV.

## Reading the result
delta = log p(candidate forecast's observed vector) minus the baseline log density, evaluated on the same outcomes. Positive favors the candidate. Each cases entry gives withheld group labels, retained score difference and whether the sign reversed beyond 1e-8 nats. minimum_groups is null if no strict reversal was found within depth or the full score was tied. levels reports extremes and subset counts. Do not discard data on the basis of this diagnostic. Subset counts are dependent, not p-values. No false-alarm rate or planetary status follows.

Default --depth 2 requires at least three groups. For two groups use --depth 1. Limit 20,000 combinations. Dense matrices require quadratic memory and cubic setup. Use --verify on small datasets to recompute each retained score directly. Large groups and exhaustive searches can be expensive.

## Calculation
For a joint Gaussian with precision Q and residual r, set u = Qr. For omitted indices D, subtract the conditional log density of D given the retained data from the full score. That conditional log density equals
0.5 [log det Q_DD − |D| log(2π) − u_Dᵀ Q_DD⁻¹ u_D].
This uses a factorization of the small precision block for each subset. Direct verification instead evaluates SciPy's Gaussian density on each retained principal covariance submatrix. This is marginal scoring of fixed forecasts, not refitting, training-set cross-validation or a new Gaussian identity. For related work see Bürkner, Gabry & Vehtari, https://paulbuerkner.com/publications/pdf/2020__Buerkner_et_al__Computational_Statistics.pdf .

## Reproduce the bundled benchmark
    python -m unittest -v
    python example.py
    python replay.py
    python calibration.py

example.py rewrites the two sample inputs. replay.py prints the full 12-run JSON (reference results.json). report.py renders that specific file with a fixed narrative for the bundled benchmark only. calibration.py prints the coverage table. Tests include forecast swap, randomized correlated blocks, duplicate IDs, timing, ties and numerical comparisons. tests.txt records the bundled run. The results are retrospective and have not been independently peer reviewed.

## Method
RadVel tutorial data https://github.com/California-Planet-Search/radvel/blob/master/example_data/epic203771098.csv (local copy exovalidate/k224.csv, MIT notice in RADVEL_LICENSE, digest in results.json). See https://radvel.readthedocs.io/en/latest/tutorials/K2-24_Fitting%2BMCMC.html for periods. This is our illustrative regression comparison, not a reproduction of the published orbital fit.

Use the first floor(fraction × unique integer time bins) for training. Bins approximate observing days, not physical nights. Compare intercept alone against intercept plus free sine/cosine coefficients at 20.885258 and 42.363011 days. With fixed covariance C = diag(errvel² + jitter²) + red² exp(-|dt|/5 days), estimate coefficients by generalized least squares. Condition test errors on training errors and integrate coefficient uncertainty under a flat prior. Hyperparameters are illustrative, not inferred. Periods are externally supplied. Data are known historically. No blind confirmation, causal identification or stellar activity discrimination.

## Calibration
10,000 simulated time series on this cadence, fixed coefficients, independent Gaussian errors with 3 m/s added jitter. Joint 95% ellipsoid coverage for the entire final 16-vector appears in coverage.txt (assumed jitter then coverage fraction). This checks the matched linear model and two misspecifications only. It does not measure false planet detections or establish the real star's noise.

## Provenance and review
Project contact: Aayush Kadam. Code and documentation prepared with AI assistance. RadVel example data retain their accompanying RADVEL_LICENSE. No private HD 103559 data, credentials or unpublished observations are included.

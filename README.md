# ExoValidate RV 2.1.0
**Which observations drive the ranking, and does it persist later?**
## What's new in 2.1
The offline viewer compares 25 example systems and 75 overlapping runs. Use the system and noise selectors, hover over the day chart or expand the table to identify influential days. Print to PDF from the browser. For a local upload use sample-output.json. New observations are processed with the Python command below. An instrument/day drop is a sensitivity check, never a data cleaning instruction.

**Primary result.** Across the 20 additional systems, partial scaling improved point estimates under white and red noise, tied under rotation noise and did not establish an advantage in any of the three paired intervals. The useful output is which days influence the ranking. Treat the three AUC scores as exploratory. See RESULTS.md. No independent scientific review or NASA endorsement.

## Rebuild the extended release
1. With requirements installed, run python expanded.py from this directory. It fetches 20 pinned Systemic2 files into .cache if missing. A local cache seeded via the GitHub connector was used for this run. The historical v2.1.0 automatic download path was not exercised; the current-source acquisition path has been hardened and regression-tested with mocked responses, not a new external download. See manifest.json for commit URLs, normalized hashes and source references. No extra raw files are redistributed. Offline viewing, packaged tests and sample analysis need no further downloads.
2. Run python analyze.py, python fresh.py and python dashboard.py in order. Outputs overwrite history.json, replay.csv, comparison.json, fresh.json and ExoValidate-RV.html. Set OPENBLAS_NUM_THREADS=1 for small dense matrices. The current-source SHA256SUMS covers this working snapshot; SHA256SUMS.v2.1.0 is the byte-for-byte historical release manifest from tag v2.1.0 (commit 8904325d84d1841d32212a661cda8fb47f5a0d69), preserved unchanged. To verify the historical source release, check out that tag and use its manifest. Current-source changes are limited to acquisition hardening, tests and this documentation; frozen scientific data and result hashes are unchanged. PLAN.sha256 records the internal analysis plan. For reproducibility use the pinned Python 3.12 environment and preserve input time offsets.
3. Run node smoke.cjs if Node is installed to exercise the viewer against a mock DOM. Actual cross-browser rendering remains unverified. CI is configured in .github/workflows/tests.yml but no remote runs are claimed. Use the wheel for installation or install from source with python -m pip install .


Open ExoValidate-RV.html locally to switch systems and noise assumptions. No account or server required. Use a desktop browser if a file preview disables scripts. For the earlier fixed-period K2-24 diagnostic see report.html and AUDIT.md. The two K2-24 analyses intentionally ask different questions.

## Quick start
Run from the extracted folder in a clean Python 3.12 environment. On Windows substitute py -3.12 for python as needed.

    python -m pip install -r requirements.txt
    python -m exovalidate.cli sample.csv my-review.json
    python -m unittest -v

Select my-review.json in the offline dashboard. Output filenames must be new. For installation outside this folder use the wheel in dist with pip. It provides exovalidate-replay for chronological CSV replay and exovalidate for supplied forecasts. The examples, viewer, tests and research scripts are in this archive separately.

CSV columns in order: time,instrument,sigma,rv. Use numeric days in one time standard, a stable instrument/configuration label, positive 1-sigma uncertainty and radial velocity (both m/s). Prevalidate duplicates and instrument changes. The tool sorts times, takes floor(time) as observing-day ID and needs at least 14 distinct bins, three usable middle and three final bins, a full rank design and at most 20,000 day subsets. Keep the time origin fixed as it changes day boundaries. Intended for modest datasets. For custom models and alternative groupings see AUDIT.md.

## Original five-system protocol
Five example files from RadVel and RVSearch (data/SOURCES.md, license notices at root). No target selected on a scientific label. This convenience sample is neither representative nor blinded. Time order is a proxy for availability. Published velocities may incorporate later recalibration. It is not a reconstruction of historical knowledge.

1. Partition unique integer days at floor(60%) and floor(80%). K2-131 has 14 days, so the initial minimum of 15 was relaxed to 14 after inspecting cadence. Exclude evaluation instruments absent from training. Of 863 source rows, 73 HD 164922 rows for instrument a are excluded. All 790 remaining rows have assigned windows.
2. Compare separate instrument offsets with those offsets plus one circular sinusoid. Select a common period by training-only weighted least squares on 1,200 log-spaced periods from 0.4 days to the training span (minimum upper limit 2 days). No correction for searched periods or aliases. The grid peak is not a measured planet period. The model can severely underfit multi-planet systems.
3. Fit by generalized least squares on training data only. Propagate coefficient uncertainty as in AUDIT.md. White diagonal variance is sigma²+9. Red adds 9 exp(−|lag|/5). Rotation adds 9 exp(−|lag|/30) cos(2π lag/25) to white. These fixed covariances in (m/s)² are sensitivity scenarios, not learned stellar periods or validated activity classifiers. Correlated components are shared across instruments.
4. Score middle and final vectors separately conditional only on training. Positive Δ favors the sinusoid. Withhold every middle day and pair, marginalizing rather than refitting. Check each against direct SciPy evaluation. A warning means a sign change outside ±1e−8. Separately omit each instrument where another remains. A later reversal concerns two model scores, never the physical existence of a planet.
5. Greedily choose three distinct final days from actual timestamps, maximizing joint mean bidirectional Gaussian KL divergence without reading final velocities. See visits, visit_instruments, forecast_gain (cumulative nats) and visit_delta in history.json. This is a retrospective design diagnostic with known cadence and errors. It is not a telescope scheduler or an optimality guarantee.

## Findings and limitations
Five of 15 runs reversed (K2-24 white/red and K2-131 all three). All five had warnings. Two further warnings did not reverse (K2-24 rotation and TOI-141 white). Runs share data and are not independent. No claims about the underlying planetary systems follow.

Simulation uses a different controlled question. It supplies the 13.7-day test period, one instrument and 12 training, 8 middle and 8 later observations. The white-noise model competes against a sinusoid with the same noise. Null has only measurement error and 3 m/s jitter. Sinusoid adds random phase and amplitude uniform from 1 to 9 m/s. Activity adds a damped 13.7-day oscillatory covariance with 24-day decay and 5 m/s amplitude. No astrophysical labels are inferred. True positives refer to later ranking changes, not planets.

The first 125,000 trials use seeds 850–852. Negative absolute middle Δ is the simple uncertainty score. Binary warning AUC equals balanced accuracy. After inspecting initial results we added negative absolute Δ divided by the Euclidean norm of single-deletion score changes (floor 1e−12). The 30,000 follow-up trials use seeds 7621–7623, 1.37× spacing and uncertainties increasing from 1 to 4 m/s. On that follow-up, scaled vs simple AUC is 0.598 vs 0.557 for null, 0.660 vs 0.724 for sinusoid and 0.603 vs 0.569 for activity. No universal predictive advantage. These are internal simulations, not an external validation.

## Reproduction of the original analysis
From this directory run python benchmark.py, python simulation.py and python stress.py in order to regenerate initial-history.json, simulation.json and stress.json. Limit BLAS threads to one for speed. The three scripts overwrite their respective generated results. tests.txt records the development run. SHA256SUMS describes this current-source copy; SHA256SUMS.v2.1.0 identifies the historical distributed release. See AUDIT.md for the legacy two-period example and additional 10,000 calibration trials, outside the 155,000 total.

Related work: Nixon et al., https://arxiv.org/abs/2610.07181 on leave-one-out RV analysis. Our omission test operates on frozen forecast distributions without refitting or claiming mathematical priority. Project contact Aayush Kadam. AI-assisted development. Independent project. No NASA endorsement. See RADVEL_LICENSE and RVSEARCH_LICENSE for third-party notices.

## License
Original software is available under the MIT License. See LICENSE. The RadVel and RVSearch examples retain their upstream notices. The additional Systemic2 source files are linked separately and their own terms apply.

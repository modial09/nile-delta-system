# Forecasting holdout test, 6 December 2026

Question: can a learned or statistical method forecast wheat yield or
price better than the simple baselines (historical mean, last value,
drift, linear trend) on the real series held in this repo?

Method: rolling origin, one step ahead. Each forecast uses only the
years before it. Yields are tested on the last 10 observed years
(2015 to 2024) and prices on the last 8 observed years, for all five
crops, from data/external/faostat_crops_egypt.csv and
data/external/faostat_producer_prices_egypt_dec2025.csv. Fourteen
methods were run: the four baselines, simple exponential smoothing
(SES), Holt trend smoothing, AR(1), AR(2), ridge, Bayesian ridge,
random forest, gradient boosting, extra trees, and an average
ensemble of ridge, random forest and gradient boosting. Machine
learning features were lagged values, rolling means and calendar
year only. No feature uses the season being forecast.

## Headline results (RMSE, holdout window)

Wheat yield, tonnes per hectare, 2015 to 2024:
SES 0.235, AR(2) 0.241, Holt 0.248, ML ensemble 0.255, ridge 0.277,
Bayesian ridge 0.281, drift 0.292, last value 0.295, random forest
0.349, gradient boosting 0.403, linear trend 0.703, mean 1.945.

Wheat price, EGP per tonne, 2017 to 2024:
AR(1) 2975, drift 3135, ridge 3248, last value 3252, Bayesian ridge
3278, gradient boosting 3469, random forest 4335, linear trend 4831,
mean 6874. Every method has a mean absolute percentage error near
25 percent on wheat price. The price series jumps by regime (2019,
2023, 2024), and no method tested sees those jumps coming.

## Findings

1. Gradient boosting does not beat the baselines. On wheat yield it
   is the worst of the serious methods (0.403 against 0.295 for the
   last value), and on wheat price it also loses to drift. Random
   forest also loses to the last value on wheat yield and price.
   Tree ensembles are discarded as forecasters for these short
   annual series. This is a negative result and it stands.

2. SES beats the last value baseline on all five yield series
   (wheat 0.235 against 0.295, rice 0.352 against 0.369, maize 1.008
   against 1.225, sugar beet 8.654 against 10.853, potatoes 2.046
   against 2.442). The gains are modest, roughly 5 to 20 percent of
   RMSE, and they are consistent, which the tree methods are not.

3. AR(1) is the best price forecaster for wheat and maize in the
   window, but it fails badly on rice price (6379 against 4176 for
   drift), so it is adopted as a candidate, not as a default.

4. Bayesian ridge tracks ordinary ridge almost exactly everywhere.
   It adds no accuracy on these series. It is not wired in. Its one
   honest use would be a predictive spread, and the module already
   builds its band from backtest residuals, so the Bayesian layer
   would duplicate an existing step.

5. Prices remain hard. No method brings wheat price error below
   about 24 percent MAPE in the holdout window. The stochastic model
   should keep treating price as a wide scenario variable, not as a
   forecastable point.

Robustness check, earlier window 2005 to 2014, yields only: SES
again beats the last value on wheat (0.307 against 0.370), maize
(0.742 against 0.888), sugar beet (6.652 against 8.370) and potatoes
(1.501 against 1.754), and ties on rice (0.281 against 0.280).
Gradient boosting loses to the last value on wheat, maize and
potatoes in this window too. The SES result is not a window
artefact. The tree result is not a window artefact either.

## What changed in the code

src/forecasting.py now includes SES and AR(1) in the candidate pool
(ALL_MODELS) of its rolling origin backtest. Model selection stays
exactly as before: the lowest backtest RMSE wins, subject to a
finite positive full data refit. SES and AR(1) therefore feed the
stochastic model only where they honestly win the module's own
backtest, crop by crop. Gradient boosting and random forest remain
in the pool as candidates and keep losing on the record, which is
itself evidence the selection is not rigged toward machine learning.

## Causal inference note

No causal design is honestly feasible on the data in this repo. The
series are national annual aggregates with no untreated comparison
unit, no policy variation recorded at a level below the nation, and
no instrument. A difference in differences or synthetic control
design would need governorate level panel outcomes around a dated
intervention, which the repo does not hold. Any causal claim from
these series alone would be a time trend wearing a costume.

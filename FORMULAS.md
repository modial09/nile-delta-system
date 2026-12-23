# Formulas used by the model, function by function

This file lists every formula the code in `src/` actually computes, matched
to the function that computes it. It is the companion to Appendix A of
`paper/Academic_Paper.md`, which states the same formulas for a reader.
If a formula is not in the code, it is not in this file.

Notation: d district, c crop, w water state, l layer, s scenario (w, l).
pi(s) is the scenario weight. Duty(c) is the full water duty per hectare.
Y(c, d, l) is the yield at full watering. P(c, l) is the price. K(c) is the
cost per hectare. Qcon is national wheat consumption, 20,600,000 tonnes.

## src/allocation_model.py

**scenario_weights()** builds the scenario weights as a product of three
stated factors: storage in equal thirds, inflow types at 0.30, 0.45 and
0.25, layers at 0.25, 0.50 and 0.25. In plain words: each of the 27
scenarios is weighted by multiplying its three stated shares.

**water_budget(w)** returns the water budget of a state: the anchor of
11.00 billion cubic metres times a release factor, split across districts
by physical land share. The release factor is

    f(w) = min(1.05, max(0.70, inflow_ratio(type) + storage_adjustment))

with inflow ratios dry 0.7807, normal 0.9547, high 1.2213, read off the
1871 to 1970 Aswan record (years classed dry below 0.85 of the record
mean, normal to 1.08, high above), and storage adjustments of minus 0.04
at low storage, plus 0.02 at normal and plus 0.10 at high. Named stress
states override the budget directly. In plain words: a state's budget is
the anchor scaled by how much water its inflow type and storage would
release under the stated rule.

**load_all()** builds the yield layers by scaling the published 2020/2021
district yield of each crop: the low layer is the published yield times
the forecast band low divided by the forecast, the expected layer is the
published yield, and the high layer is the published yield times the band
high divided by the forecast. Berseem's price in every layer is 0.125
times the maize price of the same layer, its yield is 68.183 fresh tonnes
per hectare in every district and layer, and its area is 1,253,666
feddans times the Delta share 0.6824 times 0.42, giving 359,311 hectares
split by physical land share. Published costs: wheat 82,066.67 pounds per
hectare (the Agricultural Research Center budget of 34,468 pounds per
feddan divided by 0.42); every other crop its official 2022 cost times
the consumer price factor 1.959039; berseem (9,792 / 0.42) times 1.959039
equals 45,673.60. Land reserves: for each season pool, the reserve is the
smaller of the pool's proportional share of the unmodelled cropped area
and the physical land minus the observed pool area, floored at zero. In
plain words: layers stretch one observed yield pattern by the forecast
band, berseem is priced off maize, and part of each district's land is
held back for crops the model does not carry.

**build()** assembles the programme. Decision variables: winter hectares
x(d, c) chosen once; summer and Nili hectares z(d, c, w) per water state;
and per scenario a binary keep choice k(d, c, s), kept hectares a(d, c, s)
and delivered water wv(d, c, s). The keep links are

    a <= planted;   a <= BigM * k;   a >= planted - BigM * (1 - k)

with BigM the pool land limit. Water on kept area obeys

    0.30 * Duty(c) / 1000 * a <= wv <= Duty(c) / 1000 * a

with wv in thousands of cubic metres. Production follows the FAO yield
response form:

    q(d, c, s) = Y(c, d, l) * [(1 - Ky(c)) * a + Ky(c) * wv / (Duty(c) / 1000)]

with Ky from 1.00 to 1.25 across crops. The objective is

    maximise  sum over s of pi(s) * M(s)
    M(s) = sum over d, c of P(c, l) * q(d, c, s)
           - winter planting costs - late planting costs of state w

with costs charged on planted hectares. Constraints: planted hectares in
each season pool no more than physical land minus the reserve; in the
capped world, planted hectares of a crop no more than its cap share times
physical land (wheat 0.50, rice 0.35, maize 0.40 in each season, sugar
beet 0.30, potatoes 0.15 in each season, berseem 0.30); district water,
the sum of wv over crops, no more than the district share of the state
budget; total rice hectares in each water state no more than 451,164;
and, when a floor F is imposed, total wheat production at least
F * Qcon in every scenario. With relax=True the keep choice is
continuous; that form is used only for dual readings. In plain words:
plant once for all scenarios, then keep or drop each planted crop whole
and water what is kept between three tenths and the whole of its duty,
maximising the weighted average profit.

**frontier()** solves build() at each cover level and reports the
expected margin, the guarantee cost (the unconstrained margin less the
margin at that level), the step cost against the next lower level, and
the CVaR cost. With no level imposed it maximises a single variable t
subject to wheat production of at least t in every scenario; t divided
by Qcon is the ceiling cover. **cvar_of()** sorts scenario margins
ascending and averages them over the lowest 0.25 of probability mass,
splitting the boundary scenario, divided by 0.25. In plain words: the
frontier prices each promise level against no promise, and CVaR reads
the average profit in the bad quarter of scenarios.

**dro mode (build_dro)** maximises z subject to z no greater than the
weighted margin sum under each of twelve weight vectors: the nominal
weights and eleven tilts that multiply one component family by 1.5 and
renormalise. In plain words: the robust plan maximises the worst of
twelve stated weightings of the same scenarios.

## src/corrected_run_cycle4.py

**costs_2025w()** returns every crop's official 2022 cost times
2.174363, the ratio of the wheat budget 82,066.67 to wheat's official
2022 cost 37,742.86. **beet_override()** scales every sugar beet price
layer by one ratio so the expected layer reads exactly 2,000 pounds per
tonne. In plain words: the corrected basis reprices beet to the official
guaranteed price and carries every cost to 2025 on wheat's own cost rise.

## src/forecasting.py

Each series is forecast by the candidate with the lowest root mean
square error on a rolling origin backtest, residuals being actual minus
forecast. The band is the forecast plus the 25th percentile of the
backtest residuals (low) and plus the 75th percentile (high). Candidates:
naive, the last value; drift, the last value plus the horizon times the
mean step; simple exponential smoothing with alpha 0.5, flat; AR(1)
fitted by least squares and iterated; and ridge (alpha 1.0 on
standardised features), random forest (300 trees, minimum leaf 2) and
gradient boosting (100 trees, depth 2, learning rate 0.08) fitted on the
logarithm of the target with features lag 1, lag 2, lag 3 and trend,
plus lagged area where the record is complete, predictions exponentiated
back. Skill is the model RMSE divided by the naive RMSE. Sequential band
coverage at each origin uses only earlier origins, with at least five
required. In plain words: methods race on years they never saw, the
winner per series writes the forecast, and the middle half of its past
errors becomes the band.

## src/procurement_model.py

**fit_response()** regresses the delivered share on the price ratio by
ordinary least squares over the six seasons 2019 to 2024:

    share = intercept + slope * ratio,   ratio = state price / farm gate price

both prices per tonne, the state price per ardeb divided by 0.15. The
central curve is 0.2611 + 0.1682 * ratio. **response_curves()** builds
the low curve by reducing the slope by one standard error and pivoting
at the sample mean (0.2893 + 0.1351 * ratio), and the high curve by
refitting on all eight seasons with constructed ratios for 2025 and 2026
that use the model's expected wheat price as the alternative; inside
grid_mode that alternative is the current model price, and the curve the
grid runs on is 0.4001 + 0.0214 * ratio. Delivered tonnage is the share
times the production basis of 10,200,000 tonnes. **finance()** computes

    bill = delivered * price per tonne
    gap = max(0, 5,000,000 - delivered);   gap cost = gap * world price * exchange rate
    carrying per tonne = price * financing rate * holding months / 12
                         + storage per tonne month * holding months
    total = bill + gap cost + carrying

at central parameters world 313 dollars, exchange rate 55.25, financing
0.25, holding 5 months, storage 60. The step cost between adjacent grid
rows is the change in total divided by the change in delivered.
**blended_price()** values wheat at the delivered share times the state
price plus the remaining share times the layer price. In plain words:
the share line turns a price into deliveries, and the finance layer
counts the bill, the imported gap and the carrying as one total.

## src/procurement_methods.py

**monte_carlo()** takes 2,000 draws per price, seed 20261117: the
response curve at weights 0.25, 0.50, 0.25; production 10,200,000 times
a multiplier drawn from FAOSTAT wheat production years 2015 to 2024
divided by their mean; the alternative price from the three foundation
price layers at the same weights; the world price from its three
scenarios at the same weights; other financial inputs central. The worst
quarter is the mean of the highest 25 percent of totals.
**sensitivity()** moves one financial input at a time between its stated
low and high at the announced price of 2,650 and ranks the swings.
**Break even**: berseem margin is its price times its Beheira yield less
its cost; the wheat revenue needed per hectare is that margin plus the
wheat cost; the full delivery break even price per tonne is the needed
revenue divided by the district wheat yield; the blended break even
solves blended(p) equals the needed revenue per tonne by bisection. In
plain words: the simulation samples recorded years and stated scenarios,
and the break even asks what state price makes wheat earn what berseem
earns on the same hectare.

## src/methods.py

**replay_year()** rebuilds a past year inside the model: the yield
multiplier of a crop group is its yield in that year divided by its 2021
yield, applied to the model's expected district yields in every layer,
berseem taking the wheat multiplier; the price deflator is the forecast
wheat price divided by the year's historical wheat price, and each
crop's replay price is its historical price in the nearest available
year times the deflator, flat across layers, berseem at 0.125 of the
maize replay price. Replays run at the reference scenario (normal
storage, normal inflow, expected layer). The capacity reading maximises
t for the fixed plan; the delivery reading maximises margin.
**monte_carlo()** draws 200 whole years uniformly from 2015 to 2024,
seed 20261116 reset per cover level; the hold share is the share of
draws whose capacity reaches the floor. In plain words: each past year
is replayed on the model's own scale, and the draws report how often a
fixed plan would have kept its promise.

## Dual readings: src/duals_relaxation.py and src/water_split_cycle3.py

The build solver returns no usable duals for the programme with binary
variables, so duals are read from the continuous relaxation (build with
relax=True) through the constraint dual values. The floor shadow cost is
the sum over scenarios of the absolute dual of the scenario wheat floor
constraint, in pounds per tonne. The water price of a governorate is the
largest absolute dual of its district water constraints over scenarios,
in pounds per thousand cubic metres, reported with the count of
scenarios in which water binds. In plain words: the shadow cost is what
one more promised tonne charges the system, and the water price is what
one more unit of water earns where it is scarcest.

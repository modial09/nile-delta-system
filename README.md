# Nile Delta wheat study

**[Enter the interactive study: the story, the map and the dashboard](https://modial09.github.io/nile-delta-system/web/immersive.html)**

The page above walks the whole study in eight short chapters, with the interactive map and the price and guarantee ladders you can move yourself. Everything behind it, the code, the data and the papers, is in the folders below.

I am Mohamed Diallo. This repository holds my applied project for graduate study in business analytics: a study of the wheat promise in the Nile Delta, built on a two stage stochastic programme.

This study is the analytical core of a wider field research programme of mine, Agricultural Systems and Water Allocation in Egypt. The programme pairs field visits across Egyptian governorates with modelling: I visit farms and irrigation systems in person, trace how water reaches the land and how produce reaches a buyer, and then ask which parts of what I saw a model can price. Two visits are complete, to Beni Suef and Ismailia, and Section 10 of the paper reports them. Visits to Mansoura, Menoufia and Kafr El Sheikh come next, and Siwa, Sinai and Aswan follow later. This repository holds the modelling half of the programme. No field number from the visits enters the model.

## The study in brief

Egypt consumes about 20.6 million tonnes of wheat a year and grows roughly half of it at home. The subsidised baladi loaf makes wheat the one promise the Egyptian state cannot break, and two decisions decide how much of that promise is kept at home. The first is a promise about land: what share of national wheat consumption should the Delta be required to grow, in a bad water year as well as a good one? The second is a price: what should the state announce, each autumn, as the price it will pay farmers for the coming harvest? This study prices both decisions, and reports the weak results with the strong ones.

## The method: a two stage stochastic programme

The core model is a two stage stochastic linear programme over eight Delta governorates, three planting seasons and nine crops, and the stochastic structure is the point of the work. Winter planting is fixed in November, before anyone knows the season's water, so the programme decides in the same order as the farmer and the ministry do. In the first stage it chooses one winter planting plan that must serve every scenario. In the second stage, once a water state is known, summer planting and water allocation adapt to it. A scenario combines three things: a Lake Nasser storage state, an inflow year type, and a price and yield layer. One stated release rule turns the storage state and the inflow type into a water budget. That gives 27 scenarios, each with a stated planning weight.

The objective is to maximise expected farm margin, revenue minus cost across all scenarios. A wheat guarantee is a floor on production in every scenario at once. The baseline is the same programme with no guarantee imposed. The cost of a guarantee at any level is the expected margin given up against that baseline. The baseline earns an expected margin of 280.4 billion pounds on the published basis and grows no wheat at all, because margin alone puts the winter land into other crops. Against it, a guarantee of 15 percent cover costs 6.6 billion pounds, 20 percent costs 13.5 billion, and 25 percent costs 22.4 billion, or 24.9 billion priced on the worst quarter of scenarios. On the corrected basis, which reprices sugar beet to its official guaranteed price and puts every crop cost on one year, the same three levels cost 3.4, 9.3 and 17.6 billion. The ceiling under the planting caps is 27.81 percent cover; a guarantee of 30 percent cannot be held.

The second model treats the state procurement price as a decision variable. A delivery response fitted on the public record of eight seasons estimates how much of the crop each candidate price brings to state collection points, and a financial layer counts each price in full: the bill, the import cost of the shortfall against the target of 5.0 million tonnes, and the carrying cost. At the superseded October price of 2,650 pounds per ardeb, the state buys 3.919 million tonnes at a total programme cost of 96.3 billion pounds and misses the target by about 1.08 million tonnes. At the December top grade of 2,850 it buys 4.014 million tonnes at 102.5 billion, and no price in the grid reaches the target on any of the three response curves.

The full pipeline was rerun end to end on 23 December 2026, on the frozen data and code of this repository, and the paper was reconciled to the rerun. The foundation checks pass sixteen of sixteen; the extension checks pass twelve of thirteen, the one failure being a cross solver difference of about 9.79 million pounds on a plan that plants no wheat under either solver. The distributionally robust solve at 15 percent cover did not return a plan on this basis and no robust figure at that level is reported. The formulas the code uses are listed in FORMULAS.md.

## What is in the folders

- `src/` holds the model code, described below.
- `data/external/` holds the input tables, all from public sources.
- `data/processed/` holds the files the runs produce: the results files, the saved plans and the Monte Carlo samples, plus the forecast table the allocation model reads.
- `notebooks/` holds a first look at the data.
- `paper/` holds the written documents and the script that builds them.

## The code

- `forecasting.py` forecasts next season prices and yields from the historical series, scores itself with rolling backtests, and writes the forecast table.
- `allocation_model.py` builds the allocation model, the two stage stochastic linear programme in PuLP described above. Its modes solve the headline world (`main`), the capped frontier that produces the baseline and the guarantee ladder (`caps`), the distributionally robust variant (`dro`), and scaled and user supply variants.
- `procurement_model.py` adds the delivery response and the price grid on top of the allocation model.
- `methods.py` runs the Monte Carlo replay, the ten year backtest and the break even sensitivity for the allocation results, in the modes `mc`, `backtest` and `breakeven`.
- `procurement_methods.py` runs the same kind of testing for the price results, in the modes `mc`, `breakeven` and `sensitivity`.
- `user_template.py` reads an optional input template, so a reader can supply district figures of their own and rerun with them. With no template supplied, the model runs on the data in `data/external/`.
- `check_v6.py` and `check_v7.py` are the checking routines the papers describe. They reread the saved results and test the headline numbers by separate routes.
- `duals_relaxation.py` reads the shadow prices of the wheat floor and of district water from the continuous relaxation of the programme, the only form in which dual values are available.
- `FORMULAS.md`, in the repository root, lists every formula the code uses, matched function by function.
- `data_loading.py` and `routing_model.py` are earlier working files I keep for reference.

One note on the language bar: GitHub counts bytes, not work. The model is the Python in `src/`. The HTML in this repository is presentation only, the papers rendered for the web and the interactive study page, and the rendered papers are marked as generated files, which is what they are.

## How to run

Install the packages in `requirements.txt` in the environment at `.venv`, then from the project root run, in this order:

```
.venv/bin/python src/forecasting.py
.venv/bin/python src/allocation_model.py main
.venv/bin/python src/allocation_model.py caps
.venv/bin/python src/allocation_model.py dro
.venv/bin/python src/methods.py mc
.venv/bin/python src/methods.py backtest
.venv/bin/python src/methods.py breakeven
.venv/bin/python src/procurement_model.py grid
.venv/bin/python src/procurement_methods.py mc
.venv/bin/python src/procurement_methods.py breakeven
.venv/bin/python src/procurement_methods.py sensitivity
.venv/bin/python src/check_v6.py
.venv/bin/python src/check_v7.py
```

The order matters. The caps run saves the plans the methods scripts replay, the grid run writes the results file the procurement methods read, and the check scripts read the results files the model and methods runs write. Results are written to `data/processed/`.

## Map and front page

The `web/` folder holds the study's interface, live at https://modial09.github.io/nile-delta-system/web/ : an eight chapter scroll story (`web/index.html`, with the design brief at `web/DESIGN_BRIEF.md`) that walks a reader through the promise, the map, the model, the ladder, the reliability record, the price, the checks and the field research, with `web/study.html` keeping the earlier full text front page. The folder also holds a map project built for GeoLibre, the free open source map software. The project file (`web/nile_delta.geolibre`, with an identical `.geolibre.json` copy) carries four layers over the eight model governorates: the boundaries, observed wheat figures for 2020/2021 from the Ministry tables in this repository, the model's winter planting plan at 25 percent wheat cover, and the canals and drains mapped by OpenStreetMap contributors, which is an incomplete map and is labelled as such wherever it is described. `web/layers/LAYERS.md` documents each layer and its source, and `web/GEOLIBRE_NOTES.md` states plainly what about the file format is verified and what is assumed; the file loads and saves cleanly in the official GeoLibre Python package, and a first open on screen in GeoLibre Web is still owed. A separate test of land height data for the canal tail question was run during this work and failed on the evidence: the Delta is too flat for height based flow analysis at this scale, so no height layer is included. The study's status after the full rerun of 23 December 2026: check_v6 passes 16 of its 16 checks and check_v7 passes 12 of its 13, the one failure being a cross solver difference on a plan that plants no wheat under either solver; the story page's Chapter 7 still states the earlier position and is to be updated.

## Data

The inputs are public. Egyptian official statistics carry the land, cropping pattern, yield and cost figures: CAPMAS tables and Ministry of Agriculture bulletins, with the cost bulletin running to 2022. FAOSTAT carries the producer price and crop series. The water states come from the gauged Aswan inflow record. FAO WaPOR satellite figures are used as a comparison only. `data/SOURCES.md` lists what came from where, file by file.

## The papers

`paper/Academic_Paper.pdf` is the main paper. `paper/Larson_Paper.pdf` is a shorter account written for a methods reader, `paper/Ministry_Brief.pdf` is a two page brief for a policy reader, and `paper/User_Walkthrough.pdf` explains the project in plain language. The Markdown sources sit beside the PDFs, and `paper/build_papers.py` rebuilds the HTML and PDF files from them.

## A note on status

This is exploratory research. Every number is a model result on stated assumptions and a stated data basis, not a measurement of Egypt, and the papers say plainly where the evidence is thin, including where my own checks failed. I am glad to receive criticism of the model and the data choices.

# Layers for the Nile Delta wheat study map

Built on 6 December 2026. The first three layers are built from files already in this repository. The fourth layer, in section 4 below, is built from OpenStreetMap data and says so in its own entry. Each layer is one map data file. Each file stores shapes for the eight governorates and facts attached to each shape. File names end in geojson, which is a text format for map shapes. Place points in every layer are rounded to five decimal places to keep file sizes down. The shapes are otherwise unchanged.

The eight model governorates, read from `DISTRICTS` in `src/allocation_model.py`, are Beheira, Sharkia, Dakahlia, Kafr El Sheikh, Gharbia, Menoufia, Qalyubia and Damietta. The boundary file spells three of them differently, and the join uses this mapping: Beheira matches Behera, Kafr El Sheikh matches Kafr El-Shikh, and Qalyubia matches Kalyoubia. Every layer carries both names, in the fields `governorate` (model name) and `boundary_name` (boundary file name).

## 1. delta_governorate_boundaries.geojson

Source: `data/raw/wapor_work/egy_admin1.geojson`, filtered from 27 Egyptian governorates to the eight model governorates. The boundary records carry `valid_on` 2017-04-21 and version v01.

Fields:

* `governorate`: model governorate name.
* `boundary_name`: name in the boundary file.
* `governorate_ar`: Arabic name from the boundary file.
* `adm1_pcode`: administrative code from the boundary file, for example EG18 for Behera.
* `area_sqkm`: governorate area in square kilometres, as carried in the boundary file. This is total administrative area, not farmland.
* `center_lon` and `center_lat`: governorate centre from the boundary file.
* `boundary_valid_on`: validity date carried in the boundary file.

## 2. model_plan_cover25_winter.geojson

Source: `data/processed/plan_caps_cover25.csv`, the saved winter planting plan from the capped run at a 25 percent wheat cover guarantee, joined to the boundaries above. Only the winter rows are used, because winter planting is the first stage decision of the model, fixed before the water state is known. Areas are hectares, as written in the plan file.

Fields:

* `floor_cover`: 0.25 for every shape. This is the promise level for this plan. It means wheat supply equal to 25 percent of national wheat use, which is 20.6 million tonnes. It does not mean 25 percent of local land.
* `plan_wheat_area_ha`: planned wheat area. Beheira 193,770.36 ha, Sharkia 187,637.10 ha, Dakahlia 120,171.00 ha, Kafr El Sheikh 104,240.59 ha, Menoufia 70,543.62 ha, Gharbia 53,112.92 ha, Qalyubia 12,681.92 ha, Damietta 8,727.35 ha. The eight sum to 750,884.86 ha.
* `plan_winter_area_ha_all_winter_crops`: planned winter area summed over wheat, sugar beet, winter potatoes and berseem.
* `plan_wheat_share_of_winter_area_pct`: wheat area as a percent of the planned winter area in that governorate. This is a land share inside the plan. It is not the 25 percent cover guarantee, which is measured against national consumption.
* `plan_sugar_beet_area_ha`, `plan_potatoes_winter_area_ha`, `plan_berseem_area_ha`: the other winter crops of the plan.
* `wheat_area_class`, `fill`, `stroke`, `stroke-width`, `fill-opacity`: map styling only. The class breaks are under 20,000 ha, 20,000 to under 60,000 ha, 60,000 to under 110,000 ha, 110,000 to under 150,000 ha, and 150,000 ha and over, coloured from light to deep navy. These breaks were chosen for this map; they are not a model output.

Study level results for this plan, from `data/processed/results_caps.json` and the README: expected margin at 25 percent cover is 192.8 billion EGP, against a baseline of 221.7 billion EGP with no wheat grown, so the guarantee costs 28.9 billion EGP, or 31.5 billion EGP priced on the worst quarter of scenarios.

## 3. capmas_observed_2020_2021.geojson

Sources: `data/external/capmas_governorate_area.csv`, `data/external/capmas_governorate_production.csv`, `data/external/capmas_governorate_yield.csv` and `data/external/capmas_governorate_total_cropped_area.csv`, wheat rows and total area rows for the agricultural year 2020/2021 only. The repo files name the source tables as Ministry of Agriculture tables carried in those CAPMAS named files, with source ids such as MOA_Winter_2020_2021, Table 2. This layer is observed history. It is not a model result, and it is what the model plan can be compared against.

Fields:

* `observed_wheat_area_ha` and `observed_wheat_area_feddan`: the wheat area that was recorded, given in hectares and in feddans. A feddan is an Egyptian land unit used in the source tables.
* `observed_wheat_production_tons`: observed wheat production in tons.
* `observed_wheat_yield_tons_per_ha`: published wheat yield in tons per hectare.
* `total_cropped_area_ha`: total cropped area in hectares, all crops and seasons.
* `cultivated_area_ha`: cultivated area in hectares.
* `source_id` and `source_table_wheat`: the source id and table named in the repo files for the wheat rows.

## What is not in these layers

What is not in these layers. No private or shared dataset is used in any layer in this folder. The layers use repository files only. There is also no height layer. Height data for the Delta was tested separately and failed for the canal tail question, because the land is too flat and the errors in the height data are far larger than the real fall of the land. That test is described in the separate DEM analysis note. Do not use these layers to claim that land height explains why tail farms get water late.

## 4. osm_canals_drains.geojson

Source: OpenStreetMap data, downloaded as the Geofabrik Egypt extract dated 30 November 2026 (shapefile files inside the extract are dated 1 December 2026). Data (c) OpenStreetMap contributors, available under the Open Database License (ODbL). Attribution: OpenStreetMap contributors. This is the one layer in this folder that comes from outside the repository. It was added on 6 December 2026.

Content: every line in that extract classed as a canal or a drain, clipped to the eight model governorates. Lines that cross a governorate border are split at the border, and each piece carries the governorate it falls in. Geometry is simplified by about 11 metres and coordinates are rounded to five decimal places, which keeps the file at about 1.9 MB. The file holds 4,435 line pieces: canal and drain pieces for the eight governorates.

Dropped from the extract, on purpose: lines classed as river (275.74 km inside the eight governorates) and stream (88.84 km), because this layer is about the built canal and drain network, not natural water. The extract has no ditch class for Egypt. The small farm channels called mesqa are largely not mapped in OpenStreetMap at all, so they are not in this layer either.

Fields:

* `governorate`: model governorate name.
* `boundary_name`: name in the boundary file.
* `waterway`: canal or drain, as classed in the extract.
* `osm_id`: the OpenStreetMap way id the piece came from. One way can appear as several pieces.
* `name`: the name recorded in OpenStreetMap, where one exists. Most pieces have no name.
* `source`: short source note carried on each feature.

Completeness warning, read before using this layer: OpenStreetMap mapping completeness varies a lot by governorate. In this extract Menoufia has no drain lines at all and Dakahlia has only 32.98 km of drains, while Beheira has 619.61 km. That gap says more about who mapped what than about the real drain network. Lengths and distances from this layer are therefore safest read as a picture of the mapped main network, and as lower bounds on the real network. Do not use this layer to rank governorates by how well they are really served by canals or drains, and do not use it to claim where the tail of a canal is: the tail behaviour farmers describe happens on the small channels that are not mapped here.

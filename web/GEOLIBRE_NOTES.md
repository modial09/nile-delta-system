# GeoLibre project notes

Project files: `web/nile_delta.geolibre` and `web/nile_delta.geolibre.json`. The two files are byte identical copies of one project. (Checked on 7 December 2026: they had drifted apart by exactly one value, the identifier of the canal and drain layer, most likely regenerated when one copy was saved again by the Python package. The package saved copy was made canonical and copied over the other, and the pair verified byte identical.) The GeoLibre documentation says projects are now saved as `.geolibre`, and that GeoLibre continues to open the earlier `.geolibre.json` name, with no change in file contents. Open either file in GeoLibre Web at web.geolibre.app or in the desktop app. The file is about 4 MB: three of the layers embed their own copy of the eight governorate polygons and the fourth embeds the mapped canal and drain lines.

Read this first. This file was built from written guides. It has since been loaded and saved again by the official GeoLibre Python package, version 3.12.0, on 6 December 2026, and every layer survived that test, most recently the four layer version with the canal and drain layer added later the same morning. It has not yet been opened on screen in GeoLibre Web or the desktop app, so how it looks when drawn is still untested, and part of the file could still be ignored on screen without warning.

## Sources used for the format

* Project Format page, geolibre.app/project-format, read on 6 December 2026.
* Writing .geolibre.json by hand, in the opengeos/GeoLibre repository at skills/geolibre/references/project-json.md, read on 6 December 2026.
* The sample project path named in the older format page, sample-data/example.geolibre.json, returned a 404 on GitHub when checked on 6 December 2026, so no example file was copied.

## Verified from those sources

* The app writes version `0.2.0`; older files and the Python package write `0.1.0`. This hand built project uses `0.1.0`, following the hand authoring guide and its minimal valid example.
* GeoJSON is a text format for storing map shapes and the facts attached to each shape. A layer in this format draws from the shapes stored inside the project file itself.
* A layer can instead point to data stored on the web. That only works with a full web address. A layer that points to a file on the computer where it was made will not work on another computer.
* `basemapStyleUrl` is a MapLibre style JSON URL, or an empty string for a blank background. The light Positron style URL used here, https://tiles.openfreemap.org/styles/positron, is taken from the hand authoring guide example, not verified on the format page.
* Documented style keys include `fillColor`, `fillOpacity`, `strokeColor`, `strokeWidth`, `strokeOpacity`, `strokeDash`, `circleRadius`, `minZoom` and `maxZoom`. Each shape can also carry its own simple colour instructions, such as its fill colour and its outline colour. The guide calls these instructions simplestyle. The results layer uses them for its navy colour bands.
* The `popup` block shape and the dashboard `widgets` block shape (bar chart with category, aggregation, valueField, title and color) are documented on the Project Format page, and are used here in those shapes. The `legend` block in this file contains only `title` and `groupByLayer`.
* GeoJSON is a supported layer data format.
* Layer order, the coordinate system and centre rule, layer id rules, the required top level fields, local file layers, and opening a project in other shells are not verified here. Short pointers to them are in the Assumed section below.

## Assumed, not verified

* No guide was found for a map that colours each area by a value band. Map makers call that kind of map a choropleth. So the colour bands here are not an instruction to the app to build such a map. They are fixed colours attached to each shape when the layer was made. They are explained in `web/layers/LAYERS.md`. If GeoLibre ignores simplestyle on this layer type, the layer still opens and draws in its single layer level deep navy style.
* Assumed, not verified: only three top level fields are required, `version`, `name` and `mapView`, and unknown or malformed values fall back to defaults rather than breaking the app. This was moved from the Verified section because it is not supported by the project format page; it is inferred from the guides and examples.
* Assumed, not verified: layers draw in array order, and the first layer is the bottom layer. This is inferred from examples, not stated as a rule on the project format page.
* Assumed, not verified: coordinates are WGS84, and `mapView.center` is `[lng, lat]`. This is inferred from examples, not stated as a rule on the project format page.
* Assumed, not verified: layer ids are unique, and a UUID is the convention. This is inferred from examples, not stated as a rule on the project format page.
* Assumed, not verified: local `sourcePath` layers do not travel to another computer. This is inferred from examples, not stated as a rule on the project format page.
* Assumed, not verified: a project made in any shell opens in the others. This is inferred from the guides, not stated as a rule on the project format page.
* The project has not been opened on screen in a live GeoLibre session by the builder, who cannot operate a browser. It has been loaded and saved again by the official GeoLibre Python package, version 3.12.0, on 6 December 2026, with every layer, the map view and the chart widget intact after the round trip, most recently in the four layer version. A first open on screen in GeoLibre Web or the desktop app is still owed. The hand authoring guide warns that a hand written project can be silently ignored in part, and recommends checking the result by opening it.
* `mapView.bbox` is documented as optional. It is included as the Delta extent and is ignored if a build does not use it.
* The bar widget is written in the documented shape. If the layer binding is not accepted, the widget shows as empty and the map layers are unaffected.

## Styling choices

White and light background through the Positron basemap, deep navy `#0b2a4a` as the darkest class and for outlines, and a single hue navy scale for the one coloured layer. No rainbow ramp is used anywhere.

## Study status, stated wherever the paper status is described

Study status. This is early exploratory research, not a final result. The test script called check_v6 ran 16 checks. It passed 15 and failed 1. The failed check is the order of the safer prices at 20 percent and 25 percent wheat cover, and that failure still stands. On the corrected basis the paper now leads with, growing no wheat gives an expected margin of 204.3 billion EGP, and under planting limits wheat cover of 15 percent costs 8.89 billion EGP, 20 percent costs 15.54 billion EGP, and 25 percent costs 23.88 billion EGP. On the published basis the same figures are 221.7 billion for the baseline and 11.5, 19.5 and 28.9 billion for the three levels. Priced on the worst quarter of cases, 25 percent costs 31.5 billion EGP. The highest cover the limits allow is 27.83 percent. Cover of 30 percent cannot be held. Fresh reruns of the check routines on the night of 6 to 7 December 2026 read 13 of 16 for check_v6 and 10 of 13 for check_v7; the story page states the position in full in its Chapter 7.

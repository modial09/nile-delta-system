# Design Brief: The Nile Delta Study Interface

Written before the build, from a learning journey of 131 sources studied on 6 December 2026: 30 on scrollytelling and data stories, 35 on data visualisation craft and typography, 34 on map interfaces and cartography, 32 on 3D and WebGL. The full source lists, with the principle each source taught, sit in the project research files (nile_ui_research_scrollytelling.md, nile_ui_research_dataviz.md, nile_ui_research_maps.md, nile_ui_research_3d.md).

## What this interface is

A reader scrolls through the study as a story in eight chapters: the promise, the place, the model, the ladder, the reliability truth, the price, the checks, and the field. The model stays in the back. This page is its face. After the guided story, the reader reaches open ground: the papers, the data sources, the GeoLibre map project, and the full text version of the study page. That shape, guided first and open second, is the martini glass structure the storytelling research recommends.

## Principles adopted, and where each one bites

1. **One stage, one change per step.** Each chapter holds one visual and changes one named thing at a time. The map chapter adds one layer per scroll step. The ladder chapter adds one rung at a time. Nothing competes for attention.
2. **Never scrolljack.** Native scroll only, fast, incremental and reversible. A reader can flick back and recheck any number in a second. All animation is triggered by position, never by taking over the wheel.
3. **The title states the finding, the subtitle states the scope.** Every chapter and every exhibit is titled with its conclusion in a full sentence. Units, basis and period sit in the line beneath, so no reader has to guess what a number is measured in.
4. **Direct labels replace legends.** Governorates are named on the map itself. Bars carry their values. The model diagram labels its own boxes and its own arrow. A legend survives only for the colour scale.
5. **Colour is a normalised density, never a raw size, and one scale serves both maps.** Observed wheat and the model plan are coloured by wheat hectares per square kilometre on one five class ColorBrewer Blues scale with identical breaks, so the two maps can be compared honestly; the wheat share of winter land is printed beside the density in the governorate table, since the two answer different questions. The accent blue #2251FF is reserved for emphasis and links, never as a data fill. (As built note, 7 December 2026: the first draft of this principle said colour by share; the build colours by density, because governorate areas differ widely and density is the quantity a reader can compare across the two maps, and the brief is corrected here to describe the build.)
6. **Reliability is a count of years, not a lone percentage.** The backtest is drawn as ten individual years, 2015 to 2024, with 2017 and 2021 lit and the rest grey. The Monte Carlo result, 18.5 percent of 200 drawn years, sits in its own labelled panel and is never merged with the backtest.
7. **Show the work.** The failed check, the flat ladder, the stretch level and the open data gaps are designed chapters, not footnotes. A research interface that hides its weak points teaches the reader to distrust its strong ones.
8. **Follow one place through the story.** Menoufia appears in the map chapter, in the canal layer, and again in the field chapter, where a visit tests what the map could not show.
9. **3D only where height is a data value.** One opt in view extrudes the governorates by their plan wheat share. There is no globe, no terrain relief (the Delta is almost flat, so visible relief would lie), no camera flight and no 3D bar chart. The 3D view loads only when asked, from MapLibre GL JS on a CDN, and the whole study stays readable if WebGL or the CDN fails.
10. **The ground stays near blank.** No coloured basemap under the data. White and light grey land, deep navy for boundaries, text and canals, so the data fill is the only colour on the map.
11. **Text is set for sustained reading.** Serif body at 18 to 20 pixels, line height near 1.7, measure near 65 characters, left aligned. Chapter headings are numbered full sentences, in the house style of the study documents: Jost headings with blue numbers, Cormorant Garamond body.
12. **Accessibility and performance are build constraints.** Visible focus, reduced motion honoured as a hard gate (animation becomes instant state change), every exhibit carries a data table or text equivalent, below fold media lazy loads, and the page must remain completable by scrolling alone on a phone.

## Technical route

Static site, no build step, served by GitHub Pages from the web folder's repository. The story page is one HTML file with inline CSS and JavaScript. The choropleth is inline SVG generated from the project's own GeoJSON layers, simplified for the web with topology preserved, so the map works with no library and no network. The canal paths travel inside the same map data file and are revealed at the canal step; only their drawing is staged, not their loading. The 3D extrusion is the single external dependency, loaded on demand. The previous full text page is preserved whole as study.html, and the GeoLibre project files stay in place beside the story.

## The honesty contract

Every number on this page is a checked number from the paper, quoted on the basis the paper states. Corrected and published bases are never mixed inside one figure. check_v6 at 15 of 16 is stated wherever the study status is stated, with the failed check named. Where a fresh check run disagrees with the paper, the page says so and dates it.

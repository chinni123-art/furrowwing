# FurrowWing

**A modular drone concept and an offline field scouting app for growers.** Start with two warm patches in a field of 24 zones. Decide which rows to walk, record what you find and compare how much fuel two pump schedules would use.

[Research paper](docs/FurrowWing_Research.pdf) · [Dimensioned drawing](hardware/FW-01_concept.pdf) · [3D model](hardware/FW-01.glb) · [OpenSCAD source](hardware/FW-01.scad) · [USDA data and sources](data/README.md)

![FW-01 quadcopter concept with the thermal pod installed](hardware/renders/thermal.png)

The original TRIMAX draft combined Farm Water Mapper and the FieldPair scheduling model. FurrowWing adds a configurable airframe, local CSV analysis, scout reports, whole-field heat checks and an irrigation comparison across all 50 states. **The software runs today. The aircraft is an unflown CAD concept.** No sensor, radio, pump or vehicle connects to this app.

## Open the app

Download the repository and open [index.html](index.html) in a modern browser with JavaScript enabled. GitHub's file viewer shows the source, so download the raw file or use GitHub Pages. Everything the app needs, including the paper and 3D mesh, is embedded. No installation or account is required. External source links need internet access.

1. **Drone** — Drag to rotate or use the arrow keys. Choose a payload, detach it and zoom in on the mount. The exploded view separates components for visibility. The proposed physical rail slides horizontally.
2. **Field scan** — Select B2 and C5 in the simulated field. Switch from temperature to heat score. Log a ground observation and export the report. Try Uniform heat, then Uneven heat, to reproduce two failure cases.
3. **Irrigation** — Keep B cleared at hour 1. Reduce paired flow from 10 to 8 to 6.5 L/s. Watch the proposed overlap shrink and disappear. Uncheck the equipment assumptions to block overlap.
4. **Research** — Compare irrigated acres and timing practices across states. Toggle the nine-county comparison between irrigated area and cotton acreage. Download the two-page study.

## What the drone would carry

| Attachment | Reason to fly | Independent check |
| --- | --- | --- |
| Radiometric thermal | Find leaves warmer than comparable plants | Check root-zone moisture and line flow |
| RGB camera | Survey authorized fields, irrigation hardware, fences, gaps and pooling | Inspect the damaged or wet area in person |
| Multispectral camera | Track changes in canopy vigor using calibrated bands | Compare growth stage, soil exposure and crop health |
| Probe radio relay | Retrieve readings from compatible installed ground probes | Verify sensor placement, depth, time and calibration |

The [hardware notes](hardware/README.md) cover the common mount, dimensions and the lowest modeled clearance of 15.1 mm. Each configuration takes one pod. Flight time, payload capacity, range, mechanical retention, sensing accuracy and field performance are unknown. The CAD uses simplified envelopes. It is unsuitable for fabricating flight parts.

## Why temperature matters

Water evaporating through leaf pores cools a plant. A plant conserving water can close those pores and warm up before visible wilting. Sunlight, wind, humidity, bare soil and disease can produce similar signals. Walk the flagged rows and some unflagged rows. Compare moisture at known depths, check nozzles and pressure, and recheck repaired areas in similar weather. A cool-looking map alone cannot clear an entire field.

The [thermal sensing review](https://doi.org/10.3390/rs11101240) explains this mechanism. A [cotton field experiment](https://doi.org/10.1007/s11119-025-10261-1) motivates the use of aerial indices. Our simplified model has no field accuracy estimate.

### Use a canopy grid

Choose **Import CSV**. Supply a rectangular, headerless grid of calibrated canopy temperatures in Celsius, matching air temperature at capture and square cell width in meters. Exclude soil, shadows and invalid readings in preprocessing. The app does not convert camera photos, mask a canopy, align GPS data or interpolate missing cells.

- The [sample grid](examples/canopy.csv) uses 32 °C air, 20 m cells, 40 rows and 60 columns. That represents 96 ha. Each complete 10 × 10 block covers 4 ha. Partial edge blocks use their observed area.
- The browser accepts up to 200 × 200 cells and 2 MB. Valid ranges are −60 to 90 °C per cell, −60 to 60 °C for air and 0.01 to 1,000 m per side. These are input checks. They do not establish physical plausibility.
- Rows A, B, C and D run from top to bottom. B2 means row 2, column 2 in the Python reports. The grid follows CSV order, with no assumed compass orientation. Map proportions adapt to the screen.
- Data and observations stay in the open tab. **Export before reloading, closing or replacing an imported grid.** The report contains zone summaries and notes. Keep the original grid separately.

For each cell, the model clips `(temperature − wet) / (dry − wet)` to [0, 1]. The 5th percentile represents the cool reference. The dry reference is air plus 5 °C. The cited study averaged the coolest 5% of canopy pixels. This implementation takes the percentile itself. An unrounded zone mean at 0.30 triggers inspection, and 0.50 raises priority. A tolerance of 1e−12 covers summation noise. Scores are relative heat indicators, never irrigation doses.

| Synthetic input | Local outcome | Whole-field action |
| --- | --- | --- |
| [Two patches](examples/base/report.json) | B2 scores 0.587 and C5 scores 0.440 | Verify both plus a comparison row |
| [Uniform heat](examples/uniform_review/report.json) | At 36 °C every zone scores zero | Hold for field inspection |
| [Uneven heat](examples/mixed_review/report.json) | Two zones at 36.5 °C hide 22 zones at 35 °C | Hold for field inspection |

The earlier check missed the uneven field because its temperature spread exceeded 1 °C. FurrowWing holds any grid with a median at least 2 °C above air, regardless of spread. A dry reference at or below the cool reference disables scoring. This provisional rule can miss other conditions or generate false alarms.

## Water and pump calculations

**Water volume** uses a grower's independently chosen net depth. Gross cubic meters equal hectares × depth in millimeters × 10 ÷ application efficiency as a fraction. A 4 ha example at 3 mm and 80% efficiency gives 150 m³. A root-zone water balance or local guidance should determine the depth. The calculator leaves the pump simulation unchanged.

**Pump timing** assumes two matched pumps delivering 10 L/s each when run separately. A needs 144 m³ by hour 4.5. B needs 108 m³ by hour 7. The example clears B at hour 1. Sequential operation takes 7 hours and burns 19.60 L under load.

| Paired flow per line | A alone | Both | B alone | Diesel | Saved per cycle |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 L/s | 1 h | 3 h | 0 h | 14.50 L | 5.10 L |
| 8 L/s | 2 h | 2.5 h | 1 h | 18.15 L | 1.45 L |
| 6.5 L/s | 4 h | 0 h | 3 h | 19.60 L | 0 L |

All three deliver **252 m³**. The simulation changes fuel use while holding water volume fixed. An existing timer could match the ideal schedule. The model omits startup, idle fuel, varying pressure, flight energy and labor. It assumes constant power and fuel rates within each phase.

For paired-to-solo flow ratio `r`, one shared hour replaces `2r` solo hours. It saves `2r × solo fuel rate − paired fuel rate` liters. Each pump starts once, A first, with a minimum start gap. Both jobs must meet their deadlines in the sequential reference. The planner limits overlap by clearance, volume, deadlines and a 0.25 L minimum gain. Only `result.plan` is selected. The maximum-overlap comparison can miss deadlines.

- [Kubota SQ-3250](https://generator.kubota.com/products/60hz/sq_3250.html) supplies the 20 kW reference and 2.8 and 3.9 L/h fuel rates at 25% and 50% load.
- [EIA carbon coefficients](https://www.eia.gov/environment/emissions/CO2_vol_mass.php) supply the factor of 10.19 kg direct CO₂ per U.S. gallon of diesel used in the Python reports.
- [University of Minnesota Extension](https://extension.umn.edu/natural-resources/conservation/agricultural-soil-and-water/irrigation/evapotranspiration-based-irrigation-scheduling-or-water-balance-method) describes soil water accounting.

## Reproduce the software results

Python 3.9+ is required for rebuilding and the command line. The delivered version was checked with Python 3.12, NumPy 2.3.5, Matplotlib 3.10.8 and Node.js 24. Node enables the five JavaScript comparison tests. The prebuilt HTML runs without those tools.

```sh
python -m pip install -r requirements.txt
python fieldpair.py --out runs/full
python fieldpair.py --pair-flow 8 --out runs/reduced
python fieldpair.py --pair-flow 6.5 --out runs/low
python fieldpair.py --uniform-hot --out runs/uniform
python fieldpair.py --readings examples/mixed_hot.csv --air-temp 32 --out runs/mixed
python build_demo.py
python -m unittest -v
python data/check_data.py -v
```

Use a fresh output folder for every run. Look at `report.json` first, including the hold reason and validity flag. Valid maps also have `zone_flags.csv` and `raw_stress.png`. The legacy command `python water_map.py` produces a preview only.

For custom grids, specify `--readings`, `--air-temp` and `--cell-m`. The Python command defaults to 20 m cells. Missing orders produce REVIEW. The [sample settings](examples/settings.json) contain synthetic approvals. Use them only to reproduce the fixture.

```sh
python fieldpair.py --readings examples/canopy.csv --air-temp 32 --cell-m 20 --settings examples/settings.json --out runs/replay
```

Only model a site with independent water orders for two different flagged zones. IDs are one-based. Times are elapsed hours, volumes are cubic meters. Priority, score and deadline determine job order. A must be clear at time zero. Paired flow is per line. Paired power and fuel rates are totals. Keep `overlap_verified` false without independent checks of pressure, supply, motor starting and electrical capacity.

### Source and checks

- [fieldpair.py](fieldpair.py) contains the scheduler and whole-field checks. [water_map.py](water_map.py) produces the relative scores and plots.
- [web/](web/) contains readable HTML, CSS, JavaScript and compressed assets. Edit these sources and run [build_demo.py](build_demo.py) to regenerate the single-file app. It embeds 51 paired flow settings × 9 clearance times × 2 equipment conditions.
- The 31 software tests check all 918 packaged schedules, a 1,275-case reference search, 256 seeded variations, exact thresholds, invalid data, partial zones, consent and CLI behavior. Two more tests check the [USDA extracts](data/README.md). These are software and data consistency checks.
- To refresh CAD assets after editing geometry, install OpenSCAD and Blender as described in the hardware notes. Run `python hardware/render_cad.py --refresh-viewer`. Convert the resulting thermal PNG and four pod PNGs to lossless-alpha WebP with the matching basenames under `web/assets/`. Rebuild the HTML. The drawings and paper are revision snapshots.
- The aerial landscape is an AI-generated illustration. All aircraft views come from the CAD model. The browser uses a local triangle renderer. Browsers without gzip stream decoding show a static pod image.

## Proposed field trial

Hale County leads the nine Texas High Plains counties compared in [the data notes](data/README.md) on both irrigated acres and total cotton acres. Those groups can overlap. The Census profiles do not establish irrigated cotton acreage. There is no field partner or measured benefit yet.

Have a grower compare equal-time scouting with and without the map on randomized, comparable blocks. Ask an independent observer to check flagged and randomly sampled unflagged rows. Record confirmed problems per scout-hour, missed problems, false alarms and repair follow-up. Separately measure delivered water, diesel use and yield. Bench-test the pod mount and sensor calibration before field trials.

## Put it on GitHub

1. Create an empty repository called `furrowwing`. Extract the release ZIP first. Upload the contents so `index.html`, `README.md` and `LICENSE` are at the root, keeping the subfolders intact.
2. Commit to `main`. For the web app alone, the root HTML file is sufficient. For the complete research record, include the remaining files.
3. In **Settings → Pages**, choose **Deploy from a branch**, select **main** and **/(root)** and save. See [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Confirm the intended visibility before uploading private field records.

## Credits

Farm Water Mapper © 2026 Chinni Vyas. FieldPair and FurrowWing additions © 2026 Yatharth Vyas. See the [MIT license](LICENSE). DM Sans is included under the [SIL Open Font License](web/assets/OFL.txt). USDA data and research sources are credited in the data notes and paper. No agency or manufacturer endorsement is implied.

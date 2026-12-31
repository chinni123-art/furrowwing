# Where to test FurrowWing

**Proposed first trial — irrigated cotton in Hale County, Texas.** Ask a grower with a metered system and independent soil measurements to compare the first few locations a field scout would visit with and without the thermal map. Check a sample of unflagged locations too. Record confirmed problems, missed problems, time spent and water applied. These data describe where to recruit a trial. They cannot establish whether the prototype works or how much water it might save.

## Why Hale County

The Texas Alliance for Water Conservation (TAWC) documented declining well capacity, variable water availability and on-farm sensor demonstrations in the High Plains over the Ogallala Aquifer. We used the nine project counties in **Task 1**, rather than all of Texas, to define a comparison group with a history of irrigation trials. Among those nine, Hale led on two separate 2022 measures.

| County | Irrigated acres, all land uses | Cotton acres, all water regimes |
| --- | ---: | ---: |
| Hale | 125,825 | 95,850 |
| Castro | 121,782 | 24,231 |
| Lubbock | 62,819 | 46,995 |
| Floyd | 61,317 | 70,663 |
| Moore | 50,415 | 17,872 |
| Crosby | 48,858 | 74,540 |
| Swisher | 42,612 | 30,716 |
| Dawson | 35,436 | 43,466 |
| Martin | 20,914 | 16,362 |

The two columns can overlap. **The number of irrigated cotton acres is unknown from these profiles.** Confirm the crop, irrigation method, equipment access and willingness to participate before choosing a field. This comparison implies no affiliation with the listed agencies, TAWC or local producers.

- [texas_high_plains_2022.csv](texas_high_plains_2022.csv) contains the five-digit county identifier, county name, number of farms of all kinds, land in farms, irrigated acres, all cotton acres and the original USDA profile URL for every row.
- USDA NASS, [2022 Census of Agriculture, Texas county profiles](https://www.nass.usda.gov/publications/agcensus/2022/online-resources/county-profiles/texas). For each profile see page 1 for farm count, acreage in farms and irrigated acres, then page 2 for cotton under the top crops by area. The [Hale profile](https://www.nass.usda.gov/sites/default/files/publications/agcensus/2022/Online_Resources/County_Profiles/Texas/cp48189.pdf) lists 575,527 acres in farms, 22% irrigated after rounding. Its 779 farms include non-irrigators.
- K. Jagadish et al., [TAWC final report to the Texas Water Development Board, contract 2213582650](https://www.twdb.texas.gov/publications/reports/contracted_reports/doc/2213582650.pdf#page=5), Task 1, printed pages 2–3, figures 1–2. County list and regional context only.

A regional precedent informs the proposed trial. In a 2022 cotton experiment in Lubbock, Texas, Risal and colleagues used an RGB drone to map canopy cover. Separate ground instruments tracked canopy temperature and soil moisture. Keeping these channels separate would let a pilot test whether the aircraft adds value beyond existing probes and routine scouting. See [Risal et al. (2024), Water 16, 1300, §§2.1–2.2](https://doi.org/10.3390/w16091300).

## National and state comparison

The [USDA NASS 2023 Irrigation and Water Management Survey](https://data.nass.usda.gov/publications/agcensus/2022/online-resources/farm-and-ranch-irrigation-survey) provides estimates for 2023. Its scope and year differ from those of the county census. Keep the datasets separate. Both state files use one national row (`US`) followed by the 50 states with two-letter codes. Exclude the national row when ranking or summing states. Institutional, research and experimental farms are excluded.

**Area and water.** [irrigation_2023.csv](irrigation_2023.csv) uses 2023 state and U.S. rows from [Table 7](https://data.nass.usda.gov/sites/default/files/publications/agcensus/2022/Online_Resources/Farm_and_Ranch_Irrigation_Survey/fris_1_007_007.pdf), printed page 18, first four numeric columns covering all water sources and total area. Footnotes 1 and 2 appear on page 21.

| Field | Meaning |
| --- | --- |
| `farms` | Farms that irrigated in 2023 |
| `irrigated_acres` | Total irrigated acres including areas under protection converted to acres and rounded per operation |
| `water_acre_ft` | Water applied in acre-feet. One acre-foot covers one acre to a depth of one foot |
| `avg_acre_ft_per_acre` | Published acre-feet applied per irrigated acre, rounded to one decimal |

Use the published U.S. totals of 212,714 farms, 53,135,170 acres and 81,005,833 acre-feet. The state water sum is five acre-feet lower, consistent with the rounding note. California, Nebraska, Arkansas, Texas and Idaho rank first through fifth by irrigated area. Together they account for 26,622,451 acres (50.1% of U.S. area) and 44,605,033 acre-feet (55.1% of U.S. volume). The state comparison includes covered cultivation and diverse crops. Neither application depth nor total water use measures avoidable waste.

**Irrigation timing.** [irrigation_methods_2023.csv](irrigation_methods_2023.csv) uses selected 2023 columns from [Table 25](https://data.nass.usda.gov/sites/default/files/publications/agcensus/2022/Online_Resources/Farm_and_Ranch_Irrigation_Survey/fris_1_025_025.pdf), printed page 94. The denominator `any_method` counts farms reporting any method. Five selected farm counts cover observation of crop condition, soil feel, soil moisture devices, plant moisture devices and daily evapotranspiration reports. Operations could select multiple methods. Each percentage uses the same geography's denominator. The original dash is encoded as zero following the [survey legend](https://data.nass.usda.gov/sites/default/files/publications/agcensus/2022/Online_Resources/Farm_and_Ranch_Irrigation_Survey/intro.pdf#page=3).

In Texas, 9,172 of 10,896 farms (84.2%) reported using crop condition and 1,133 (10.4%) reported soil moisture devices. The overlap is unknown. This supports making the map useful to a scout even without a networked probe. It does not measure drone adoption or demand.

## Checks

Run `python data/check_data.py -v` from the repository root with Python 3.9 or later. The two standard-library tests verify row coverage, geographic joins, national totals, area-weighted average depths to the published precision, state shares, the Texas method percentages and the county selection. They run offline. Recheck the linked source tables when updating the extracts.

The files contain selected numerical observations from USDA NASS, with thousands separators removed. They contain no farm-level records, flight observations or simulator outputs.

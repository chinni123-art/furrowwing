"""Verify FurrowWing's USDA extracts and reproduce geographic comparisons."""

import csv
from pathlib import Path
from unittest import TestCase

DATA = Path(__file__).resolve().parent


def read_csv(filename):
    with (DATA / filename).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class GeographyTests(TestCase):
    def test_survey_tables(self):
        us, *states = read_csv("irrigation_2023.csv")
        all_methods, *methods = read_csv("irrigation_methods_2023.csv")
        self.assertEqual(us["code"], "US")
        self.assertEqual(len(states), 50)
        self.assertEqual(len(methods), 50)
        self.assertEqual(len(set(r["code"] for r in states)), 50)
        self.assertEqual(len(set(r["state"] for r in states)), 50)
        for area, decisions in zip([us] + states, [all_methods] + methods):
            self.assertEqual(area["code"], decisions["code"])
            self.assertEqual(area["state"], decisions["state"])
            self.assertEqual(area["farms"], decisions["any_method"])
            average = int(area["water_acre_ft"]) / int(area["irrigated_acres"])
            self.assertEqual(round(average, 1), float(area["avg_acre_ft_per_acre"]))
            for metric, count in decisions.items():
                if metric not in ("code", "state"):
                    self.assertTrue(0 <= int(count) <= int(decisions["any_method"]))
        self.assertEqual(int(us["farms"]), 212714)
        self.assertEqual(int(us["irrigated_acres"]), 53135170)
        self.assertEqual(int(us["water_acre_ft"]), 81005833)
        for k in ("farms", "irrigated_acres", "water_acre_ft"):
            diff = int(us[k]) - sum(int(s[k]) for s in states)
            # Table 7, footnote 2. Published acre-feet differ from the sum by 5.
            self.assertEqual(diff, 5 if k == "water_acre_ft" else 0)
        for k in set(all_methods) - {"code", "state"}:
            self.assertEqual(int(all_methods[k]), sum(int(r[k]) for r in methods))
        largest = sorted(states, key=lambda r: -int(r["irrigated_acres"]))[:5]
        self.assertEqual([r["code"] for r in largest], ["CA", "NE", "AR", "TX", "ID"])
        for metric, percent in (("irrigated_acres", 50.1), ("water_acre_ft", 55.1)):
            share = sum(int(s[metric]) for s in largest) / int(us[metric])
            self.assertEqual(round(100 * share, 1), percent)
        texas = next(s for s in methods if s["code"] == "TX")
        for metric, percent in (("crop_condition", 84.2), ("soil_moisture_device", 10.4)):
            self.assertEqual(round(100 * int(texas[metric]) / int(texas["any_method"]), 1), percent)

    def test_candidate_counties(self):
        counties = read_csv("texas_high_plains_2022.csv")
        self.assertEqual(len(counties), 9)
        self.assertEqual(len(set(c["county_fips"] for c in counties)), 9)
        for county in counties:
            self.assertTrue(county["source_url"].endswith(f'cp{county["county_fips"]}.pdf'))
            self.assertTrue(0 < int(county["irrigated_acres"]) <= int(county["land_in_farms_acres"]))
        for metric, value in (("irrigated_acres", 125825), ("cotton_acres_all", 95850)):
            largest = max(counties, key=lambda r: int(r[metric]))
            self.assertEqual(largest["county"], "Hale")
            self.assertEqual(int(largest[metric]), value)


if __name__ == "__main__":
    from unittest import main

    main()

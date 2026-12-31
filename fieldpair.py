"""FurrowWing / FieldPair. Screen two irrigation jobs for efficient diesel generation.

A software model only. No equipment interface. Requires Python 3.9+.
Derived from FieldPair and Farm Water Mapper. Temperatures guide inspection only.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from water_map import simulate_field, water_stress, zone_report, save_map

MODEL = dict(
    single_flow_lps=10., paired_flow_lps=10., single_kw=5., paired_kw=10.,
    single_fuel_lph=2.8, paired_fuel_lph=3.9, min_gain_l=.25,
    overlap_verified=True, start_gap_min=1.
)
JOBS = [
    dict(row=2, col=2, volume_m3=144., due_h=4.5, approved=True, cleared_h=0.),
    dict(row=3, col=5, volume_m3=108., due_h=7., approved=True, cleared_h=1.)
]
CO2_PER_L = 10.19 / 3.785411784


def number(x, positive=True):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError("Expected a finite number")
    if x < 0 or (positive and x == 0):
        raise ValueError("Unexpected negative or zero value")
    return float(x)


def hot_field():
    """Stress test. All 24 simulated zones warrant inspection by construction."""
    return np.full((40, 60), 36., dtype=float)


def mixed_hot_field():
    """Second stress test. The original low-contrast check missed this hot background."""
    t = np.full((40, 60), 35., dtype=float)
    t[10:20, 10:20] = 36.5
    t[20:30, 40:50] = 36.5
    return t


def analyze(t, air=32., cell_m=20.):
    # Keep the original relative score. Guard against an entire field running hot.
    t = np.asarray(t, dtype=float)
    if t.ndim != 2 or min(t.shape) < 1 or not np.isfinite(t).all():
        raise ValueError("Provide a rectangular, finite canopy temperature grid")
    if not math.isfinite(air):
        raise ValueError("Provide a finite air temperature")
    number(cell_m)
    wet, mid, high = np.percentile(t, [5, 50, 95])
    dry = air + 5.
    meta = dict(wet_c=float(wet), dry_c=dry, median_c=float(mid),
                spread_c=float(high - wet), air_c=air, cell_m=cell_m)
    if dry <= wet:
        return [], None, {**meta, "hold": "No valid wet/dry reference. Inspect the field."}
    stress = water_stress(t, air)
    zones = zone_report(stress, 10, cell_m)
    hold = ""
    if mid >= air + 2:
        hold = "Widespread canopy heat. Verify water status independently before planning."
    return zones, stress, {**meta, "hold": hold}


def plan(zones, meta, requests, profile):
    """One generator, two equal pump circuits. Each can start once, A first.

    B can be started only after its clearance. A-first sequential operation must
    be feasible as a reference. Pairing never creates a water order.
    """
    def stop(reason):
        return dict(status="REVIEW", reason=reason)
    if meta.get('hold'):
        return stop(meta['hold'])
    if not isinstance(requests, (list, tuple)) or any(not isinstance(j, dict) for j in requests):
        raise ValueError("Jobs must be a list of water orders")
    if not requests:
        return stop("No independently approved water orders.")
    if len(requests) != 2:
        return stop("This demonstration only screens two distinct approved jobs.")
    if any(j.get('approved') is not True for j in requests):
        return stop("An approval is missing. Do not infer a dose from the map.")
    if not isinstance(profile, dict) or set(MODEL) != set(profile):
        raise ValueError("All and only the documented site profile keys are required")
    for key in MODEL:
        if key == "overlap_verified":
            if type(profile[key]) is not bool:
                raise ValueError("overlap_verified must be true or false")
        else:
            number(profile[key], key != 'min_gain_l')
    by_id = {(z['zone_row'], z['zone_col']): z for z in zones}
    jobs = []
    for j in requests:
        if type(j.get("row")) is not int or type(j.get('col')) is not int:
            raise ValueError("Row and column must be integer IDs")
        z = by_id.get((j['row'], j['col']))
        if not z or z['status'] == 'BELOW FLAG':
            return stop("The approved zone is absent or not flagged by this map. Check the field.")
        for k in ['volume_m3', 'due_h', 'cleared_h']:
            number(j[k], k != 'cleared_h')
        jobs.append({**j, 'stress': z['stress'], 'alert': z['status']})
    if (jobs[0]['row'], jobs[0]['col']) == (jobs[1]['row'], jobs[1]['col']):
        return stop("The two jobs must serve different zones.")
    jobs.sort(key=lambda j: (j['alert'] != 'INSPECT FIRST', -j['stress'], j['due_h']))
    A, B = jobs
    if A['cleared_h'] != 0:
        return stop("Set time zero at the first confirmed job. A must be cleared then.")
    q = profile['single_flow_lps']
    r = profile['paired_flow_lps'] / q
    if r <= 0:
        raise ValueError("Paired flow ratio must be positive")
    if r > 1:
        return stop("This version covers paired flow up to the solo flow only.")
    a, b = (job["volume_m3"] / (3.6 * q) for job in jobs)
    if not all(math.isfinite(value) and value > 0 for value in (a, b)):
        raise ValueError("Invalid solo pump duration")
    check = max(B['cleared_h'], profile['start_gap_min'] / 60)
    # Absorb floating point noise on exactly feasible decimal deadlines.
    eps = 1.e-9
    if check > a + eps or A['due_h'] + eps < a or B['due_h'] + eps < a + b:
        return stop("No continuous A-first sequential reference within these limits. Review timing.")
    f, g = profile['single_fuel_lph'], profile['paired_fuel_lph']
    p1, p2 = profile['single_kw'], profile['paired_kw']
    rate = 2 * r * f - g
    # x is the duration of simultaneous operation in hours. The solo tails
    # are a-r*x and b-r*x. For r<1, slowing A consumes its available slack.
    cap = min((a - check) / r, b / r)
    if r < 1:
        cap = min(cap, (A['due_h'] - a) / (1 - r))
    if r < .5:
        cap = min(cap, (B['due_h'] - a - b) / (1 - 2 * r))
    cap = max(0., cap)
    potential = cap * rate
    reason = "Overlap selected. Meter actual delivered volume in both zones."
    x = cap
    if not profile['overlap_verified']:
        x = 0.
        reason = "Paired pressure, supply or electrical capacity unverified. Simulation keeps the jobs separate."
    elif cap < 1e-10:
        x = 0.
        reason = "The approval time or crop deadline prevents overlap."
    elif potential <= profile['min_gain_l'] + 1.e-9:
        x = 0.
        reason = "Estimated savings do not exceed the fuel margin."
    def schedule(overlap):
        soloA = max(0., a - r * overlap)
        soloB = max(0., b - r * overlap)
        endA = soloA + overlap
        endB = endA + soloB
        fuel = f * (soloA + soloB) + g * overlap
        kwh = p1 * (soloA + soloB) + p2 * overlap
        valid = (endA <= A['due_h'] + 1e-8 and endB <= B['due_h'] + 1e-8 and
               soloA >= check - 1.e-8 and profile['overlap_verified'] is True) if overlap > 0 else True
        return dict(a_only_h=soloA, overlap_h=overlap, b_only_h=soloB,
                    a_finish_h=endA, b_finish_h=endB, loaded_fuel_l=fuel,
                    ac_kwh=kwh, kwh_per_l=kwh / fuel,
                    passed_windows_and_equipment=valid,
                    a_delivered_m3=(soloA + r * overlap) * q * 3.6,
                    b_delivered_m3=(soloB + r * overlap) * q * 3.6)
    reference = schedule(0.)
    selected = schedule(x)
    if not selected["passed_windows_and_equipment"]:
        return stop("Selected plan failed the final timing or equipment check.")
    # Counterfactual for an aggressive timer: prioritize overlap over deadlines.
    blind = schedule(min(a, b) / r)
    saved = reference['loaded_fuel_l'] - selected['loaded_fuel_l']
    return dict(status="OVERLAP" if x > 0 else "SEQUENTIAL", reason=reason,
                a= A, b=B, base=reference, plan=selected,
                maximum_overlap_comparison=blind,
                flow_break_even_lps=q * g / (2 * f), gain_per_overlap_h_l=rate,
                saved_l=saved, saved_percent=100 * saved / reference['loaded_fuel_l'],
                avoided_direct_co2_kg=saved * CO2_PER_L)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--readings', type=Path, help="Canopy-only numeric CSV. Requires --air-temp.")
    group.add_argument('--uniform-hot', action="store_true", help="Replay the documented failure")
    parser.add_argument('--air-temp', type=float)
    parser.add_argument('--cell-m', type=float, default=20.)
    parser.add_argument('--settings', type=Path, help="JSON with 'jobs' and 'profile'.")
    parser.add_argument('--pair-flow', type=float, help="Override the paired flow per line in L/s")
    parser.add_argument('--out', type=Path, default=Path('fieldpair_output'))
    args = parser.parse_args()
    if args.readings and args.air_temp is None:
        parser.error("Custom grids require --air-temp")
    if args.uniform_hot and args.air_temp not in (32., None):
        parser.error("Use 32 C in the documented failure")
    air = 32. if args.air_temp is None else args.air_temp
    try:
        if args.readings:
            field = np.loadtxt(args.readings, delimiter=',', comments=None, ndmin=2, encoding='utf-8-sig')
        elif args.uniform_hot:
            field = hot_field()
        else:
            field = simulate_field(air_temp=air)
        zones, stress, meta = analyze(field, air, args.cell_m)
        if args.settings:
            obj = json.loads(args.settings.read_text(encoding='utf-8'))
            requests, profile = obj['jobs'], obj['profile']
        else:
            requests, profile = ([] if args.readings else JOBS), MODEL.copy()
        if args.pair_flow is not None:
            profile["paired_flow_lps"] = number(args.pair_flow)
        result = plan(zones, meta, requests, profile)
        output = {"input_source": "csv" if args.readings else "simulation",
                "valid_map": stress is not None, "map": meta, "profile": profile,
                "jobs": requests, "result": result}
        report_json = json.dumps(output, indent=2, allow_nan=False)
        folder = args.out
        folder.mkdir(parents=True, exist_ok=True)
        # Never mix current results with an older run in the same directory.
        if any((folder / name).exists() for name in ('zone_flags.csv', 'raw_stress.png', 'report.json')):
            raise ValueError("An earlier report exists here. Choose a fresh --out directory.")
        if zones:
            with (folder / 'zone_flags.csv').open('w', encoding='utf-8', newline='') as csvfile:
                report = csv.DictWriter(csvfile, fieldnames=['zone_row', 'zone_col', 'stress', 'status', 'area_m2', 'map_hold'])
                report.writeheader()
                for zone in zones:
                    report.writerow({**zone, "map_hold": bool(meta["hold"])})
            save_map(stress, folder / 'raw_stress.png', "Raw map | " + ('REVIEW REQUIRED' if meta['hold'] else 'check field before use'))
        else:
            print("No new map or flags produced. Check the wet and dry references.")
        (folder / 'report.json').write_text(report_json, encoding='utf-8')
        print(result['status'], result['reason'])
        if "saved_l" in result:
            print("Solo / paired / solo hours: " + " / ".join(f"{result['plan'][key]:.3f}" for key in ('a_only_h', 'overlap_h', 'b_only_h')))
            print(f"Estimated loaded fuel saved: {result['saved_l']:.3f} L, {result['saved_percent']:.2f}%")
        print("Research only. No equipment is controlled. Outputs:", folder)
    except (ValueError, TypeError, KeyError, OSError, IndexError, AttributeError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

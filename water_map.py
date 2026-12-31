"""FurrowWing / Farm Water Mapper.

Screen a calibrated canopy-only grid for relative heat. Run fieldpair.py
for whole-field checks and reporting. No water orders are inferred.

    python water_map.py                               # simulated field
    python water_map.py readings.csv --air-temp 32    # your own readings
"""

import argparse
import csv

import matplotlib

matplotlib.use("Agg")  # save images without needing a screen
import matplotlib.pyplot as plt
import numpy as np


def simulate_field(rows=40, cols=60, air_temp=32.0, seed=1):
    """Make fake leaf temperatures (deg C) with two warm patches."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:rows, 0:cols]
    temps = air_temp - 4 + rng.normal(0, 0.4, (rows, cols))
    for center_y, center_x, heat in [(15, 15, 7.0), (25, 45, 5.0)]:
        distance_sq = (y - center_y) ** 2 + (x - center_x) ** 2
        temps += heat * np.exp(-distance_sq / (2 * 5**2))
    return temps


def water_stress(temps, air_temp):
    """Relative heat between provisional references. This is not a moisture reading."""
    wet = np.percentile(temps, 5)  # coolest leaves stand in for watered crop
    dry = air_temp + 5  # rough temperature of a leaf that has stopped cooling
    if dry <= wet:
        raise ValueError("The lower reference is at or above the dry reference.")
    return np.clip((temps - wet) / (dry - wet), 0, 1)


def zone_report(stress, zone_size, cell_m):
    """Flag mean pixel scores before rounding. Partial blocks keep their true area."""
    zones = []
    for row in range(0, stress.shape[0], zone_size):
        for col in range(0, stress.shape[1], zone_size):
            block = stress[row : row + zone_size, col : col + zone_size]
            score = float(block.mean())
            # Stabilize exact threshold values across NumPy and browser sums.
            if score >= 0.5 - 1e-12:
                status = "INSPECT FIRST"
            elif score >= 0.3 - 1e-12:
                status = "INSPECT"
            else:
                status = "BELOW FLAG"
            area_m2 = block.size * cell_m**2
            zones.append(
                {
                    "zone_row": row // zone_size + 1,
                    "zone_col": col // zone_size + 1,
                    "stress": round(score, 2),
                    "status": status,
                    "area_m2": area_m2,
                }
            )
    return zones


def save_map(stress, path, title):
    plt.figure(figsize=(8, 5))
    plt.imshow(stress, cmap="RdYlBu_r", vmin=0, vmax=1)
    plt.colorbar(label="Relative canopy heat score (0–1)", shrink=0.8)
    plt.title(title)
    plt.xlabel("Field position (cells)")
    plt.ylabel("Field position (cells)")
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()


def main():
    """Legacy plotting command. Reuse the same safety checks as the scheduler."""
    from fieldpair import analyze
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file", nargs="?")
    parser.add_argument("--air-temp", type=float)
    parser.add_argument("--cell-m", type=float, default=20.)
    args = parser.parse_args()
    if args.csv_file and args.air_temp is None:
        parser.error("--air-temp is required with your own readings")
    air = args.air_temp if args.air_temp is not None else 32.
    try:
        t = (np.loadtxt(args.csv_file, delimiter=",", comments=None, ndmin=2, encoding="utf-8-sig")
             if args.csv_file else simulate_field(air_temp=air))
        zones, scores, meta = analyze(t, air, args.cell_m)
        if not zones:
            parser.error(meta["hold"])
        title = "Canopy heat | " + ("REVIEW FIELD" if meta["hold"] else "inspection only")
        save_map(scores, "water_map.png", title)
        with open("zones.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[*zones[0], "map_hold"])
            writer.writeheader()
            writer.writerows(dict(z, map_hold=bool(meta["hold"])) for z in zones)
        print(meta["hold"] or "Relative heat only. Check soil and crop before acting.")
        print("Saved water_map.png and zones.csv")
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

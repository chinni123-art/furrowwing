# FurrowWing FW-01

**A field-scouting quadcopter with one interchangeable belly pod.** This design study explores where a sensor would sit, what the pilot could inspect, and how much clearance the package would have when parked.

[View the dimensioned concept sheet](FW-01_concept.pdf) · [Download the thermal assembly](FW-01.glb) · [Edit the model in OpenSCAD](FW-01.scad)

![Three-quarter CAD rendering of the FW-01 with a radiometric camera underneath the nose](renders/thermal.png)

## Choose the field question first

These are proposed payloads. The illustrations show packaging and lens positions. The model has no electronics, sensor drivers, flight controller or irrigation equipment.

| Pod in the CAD file | What a grower would investigate | What to verify on the ground |
| --- | --- | --- |
| [`thermal`](renders/thermal-pod.png) | A canopy patch looks warmer than comparable plants. Reduced evaporative cooling is one possible cause. | Check root-zone moisture, canopy cover, wind and line flow before changing water orders. |
| [`rgb`](renders/rgb-pod.png) | A row has gaps, a line appears damaged or a section of field is ponding. | Inspect the area in person. Visible images cannot establish root-zone moisture. |
| [`multispectral`](renders/multispectral-pod.png) | Canopy reflectance varies across the field or between dates. | Compare calibrated bands under comparable light. Scout for causes such as crop stage, pests, nutrition and irrigation. |
| [`relay`](renders/relay-pod.png) | An installed moisture probe has readings to retrieve. | Verify probe depth, calibration, location, timestamp and radio compatibility. Soil measurements come from the ground probe. |

The model holds **one** pod at a time. Comparing observations across separate flights would require timestamps, spatial alignment and checks for changing weather. The aircraft has no sprayer or tank. The proposed workflow sends a person to check the field before any decision about watering.

## Inspect or modify

1. Open [FW-01.scad](FW-01.scad) in OpenSCAD. Press **F5** to preview the colored model.
2. Set `pod` to `"thermal"`, `"rgb"`, `"multispectral"` or `"relay"`. Use `part = "frame"` or `part = "pod"` to isolate the mount or sensor. The default `"assembly"` shows both.
3. Set `explode = 55` to see the interface. This offsets the pod downward for illustration. The proposed insertion path runs horizontally from the nose toward the rear.
4. Press **F6** for full geometry. The included [GLB](FW-01.glb) is a colored, static thermal configuration. A glTF viewer should apply its node transforms and display dimensions in meters.

To rebuild the GLB and all eight transparent PNG illustrations, run the following from the repository root. The optional rendering workflow uses Python 3.9+, OpenSCAD 2021.01 and Blender 4.3 with Cycles and glTF export. The two executables must be on the system path. The app itself does not require these programs.

```sh
python hardware/render_cad.py
```

The script exports 36 temporary material groups, imports them at millimeter-to-meter scale, and replaces the GLB and PNGs in this folder. The GLB uses standard uncompressed geometry. Blender may report that the optional Draco compressor is unavailable. This export does not use it.

The PDF is a snapshot of revision A. Update its dimensions and regenerate any website assets separately if the geometry changes. The material list in [render_cad.py](render_cad.py) must also change if a pod gains or loses a material.

## Geometry of revision A

All values below come from the illustrated model. Coordinates and dimensions are in **millimeters**. The nose points along negative Y and Z points up. With the nose at the bottom of the plan drawing, positive X points right.

| Feature | Nominal geometry |
| --- | --- |
| Motor centers | X = ±208 and Y = ±188. The center spacings are 416 across, 376 fore to aft and 560.7 diagonally. |
| Rotor envelopes | Four rotor discs, each 280 mm in diameter. Nominal swept footprint is 696 × 656. The smallest gap between adjacent discs is 96. |
| Parked geometry | Height 200.4 above a level skid plane. Skid centerlines are 188 apart. The blades in their illustrated positions occupy a smaller footprint than the swept discs. |
| Receiver datum | Sliding flange centered at (0, −54, −36). Receiver floor and asymmetric guide lips capture a 53 × 52 × 5 flange. |
| Orientation key | The neck is 37 mm wide and offset 1.5 mm along positive X. The guide opening spans X = −18 to +21. This leaves 1 mm on each side in the intended orientation. |
| Retention | Fixed rear stop and orange latch envelope. The latch, power connection, data interface and secondary restraint still need mechanical and electrical design. |

### Pod envelopes

Each envelope includes the sliding shoe. Clearance is measured from the lowest mesh vertex to the skid plane at Z = −135.5 with the illustrated tilt and `explode = 0`. Dimensions are rounded to one decimal place.

| Pod | Width | Length | Height | Static clearance |
| --- | ---: | ---: | ---: | ---: |
| Thermal | 94.1 | 68.8 | 86.9 | 15.1 |
| RGB | 94.1 | 68.2 | 80.0 | 22.0 |
| Multispectral | 79.0 | 73.3 | 83.7 | 18.3 |
| Probe relay | 118.2 | 56.5 | 79.3 | 22.7 |

The thermal pod has only **15.1 mm of nominal clearance**. Ground irregularities, skid deflection or extra gimbal travel could use that gap. A physical prototype should start with a nonflying fit check on a bench. Verify shoe insertion, positive retention, contact clearance, unobstructed camera views and full tilt travel with representative sensor masses.

## Validation boundary

The OpenSCAD source uses overlapping solid envelopes. Motor housings, battery, blades and optics are visual stand-ins. The thermal assembly was rendered through OpenSCAD's geometry engine, and the four pod envelopes were measured from exported geometry. The GLB contains 15 mesh groups and 41,556 triangles in revision A.

These checks establish file integrity and static layout. Fabrication would require engineered components, fasteners, tolerances, wiring, material selection and structural analysis. Mass balance, thrust, endurance, vibration isolation, weather sealing, radio range, crop-sensing accuracy and flight safety remain unverified. Do not use this geometry as a flight-ready parts set or as a propeller design.

# Table cleanup sign

![Single-color tabletop sign with raised hollow lettering in a matching stand](preview.png)

The lowercase letters have 1 mm thick outlines that rise 1.2 mm above the plaque. Light catches the rims and casts shadows into the open channels, so the words read in a single filament color. The sign slides into a separate rounded stand and leans back 9°.

## Print on a QIDI Q1 Pro

| File | Size in millimeters | Bed orientation |
| --- | --- | --- |
| [Sign](sign.stl) | 186 × 85 × 4.4, including the tongue | Flat back down, letters facing up |
| [Stand](stand.stl) | 128 × 52 × 17 | Flat base down, slot facing up |

In QIDIStudio, select the QIDI Q1 Pro with a 0.4 mm nozzle and the `0.20mm Standard @Q1 Pro` process. Import both STLs at 100% in millimeters. Place the stand behind the flat plaque on the same build plate, leaving a gap between the parts. Keep the supplied orientations, assign the loaded filament to both parts and leave supports off. One spool prints the whole assembly.

## Assemble

Insert the tongue into the slot until the two shoulders of the plaque sit on the stand. The letters face the taller front edge of the base. The assembled sign is about 186 mm wide, 52 mm deep and 89 mm tall.

The 94 × 3.2 mm tongue sits in a 94.6 × 3.76 mm slot with a flared entry. The intended clearance is 0.28 mm on each face and 0.30 mm at each end. Fit has been checked digitally. Actual clearance depends on printer calibration.

## Edit the design

Open [sign.scad](sign.scad) in OpenSCAD with the bundled `type` folder alongside it. Render with F6 and export as STL. The two text lines, plaque dimensions and wall width are parameters at the top of the file.

The stand dimensions and clearances are in [build_stand.py](build_stand.py). Run `python build_stand.py` to regenerate its binary STL. If you change the tongue dimensions, update the matching parameters in both sources.

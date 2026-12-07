# Table cleanup sign

![Assembled cream sign with dark teal outline lettering and stand](preview.png)

The lowercase letters have 1 mm raised walls around open channels. The plaque forms the floor of each channel. The sign slides into a separate rounded stand and leans back 9°.

## Print

| File | Size in millimeters | Bed orientation |
| --- | --- | --- |
| [Sign](sign.stl) | 186 × 85 × 4.4, including the tongue | Flat back down, letters facing up |
| [Stand](stand.stl) | 128 × 52 × 17 | Flat base down, slot facing up |

Import each STL in millimeters at 100% scale. Both files are already in print orientation. A 0.4 mm nozzle and 0.20 mm layers work for both parts with supports off.

For the colors shown, start the plaque in cream. In the slicer preview, set a filament change on the first layer that prints only the lettering, frame and sparkles. The solid face ends at 3.20 mm. With uniform 0.20 mm layers including the first layer, the first accent layer finishes at 3.40 mm. Print the stand in the accent color.

## Assemble

Insert the tongue into the slot until the two shoulders of the plaque sit on the stand. The letters face the taller front edge of the base. The assembled sign is about 186 mm wide, 52 mm deep and 89 mm tall.

The 94 × 3.2 mm tongue sits in a 94.6 × 3.76 mm slot with a flared entry. The intended clearance is 0.28 mm on each face and 0.30 mm at each end. Fit has been checked digitally. Actual clearance depends on printer calibration.

## Edit the design

Open [sign.scad](sign.scad) in OpenSCAD with the bundled `type` folder alongside it. Render with F6 and export as STL. The two text lines, plaque dimensions and wall width are parameters at the top of the file.

The stand dimensions and clearances are in [build_stand.py](build_stand.py). Run `python build_stand.py` to regenerate its binary STL. If you change the tongue dimensions, update the matching parameters in both sources.

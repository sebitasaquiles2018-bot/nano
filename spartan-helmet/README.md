# Spartan helmet · 54 cm

[Rotate the model](inspect.html) · [View all sides](preview-views.png) · [See the separate crest](preview-crest.png) · [Open the CAD assembly](Spartan-54.step)

This single-color costume helmet has a hollow crown, open ear arches and a removable swept crest. A raised Greek key band hides the join between the crown and the face. The assembled helmet stands approximately **330 mm tall** with the crest, or **243 mm** without it.

**Costume use only.** The shell provides no rated impact protection. Check vision, breathing, comfort and quick removal with the wearer. Keep small loose parts away from children. Remove the crest if it shifts, catches on anything or makes the helmet unstable.

![Three views of the actual CAD model](preview-views.png)

## Print the fit tests first

Open one numbered project at a time in **QIDIStudio**. The [Q1-Pro folder](Q1-Pro/) contains unsliced 3MF projects for a Q1 Pro with a 0.4 mm nozzle. Keep the supplied orientation and 100% scale. Select the actual filament, slice locally and inspect the first layer, supports and openings before printing. The STL alternatives are in [print](print/) and [crest](crest/). Use one format per plate.

1. **[00 · Fit ring](Q1-Pro/00-fit-ring.3mf)** — The little tab points toward the nose. Smooth the rim, then try it just above the eyebrows and ears. The inside oval measures **168 × 209 mm**. This allows about 8–9 mm on each side of an assumed 150 × 192 mm head oval. The 54 cm circumference alone cannot establish head shape. The ring should pass comfortably over the head with space for the intended pads. Stop if it binds. The ring checks the brow only.
2. **[01 · Crest fit](Q1-Pro/01-crest-fit-test.3mf)** — The plate has a socket block and two half pegs. Clean off any first-layer flare. Hold or glue the flat backs of the two halves together, then test the round peg in the socket. It should seat without forcing. The 9 mm peg has 0.28 mm radial clearance and 0.65 mm end clearance. If loose, try a thin removable tape shim. If tight, lightly sand the peg and retest.

## Print the parts

The supplied projects start with 0.20 mm layers, three walls, 12% gyroid infill and one Generic PLA filament. Bronze in the render illustrates a single filament color. The ornament is modeled into the surface.

| Plate | Part | Footprint and height in mm | Print setup |
|---|---|---|---|
| [02](Q1-Pro/02-crown.3mf) | Crown | 206 × 206 × 107 | Brow down, 4 mm brim, automatic tree supports. Inspect the inside of the dome. |
| [03](Q1-Pro/03-face.3mf) | Face and nape | 212 × 212 × 136 | Inverted with brow down, 4 mm brim, automatic tree supports. Check the lower eye rims and nose. |
| [04](Q1-Pro/04-right.3mf) and [05](Q1-Pro/05-left.3mf) | Crest halves | 160 × 217 × 13 each | Print each plate once, flat glue surface down. Supports off. |
| [06](Q1-Pro/06-four-keys.3mf) | Four alignment pins | 15 × 15 × 8 as a set | Upright, 3 mm brim. Trim the brim before testing the fit. |

The [one-piece crest STL](crest/crest-whole.stl) and [crest STEP](crest/crest.step) are standalone models. For printing on the Q1 Pro, use the two numbered halves. This avoids balancing the full crest on its curved tail and supporting its arch.

## Assemble and fit

1. Remove supports and brims. Smooth every edge near the eyes, nose, ears, cheeks and neck. Remove rough spots inside the shell and clean all holes.
2. Dry-fit the four 3 × 8 mm pins in the brow holes. The matching holes are 3.48 mm in diameter and 4.6 mm deep on each side. Check that both flat rims close evenly. Join the rims and pins with an adhesive compatible with the chosen plastic. Hold in alignment and let the adhesive cure fully according to its label.
3. Fit the shell without the crest first. Add removable soft pads at the forehead, back, sides and top as needed. Adjust the top pad until the eyes line up with the openings. Their centers are about 32 mm below the brow seam, with about 34 mm vertical clearance 30 mm either side of the centerline. Check that the rigid nose section clears the wearer.
4. Bond the two crest halves together along their flat backs, aligning the half pegs before the glue sets. Keep adhesive out of the crown sockets. Once cured, point the long curved tail toward the back and lower both pegs straight into the crown. Lift from the base to remove. This is a slip fit with no locking catch.

## CAD and verification

[Spartan-54.step](Spartan-54.step) contains the crown, face, both crest halves and four alignment pins as separate solids. The nominal shell wall is 3.2 mm. The two crest sockets are 42 mm apart, center to center. The editable sources are [helmet.py](helmet.py) and [crest.py](crest.py).

The STEP files were reopened and checked for valid solids. The CAD checks found no solid overlap at the joints. All STL components passed closed-volume checks. QIDIStudio imported the seven projects at the intended millimeter scale without reporting mesh repairs. The plate footprints and sampled cross sections were checked. The local command-line slicer crashed during a G-code export test. No G-code, physical print or wearer fit has been verified.

### Rebuild

Use Python 3.13 with CadQuery 2.8.0. Edit `WIDTH` and `DEPTH` in `helmet.py` to adjust the clear brow diameters within the documented limits. Test the ring before rebuilding the full set. The supplied 3MF projects are for the original dimensions. Import the new STLs in their place after resizing.

```sh
python -m pip install cadquery==2.8.0 trimesh
python helmet.py --gauge-only
python helmet.py
python viewer.py
```

The full build creates assembly-position meshes under `work/assembled` for the offline viewer and optional Blender renders. Run `python render.py` in an environment with Blender's `bpy` module to regenerate the images.

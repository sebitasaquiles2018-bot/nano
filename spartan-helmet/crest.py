"""Removable swept crest, in millimetres. The YZ plane is the flat glue joint."""
from math import cos, sin

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.Geom import Geom_BezierSurface
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.gp import gp_Pnt


def _patch(rows):
    """One exact tensor-product surface, with common poles at adjacent seams."""
    poles = TColgp_Array2OfPnt(1, len(rows), 1, len(rows[0]))
    for i, row in enumerate(rows, 1):
        for j, point in enumerate(row, 1):
            poles.SetValue(i, j, gp_Pnt(*point))
    return cq.Face(BRepBuilderAPI_MakeFace(Geom_BezierSurface(poles), 1e-7).Face())


def _fan(n):
    # Each lock sweeps through four elliptical guides. The first defines the
    # roots, the two intermediate guides control curl, the last shapes the tips.
    guides = [(5, 32, 105, 100, -.80, 1.05), (5, 34, 117, 119, -.875, 1.18),
              (7, 44, 121, 135, -1, 1.43), (7, 47, 118, 145, -.96, 1.77)]
    relief = (0, .47, 1.02, 1.26, .98, .44, 0)
    flank, perimeter = [], []

    def section(i, j):
        t = (i + j / 6) / n
        turn = max(0, (t - .91) / .09)
        roll = relief[j] * (1 + .10 * sin(i * 2.4))
        row = []
        for k, (cy, cz, ry, rz, a, b) in enumerate(guides):
            theta = a + t * (b - a)
            # Scallop the outside contour, fading out into the rounded tail.
            if k == 3:
                rise = 1.65 * roll * (1 - turn)
                ry, rz = ry + rise, rz + rise
            y, z = cy + ry * sin(theta), cz + rz * cos(theta)
            if k == 2:
                y, z = y - 5 * turn**4, z - 4 * turn**4
            if k == 3:
                y, z = y - 7 * turn**3, z + 16 * turn**3
            x = (6.4, 7.5, 8.4, 5.7)[k] + (2.3, 3.6, 4.0, 2.1)[k] * roll
            row.append((x, y, z))
        return row

    def rim(profile):
        back = [(0, y, z) for x, y, z in profile]
        perimeter.append(cq.Edge.makeBezier([cq.Vector(*p) for p in back]))
        flank.append(_patch([back, profile]))

    for i in range(n):
        rows = [section(i, j) for j in range(7)]
        flank.append(_patch(rows))
        rim([row[0] for row in rows])
        rim([row[-1] for row in rows])
        if i == 0:
            rim(rows[0])
        if i == n - 1:
            rim(rows[-1])
    flank.append(cq.Face.makeFromWires(cq.Wire.assembleEdges(perimeter)))
    return cq.Solid.makeSolid(cq.Shell.makeShell(flank))


def _polar(r, a):
    return 5 + r * sin(a), 31 + r * cos(a)


def _band(r, half, x0, x1, edge, a=-.81, b=1.075):
    """A circular strip with semicircular caps and a rolled upper edge."""
    def end(angle, sign):
        y, z = _polar(r, angle)
        return y + sign * half * cos(angle), z - sign * half * sin(angle)
    mid = (a + b) / 2
    return (cq.Workplane('YZ', origin=(x0, 0, 0))
            .moveTo(*_polar(r + half, a))
            .threePointArc(_polar(r + half, mid), _polar(r + half, b))
            .threePointArc(end(b, 1), _polar(r - half, b))
            .threePointArc(_polar(r - half, mid), _polar(r - half, a))
            .threePointArc(end(a, -1), _polar(r + half, a)).close()
            .extrude(x1 - x0).faces('>X').edges().fillet(edge).val())


def make_crest(locks=32, peg_radius=4.5, peg_offset=21.0):
    """Return one half. Mirror it across YZ for the opposite side.

    Peg radius and half-spacing must match the socket settings on the crown.
    """
    if not (20 <= locks <= 44 and 3.5 <= peg_radius <= 5 and 15 <= peg_offset <= 24):
        raise ValueError('Crest dimensions outside the supported range')
    # Broad level foot and a slightly waisted web supporting the curved cradle.
    foot = (cq.Workplane('YZ').moveTo(-31, 107).lineTo(31, 107)
            .lineTo(31, 109).threePointArc((30.41, 110.41), (29, 111))
            .lineTo(-29, 111).threePointArc((-30.41, 110.41), (-31, 109))
            .close().extrude(10.8).faces('>X').edges().fillet(.75).val())
    neck = (cq.Workplane('YZ').moveTo(-28, 110)
            .threePointArc((-25.8, 115), (-34, 124)).lineTo(34, 124)
            .threePointArc((25.8, 115), (28, 110)).close().extrude(8.8)
            .faces('>X').edges().fillet(.8).val())
    # Each half contains two semicircular spigots with chamfered lead-ins.
    spigots = []
    for y in (-peg_offset, peg_offset):
        p = (cq.Workplane('XY', origin=(0, y, 99)).moveTo(0, -peg_radius)
             .threePointArc((peg_radius, 0), (0, peg_radius)).close().extrude(9)
             .edges('%CIRCLE and <Z').chamfer(.8).val())
        spigots.append(p)
    saddle = _band(97.5, 8.5, 0, 10.8, 1.2)
    rails = [_band(r, 1.35, 10.35, 12.25, 1.05) for r in (92.1, 102.9)]
    studs = []
    for i in range(9):
        y, z = _polar(97.5, -.79 + i * .23)
        studs.append(cq.Workplane('YZ', origin=(10.3, y, z)).circle(2.5)
                     .extrude(2.8).edges('>X').fillet(1.45).val())
    base = saddle.fuse(foot, neck, *spigots, *rails, *studs).clean()
    result = base.fuse(_fan(locks)).clean()
    if len(result.Solids()) != 1 or not result.isValid():
        raise RuntimeError('Invalid crest geometry')
    return result.Solids()[0]

"""Build the sign stand in millimetres. Run with Python 3.9+ (standard library)."""

from dataclasses import dataclass
from math import cos, hypot, pi, radians, sin, tan
from pathlib import Path
import struct


@dataclass(frozen=True)
class Dimensions:
    width: float = 128.0
    depth: float = 52.0
    corner_radius: float = 16.0
    top_round: float = 4.2
    foot_chamfer: float = 0.6
    lean: float = 9.0  # Degrees rearward from vertical
    shoulder_y: float = -3.0  # Back of the plaque at its shoulder
    shoulder_z: float = 14.0
    tongue_width: float = 94.0
    tongue_thickness: float = 3.2
    tongue_length: float = 10.0
    end_gap: float = 0.30  # Each end of the tongue, along the width
    face_gap: float = 0.28  # Each face of the tongue, normal to the plaque
    bottom_gap: float = 0.65
    entry_flare: float = 0.45  # Extra opening per side at the very top
    entry_depth: float = 0.65


def plaque_to_stand(x, y, z, d):
    """Plaque print axes: x across, y up from shoulder, z forward from back."""
    angle = radians(d.lean)
    return (x, d.shoulder_y + y * sin(angle) - z * cos(angle),
            d.shoulder_z + y * cos(angle) + z * sin(angle))


def slot_rectangle(d, insertion, extra_gap):
    """CCW viewed from above. Each edge lies in a plane parallel to the shoulder."""
    half_width = d.tongue_width / 2 + d.end_gap + extra_gap
    front = d.tongue_thickness + d.face_gap + extra_gap
    back = -d.face_gap - extra_gap
    return [plaque_to_stand(x, -insertion, z, d)
            for x, z in ((half_width, front), (half_width, back),
                         (-half_width, back), (-half_width, front))]


def perimeter(d, inset, height):
    """Return four corner arcs, starting at the front of the right-hand arc."""
    result = []
    x = d.width / 2 - d.corner_radius
    y = d.depth / 2 - d.corner_radius
    radius = d.corner_radius - inset
    for corner, (cx, cy) in enumerate(((x, -y), (x, y), (-x, y), (-x, -y))):
        arc = []
        for step in range(17):  # Max plan-view chord error below 0.020 mm at R16
            angle = (corner - 1 + step / 16) * pi / 2
            px = cx + radius * cos(angle)
            py = cy + radius * sin(angle)
            arc.append((px, py, height(py)))
        result.append(arc)
    return result


def connect_rings(triangles, first, second):
    for i in range(len(first)):
        j = (i + 1) % len(first)
        triangles.extend(((first[i], first[j], second[j]),
                          (first[i], second[j], second[i])))


def build(d):
    if not (0 < d.top_round < d.corner_radius < min(d.width, d.depth) / 2
            and 0 < d.foot_chamfer < d.corner_radius and 0 <= d.lean <= 20):
        raise ValueError("Check the footprint, roundovers, or lean (0–20 degrees).")
    if min(d.tongue_width, d.tongue_thickness, d.tongue_length, d.end_gap,
           d.face_gap, d.bottom_gap, d.entry_flare, d.entry_depth) <= 0:
        raise ValueError("Tongue, clearance, and entry dimensions must be positive.")
    insertion = d.tongue_length + d.bottom_gap
    if d.entry_depth >= insertion:
        raise ValueError("The guiding section of the socket needs a straight wall.")

    def top_height(y):
        return d.shoulder_z - (y - d.shoulder_y) * tan(radians(d.lean))

    if top_height(d.depth / 2) - d.top_round <= d.foot_chamfer:
        raise ValueError("Base is too thin for its upper roundover.")
    rim = slot_rectangle(d, 0, d.entry_flare)
    throat = slot_rectangle(d, d.entry_depth, 0)
    floor = slot_rectangle(d, insertion, 0)
    if min(p[2] for p in floor) < 1.6:
        raise ValueError("Socket needs at least 1.6 mm of material beneath it.")
    # All socket points must fit within the upper landing plus a 2 mm rim.
    radius = d.corner_radius - d.top_round
    for x, y, z in rim + throat + floor:
        dx = max(0, abs(x) - (d.width / 2 - d.corner_radius))
        dy = max(0, abs(y) - (d.depth / 2 - d.corner_radius))
        if hypot(dx, dy) > radius - 2:
            raise ValueError("Socket is too large or too close to an outside wall.")

    rings = [perimeter(d, d.foot_chamfer, lambda y: 0),
             perimeter(d, 0, lambda y: d.foot_chamfer)]
    for step in range(11):
        angle = pi / 2 * step / 10
        inset = d.top_round * (1 - cos(angle))
        drop = d.top_round * (1 - sin(angle))
        rings.append(perimeter(d, inset, lambda y: top_height(y) - drop))
    loops = [[point for arc in ring for point in arc] for ring in rings]
    triangles = []
    for i, vertex in enumerate(loops[0]):
        triangles.append(((0.0, 0.0, 0.0), loops[0][(i + 1) % len(loops[0])], vertex))
    for first, second in zip(loops, loops[1:]):
        connect_rings(triangles, first, second)

    # Stitch each rounded corner to its corresponding corner of the socket.
    landing = rings[-1]
    for i, arc in enumerate(landing):
        j = (i + 1) % 4
        triangles.extend((a, b, rim[i]) for a, b in zip(arc, arc[1:]))
        triangles.extend(((arc[-1], landing[j][0], rim[j]),
                          (arc[-1], rim[j], rim[i])))
    connect_rings(triangles, rim, throat)
    connect_rings(triangles, throat, floor)
    triangles.extend(((floor[0], floor[1], floor[2]), (floor[0], floor[2], floor[3])))
    return triangles


def export_stl(triangles, path):
    with Path(path).open("wb") as stream:
        stream.write(b"Table sign stand | units: mm".ljust(80, b"\0"))
        stream.write(struct.pack("<I", len(triangles)))
        for a, b, c in triangles:
            u = tuple(b[i] - a[i] for i in range(3))
            v = tuple(c[i] - a[i] for i in range(3))
            normal = (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2],
                      u[0]*v[1] - u[1]*v[0])
            length = hypot(*normal)
            stream.write(struct.pack("<12fH", *(n / length for n in normal),
                                     *a, *b, *c, 0))


if __name__ == "__main__":
    export_stl(build(Dimensions()), Path(__file__).with_name("stand.stl"))

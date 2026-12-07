// Tabletop sign. All dimensions are in millimeters. Print with the text facing up.
// The origin is the center of the shoulder where the plaque meets the stand.
use <type/NationalPark-Bold.ttf>

/* [Plaque] */
width = 186;
shoulder_to_top_edge = 67;
corner_radius = 10;
plate_thickness = 3.2;
relief_height = 1.2;
outline_width = 1.0;
stroke_growth = 0.36;
frame_inset = 3.0;
frame_width = 1.0;

/* [Stand interface] */
tongue_width = 94;
tongue_depth = 10;
tip_chamfer = 1;

/* [Lettering] */
first_line = "please clean up";
second_line = "table after use";
typeface = "National Park:style=Bold";

/* [Hidden] */
$fa = 4;
$fs = 0.24;
w = width;
h = shoulder_to_top_edge;
crest_radius = 17;
crest_rise = 8;
blend_radius = 6;
join_overlap = 0.02;

assert(w >= 160 && h >= 62, "Provide enough room for the lettering and frame.");
assert(corner_radius > frame_inset + frame_width && 2*corner_radius < h);
assert(tongue_width > 2*tip_chamfer && tongue_width < w - 2*corner_radius);
assert(tongue_depth > tip_chamfer && tip_chamfer >= 0);
assert(plate_thickness > join_overlap && relief_height > 0);
assert(outline_width >= 0.85 && outline_width <= 1.25);
assert(stroke_growth >= 0 && stroke_growth <= 0.5);

module plaque_face() {
    // Blend the little arched crest into the straight top edge.
    offset(r = -blend_radius) offset(r = blend_radius) union() {
        translate([0, h/2])
            offset(r = corner_radius)
                square([w - 2*corner_radius, h - 2*corner_radius], center = true);
        translate([0, h + crest_rise - crest_radius]) circle(r = crest_radius);
    }
}

module tongue() {
    a = tongue_width/2;
    d = tongue_depth;
    c = tip_chamfer;
    polygon([[-a, join_overlap], [-a, -d+c], [-a+c, -d],
             [a-c, -d], [a, -d+c], [a, join_overlap]]);
}

// Widen the type strokes slightly, then trace both sides of each stroke.
// The inset leaves an open channel down to the face of the plaque.
module lettering(words, line_width, line_height) {
    module glyphs() {
        offset(delta = stroke_growth)
            resize([line_width, line_height])
                text(words, size = 20, font = typeface, spacing = 1.04,
                     halign = "center", valign = "bottom");
    }
    difference() {
        glyphs();
        offset(delta = -outline_width) glyphs();
    }
}

module glint(span, waist) {
    // Rounded tips leave printable material at the four extremities.
    offset(r = 0.45) polygon([[0, span], [waist, waist],
                              [span*0.78, 0], [waist, -waist],
                              [0, -span], [-waist, -waist],
                              [-span*0.78, 0], [-waist, waist]]);
}

module raised_details() {
    difference() {
        offset(delta = -frame_inset) plaque_face();
        offset(delta = -frame_inset-frame_width) plaque_face();
    }
    translate([0, h*0.50]) lettering(first_line, w-24, h*0.313);
    translate([0, h*0.164]) lettering(second_line, (w-24)*0.952, h*0.251);
    translate([-1.65, h-2.2]) glint(4.2, 0.88);
    translate([3.95, h+0.65]) glint(1.9, 0.47);
}

// One filament forms both the plaque and the raised outlines.
color("#80AA9C") union() {
    linear_extrude(height = plate_thickness)
        union() { plaque_face(); tongue(); }
    translate([0, 0, plate_thickness - join_overlap])
        linear_extrude(height = relief_height + join_overlap) raised_details();
}

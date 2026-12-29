"""Sonar sensor mount v3 for the skid4 milk crate (fleet chat, 2026-12-29). One piece, no screws.
Snaps onto a vertical crate wire (4.2-4.5 mm, rusty) from the front; a zip tie in the groove pinches it.
Turning it on the wire sets the aim left/right, sliding it sets the height. No tilt in v1.
Sensor: RCWL-9610A "HC-SR04" board, Scott's calipers 29 Dec: board 45.5 x 20.3, cans 15.8 dia,
41.8 outside to outside, 10.3 inside to inside -> 26.0 centres. Cans press into the plate from behind.
v2 (29 Dec): v1 could not take the sensor: only 14 mm between plate and clip, the sensor needs 16 to go in,
and a rib stood in the way. Clip moved back 4 mm, rib replaced by a foot round the clip; holes 16.4 with a peaked
top (v1 holes at 16.2 sagged at the top and were very tight on 15.8 cans).
v3 (29 Dec): v1 broke at the foot of the clip when forced onto the wire: the slab held the clip shut at its
base. Now only the front third of the clip joins the slab (with a block in front of it); a 1.6 mm gap frees
the two arms over their whole height.
Modelled as printed: slab on the bed, wire axis = Z. Mounted, the slab is at the top or the bottom;
the header edge of the board is the open edge.
"""
import sys, numpy as np, trimesh
from manifold3d import Manifold
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
PW, PT = 50.0, 5.0            # plate width, thickness
SLAB = 4.0                    # slab thickness (on the bed)
BH, GAP = 20.4, 0.6           # board height, gap slab-to-board edge
CAN, PITCH = 16.4, 26.0       # hole for a 15.8 can; can centres
ZC = SLAB + GAP + BH / 2      # hole centre height
ZTOP = SLAB + GAP + BH + 2.0  # plate / clip top
WY = 28.0                     # wire centre behind the plate front
ID, OD, SLOT = 4.7, 9.6, 3.7  # clip bore, outside, snap opening
G0, G1, GD = 11.5, 16.0, 0.8  # zip-tie groove: from, to, depth
def box(x0, x1, y0, y1, z0, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylz(x, y, d, z0, z1, n=64): return Manifold.cylinder(z1 - z0, d / 2, d / 2, n).translate((x, y, z0))
def cyly(x, z, d, y0, y1, n=72): return Manifold.cylinder(y1 - y0, d / 2, d / 2, n).rotate((-90, 0, 0)).translate((x, y0, z))
def hull(pts):
    h = trimesh.convex.convex_hull(np.array(pts, float))
    return Manifold(__import__('manifold3d').Mesh(np.asarray(h.vertices, np.float32), np.asarray(h.faces, np.uint32)))
plate = box(-PW / 2, PW / 2, 0, PT, 0, ZTOP)
circ = [(OD / 2 * np.cos(a), WY + OD / 2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
foot = [(-PW / 2, 0), (PW / 2, 0), (-PW / 2, PT), (PW / 2, PT)] + circ
slab = hull([(x, y, z) for (x, y) in foot for z in (0, SLAB)])
tube = cylz(0, WY, OD, 0, ZTOP)
rib = box(-4.0, 4.0, 21.6, WY - 2.0, SLAB, 11.0)                                        # block in front of the clip, clear of the sensor's way in
m = plate + slab + tube + rib
for sx in (-1, 1):
    m -= cyly(sx * PITCH / 2, ZC, CAN, -1, PT + 1)
    r = CAN / 2; m -= hull([(sx * PITCH / 2 + dx, y, ZC + dz) for y in (-1, PT + 1) for (dx, dz) in ((-r * 0.6, r * 0.8), (r * 0.6, r * 0.8), (0, r + 1.0))])   # peaked top, prints without sag
m -= box(-3.5, 3.5, PT - 3.0, PT + 0.01, SLAB + GAP + 1.5, ZTOP + 1)        # relief for parts on the board face
wedge = hull([(x, y, z) for z in (-2, SLAB + 2) for (x, y) in ((0, WY), (-30 * np.sin(np.pi / 3), WY - 15), (0, WY - 30), (30 * np.sin(np.pi / 3), WY - 15))])
m -= (cylz(0, WY, OD + 3.2, -1, SLAB + 0.01) - cylz(0, WY, OD, -2, SLAB + 1)) - wedge   # frees the arms from the slab
m -= cylz(0, WY, ID, -1, ZTOP + 1)
m -= box(-SLOT / 2, SLOT / 2, WY, WY + OD, -1, ZTOP + 1)                   # snap opening, away from the sensor
ring = cylz(0, WY, OD + 2, G0, G1) - cylz(0, WY, OD - 2 * GD, G0 - 1, G1 + 1)
m -= ring
me = m.to_mesh(); t = trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts)
print('watertight', t.is_watertight, 'bounds', t.bounds.round(2).tolist(), 'cm3', round(t.volume / 1000, 2))
t.export(f'{OUT}/fleet-sonar-mount-v3.stl')

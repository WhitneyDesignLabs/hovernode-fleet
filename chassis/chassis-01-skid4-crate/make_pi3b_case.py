"""Case for the fleet brain, a Raspberry Pi 3B (chat, 2026-12-21). Tray + lid, black PETG, no screws.

Board 85 x 56, holes 58 x 49 at 3.5 from the SD-end corner (Raspberry Pi mechanical drawing; NOT measured on
Scott's board). Origin = board corner at the SD end on the power-jack side; X along the 85, Y along the 56.
Open at the USB/Ethernet end. Notch for the micro-USB power plug and for the SD card. HDMI, audio and the
camera/display connectors are covered. Slot in the lid over the 40-pin header; vents; a flat pad on the lid
with four tie slots for the Pi's own buck (LM2596-type, about 43 x 21). The board sits on four posts with
pins; four ribs on the lid's long walls hold it down. Lid and tray are held by two zip ties round the case
(grooves under the tray), which can take in a crate wire. Print: tray as modelled, lid top face down.
"""
import sys, numpy as np, trimesh
from manifold3d import Manifold
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
BL, BW, PCB = 85.0, 56.0, 1.5
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
CLR, WALL = 0.6, 2.4                 # board-to-wall gap; wall = 1.1 inner tongue + 0.2 gap + 1.1 outer
FLOOR, POST = 2.0, 4.0               # floor; post height (room for the SD socket under the board)
ZB = FLOOR + POST; ZT = ZB + PCB     # board underside 6.0, top 7.5
SPLIT, TONGUE = 7.0, 1.5             # tray wall top; tongue above it
ZIN, PLATE = 26.0, 2.0               # lid underside (USB sockets top out at 23.5); lid plate
X0, X1 = -CLR - WALL, 87.5           # outside, SD end; open end (USB sockets overhang the board by ~2)
Y0, Y1 = -CLR - WALL, BW + CLR + WALL
def box(x0, x1, y0, y1, z0, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cyl(x, y, d, z0, z1): return Manifold.cylinder(z1 - z0, d / 2, d / 2, 48).translate((x, y, z0))

# ---- tray
tray = box(X0, X1, Y0, Y1, 0, FLOOR)
for (ya, yb) in ((Y0, Y0 + WALL), (Y1 - WALL, Y1)): tray += box(X0, X1, ya, yb, 0, SPLIT)
tray += box(X0, X0 + WALL, Y0, Y1, 0, SPLIT)
tray += box(X0 + 1.3, X1, -CLR - 1.1, -CLR, SPLIT, SPLIT + TONGUE)                 # tongues (inner half of the wall)
tray += box(X0 + 1.3, X1, BW + CLR, BW + CLR + 1.1, SPLIT, SPLIT + TONGUE)
tray += box(-CLR - 1.1, -CLR, -CLR - 1.1, BW + CLR + 1.1, SPLIT, SPLIT + TONGUE)
for (x, y) in HOLES:
    tray += cyl(x, y, 6.0, FLOOR, ZB) + cyl(x, y, 2.3, ZB, ZT + 0.8)
tray -= box(4.2, 17.0, Y0 - 1, -CLR + 0.01, 4.5, 20)                               # micro-USB plug, lower half
tray -= box(X0 - 1, -CLR + 0.01, 20, 36, FLOOR, 20)                                # SD card through the end wall
tray -= box(X0 - 1, 6.0, 20, 36, -1, FLOOR + 1)                                    # finger scoop under the card
for xc in (1.25, 72.0): tray -= box(xc - 2.75, xc + 2.75, Y0 - 1, Y1 + 1, -1, 0.8) # tie grooves underneath

# ---- lid (modelled in place)
lid = box(X0, X1, Y0, Y1, ZIN, ZIN + PLATE)
lo, hi = SPLIT + 0.1, SPLIT + TONGUE + 0.2
for (ya, yb, yi) in ((Y0, Y0 + 1.1, Y0 + WALL), (Y1 - 1.1, Y1, Y1 - WALL)):
    lid += box(X0, X1, ya, yb, lo, ZIN)                                            # outer half, full height
    lid += box(X0, X1, min(yb, yi), max(ya, yi), hi, ZIN)                          # inner half, above the tongue
lid += box(X0, X0 + 1.1, Y0, Y1, lo, ZIN) + box(X0, X0 + WALL, Y0, Y1, hi, ZIN)
for x in (3.5, 61.5):                                                              # hold-down ribs over the hole pads
    lid += box(x - 1.5, x + 1.5, -CLR, 2.0, ZT + 0.3, ZIN)
    lid += box(x - 1.5, x + 1.5, BW - 2.0, BW + CLR, ZT + 0.3, ZIN)
lid -= box(4.2, 17.0, Y0 - 1, -CLR + 0.01, 0, 15.0)                                # micro-USB plug, upper half
lid -= box(X0 - 1, -CLR + 0.01, 20, 36, 0, 9.5)                                    # SD card
lid -= box(6.5, 58.6, 47.5, 55.8, ZIN - 1, ZIN + PLATE + 1)                        # 40-pin header slot
for xc in (12, 17, 22, 27, 32): lid -= box(xc - 1.2, xc + 1.2, 14, 42, ZIN - 1, ZIN + PLATE + 1)   # vents
for xc in (46.0, 72.0):
    for yc in (4.0, 33.0): lid -= box(xc - 2.75, xc + 2.75, yc - 1.1, yc + 1.1, ZIN - 1, ZIN + PLATE + 1)  # buck ties

def mesh(m):
    mm = m.to_mesh(); t = trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)
    assert t.is_watertight; return t
assert (tray ^ lid).volume() < 1e-6, 'tray and lid overlap'
pcb = box(0, BL, 0, BW, ZB, ZT)
for (x, y) in HOLES: pcb -= cyl(x, y, 2.75, 0, 30)
assert (pcb ^ (tray + lid)).volume() < 1e-6, 'board collides with the case'
lid_print = lid.rotate((180, 0, 0)).translate((0, 0, ZIN + PLATE))
lid_print = lid_print.translate((0, Y1 + 8 - lid_print.bounding_box()[1], 0))
plate = tray + lid_print
mesh(tray).export(f'{OUT}/pi3b-case-v1-tray.stl'); mesh(lid).export(f'{OUT}/pi3b-case-v1-lid-in-place.stl')
mesh(lid_print).export(f'{OUT}/pi3b-case-v1-lid-print.stl'); mesh(plate).export(f'{OUT}/pi3b-case-v1-plate.stl')
print('tray', np.round(mesh(tray).bounds, 2).tolist(), round(tray.volume() / 1000, 1), 'cm3')
print('lid ', np.round(mesh(lid).bounds, 2).tolist(), round(lid.volume() / 1000, 1), 'cm3')
print('plate', np.round(mesh(plate).bounds, 2).tolist(), 'bodies', len(plate.decompose()))

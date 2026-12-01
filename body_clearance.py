"""3D-body clearance check for a KiCad board.

Usage:  python tools/body_clearance.py <board.kicad_pcb>

For every footprint with a STEP model, reads the model's B-rep vertices (VERTEX_POINT only; plain
CARTESIAN_POINTs include surface axes and construction points far outside the body), applies the
model's scale/rotate/offset and the footprint's position/rotation, and reports:
  - each body's extents on the board (X, Y) and height (Z),
  - body-to-body clearance (gap between XY bounding boxes; negative = overlap),
  - body-to-board-edge clearance against the real Edge.Cuts outline (lines, rects, arcs, circles,
    polygons, at board level or inside footprints). Positive = inside the board by that much;
    negative = overhangs the edge by that much.
Limits: bodies are treated as their XY bounding boxes (conservative for rotated or odd shapes);
models in formats other than STEP are skipped and listed.
"""
import itertools
import math
import os
import re
import sys

KDIR = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'KiCad', '10.0', 'share', 'kicad', '3dmodels')
ARC_STEPS = 32


def blocks(text, head):
    """Yield (start, s-expression text) for each '(head ...' block, balanced on parentheses."""
    for m in re.finditer(r'\(' + head + r'\b', text):
        s, d = m.start(), 0
        for j in range(s, len(text)):
            if text[j] == '(':
                d += 1
            elif text[j] == ')':
                d -= 1
                if d == 0:
                    yield s, text[s:j + 1]
                    break


def num_pair(blk, key):
    m = re.search(r'\(' + key + r'\s+([-\d.eE+]+)\s+([-\d.eE+]+)', blk)
    return (float(m.group(1)), float(m.group(2))) if m else None


def arc_points(p0, pm, p1):
    """Points along the circular arc through p0, pm, p1."""
    ax, ay = p0; bx, by = pm; cx, cy = p1
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return [p0, p1]
    ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d
    uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, am, a1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (p0, pm, p1))
    def norm(a):
        return a % (2 * math.pi)
    sweep = norm(a1 - a0)
    if norm(am - a0) > sweep:          # mid point not on the CCW sweep: go the other way
        sweep -= 2 * math.pi
    return [(ux + r * math.cos(a0 + sweep * i / ARC_STEPS), uy + r * math.sin(a0 + sweep * i / ARC_STEPS))
            for i in range(ARC_STEPS + 1)]


def fp_transform(x, y, fx, fy, frot):
    a = math.radians(frot)
    return fx + x * math.cos(a) + y * math.sin(a), fy - x * math.sin(a) + y * math.cos(a)


def outline_segments(text, footprints):
    """All Edge.Cuts segments in board coordinates."""
    segs = []
    def add_shape(kind, blk, tf):
        if kind == 'line':
            a, b = num_pair(blk, 'start'), num_pair(blk, 'end')
            pts = [a, b]
        elif kind == 'rect':
            (x0, y0), (x1, y1) = num_pair(blk, 'start'), num_pair(blk, 'end')
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        elif kind == 'arc':
            pts = arc_points(num_pair(blk, 'start'), num_pair(blk, 'mid'), num_pair(blk, 'end'))
        elif kind == 'circle':
            (cx, cy), (ex, ey) = num_pair(blk, 'center'), num_pair(blk, 'end')
            r = math.hypot(ex - cx, ey - cy)
            pts = [(cx + r * math.cos(2 * math.pi * i / 64), cy + r * math.sin(2 * math.pi * i / 64)) for i in range(65)]
        elif kind == 'poly':
            pts = [tuple(map(float, p)) for p in re.findall(r'\(xy\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)', blk)]
            pts.append(pts[0])
        else:
            return
        pts = [tf(*p) for p in pts]
        segs.extend(zip(pts, pts[1:]))

    fp_spans = [(s, s + len(b)) for s, b in footprints]
    for kind in ('line', 'rect', 'arc', 'circle', 'poly'):
        for s, blk in blocks(text, 'gr_' + kind):
            if '"Edge.Cuts"' in blk and not any(a <= s < b for a, b in fp_spans):
                add_shape(kind, blk, lambda x, y: (x, y))
    for s, fblk in footprints:
        at = list(map(float, re.search(r'\n\t\t\(at ([^)]*)\)', fblk).group(1).split()))
        fx, fy, frot = at[0], at[1], (at[2] if len(at) > 2 else 0.0)
        for kind in ('line', 'rect', 'arc', 'circle', 'poly'):
            for _, blk in blocks(fblk, 'fp_' + kind):
                if '"Edge.Cuts"' in blk:
                    add_shape(kind, blk, lambda x, y: fp_transform(x, y, fx, fy, frot))
    return segs


def point_seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def inside(p, segs):
    """Even-odd ray cast against all outline segments (handles cut-outs too)."""
    x, y = p
    c = False
    for (ax, ay), (bx, by) in segs:
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def segs_intersect(p1, p2, p3, p4):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = orient(p3, p4, p1), orient(p3, p4, p2), orient(p1, p2, p3), orient(p1, p2, p4)
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def edge_clearance(box, segs):
    """Positive: rectangle fully inside the board, min distance to the outline.
    Negative: how far the rectangle reaches past the outline."""
    x0, y0, x1, y1 = box
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    rect_edges = list(zip(corners, corners[1:] + corners[:1]))
    # dense sample of the rectangle (perimeter + interior grid) for the overhang case
    n = 40
    samples = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n) for i in range(n + 1) for j in range(n + 1)]
    outside = [p for p in samples if not inside(p, segs)]
    crosses = any(segs_intersect(a, b, c, d) for a, b in rect_edges for c, d in segs)
    if not outside and not crosses:
        d = min(point_seg_dist(c, a, b) for c in corners for a, b in segs)
        # outline vertices that poke into the rectangle's gap region
        for a, b in segs:
            for q in (a, b):
                d = min(d, min(point_seg_dist(q, e0, e1) for e0, e1 in rect_edges))
        return d
    return -max((min(point_seg_dist(p, a, b) for a, b in segs) for p in outside), default=0.0)


def step_vertices(path):
    t = open(path, encoding='latin-1').read()
    cp = {m.group(1): tuple(map(float, m.group(2, 3, 4))) for m in re.finditer(
        r"#(\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*\)", t)}
    vids = re.findall(r"VERTEX_POINT\s*\(\s*'[^']*'\s*,\s*#(\d+)\s*\)", t)
    return [cp[v] for v in vids if v in cp], ('mm' if '.MILLI.' in t else '?')


def main(board):
    proj = os.path.dirname(os.path.abspath(board))
    text = open(board, encoding='utf-8').read()
    footprints = [(s, b) for s, b in blocks(text, 'footprint') if text[s - 2:s] == '\n\t']
    parts, skipped = {}, []
    for _, blk in footprints:
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        at = list(map(float, re.search(r'\n\t\t\(at ([^)]*)\)', blk).group(1).split()))
        fx, fy, frot = at[0], at[1], (at[2] if len(at) > 2 else 0.0)
        mm = re.search(r'\(model "([^"]+)"\s*\(offset\s*\(xyz ([^)]*)\)\s*\)\s*\(scale\s*\(xyz ([^)]*)\)\s*\)'
                       r'\s*\(rotate\s*\(xyz ([^)]*)\)', blk, re.S)
        if not mm:
            skipped.append((ref, 'no model'))
            continue
        path = os.path.normpath(mm.group(1).replace('${KICAD10_3DMODEL_DIR}', KDIR).replace('${KIPRJMOD}', proj))
        if not path.lower().endswith(('.step', '.stp')) or not os.path.exists(path):
            skipped.append((ref, path))
            continue
        off = list(map(float, mm.group(2).split()))
        sc = list(map(float, mm.group(3).split()))
        rot = [math.radians(-float(v)) for v in mm.group(4).split()]
        pts, unit = step_vertices(path)
        out = []
        for x, y, z in pts:
            x, y, z = x * sc[0], y * sc[1], z * sc[2]
            c, s = math.cos(rot[0]), math.sin(rot[0]); y, z = y * c - z * s, y * s + z * c
            c, s = math.cos(rot[1]), math.sin(rot[1]); x, z = x * c + z * s, -x * s + z * c
            c, s = math.cos(rot[2]), math.sin(rot[2]); x, y = x * c - y * s, x * s + y * c
            x, y, z = x + off[0], -(y + off[1]), z + off[2]          # model y is up, board y is down
            X, Y = fp_transform(x, y, fx, fy, frot)
            out.append((X, Y, z))
        xs, ys, zs = zip(*out)
        parts[ref] = dict(x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys), z0=min(zs), z1=max(zs), n=len(pts), unit=unit)

    segs = outline_segments(text, footprints)
    if segs:
        bx = [p[0] for s in segs for p in s]; by = [p[1] for s in segs for p in s]
        print(f"Board outline: {len(segs)} segments, extents X {min(bx):.2f}..{max(bx):.2f}  Y {min(by):.2f}..{max(by):.2f}"
              f"  ({max(bx) - min(bx):.2f} x {max(by) - min(by):.2f} mm)\n")
    else:
        print("Board outline: none found on Edge.Cuts; edge clearances skipped.\n")

    print(f"{'ref':5} {'X range (mm)':>18} {'Y range (mm)':>18} {'Z range':>14}  verts unit")
    for r, p in sorted(parts.items()):
        print(f"{r:5} {p['x0']:7.2f} .. {p['x1']:6.2f}   {p['y0']:7.2f} .. {p['y1']:6.2f}   {p['z0']:5.2f}..{p['z1']:5.2f}  {p['n']:5} {p['unit']}")

    def gap(a, b):
        dx = max(b['x0'] - a['x1'], a['x0'] - b['x1']); dy = max(b['y0'] - a['y1'], a['y0'] - b['y1'])
        return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))
    print("\nBody-to-body clearance (XY bounding boxes; negative = overlap):")
    for g, a, b in sorted((gap(parts[a], parts[b]), a, b) for a, b in itertools.combinations(sorted(parts), 2)):
        print(f"  {a}-{b}: {g:6.2f} mm")

    if segs:
        print("\nBody to board edge (positive = inside by; negative = overhangs by):")
        for r, p in sorted(parts.items()):
            c = edge_clearance((p['x0'], p['y0'], p['x1'], p['y1']), segs)
            print(f"  {r:5} {c:6.2f} mm{'   OVERHANG' if c < 0 else ''}")
    for ref, why in skipped:
        print(f"Skipped {ref}: {why}")


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

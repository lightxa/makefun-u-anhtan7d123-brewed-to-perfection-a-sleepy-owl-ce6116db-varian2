#!/usr/bin/env python3
"""Sleepy owl barista perched on a giant mug rim, pouring a crooked heart.
Procedural, deterministic, stdlib only. Supersampled 2x, downsampled to 1024."""
import math, os, struct, zlib

SS = 2
W = H = 1024
IW = W * SS
px = bytearray(IW * IW * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("4A2C1A"); CREAM  = C("FFF3DC"); PAPER = C("FBE8C8")
WARM   = C("F6D9A8"); PEACH  = C("F2B880"); SUN   = C("FFD98A")
BROWN  = C("8A5A33"); DBROWN = C("65401F"); LBROWN= C("B07B45")
BELLY  = C("F7E3BE"); FACE  = C("FBEED2"); BLUSH = C("F2A08C")
TEAL   = C("2E7D74"); DTEAL  = C("1F5C55"); MUG   = C("D96F4E")
DMUG   = C("B4502F"); COFFEE = C("5A3220"); COFFEE2 = C("74452A")
MILK   = C("FFF8E8"); STEEL  = C("C9D2D6"); DSTEEL = C("8FA3AB")
RED    = C("C94F42"); GOLD   = C("E9A93B"); LEAF  = C("6FA05A")

def put(x, y, col):
    if 0 <= x < IW and 0 <= y < IW:
        i = (y * IW + x) * 3
        px[i:i+3] = bytes(col)

def blend(x, y, col, a):
    if 0 <= x < IW and 0 <= y < IW:
        i = (y * IW + x) * 3
        px[i]   = int(px[i]   * (1-a) + col[0] * a)
        px[i+1] = int(px[i+1] * (1-a) + col[1] * a)
        px[i+2] = int(px[i+2] * (1-a) + col[2] * a)

def s(v):  # scale design coords to internal
    return v * SS

def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    cx, cy, rx, ry = s(cx), s(cy), s(rx), s(ry)
    if rot == 0.0 and a >= 1.0:  # fast row-span fill
        cb = bytes(col)
        for y in range(max(0, int(cy-ry)), min(IW, int(cy+ry)+1)):
            v = (y - cy) / ry
            if abs(v) > 1: continue
            dx = rx * math.sqrt(1 - v*v)
            xa, xb = max(0, int(cx-dx)), min(IW-1, int(cx+dx))
            i = (y*IW + xa) * 3
            px[i:i+(xb-xa+1)*3] = cb * (xb-xa+1)
        return
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    x0, x1 = int(cx-ext), int(cx+ext)
    y0, y1 = int(cy-ext), int(cy+ext)
    for y in range(max(0, y0), min(IW, y1+1)):
        dy = y - cy
        for x in range(max(0, x0), min(IW, x1+1)):
            dx = x - cx
            u = (dx*cr + dy*sr) / rx
            v = (-dx*sr + dy*cr) / ry
            if u*u + v*v <= 1.0:
                if a >= 1.0: put(x, y, col)
                else: blend(x, y, col, a)

def ring(cx, cy, rx, ry, width, col, rot=0.0, a0=0.0, a1=2*math.pi):
    steps = max(60, int(max(rx, ry) * 3))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        x = cx + rx * math.cos(t); y = cy + ry * math.sin(t)
        xr = cx + (x-cx)*math.cos(rot) - (y-cy)*math.sin(rot)
        yr = cy + (x-cx)*math.sin(rot) + (y-cy)*math.cos(rot)
        ellipse(xr, yr, width/2, width/2, col)

def polygon(points, col, a=1.0):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(max(0, y0), min(IW, y1+1)):
        nodes = []
        for i in range(n):
            x1, y1e = pts[i]; x2, y2e = pts[(i+1) % n]
            if (y1e <= y < y2e) or (y2e <= y < y1e):
                nodes.append(x1 + (y - y1e) / (y2e - y1e) * (x2 - x1))
        nodes.sort()
        for k in range(0, len(nodes)-1, 2):
            xa, xb = max(0, int(nodes[k])), min(IW-1, int(nodes[k+1]))
            if a >= 1.0:
                i = (y*IW + xa) * 3
                px[i:i+(xb-xa+1)*3] = bytes(col) * (xb-xa+1)
            else:
                for x in range(xa, xb+1):
                    blend(x, y, col, a)

def thick_line(points, width, col, a=1.0):
    for i in range(len(points)-1):
        x1, y1 = points[i]; x2, y2 = points[i+1]
        dist = math.hypot(x2-x1, y2-y1)
        steps = max(2, int(dist * 2))
        for j in range(steps+1):
            t = j / steps
            ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, width/2, width/2, col, a)

def curve(p0, p1, p2, width, col, a=1.0):
    pts = []
    for i in range(41):
        t = i / 40
        x = (1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0]
        y = (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]
        pts.append((x, y))
    thick_line(pts, width, col, a)

def outlined_ellipse(cx, cy, rx, ry, col, ow=7, rot=0.0):
    ellipse(cx, cy, rx+ow/2, ry+ow/2, INK, rot=rot)
    ellipse(cx, cy, rx, ry, col, rot=rot)

def outlined_polygon(points, col, ow=7):
    polygon(points, col)
    thick_line(points + [points[0]], ow, INK)

def background():
    # vertical warm gradient
    for y in range(IW):
        t = y / IW
        col = tuple(int(PAPER[i]*(1-t) + PEACH[i]*t) for i in range(3))
        row = bytes(col) * IW
        px[y*IW*3:(y+1)*IW*3] = row
    # big arched window / sunrise disc behind the owl
    ellipse(512, 430, 400, 400, SUN, a=0.55)
    ellipse(512, 430, 335, 335, CREAM, a=0.45)
    ring(512, 430, 400, 400, 10, C("D99A5B"))
    # window mullions, faint
    thick_line([(512, 40), (512, 820)], 8, C("E4B078"), a=0.5)
    thick_line([(120, 430), (904, 430)], 8, C("E4B078"), a=0.5)
    # hanging lamps
    for lx in (150, 874):
        thick_line([(lx, 0), (lx, 120)], 6, INK)
        polygon([(lx-58, 185), (lx+58, 185), (lx+26, 118), (lx-26, 118)], TEAL)
        thick_line([(lx-58, 185), (lx+58, 185)], 8, INK)
        ellipse(lx, 200, 20, 24, GOLD)
        ellipse(lx, 200, 46, 46, GOLD, a=0.18)
    # shelf silhouettes with jars, low contrast
    for sx, sy in ((70, 330), (830, 320)):
        thick_line([(sx, sy+70), (sx+130, sy+70)], 10, DBROWN, a=0.65)
        for j, (jw, jh, jc) in enumerate(((34, 52, RED), (30, 66, TEAL), (36, 46, GOLD))):
            jx = sx + 14 + j*42
            polygon([(jx, sy+70), (jx+jw, sy+70), (jx+jw, sy+70-jh), (jx, sy+70-jh)], jc, a=0.75)
            ellipse(jx+jw/2, sy+70-jh, jw/2, 7, jc, a=0.75)
    # counter
    polygon([(0, 905), (1024, 905), (1024, 1024), (0, 1024)], C("9C6538"))
    thick_line([(0, 905), (1024, 905)], 10, INK)
    for gx in range(60, 1024, 130):
        curve((gx, 945), (gx+45, 935), (gx+95, 948), 5, DBROWN, a=0.45)
    # scattered coffee beans on counter
    for bx, by, br in ((120, 955, .5), (185, 975, -.4), (860, 960, .9), (925, 980, -.7), (795, 985, .2)):
        ellipse(bx, by, 22, 15, COFFEE, rot=br)
        curve((bx-16*math.cos(br), by-16*math.sin(br)), (bx, by+4), (bx+16*math.cos(br), by+16*math.sin(br)), 4, INK)

def crooked_heart(cx, cy, scale):
    """Latte heart gone wrong: one fat lobe, one shrivelled, tip bent sideways."""
    pts = []
    for i in range(90):
        t = 2*math.pi*i/90
        x = 16*math.sin(t)**3
        y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        # asymmetry: left lobe swells, right lobe shrinks
        x = x*1.35 if x < 0 else x*0.62
        # shear so the tip flops to the right, plus a droop on the small side
        x += (-y)*0.28
        if x > 2 and y < 2:
            y -= 2.2
        # rotate the whole heart drunkenly
        ang = math.radians(-16)
        xr = x*math.cos(ang) - y*math.sin(ang)
        yr = x*math.sin(ang) + y*math.cos(ang)
        pts.append((cx + xr*scale, cy - yr*scale*0.62))  # squash for mug-top perspective
    return pts

def mug_and_coffee():
    # saucer shadow + saucer
    ellipse(545, 932, 330, 42, DBROWN, a=0.35)
    outlined_ellipse(545, 918, 315, 46, CREAM, ow=8)
    ellipse(545, 912, 240, 32, WARM)
    # handle behind body, right side
    ring(845, 770, 78, 105, 46, INK)
    ring(845, 770, 78, 105, 34, MUG)
    # mug body: gently tapered, rounded bottom corners via stacked shapes
    body = [(272, 648), (818, 648), (788, 872), (730, 912), (360, 912), (302, 872)]
    outlined_polygon(body, MUG, ow=9)
    # body shading + highlight + a sleepy crescent motif (no text)
    polygon([(700, 660), (818, 648), (788, 872), (730, 912), (665, 912)], DMUG, a=0.55)
    curve((345, 690), (330, 790), (365, 875), 26, CREAM, a=0.35)
    ellipse(545, 800, 52, 52, GOLD)
    ellipse(570, 785, 46, 46, MUG)
    for sx, sy in ((455, 745), (650, 835), (470, 860)):
        thick_line([(sx-14, sy), (sx+14, sy)], 7, GOLD)
        thick_line([(sx, sy-14), (sx, sy+14)], 7, GOLD)
    # rim + coffee surface seen from above
    outlined_ellipse(545, 648, 273, 98, CREAM, ow=9)
    ellipse(545, 648, 248, 84, COFFEE)
    ellipse(545, 640, 248, 84, COFFEE2, a=0.35)
    # crema swirls
    ring(545, 648, 205, 66, 7, C("A9713F"), a0=0.3, a1=2.6)
    ring(545, 648, 150, 47, 6, C("A9713F"), a0=3.4, a1=5.6)
    # THE crooked heart, big and unmissable, cream on dark coffee
    heart = crooked_heart(560, 652, 6.4)
    polygon(heart, MILK)
    thick_line(heart + [heart[0]], 5, C("E8D9B8"))
    # a stray milk blob that missed, and a drip escaping over the rim
    ellipse(385, 618, 26, 13, MILK, rot=0.4)
    ellipse(345, 640, 13, 8, MILK, rot=-0.3)
    curve((300, 672), (292, 715), (300, 748), 15, MILK)
    ellipse(301, 758, 11, 14, MILK)

def owl():
    # drooping far wing behind body (exhausted)
    outlined_ellipse(215, 500, 52, 118, DBROWN, ow=8, rot=0.35)
    for i in range(3):
        curve((205+i*16, 440+i*8), (195+i*16, 520), (215+i*14, 590), 5, INK, a=0.5)
    # ruffled ear tufts, one flopped over from sleepiness
    outlined_polygon([(245, 300), (205, 195), (265, 240), (250, 175), (320, 255)], BROWN, ow=8)
    outlined_polygon([(420, 275), (505, 225), (455, 300), (520, 295), (445, 345)], BROWN, ow=8)
    # body egg, tilted head feel via asymmetric cheeks
    outlined_ellipse(340, 425, 142, 172, BROWN, ow=9, rot=-0.06)
    # feather scallops on shoulders
    for fx, fy in ((250, 360), (240, 420), (445, 350), (455, 415)):
        ring(fx, fy, 26, 20, 5, DBROWN, a0=0.15*math.pi, a1=0.95*math.pi)
    # belly
    ellipse(345, 500, 98, 108, BELLY)
    # apron over belly: bib, skirt, straps, pocket with a spoon
    outlined_polygon([(300, 452), (392, 452), (425, 615), (268, 615)], TEAL, ow=8)
    thick_line([(308, 452), (292, 395)], 16, DTEAL)
    thick_line([(384, 452), (404, 398)], 16, DTEAL)
    thick_line([(268, 560), (425, 560)], 7, DTEAL)
    outlined_polygon([(318, 572), (378, 572), (372, 610), (324, 610)], DTEAL, ow=6)
    ellipse(360, 556, 10, 15, STEEL, rot=0.5)
    thick_line([(356, 566), (350, 592)], 6, DSTEEL)
    # a milk splash stain on the apron
    ellipse(305, 515, 17, 12, MILK, rot=0.5)
    ellipse(328, 532, 8, 6, MILK)
    # face disc: two overlapping cream lobes (classic owl heart face)
    ellipse(298, 350, 72, 78, FACE)
    ellipse(398, 342, 72, 78, FACE)
    ellipse(348, 400, 66, 58, FACE)
    # heavy brow ridges pressing down
    curve((238, 322), (292, 292), (345, 318), 13, DBROWN)
    curve((362, 310), (412, 288), (458, 315), 13, DBROWN)
    # LEFT eye fully shut: a contented downward crescent with lashes
    curve((258, 352), (296, 382), (336, 350), 11, INK)
    for lx, ly, dx in ((272, 368, -8), (297, 376, 0), (322, 366, 8)):
        thick_line([(lx, ly), (lx+dx, ly+15)], 6, INK)
    # RIGHT eye half-shut: amber iris peeking under a drooping lid
    outlined_ellipse(402, 352, 34, 38, C("F4B942"), ow=7)
    ellipse(402, 362, 15, 19, INK)
    ellipse(408, 352, 6, 8, MILK)
    # lid slab covering top half, slightly slanted
    lid = [(402+36*math.cos(math.radians(a)), 352+40*math.sin(math.radians(a)))
           for a in range(180, 361, 15)]
    lid += [(438, 348), (420, 360), (402, 364), (384, 360), (366, 354)]
    polygon(lid, BROWN)
    curve((366, 354), (402, 368), (438, 346), 10, INK)
    # tiny beak, slightly open in a yawn-ish gape
    outlined_polygon([(330, 392), (368, 390), (350, 420)], GOLD, ow=6)
    ellipse(350, 408, 9, 6, C("8A4B2A"))
    # blush + a stray feather sticking up
    ellipse(262, 408, 24, 14, BLUSH, a=0.8)
    ellipse(438, 398, 24, 14, BLUSH, a=0.8)
    curve((350, 262), (338, 218), (305, 200), 9, DBROWN)
    curve((368, 260), (372, 215), (398, 196), 9, DBROWN)
    # feet gripping the mug rim, toes curled over the edge
    for fx in (300, 385):
        for toe in (-26, 0, 26):
            curve((fx+toe*0.4, 592), (fx+toe, 606), (fx+toe*1.15, 628), 15, GOLD)
            curve((fx+toe*0.4, 592), (fx+toe, 606), (fx+toe*1.15, 628), 6, C("C47F22"))

def jug_and_stream():
    # extended wing reaching right, wingtip feathers curled round the jug
    outlined_ellipse(500, 468, 105, 44, BROWN, ow=8, rot=0.42)
    for i in range(3):
        curve((455+i*30, 440+i*14), (520+i*26, 478+i*12), (575+i*18, 505+i*8), 5, DBROWN, a=0.6)
    # tiny steel milk jug, tipped hard toward the mug
    jug = [(585, 420), (665, 455), (640, 545), (565, 520)]
    outlined_polygon(jug, STEEL, ow=8)
    polygon([(585, 420), (620, 435), (600, 532), (565, 520)], DSTEEL, a=0.55)
    # jug mouth ellipse showing milk inside, spout lip
    ellipse(625, 438, 46, 20, MILK, rot=0.42)
    ring(625, 438, 46, 20, 7, INK, rot=0.42)
    polygon([(662, 448), (700, 470), (668, 482)], STEEL)
    thick_line([(662, 448), (700, 470), (668, 482)], 7, INK)
    # handle loop
    ring(568, 462, 30, 42, 15, INK, rot=0.4)
    ring(568, 462, 30, 42, 8, DSTEEL, rot=0.4)
    # wingtip feathers over the jug body (holding on for dear life)
    for i, (fx, fy) in enumerate(((590, 500), (612, 515), (632, 528))):
        outlined_ellipse(fx, fy, 26, 14, LBROWN, ow=6, rot=0.7)
    # THE wobbling milk stream: an S-curve that clearly misses perfection
    pts = []
    for i in range(41):
        t = i / 40
        x = 692 + (578-692)*t + math.sin(t*math.pi*2.2)*20*(1-t*0.4)
        y = 472 + (628-472)*t
        pts.append((x, y))
    thick_line(pts, 17, C("E8D9B8"))
    thick_line(pts, 11, MILK)
    # escaping droplets mid-flight
    for dx, dy, dr in ((640, 520, 9), (700, 560, 7), (615, 585, 8), (655, 605, 6)):
        ellipse(dx, dy, dr, dr*1.35, MILK)
        ring(dx, dy, dr, dr*1.35, 3, C("E8D9B8"))
    # splash crown where the stream lands on the crooked heart
    for ang in (-0.9, -0.45, 0.0, 0.45, 0.9):
        x2 = 578 + math.sin(ang)*44; y2 = 632 - math.cos(ang)*30
        curve((578, 634), ((578+x2)/2, 618), (x2, y2), 8, MILK)
        ellipse(x2, y2, 7, 9, MILK)

def steam_and_sleep():
    # steam curls rising off the coffee, drifting like the owl's attention
    for sx, ph in ((745, 0.0), (815, 1.6)):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((sx + math.sin(t*math.pi*2 + ph)*26, 590 - t*210))
        thick_line(pts, 13, MILK, a=0.55)
    # sleepy bubbles floating from the owl's head (no text, just bubbles)
    for bx, by, br in ((205, 262, 14), (178, 218, 20), (152, 162, 27)):
        ellipse(bx, by, br, br, MILK, a=0.5)
        ring(bx, by, br, br, 5, C("D9B98A"))
        ellipse(bx-br*0.35, by-br*0.35, br*0.28, br*0.2, MILK, a=0.9)

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y*SS+dy)*IW + x*SS) * 3
                for dx in range(SS):
                    i = base + dx*3
                    r += px[i]; g += px[i+1]; b += px[i+2]
            n = SS*SS
            raw += bytes((r//n, g//n, b//n))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)

def main():
    background()
    mug_and_coffee()
    owl()
    jug_and_stream()
    steam_and_sleep()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    write_png(out)
    print("wrote", out)

if __name__ == "__main__":
    main()

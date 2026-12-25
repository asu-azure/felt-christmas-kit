"""The Christmas living room: walls, window with snow, tree, presents, letter garland."""
import math
import random
from math import cos, pi, sin

from .craft import (R, ball, blob, block, cord, cut, ellipse, empty, glow, keys, lathe, letters, felt, mesh, rect,
                    rgba, rounded, set_glow, stroke, union)

WALL_Y = 2.3
TREE = (-1.75, 1.05)          # x, y
TREE_TOP = (-1.75, .80, 2.52)  # where the star sits
LAMP = (3.35, 1.25)


class Room:
    def __init__(self, banner, font):
        self.root = empty("room")
        self._shell()
        self._window()
        self._tree()
        self._things()
        self._banner(banner, font)

    def _shell(self):
        rng = random.Random(4)
        wall, panel, trim = felt("#3f6263", .9), felt("#2f4a4d", .9), felt("#cdbf9f", .9)
        wood = [felt(c, .9) for c in ("#6e5037", "#64482f", "#765739")]
        for i in range(-13, 14):  # floor boards run towards the camera
            block((.375, 9, .1), wood[rng.randrange(3)], self.root, (i * .39, -1.7, -.05), .012)
        x0, x1, z0, z1 = self.win = (1.05, 2.65, 1.05, 2.45)

        def piece(a, b, c, d, m):
            block((b - a, .2, d - c), m, self.root, ((a + b) / 2, WALL_Y + .1, (c + d) / 2), .008)
        piece(-5.2, x0, .8, 3.7, wall)
        piece(x1, 5.2, .8, 3.7, wall)
        piece(x0, x1, .8, z0, wall)
        piece(x0, x1, z1, 3.7, wall)
        piece(-5.2, 5.2, 0, .8, panel)
        block((10.4, .10, .07), trim, self.root, (0, WALL_Y - .02, .82), .02)
        block((10.4, .10, .16), trim, self.root, (0, WALL_Y - .02, .08), .02)
        for i in range(-9, 10):
            block((.05, .06, .60), felt("#3a585b", .9), self.root, (i * .55, WALL_Y, .47), .012)
        for side in (-1, 1):
            block((.2, 9, 3.7), wall, self.root, (side * 4.7, -1.7, 1.85), .01)

    def _window(self):
        x0, x1, z0, z1 = self.win
        cream, w, h = felt("#e6dcc3", 1.2), x1 - x0, z1 - z0
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        for z in (z0, z1):
            block((w + .24, .22, .12), cream, self.root, (cx, WALL_Y - .02, z), .025)
        for x in (x0, x1):
            block((.12, .22, h), cream, self.root, (x, WALL_Y - .02, cz), .025)
        block((.05, .08, h), cream, self.root, (cx, WALL_Y + .06, cz), .012)
        block((w, .08, .05), cream, self.root, (cx, WALL_Y + .06, cz + .08), .012)
        block((w + .42, .34, .07), cream, self.root, (cx, WALL_Y - .10, z0 - .07), .025)
        # night outside: glowing sky card, two hills, pines, a neighbour's lit house
        out = empty("outside", self.root, (cx, 0, 0))
        glow("sky", "#1c3050", .26)
        mesh("sky", [(-9, 11, -2), (9, 11, -2), (9, 11, 8), (-9, 11, 8)], [(0, 1, 2, 3)], glow("sky", "#1c3050", .26), out)
        for y, c, pts in ((8.5, "#7f93b8", [(-7, .2), (-3, 1.35), (0, .8), (3.5, 1.7), (7, .4), (7, -2), (-7, -2)]),
                          (6.0, "#aab9d6", [(-6, .9), (-2, .75), (1.2, 1.15), (3, .8), (6, 1.0), (6, -2), (-6, -2)])):
            cut(blob(pts), c, out, y, fuzz=False)
        pine = union([blob([(0, 1.1 - i * .28), (.16 + i * .07, .68 - i * .28), (-.16 - i * .07, .68 - i * .28)], 3) for i in range(3)])
        for x, z, y in ((-.95, .95, 5.6), (-.45, .85, 5.2), (1.25, .95, 5.5)):
            cut(pine, "#3f6a72", out, y, (x, z), fuzz=False, stitch="#dfe8f5")
        house = empty("house", out, (.45, 5.8, 1.12))
        cut(rounded(0, .16, .52, .36, .02), "#7c5a52", house, 0, fuzz=False)
        cut(blob([(-.34, .32), (0, .60), (.34, .32), (0, .36)], 3), "#eef3fb", house, -.03, fuzz=False)
        for x in (-.12, .12):
            cut(rounded(x, .17, .11, .13, .01), glow("pane", "#ffb757", 2.2), house, -.02, fuzz=False)
        rng, flake = random.Random(8), glow("snow", "#e8f0ff", .9)
        self.snow = []
        for _ in range(90):
            o = ball(rng.uniform(.012, .034), flake, self.root, seg=8)
            o.visible_shadow = False
            self.snow.append((o, cx + rng.uniform(-1.9, 1.9), rng.uniform(2.75, 5.0), rng.uniform(0, 3.2), rng.uniform(.22, .42), rng.uniform(0, 6)))

    def _tree(self):
        x, y = TREE
        t = empty("tree", self.root, (x, y, 0))
        lathe([(.0, 0), (.24, 0), (.29, .34), (.25, .34), (0, .30)], felt("#a33a32", 1.2), t)
        cut(rounded(0, .42, .15, .36, .02), "#6b4329", t, 0)
        tiers = [(.92, .42, .62), (.76, .86, .60), (.58, 1.30, .56), (.38, 1.72, .54)]
        rng, k = random.Random(5), 0
        colours = ["#d8413a", "#f2c14b", "#e9e2d0", "#5f9fc0", "#d77a94"]
        self.bulbs = []
        for i, (half, base, height) in enumerate(tiers):
            front = -.05 - .05 * i
            pts = [(0, base + height + .10), (half * .5, base + height * .48), (half, base + .06)]
            n = 7
            hem = [(half - 2 * half * (j + .5) / n, base + (.0 if j % 2 == 0 else .08)) for j in range(n)]
            pts += hem + [(-half, base + .06), (-half * .5, base + height * .48)]
            tier = blob(pts, 5).buffer(-.014).buffer(.014)  # round off the tips
            for yy, green in ((front, ("#2c6a48", "#2f7450", "#357d57", "#3b875f")[i]), (.10 + .03 * i, "#24573c")):
                cut(tier, green, t, yy, stitch="#8fc49a" if yy < 0 else None)
            # string of bulbs sagging across each tier
            line = [(-half * .78 + half * 1.56 * j / 12, front - .045, base + .20 + .10 * (2 * j / 12 - 1) ** 2) for j in range(13)]
            cord(line, .006, felt("#1d3a2b"), t)
            for j in range(0, 13, 2):
                hue = ("#ffd27a", "#ff8a6b", "#ffe9b8")[k % 3]
                name = f"bulb{i}_{k % 3}"
                b = ball((.026, .026, .036), glow(name, hue, 0), t, line[j], seg=12)
                b.location.z -= .03
                k += 1
                if name not in self.bulbs:
                    self.bulbs.append(name)
            for j in range(4 - i // 2):
                count = 4 - i // 2
                px = half * 1.1 * ((j + .5) / count - .5) + rng.uniform(-.03, .03)
                cut(ellipse(0, 0, .055, .055), colours[(i * 2 + j) % 5], t, front - .05, (px, base + height * rng.uniform(.42, .72) - abs(px) * .25), stitch="#fff3dc", thick=.03)
        self.star = empty("star", None, TREE_TOP)
        pts = [(sin(pi * i / 5) * (.17 if i % 2 == 0 else .075), cos(pi * i / 5) * (.17 if i % 2 == 0 else .075)) for i in range(10)]
        from shapely.geometry import Polygon
        cut(Polygon(pts).buffer(.012), glow("star", "#ffc84a", .4), self.star, -.02, fuzz=False, thick=.05, stitch="#fff6da")

    def tree_lights(self, t, level):
        """level: 0 = off, 1 = fully lit. The tiers light up from the top down in between."""
        for name in self.bulbs:
            tier, hue = int(name[4]), int(name[6])
            on = max(0, min(1, level * 4 - (3 - tier)))
            set_glow(name, on * (3.2 + 1.2 * sin(t * 3.2 + hue * 2.1)))

    def _things(self):
        r = self.root
        rug = cut(ellipse(0, 0, 2.05, 1.0), "#8d3b3a", r, 0, stitch="#e8c9a0", thick=.03)
        rug.location, rug.rotation_euler = (.25, -.35, .034), (R(-90), 0, 0)
        ring = cut(ellipse(0, 0, 1.55, .70), "#a8574b", r, 0, stitch="#e8c9a0", thick=.02)
        ring.location, ring.rotation_euler = (.25, -.35, .050), (R(-90), 0, 0)
        for x, y, w, h, c, rib, turn in ((-2.55, .35, .50, .42, "#c9a24a", "#8d2f2f", 8), (-1.15, .45, .40, .30, "#4f7f93", "#f0e6cf", -10),
                                         (-2.15, .05, .34, .26, "#b8483f", "#f3dfb0", -6), (-2.52, .35, .32, .24, "#5b8a64", "#f0e6cf", 14)):
            z = .42 if (w, h) == (.32, .24) else 0
            self.present(r, (x, y, z), w, h, c, rib).rotation_euler = (0, 0, R(turn))
        # floor lamp
        x, y = LAMP
        lamp = empty("lamp", r, (x, y, 0))
        lathe([(0, 0), (.22, 0), (.22, .04), (.03, .06), (.022, 1.55)], felt("#4a3427", 1.2), lamp, seg=24)
        lathe([(.34, 1.45), (.22, 1.95)], glow("shade", "#ffb765", 1.5), lamp)
        # stockings under the window sill
        for x, c in ((1.35, "#b83a34"), (1.85, "#3f7a56"), (2.35, "#c9a24a")):
            s = empty("sock", r, (x, WALL_Y - .30, .92))
            boot = blob([(-.075, .0), (.075, .0), (.078, -.20), (.16, -.27), (.13, -.34), (-.02, -.345), (-.085, -.26)])
            cut(boot, c, s, 0, stitch="#f6e7c8")
            cut(rounded(0, .0, .19, .075, .025), "#fbf6ea", s, -.03)
        # framed heart on the left wall, to fill the corner
        f = empty("frame", r, (-3.35, WALL_Y - .02, 1.75))
        cut(rounded(0, 0, .74, .86, .03), "#7a5634", f, -.02, stitch="#d9b27a")
        cut(rounded(0, 0, .56, .68, .02), "#efe4cb", f, -.05)
        cut(blob([(0, -.16), (.16, .02), (.12, .13), (0, .07), (-.12, .13), (-.16, .02)]), "#c5473f", f, -.08, stitch="#f6d5c4")

    def present(self, parent, loc, w, h, colour, ribbon, lid=False):
        """A felt gift box standing on loc. With lid=True the lid is a separate object, returned as .lid"""
        g = empty("present", parent, loc)
        body = h * .78 if lid else h
        block((w, w * .9, body), felt(colour), g, (0, 0, body / 2), .02)
        block((w * .16, w * .92, body - .01), felt(ribbon), g, (0, 0, body / 2 - .005), .004)
        if lid:
            block((w * .86, w * .76, .006), felt("#3a2418"), g, (0, 0, body), .002)
        top = empty("lid", g, (0, 0, body)) if lid else empty("top", g, (0, 0, h))
        if lid:
            block((w * 1.08, w * .98, h * .22), felt(colour), top, (0, 0, h * .11), .02)
            block((w * .17, w * 1.0, h * .23), felt(ribbon), top, (0, 0, h * .11), .006)
        z = h * .22 if lid else 0
        for side in (-1, 1):
            cut(blob([(0, 0), (side * w * .20, w * .22), (side * w * .36, w * .16), (side * w * .24, .0)]), ribbon, top, -.02, (0, z), stitch=None)
        cut(ellipse(0, .025, .035, .035), ribbon, top, -.05, (0, z))
        return (g, top) if lid else g

    def _banner(self, text, font):
        """Felt pennants on a string, one letter each. A space leaves a gap."""
        n = len(text)
        width = min(5.6, n * .40)
        height = lambda u: 3.18 - .20 * (1 - (2 * u - 1) ** 2)
        x = lambda u: .30 + (u - .5) * width
        y = WALL_Y - .10
        cord([(x(i / 40) * 1, y, height(i / 40)) for i in range(41)], .010, felt("#d9cba8"), self.root)
        colours = ["#a8332f", "#2f6b4a", "#c08a2e"]
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            u = (i + .5) / n
            p = empty("flag", self.root, (x(u), y, height(u)))
            s = width / n * .47
            cut(blob([(-s, .02), (s, .02), (s * .96, -.26), (0, -.40), (-s * .96, -.26)], 2), colours[i % 3], p, -.03, stitch="#f3dfb0")
            letters(ch, .27, felt("#f6ecd2"), p, (0, -.045, -.17), font)

    def animate(self, t):
        for o, x, y, z, speed, phase in self.snow:
            o.location = (x + .10 * sin(t * .8 + phase), y, .6 + (z - t * speed) % 3.2)

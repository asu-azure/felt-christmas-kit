"""THE FILM. This is the file to change: who is in it, what happens, where the camera is.

Try a change with   uv run make.py still 5.0   before rendering everything.
"""
from math import pi, sin

from kit.craft import empty, glow, hide, keys, lerp, set_glow
from kit.puppet import LEG, Person
from kit.room import LAMP, TREE_TOP, Room
from kit.stage import Stage

# ---------------------------------------------------------------- settings
OUT_NAME = "christmas-clip.mp4"
SIZE = (1280, 536)      # wide cinema. Phone: (720, 1280). Square: (1000, 1000). Move the cameras in Film.frame too.
FINAL_WIDTH = 1920      # the finished video is scaled to this width
BANNER = "MERRY CHRISTMAS"  # letters on the garland; about 16 characters fit
DURATION = 12.0
SHOTS = {"wide": (0, 3.6), "gift": (3.6, 7.4), "star": (7.4, DURATION)}

# hair: short, bob, long. hat: santa, beanie, None. pattern: tree, stripes, heart, None.
# photo: a file in faces/ to sew a real face on, or None for the drawn face.
# crop: (centre x, centre y, width) of the face inside that photo, each from 0 to 1.
PEOPLE = {
    "a": dict(skin="#f0bd98", hair="short", hair_colour="#33241f", hair_thread="#7a5a4c", hat="santa",
              sweater="#8f302b", trim="#f3e6c8", pattern="tree", trousers="#3b4a63", trouser_thread="#8093b5", shoes="#4a3427",
              photo=None, crop=(.5, .45, .6)),
    "b": dict(skin="#f8c9a4", hair="bob", hair_colour="#5b3524", hair_thread="#a87657", hat="beanie", hat_colour="#c9923a",
              sweater="#2c5b49", trim="#f3e6c8", pattern="stripes", trousers="#7a4a3a", trouser_thread="#c39a80", shoes="#352b2b",
              photo=None, crop=(.5, .45, .6)),
}


def blink(t, offset=0.0, every=3.1):
    p = (t + offset) % every
    return abs(p - .09) / .09 if p < .18 else 1


class Film:
    def __init__(self, quality, faces_dir, work_dir, font, threads=0):
        self.stage = s = Stage(SIZE, quality, threads)
        self.room = Room(BANNER, font)
        self.a = Person("a", PEOPLE["a"], faces_dir, work_dir)
        self.b = Person("b", PEOPLE["b"], faces_dir, work_dir)
        self.gift, self.gift_lid = self.room.present(None, (0, 0, 0), .34, .28, "#c9923a", "#a8342f", lid=True)
        # lights: warm key from the left, blue night from the window, two warm lamps in the picture
        self.key = s.spot((-2.6, -4.6, 3.3), (.1, 0, .9), 430, (1, .74, .48), 42)
        self.moon = s.spot((1.85, 2.05, 2.3), (.2, -.6, .5), 210, (.42, .66, 1), 95, .3)
        s.spot((LAMP[0], LAMP[1], 1.75), (LAMP[0] - .3, LAMP[1] - .4, 0), 150, (1, .66, .34), 120)
        s.point((LAMP[0], LAMP[1] - .1, 2.05), 26, (1, .66, .34))
        s.area((2.6, -5, 1.4), (0, 0, 1), 26, (.45, .60, .85), 3)
        self.wash = s.spot((0, -.6, 3.5), (0, 2.4, 2.4), 70, (1, .68, .40), 110, .4)
        self.tree_light = s.point((-1.75, -.05, 1.3), 0, (1, .70, .38), .5)
        self.star_light = s.point((0, 0, -30), 0, (1, .78, .42), .08)

    def shot(self, t):
        return next((k for k, (a, b) in SHOTS.items() if a <= t < b), "star")

    def frame(self, t):
        """Put everything where it belongs at t seconds. Every value is worked out from t alone."""
        room, a, b, star = self.room, self.a, self.b, self.room.star
        shot = self.shot(t)
        room.animate(t)
        level = keys(t, (8.75, 0), (9.9, 1, "lin"))  # tree lights, top to bottom
        room.tree_lights(t, level)
        self.tree_light.data.energy = 34 * level
        self.wash.data.energy = 70 + 45 * level
        hide(star)
        set_glow("star", .4)
        self.star_light.data.energy = 0
        self.gift.location = (0, 0, -30)
        breathe = .010 * sin(t * 2 * pi * .8)

        if shot == "wide":
            # A hides a present and glances over; B watches the snow, then turns round
            q = t / 3.6
            look = keys(t, (.7, 0), (1.0, 1, "back"), (1.9, 1), (2.2, 0))
            turn = keys(t, (2.3, 0), (2.75, 1, "back"))
            a.pose(t, (-.60, 0, 0), yaw=6, squash=1 + breathe, head=(0, -3 * look, 26 * look), gaze=(26 * look, -4), open=blink(t, .6),
                   mouth="open" if 1.1 < t < 1.9 else "smile", brow=(.022 * look, 0), reach={"left": (.10, .16), "right": (-.10, .16)})
            b.pose(t, (.68, .12, 0), yaw=lerp(24, -14, turn), squash=1 - breathe, head=(0, 0, lerp(24, -18, turn)), gaze=(lerp(22, -26, turn), 6 * (1 - turn)),
                   open=blink(t, 1.9), mouth="smile" if t < 2.75 else "o", brow=(.02, 0))
            self.hold_gift(a, 0)
            self.stage.shoot(lerp((.55, -7.3, 1.75), (.20, -5.9, 1.45), q), lerp((.30, .5, 1.46), (.16, .4, 1.18), q), 35, focus=(0, 0, 1), fstop=4)

        elif shot == "gift":
            u = t - 3.6
            give = keys(u, (.35, 0), (.9, 1, "back"))
            opened = keys(u, (1.75, 0), (2.05, 1, "back"))
            rise = keys(u, (1.9, 0), (3.6, 1, "out"))
            up = keys(u, (2.0, 0), (2.5, 1))
            a.pose(t, (lerp(-.70, -.62, give), 0, 0), yaw=14, squash=1 + breathe + .05 * keys(u, (.2, 0), (.35, -1), (.6, 0)), head=(-4 * up, 3, lerp(20, 8, up)), gaze=(lerp(26, 14, up), 14 * up),
                   open=blink(t, .3), happy=1.0 < u < 1.7, mouth="smile" if u < 2.0 else "open", brow=(.02 * up, 0),
                   reach={"left": lerp((.10, .16), (.47, .17), give), "right": lerp((-.10, .16), (-.24, .02), keys(u, (.7, 0), (1.0, 1)))})
            b.pose(t, (.64, 0, 0), yaw=-14, squash=1 - breathe + .07 * keys(u, (1.75, 0), (1.95, 1), (2.4, 0)), head=(-4 * up, -3, lerp(-20, -8, up)), gaze=(lerp(-26, -14, up), lerp(-8, 14, up)),
                   open=1.12 * blink(t, 1.2), mouth="smile" if u < .8 else "o" if u < 2.4 else "open", brow=(.028, 0),
                   reach={"right": lerp((-.24, .02), (-.47, .17), keys(u, (.8, 0), (1.2, 1, "back"))), "left": lerp((.24, .02), (.12, .30), up)})
            self.hold_gift(a, 0)
            self.gift.location = lerp((-.70, -.40, LEG + .06), (0, -.36, LEG + .06), give)
            self.gift_lid.location = (0, 0, .28 * .78 + .30 * opened)
            self.gift_lid.location.x = .27 * opened
            self.gift_lid.rotation_euler = (0, .9 * opened, 0)
            if u > 1.85:
                hide(star, False)
                g = self.gift.location
                star.location = (g.x + .03 * sin(u * 4), g.y, g.z + .20 + .72 * rise)
                star.scale = (.45 + .25 * rise,) * 3
                self.shine(t, lerp(.12, .55, rise))
            self.stage.shoot(lerp((.01, -4.3, 1.24), (.01, -3.9, 1.30), u / 3.8), (.01, 0, lerp(1.0, 1.08, u / 3.8)), 40, focus=(0, -.1, 1), fstop=2.8)

        else:
            u = t - 7.4
            fly = keys(u, (.1, 0), (1.35, 1))
            hop = lambda s: .16 * max(0, sin(pi * (u - s) / .42)) if s < u < s + .42 else 0
            joy = keys(u, (1.4, 0), (1.7, 1, "back"))
            calm = keys(u, (2.9, 0), (3.5, 1))
            hide(star, False)
            start = (0, -.36, 1.40)
            star.location = lerp(start, TREE_TOP, fly)
            star.location.z += .55 * sin(pi * fly)
            star.rotation_euler = (0, 2 * pi * fly, 0)
            star.scale = (lerp(.7, 1, fly) + .22 * keys(u, (1.3, 0), (1.45, 1), (1.8, 0)),) * 3
            self.shine(t, .55 + .45 * fly)
            for p, x, side, s in ((a, -.58, 1, 1.45), (b, .60, -1, 1.55)):
                h = hop(s) + hop(s + .46)
                wave = .22 * sin(t * 15 + side) * joy * (1 - calm)
                cheer = (0, 1.80 + wave, .05)  # out to the sides, clear of the wide heads
                rest = (.05, .16, .2)
                follow = keys(u, (.1, 8 * side), (1.2, -24))
                inner = {"left" if side > 0 else "right": lerp((side * .30, .12), (side * .36, .26), calm)} if calm > .02 else {}
                p.pose(t, (x + side * .06 * calm, -.20 if p is b else 0, h), yaw=lerp(follow * .5, 5 * side, calm), lean=side * 3.5 * calm, squash=1 + .10 * (h > .02) + breathe * side,
                       head=(lerp(-4, 0, calm), side * 7 * calm, lerp(follow, 6 * side, calm)), gaze=(lerp(-24, 4 * side, calm), lerp(14, 0, calm)), open=blink(t, side),
                       happy=u > 3.1, mouth="o" if u < 1.45 else "open" if u < 3.6 else "smile", brow=(.025, 0),
                       left=lerp(rest, cheer, joy * (1 - calm)), right=lerp(rest, cheer, joy * (1 - calm)), legs=(.35 * h, -.35 * h), reach=inner)
            self.stage.shoot(lerp((-.10, -5.4, 1.45), (-.05, -6.9, 1.75), keys(u, (.2, 0), (4.6, 1))), lerp((-.30, .4, 1.40), (-.10, .5, 1.52), keys(u, (.2, 0), (3.2, 1))), 35, focus=(0, 0, 1), fstop=4)

    def hold_gift(self, person, turn):
        """Rest the present on both hands."""
        l, r = person.hand_position("left"), person.hand_position("right")
        self.gift.location = ((l.x + r.x) / 2, min(l.y, r.y) - .16, (l.z + r.z) / 2 - .10)
        self.gift.rotation_euler = (0, 0, .15 * turn)
        self.gift_lid.location = (0, 0, .28 * .78)
        self.gift_lid.rotation_euler = (0, 0, 0)

    def shine(self, t, k):
        set_glow("star", (.55 + .10 * sin(t * 7)) * k)
        self.star_light.data.energy = 9 * k
        self.star_light.location = self.room.star.location
        self.star_light.location.y -= .30

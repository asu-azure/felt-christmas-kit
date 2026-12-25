"""A flat felt person with joints. Looks come from the PEOPLE settings in film.py."""
import math
import random
from math import cos, pi, sin

from mathutils import Euler, Vector
from PIL import Image, ImageOps

from .craft import R, SKIN_SMOOTH, Polygon, blob, cut, ellipse, empty, rect, rounded, stroke, union

LEG, HEAD_Z, UPPER, FORE = .42, .60, .165, .15
BODY_W, HEAD_W, ELBOW_FORWARD = .25, .43, .15
TINY = (.0001,) * 3


def layer(k):
    """Depth of the k-th sheet of felt counted towards the camera."""
    return -k * .024


def crop_face(src, dst, crop):
    """Square crop of a photo. crop = (centre x, centre y, width), each 0..1 of the photo's width/height."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGBA")
    flat = Image.new("RGBA", im.size, (248, 193, 156, 255))
    flat.alpha_composite(im)
    cx, cy, w = crop[0] * im.width, crop[1] * im.height, crop[2] * im.width
    h = w * 1.12
    box = [round(v) for v in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)]
    dst.parent.mkdir(parents=True, exist_ok=True)
    flat.convert("RGB").crop(box).resize((900, 1008), Image.LANCZOS).save(dst)
    return dst


class Person:
    def __init__(self, name, look, faces_dir, work_dir):
        self.look = look
        self.skin = look["skin"]
        SKIN_SMOOTH.add(self.skin)
        self.root = empty(name)
        self.body = empty("body", self.root)
        self.head = empty("head", self.body, (0, 0, HEAD_Z))
        self.skull = empty("skull", self.head, (0, 0, .345))
        self.skull.scale = (1.12, 1, 1.12)
        self.face = empty("face", self.skull)
        self.legs, self.arms, self.eyes, self.brows, self.mouth = [], [], [], [], {}
        photo = look.get("photo") and faces_dir / look["photo"]
        self.photo = crop_face(photo, work_dir / f"{name}.png", look.get("crop", (.5, .45, .6))) if photo and photo.exists() else None
        self._torso()
        self._head()
        for side in (1, -1):
            self._arm(side)
            self._leg(side)

    # ------------------------------------------------------------ building
    def _torso(self):
        lk, b = self.look, self.body
        top, trim = lk["sweater"], lk["trim"]
        shape = blob([(-.15, .60), (0, .585), (.15, .60), (.235, .52), (.25, .35), (.275, .08), (0, .06), (-.275, .08), (-.25, .35), (-.235, .52)])
        cut(blob([(-.235, .12), (0, .10), (.235, .12), (.245, .0), (.235, -.09), (0, -.10), (-.235, -.09), (-.245, .0)]), lk["trousers"], b, layer(.5))
        cut(shape.buffer(.012), top, b, .010, fuzz=False)
        cut(shape, top, b, layer(1), stitch=trim)
        cut(rounded(0, .60, .17, .14, .03), self.skin, b, layer(.4))
        cut(rounded(0, .575, .25, .075, .035), trim, b, layer(1.7))
        cut(rounded(0, .085, .535, .07, .03), trim, b, layer(1.7))
        kind = lk.get("pattern")
        if kind == "tree":
            t = empty("motif", b, (0, layer(1.55), .33))
            cut(union([blob([(0, .15 - i * .065), (.05 + i * .025, .06 - i * .065), (-.05 - i * .025, .06 - i * .065)], 3) for i in range(3)]), "#2f6b45", t, 0, stitch="#a9d3a8")
            cut(rounded(0, -.115, .035, .05, .006), "#7a4a2a", t, .004, fuzz=False)
            for x, z in ((0, .145), (-.03, .03), (.035, .0), (-.045, -.055), (.02, -.06)):
                cut(ellipse(x, z, .012, .012), "#ffd76a", t, layer(.55), fuzz=False, thick=.012)
        elif kind == "stripes":
            for z in (.21, .30, .39, .48):
                cut(shape.buffer(-.012).intersection(rect(-.4, z - .016, .4, z + .016)), trim, b, layer(1.45), fuzz=False, thick=.02)
        elif kind == "heart":
            cut(blob([(0, .27), (.10, .37), (.075, .43), (0, .40), (-.075, .43), (-.10, .37)]), trim, b, layer(1.55), stitch=top)

    def _head(self):
        lk, h, f, skin = self.look, self.skull, self.face, self.skin
        hair, seam = lk["hair_colour"], lk["hair_thread"]
        style = lk["hair"]
        head = blob([(-.385, .04), (-.345, .24), (-.20, .36), (0, .40), (.20, .36), (.345, .24), (.385, .04), (.392, -.13), (.285, -.268), (0, -.322), (-.285, -.268), (-.392, -.13)])
        if style in ("long", "bob"):
            low = -.62 if style == "long" else -.33
            back = blob([(-.40, .10), (-.36, .30), (-.18, .42), (0, .445), (.18, .42), (.36, .30), (.42, .08), (.46, -.12), (.475, low * .6), (.44, low), (.20, low - .05), (-.20, low - .05), (-.44, low), (-.475, low * .6), (-.46, -.12)])
            cut(back, hair, h, .055, stitch=seam)
        for side in (-1, 1):
            cut(ellipse(side * .395, -.05, .055, .070), skin, h, 0)
        cut(head.buffer(.010), skin, h, .008)
        cut(head, skin, h, layer(1))
        if self.photo:  # a real face, printed on felt and sewn on
            oval = blob([(0, .245), (.20, .19), (.285, .04), (.275, -.13), (.17, -.265), (0, -.305), (-.17, -.265), (-.275, -.13), (-.285, .04), (-.20, .19)])
            cut(oval, skin, f, layer(1.35), stitch=lk.get("face_thread", "#fff3dc"), fuzz=False, photo=self.photo, thick=.02)
        else:
            self._drawn_face()
        if style == "short":
            top = head.buffer(.040).intersection(blob([(-.52, .02), (-.375, .06), (-.30, .175), (-.10, .235), (.12, .20), (.30, .10), (.375, .05), (.52, .02), (.52, .55), (0, .62), (-.52, .55)], 8))
            cut(top, hair, h, layer(4), stitch=seam)
        else:
            fringe = [(-.50, .0), (-.385, .02), (-.325, .125)] + [(-.28 + .07 * i, .155 + .018 * (i % 2)) for i in range(9)] + [(.325, .125), (.385, .02), (.50, .0), (.5, .6), (-.5, .6)]
            cut(head.buffer(.035).intersection(Polygon(fringe)), hair, h, layer(4), stitch=seam)
        self._hat(lk.get("hat"), h)

    def _drawn_face(self):
        f, ink = self.face, "#2a1a18"
        for side in (-1, 1):
            cut(ellipse(side * .282, -.145, .058, .038), self.look.get("cheeks", "#f5a08c"), f, layer(1.06), thick=.008, fuzz=False)
            rx, rz, x = .050, .064, side * .178
            eye = empty("eye", f, (x, 0, -.052))
            pupil = empty("pupil", eye)
            cut(ellipse(0, 0, rx, rz), ink, pupil, layer(1.12), fuzz=False, thick=.012)
            cut(ellipse(0, rz * .46, rx * .27, rx * .27), "#ffffff", pupil, layer(1.20), fuzz=False, thick=.006)
            w = rx * 1.15
            shut = empty("shut", f, (x, 0, -.052))
            cut(stroke([(w * sin(a), rx * .35 - rx * .62 * cos(a)) for a in [i * .24 for i in range(-5, 6)]], .0115), ink, shut, layer(1.12), fuzz=False, thick=.012)
            happy = empty("happy", f, (x, 0, -.052))
            cut(stroke([(w * sin(a), -rx * .45 + rx * .95 * cos(a)) for a in [i * .26 for i in range(-5, 6)]], .0125), ink, happy, layer(1.12), fuzz=False, thick=.012)
            self.eyes.append((eye, pupil, shut, happy, rx, rz))
            brow = empty("brow", f)
            cut(stroke([(-.034, -.005), (0, .006), (.034, -.005)], .0085), self.look.get("brow_colour", self.look["hair_colour"]), brow, layer(1.12), fuzz=False, thick=.010)
            self.brows.append((brow, side * .178, .075))
        cut(ellipse(0, -.092, .017, .012), self.look.get("nose", "#ea9c72"), f, layer(1.12), fuzz=False, thick=.008)
        self._mouths(-.150, .052, "#8f2f22")

    def _mouths(self, z, w, lip):
        dark, y = "#5b1524", layer(1.12)

        def shape(name):
            self.mouth[name] = empty("mouth_" + name, self.face, (0, 0, z))
            return self.mouth[name]
        line = lambda pts, name: cut(stroke(pts, .0105), lip, shape(name), y, fuzz=False)
        line([(w * .72 * sin(a), w * .36 - w * .62 * cos(a)) for a in [i * .26 for i in range(-5, 6)]], "smile")
        line([(-w * .5, 0), (0, .004), (w * .5, 0)], "flat")
        line([(-w * .6, -w * .2), (0, w * .18), (w * .6, -w * .2)], "frown")
        o = shape("open")
        s = blob([(-w, w * .22), (0, w * .1), (w, w * .22), (w * .72, -w * .5), (0, -w * .85), (-w * .72, -w * .5)])
        cut(s, dark, o, y, fuzz=False)
        cut(s.intersection(ellipse(0, -w * .85, w * .6, w * .5)).buffer(-.004), "#f0706c", o, layer(1.22), fuzz=False)
        cut(s.buffer(-.005).intersection(rect(-w, -w * .02, w, w)), "#ffffff", o, layer(1.22), fuzz=False)
        cut(ellipse(0, -w * .1, w * .36, w * .46), dark, shape("o"), y, fuzz=False)

    def _hat(self, kind, h):
        if kind == "santa":
            cone = blob([(-.36, .25), (-.31, .44), (-.12, .60), (.14, .66), (.36, .58), (.50, .40), (.55, .22), (.47, .20), (.40, .36), (.36, .25), (0, .30)], 8)
            cut(cone, "#a02526", h, layer(4.9), stitch="#f29a94")
            cut(cone, "#8a1f21", h, .05)
            cut(rounded(0, .275, .86, .125, .06), "#fbf6ea", h, layer(6.2), stitch="#d9cfb8")
            cut(ellipse(.51, .19, .085, .085), "#fbf6ea", h, layer(6.4))
        elif kind == "beanie":
            c = self.look.get("hat_colour", "#d8982c")
            dome = blob([(-.41, .23), (-.37, .44), (-.20, .57), (0, .60), (.20, .57), (.37, .44), (.41, .23), (0, .26)], 8)
            cut(dome, c, h, layer(4.9), stitch="#fff2cf")
            cut(dome, c, h, .05)
            cut(rounded(0, .255, .87, .12, .05), "#fbf6ea", h, layer(6.0), stitch=c)
            cut(ellipse(0, .64, .095, .09), "#fbf6ea", h, layer(5.4))

    def _arm(self, side):
        lk = self.look
        s = empty("shoulder", self.body, (side * .225, .042, .515))
        e = empty("elbow", s, (0, -.004, -UPPER))
        hand = empty("hand", e, (0, -.004, -FORE))
        cut(blob([(-.07, .03), (0, .055), (.07, .03), (.072, -.17), (0, -.19), (-.072, -.17)]), lk["sweater"], s, layer(.9))
        cut(stroke([(0, .0), (0, -.115)], .060), lk["sweater"], e, layer(.6))
        cut(rounded(0, -.125, .135, .055, .025), lk["trim"], e, layer(1.5))
        k = .95
        palm = blob([(-.040 * k, .012 * k), (.040 * k, .012 * k), (.064 * k, -.05 * k), (.050 * k, -.115 * k), (0, -.138 * k), (-.050 * k, -.115 * k), (-.064 * k, -.05 * k)])
        thumb = stroke([(-side * .035 * k, -.040 * k), (-side * .082 * k, -.066 * k)], .026 * k, 3)
        cut(union([palm, thumb]), self.skin, hand, layer(1.2))
        self.arms.append((s, e, hand))

    def _leg(self, side):
        h = empty("hip", self.root)
        h["x"] = side * .13
        cut(rounded(0, -.16, .175, .38, .03), self.look["trousers"], h, 0, stitch=self.look.get("trouser_thread"))
        shoe = blob([(-.09, -.325), (0, -.312), (.09, -.325), (.125, -.385), (.105, -.418), (-.105, -.418), (-.125, -.385)])
        cut(shoe, self.look["shoes"], h, layer(2))
        self.legs.append(h)

    # ------------------------------------------------------------ acting
    def pose(self, t, loc=(0, 0, 0), yaw=0, lean=0, squash=1, head=(0, 0, 0), gaze=(0, 0), open=1, happy=False,
             mouth="smile", brow=(0, 0), left=(0, .12, .15), right=(0, .12, .15), legs=(0, 0), crouch=0, lift=(0, 0), reach=None):
        """Place the puppet at time t.

        loc      feet position. yaw turns the body, head=(nod, tilt, turn), all in degrees.
        gaze     (-30..30, -18..18) where the eyes look. open 0..1.2, happy=True gives smiling eyes.
        mouth    smile, flat, frown, open, o. brow=(raise, tilt degrees).
        left/right  arm as (forward, outward, elbow[, twist]) in radians. "left" is on the right of the picture.
        reach    {"left": (x, z)} puts that hand at a point measured from the body centre and the hips instead.
        legs     swing of each leg; crouch 0..1; squash 1.1 = stretched, .9 = squashed.
        With a photo face, gaze, open, happy, mouth and brow have no effect.
        """
        jit = random.Random(f"{self.root.name} {round(t * 12)}")
        wob = lambda a: jit.uniform(-a, a)

        def soften(deg):  # a flat puppet can't really turn sideways, so big turns are eased
            n = round(deg / 180) * 180
            r = deg - n
            k = max(0, min(1, (abs(r) - 45) / 45))
            k = k * k * (3 - 2 * k)
            return deg - .72 * r * (1 - k), r
        body_turn, body_rest = soften(yaw)
        head_turn, head_rest = soften(head[2])
        self.root.location = loc
        self.root.rotation_euler = (0, 0, R(body_turn + wob(.5)))
        drop = -crouch * LEG
        self.body.location = (0, 0, LEG + drop)
        self.body.rotation_euler = (0, R(lean + wob(.35)), 0)
        self.body.scale = (1 / math.sqrt(squash), 1, squash)
        self.head.rotation_euler = Euler((R(head[0]) * .4, R(head[1] * 1.3 + wob(.7)), R(head_turn)), "XYZ")
        self.head.location.z = HEAD_Z - .0022 * max(0, head[0])
        slide = .5 if self.photo else 1
        self.face.location = (.115 * sin(R(max(-60, min(60, head_rest + body_rest * .6)))) * slide, 0, -.0016 * head[0] * slide)
        shut = open < .28
        for eye, pupil, closed, smiling, rx, rz in self.eyes:
            eye.scale = TINY if happy or shut else (1, 1, max(.3, min(1.25, 1 + (open - 1) * 1.6 if open > 1 else open)))
            closed.scale = (1, 1, 1) if shut and not happy else TINY
            smiling.scale = (1, 1, 1) if happy else TINY
            pupil.location = (rx * .75 * max(-1, min(1, gaze[0] / 30)), 0, rz * .55 * max(-1, min(1, gaze[1] / 18)))
        for name, o in self.mouth.items():
            o.scale = (1, 1, 1) if name == mouth else TINY
        for (b, x, z), side in zip(self.brows, (-1, 1)):
            b.location = (x, 0, z + brow[0] * .7)
            b.rotation_euler = (0, -side * R(brow[1]), 0)
        reach = reach or {}
        self._solve(0, 1, left, reach.get("left"))
        self._solve(1, -1, right, reach.get("right"))
        for i, h in enumerate(self.legs):
            h.location = (h["x"], .012, LEG + drop)
            h.rotation_euler = (0, legs[i] * .75, 0)
            h.scale = (1, 1, max(.15, 1 - crouch - lift[i]))

    def _solve(self, i, side, arm, target):
        """Bend one arm so the hand lands on target and the elbow stays outside the body."""
        s, e, hand = self.arms[i]
        if target:
            tx, tz = target[0] - s.location.x, target[1] - s.location.z
        else:
            fwd, out, bend = arm[:3]
            twist = arm[3] if len(arm) > 3 else 0
            m = Euler((-fwd, -side * out, 0)).to_matrix()
            a = m @ Vector((0, 0, -UPPER))
            b = a + m @ (Euler((-bend, twist * side, 0)).to_matrix() @ Vector((0, 0, -FORE)))
            tx, tz = b.x, b.z
            if b.y < -.12:  # reaching forward reads as reaching inward
                tx -= side * min(.12, (-b.y - .12) * .35)
        width = BODY_W if s.location.z + tz < HEAD_Z - .02 else HEAD_W
        front = max(0, min(1, (width + .07 - abs(s.location.x + tx)) / .09))
        e.location.y = -.004 - ELBOW_FORWARD * front
        d = max(.11, min(UPPER + FORE - .002, math.hypot(tx, tz)))
        th = math.atan2(-tx, -tz) - side * math.acos(max(-1, min(1, (UPPER ** 2 + d * d - FORE ** 2) / (2 * UPPER * d))))
        th = (th + pi) % (2 * pi) - pi
        th += (-side * (R(38) if tz < -.02 else R(62)) - th) * front
        ex, ez = -UPPER * sin(th), -UPPER * cos(th)
        n = math.hypot(tx, tz)
        f = min(1, (UPPER + FORE) / n) if n > 0 and front < .01 else 1
        vx, vz = tx * f - ex, tz * f - ez
        length = max(.6 * FORE, min((3.2 if target else 2.1) * FORE, math.hypot(vx, vz)))
        s.rotation_euler = (0, th, 0)
        e.rotation_euler = (0, math.atan2(-vx, -vz) - th, 0)
        e.scale = (1, 1, length / FORE)
        hand.scale = (1, 1, FORE / length)

    def hide(self):
        self.root.location = (0, 0, -30)

    def hand_position(self, which):
        """World position of the "left" or "right" hand after pose()."""
        import bpy
        bpy.context.view_layer.update()
        return self.arms[0 if which == "left" else 1][2].matrix_world.translation.copy()

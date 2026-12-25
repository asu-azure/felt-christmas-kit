"""The felt look: materials, cut-out sheets and small mesh helpers.

Axes: x is right, y goes away from the camera, z is up. Flat pieces are drawn as
shapely shapes in (x, z) and get a little thickness along y. Smaller y = closer.
"""
import math
import random

import bpy
from mathutils import Vector
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect  # rect(x0, z0, x1, z1)
from shapely.ops import unary_union as union

R = math.radians
SKIN_SMOOTH = set()  # colours drawn as smooth felt (skin): weaker texture, no stray fibres
_materials = {}
_rng = random.Random(11)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()
    _rng.seed(11)


# ---------------------------------------------------------------- materials
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def _noise(nt, scale, detail, rough):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    c = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(c.outputs["Object"], n.inputs["Vector"])
    return n.outputs[0]


def _fabric(nt, amount, bump_strength, scale):
    """Shared weave: returns (brightness factor socket, bump normal socket)."""
    spread = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(_noise(nt, 75 * scale, 6, .75), spread.inputs[0])
    for i, v in enumerate((.3, .7, 1 - amount, 1 + amount)):
        spread.inputs[i + 1].default_value = v
    bump = nt.nodes.new("ShaderNodeBump")
    nt.links.new(_noise(nt, 95 * scale, 4, .8), bump.inputs["Height"])
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = .03
    return spread.outputs[0], bump.outputs[0]


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def felt(colour, scale=1.5):
    """Wool felt in any #rrggbb colour."""
    key = ("felt", colour, scale)
    if key in _materials:
        return _materials[key]
    m, nt, b = _new("felt" + colour)
    skin = colour in SKIN_SMOOTH
    factor, normal = _fabric(nt, .17 if skin else .26, .42 if skin else .80, scale)
    c = rgba(colour)
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    mul.inputs[0].default_value = c[:3]
    nt.links.new(factor, mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    nt.links.new(normal, b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .92
    b.inputs["Specular IOR Level"].default_value = .05
    b.inputs["Sheen Weight"].default_value = .9
    b.inputs["Sheen Roughness"].default_value = .45
    b.inputs["Sheen Tint"].default_value = tuple(min(1, x * .6 + .35) for x in c[:3]) + (1,)
    _materials[key] = m
    return m


def printed(path, scale=1.5):
    """A photo printed on felt. Used for the real-face patch."""
    key = ("printed", str(path))
    if key in _materials:
        return _materials[key]
    m, nt, b = _new("printed")
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(str(path), check_existing=True)
    img.extension = "EXTEND"
    factor, normal = _fabric(nt, .07, .28, scale)
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(img.outputs["Color"], mul.inputs[0])
    nt.links.new(factor, mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    nt.links.new(normal, b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .9
    b.inputs["Specular IOR Level"].default_value = .05
    _materials[key] = m
    return m


def glow(name, colour, strength):
    """Something that shines by itself. Change strength later with set_glow(name, value)."""
    key = ("glow", name)
    if key in _materials:
        return _materials[key]
    m, _, b = _new("glow_" + name)
    b.inputs["Base Color"].default_value = rgba(colour)
    b.inputs["Emission Color"].default_value = rgba(colour)
    b.inputs["Emission Strength"].default_value = strength
    m.cycles.emission_sampling = "NONE"
    _materials[key] = m
    return m


def set_glow(name, strength):
    nodes = _materials[("glow", name)].node_tree.nodes
    nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


# ---------------------------------------------------------------- objects
def link(obj, parent=None, loc=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    if loc is not None:
        obj.location = loc
    return obj


def empty(name, parent=None, loc=(0, 0, 0)):
    return link(bpy.data.objects.new(name, None), parent, loc)


def hide(obj, hidden=True):
    """Shrink out of sight. Only for objects whose normal scale is 1."""
    obj.scale = (.0001,) * 3 if hidden else (1, 1, 1)


def mesh(name, verts, faces, mats, parent=None, loc=(0, 0, 0), smooth=True, face_mats=None, bevel=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(m)
    if face_mats:
        me.polygons.foreach_set("material_index", face_mats)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = link(bpy.data.objects.new(name, me), parent, loc)
    if bevel:
        d = o.modifiers.new("bevel", "BEVEL")
        d.width, d.segments, d.limit_method = bevel, 3, "ANGLE"
    return o


def ball(r, mat, parent=None, loc=(0, 0, 0), seg=20):
    r = (r, r, r) if isinstance(r, (int, float)) else r
    n = seg // 2
    verts = [(0, 0, r[2])]
    for i in range(1, n):
        a = math.pi * i / n
        verts += [(r[0] * math.sin(a) * math.cos(2 * math.pi * j / seg),
                   r[1] * math.sin(a) * math.sin(2 * math.pi * j / seg), r[2] * math.cos(a)) for j in range(seg)]
    verts.append((0, 0, -r[2]))
    ring = lambda i, j: 1 + (i - 1) * seg + j % seg
    faces = [(0, ring(1, j), ring(1, j + 1)) for j in range(seg)]
    faces += [(ring(i, j), ring(i + 1, j), ring(i + 1, j + 1), ring(i, j + 1)) for i in range(1, n - 1) for j in range(seg)]
    faces += [(len(verts) - 1, ring(n - 1, j + 1), ring(n - 1, j)) for j in range(seg)]
    return mesh("ball", verts, faces, mat, parent, loc)


def block(size, mat, parent=None, loc=(0, 0, 0), bevel=.03):
    x, y, z = [s / 2 for s in size]
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh("block", v, f, mat, parent, loc, bevel=bevel)


def lathe(profile, mat, parent=None, loc=(0, 0, 0), seg=36):
    """Turned shape. profile = [(radius, z), ...] from bottom to top."""
    v = [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for r, z in profile for j in range(seg)]
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
         for i in range(len(profile) - 1) for j in range(seg)]
    return mesh("lathe", v, f, mat, parent, loc)


def cord(points, radius, mat, parent=None, loc=(0, 0, 0), seg=6):
    """Thin round string through 3D points."""
    p = [Vector(q) for q in points]
    v, f = [], []
    for i, q in enumerate(p):
        d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        u = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
        w = d.cross(u)
        v += [q + radius * (u * math.cos(2 * math.pi * j / seg) + w * math.sin(2 * math.pi * j / seg)) for j in range(seg)]
    for i in range(len(p) - 1):
        f += [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for j in range(seg)]
    return mesh("cord", v, f, mat, parent, loc)


def letters(text, size, mat, parent, loc, font, depth=.012):
    c = bpy.data.curves.new("letters", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = text, size, depth, "CENTER", "CENTER"
    c.font = bpy.data.fonts.load(str(font), check_existing=True)
    c.materials.append(mat)
    o = link(bpy.data.objects.new("letters", c), parent, loc)
    o.rotation_euler = (R(90), 0, 0)
    return o


# ---------------------------------------------------------------- 2D shapes
def ellipse(x, z, rx, rz, turn=0):
    e = affinity.scale(Point(0, 0).buffer(1, 24), rx, rz)
    return affinity.translate(affinity.rotate(e, turn, origin=(0, 0)), x, z)


def rounded(x, z, w, h, r):
    """Rounded rectangle centred on (x, z)."""
    r = min(r, w / 2 - .001, h / 2 - .001)
    return rect(x - w / 2 + r, z - h / 2 + r, x + w / 2 - r, z + h / 2 - r).buffer(r, 7)


def _spline(pts, k, closed):
    p = [Vector((q[0], q[1])) for q in pts]
    n, out = len(p), []
    for i in range(n if closed else n - 1):
        a, b, c, d = [p[(i + j) % n] if closed else p[max(0, min(n - 1, i + j))] for j in (-1, 0, 1, 2)]
        for q in range(k):
            t = q / k
            v = .5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
            out.append((v.x, v.y))
    if not closed:
        out.append(tuple(p[-1]))
    return out


def blob(pts, k=6):
    """Smooth closed shape through the points."""
    return Polygon(_spline(pts, k, True)).buffer(0)


def stroke(pts, width, k=6):
    """Smooth line through the points; width is half the thickness."""
    return LineString(_spline(pts, k, False)).buffer(width)


# ---------------------------------------------------------------- the felt cut-out
def cut(shape, colour, parent, depth=0, loc=(0, 0), thick=.034, stitch=None, fuzz=True, photo=None):
    """One sheet of felt. depth is the y of its front face (more negative = closer).

    colour: '#rrggbb' or a material. stitch: thread colour or None.
    photo: image path; the image is stretched over the shape's bounding box.
    """
    mat = felt(colour) if isinstance(colour, str) else colour
    root = empty("cut", parent, (loc[0], 0, loc[1]))
    bx0, bz0, bx1, bz1 = shape.bounds
    for g in [shape] if shape.geom_type == "Polygon" else list(shape.geoms):
        g = Polygon(g.exterior).simplify(.0009)
        if g.area < 1e-5:
            continue
        bv = min(.011, .3 * g.area / g.length)
        ring = list(g.exterior.coords)[:-1]
        if not g.exterior.is_ccw:
            ring.reverse()
        n, inner = len(ring), []
        for i in range(n):
            a, b, c = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
            d = (b - a).normalized() + (c - b).normalized()
            d = d.normalized() if d.length > 1e-6 else Vector((1, 0))
            inner.append((b.x - d.y * bv, b.y + d.x * bv))
        verts = [(x, depth, z) for x, z in inner] + [(x, depth + bv, z) for x, z in ring]
        verts += [(x, depth + thick - bv, z) for x, z in ring] + [(x, depth + thick, z) for x, z in inner]
        faces = [tuple(range(n)), tuple(range(4 * n - 1, 3 * n - 1, -1))]
        faces += [(r * n + i, (r + 1) * n + i, (r + 1) * n + (i + 1) % n, r * n + (i + 1) % n) for r in range(3) for i in range(n)]
        mats = [printed(photo), mat] if photo else [mat]
        o = mesh("felt", verts, faces, mats, root, smooth=False, face_mats=[0] + [1] * (len(faces) - 1) if photo else None)
        o.data.polygons.foreach_set("use_smooth", [False, False] + [True] * (len(faces) - 2))
        if photo:
            uv = o.data.uv_layers.new(name="photo")
            for loop in o.data.loops:
                x, _, z = o.data.vertices[loop.vertex_index].co
                uv.data[loop.index].uv = ((x - bx0) / (bx1 - bx0), (z - bz0) / (bz1 - bz0))
        if fuzz and colour not in SKIN_SMOOTH and g.length > .12:
            _fibres(g, mat, root, depth, thick)
        if stitch:
            _stitches(g, stitch, root, depth)
    return root


def _fibres(g, mat, root, depth, thick):
    ext, verts, faces = g.exterior, [], []
    out = 1 if ext.is_ccw else -1
    count = int(ext.length / .0045)
    for i in range(count):
        s = i * ext.length / count
        p, q = ext.interpolate(s), ext.interpolate((s + .004) % ext.length)
        t = Vector((q.x - p.x, q.y - p.y))
        if t.length < 1e-6:
            continue
        t.normalize()
        d = (Vector((t.y, -t.x)) * out + t * _rng.uniform(-1.1, 1.1)).normalized() * _rng.uniform(.004, .017)
        y, w, k = depth + _rng.uniform(.004, thick * .8), t * .0009, len(verts)
        verts += [(p.x - w.x, y, p.y - w.y), (p.x + w.x, y, p.y + w.y), (p.x + d.x, y + _rng.uniform(-.008, .004), p.y + d.y)]
        faces.append((k, k + 1, k + 2))
    mesh("fibres", verts, faces, mat, root, smooth=False)


def _stitches(g, colour, root, depth):
    seam = g.buffer(-.02 if g.area > .03 else -.010)
    verts, faces = [], []
    for h in [seam] if seam.geom_type == "Polygon" else list(seam.geoms):
        if h.is_empty:
            continue
        ext = h.exterior
        count = max(3, int(ext.length / .045))
        for i in range(count):
            s = i * ext.length / count
            a, b = ext.interpolate(s), ext.interpolate(s + .026)
            a, b = Vector((a.x, a.y)), Vector((b.x, b.y))
            d = b - a
            if d.length < .008:
                continue
            d.normalize()
            u, k = Vector((-d.y, d.x)) * .0048, len(verts)
            for lift, p in ((0, a), (.3, a + d * .004), (1, (a + b) / 2), (.3, b - d * .004), (0, b)):
                for c in (-1, 0, 1):
                    q = p + u * c * (.6 + .4 * lift)
                    verts.append((q.x, depth - .0065 * lift * (1 - .45 * abs(c)) + .001, q.y))
            faces += [(k + r * 3 + c, k + r * 3 + c + 1, k + r * 3 + c + 4, k + r * 3 + c + 3) for r in range(4) for c in (0, 1)]
    mesh("stitches", verts, faces, felt(colour, 3), root)


# ---------------------------------------------------------------- timing
def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * k


def _ease(k, kind):
    if kind == "lin":
        return k
    if kind == "in":
        return k * k
    if kind == "out":
        return 1 - (1 - k) ** 2
    if kind == "back":  # overshoots a little, good for pops
        k -= 1
        return 1 + 2.9 * k ** 3 + 1.9 * k * k
    return k * k * (3 - 2 * k)


def keys(t, *frames):
    """Value at time t. frames: (seconds, value[, easing into this key]).

    easing: 'lin', 'in', 'out', 'back', or nothing for smooth.
    """
    if t <= frames[0][0]:
        return frames[0][1]
    for a, b in zip(frames, frames[1:]):
        if t <= b[0]:
            return lerp(a[1], b[1], _ease((t - a[0]) / max(b[0] - a[0], 1e-6), b[2] if len(b) > 2 else ""))
    return frames[-1][1]

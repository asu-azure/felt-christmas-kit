"""Lights, camera and render settings."""
import os

import bpy
from mathutils import Vector

from .craft import R, link

LOOK = {
    # quality: (percent of full size, light samples). More samples = cleaner and slower.
    "preview": (50, 6),
    "film": (100, 10),
}


def pick_device(use_gpu):
    """Turn on the graphics card for Cycles when there is one. Returns its name or None."""
    if not use_gpu:
        return None
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            found = [d for d in prefs.get_devices_for_type(kind) if d.type != "CPU"]
        except (TypeError, ValueError, RuntimeError):
            continue
        if found:
            for d in prefs.devices:
                d.use = d.type != "CPU"
            return f"{found[0].name} ({kind})"
    prefs.compute_device_type = "NONE"
    return None


class Stage:
    def __init__(self, size, quality, threads=0):
        s = self.scene = bpy.context.scene
        percent, samples = LOOK[quality]
        s.render.engine = "CYCLES"
        w = bpy.data.worlds.new("world")
        s.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.085, .115, .165, 1), 1
        w.cycles.sampling_method = "NONE"
        self.lens = bpy.data.cameras.new("camera")
        self.camera = link(bpy.data.objects.new("camera", self.lens))
        self.lens.clip_end = 100
        s.camera = self.camera
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = "AgX - Medium High Contrast"
        s.view_settings.exposure = 1.35
        r = s.render
        r.resolution_x, r.resolution_y = size
        r.resolution_percentage = percent
        r.image_settings.file_format = "JPEG"
        r.image_settings.quality = 95
        if threads:
            r.threads_mode, r.threads = "FIXED", threads
        self.device = pick_device(os.environ.get("KIT_GPU") == "1")
        c = s.cycles
        c.device = "GPU" if self.device else "CPU"
        c.samples, c.use_adaptive_sampling = samples, False
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 3, 1, 1, 0
        c.transparent_max_bounces = 4
        c.caustics_reflective = c.caustics_refractive = False
        c.sample_clamp_indirect, c.sample_clamp_direct = 1.5, 6
        c.use_denoising, c.denoising_quality, c.denoising_prefilter = True, "BALANCED", "FAST"

    def _aim(self, o, loc, target):
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    def spot(self, loc, target, watts, colour, angle=50, soft=.12):
        d = bpy.data.lights.new("spot", "SPOT")
        d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = watts, colour, R(angle), .8, soft
        return self._aim(link(bpy.data.objects.new("spot", d)), loc, target)

    def area(self, loc, target, watts, colour, size):
        d = bpy.data.lights.new("area", "AREA")
        d.energy, d.color, d.size = watts, colour, size
        o = self._aim(link(bpy.data.objects.new("area", d)), loc, target)
        o.visible_camera = False
        return o

    def point(self, loc, watts, colour, soft=.25):
        d = bpy.data.lights.new("point", "POINT")
        d.energy, d.color, d.shadow_soft_size = watts, colour, soft
        return link(bpy.data.objects.new("point", d), None, loc)

    def shoot(self, loc, target, lens, focus=None, fstop=2.8):
        """Put the camera at loc looking at target. lens in mm; lower fstop = blurrier background."""
        loc, target = Vector(loc), Vector(target)
        self._aim(self.camera, loc, target)
        self.lens.lens = lens
        self.lens.dof.use_dof = True
        forward = (target - loc).normalized()
        self.lens.dof.focus_distance = (Vector(focus or target) - loc).dot(forward)
        self.lens.dof.aperture_fstop = fstop * .17  # the set is a miniature, so scale the blur down to match

    def save(self, path):
        self.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

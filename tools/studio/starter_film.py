"""SONG_TITLE: the starter film. Replace this scene with the song's own world; keep the shape of the file.

This is a small, complete film in real 3D (Blender Cycles) that follows the same contract as Songs 3, 4, 6 and 7, so
every tool in the studio and every render machine can use it unchanged:

    FPS, TOTAL, FADE_END          the clock
    build(options)                builds the scene once; returns (scene, film, motion, particles)
    film.frame(seconds)           poses everything for one moment, from the song clock only (no memory of the last frame)

What the starter shows, in 30 seconds: nine lights in the campaign's nine colours arrive one after another, a gold
light travels to a folded paper heart, the heart answers by lighting, one expression is written in its own colour
and stays readable, and the camera never stops. It uses the shared kit (kit.py, passes.py) and the learned effects
(fx.py). No people, no hands, no pictures: everything is geometry and light.

    blender -b -P engine/blender/sNN_film.py -- --times 9,14 --outdir stills
    python3 tools/studio/studio.py still NN --at 14 --here
    python3 tools/studio/studio.py check NN --here

Before any long render: studio.py check, then studio.py sheet, then a clip, then Anthony's word.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fx  # noqa: E402
import kit  # noqa: E402
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402

FPS = 60
TOTAL = 30.0
FADE_END = TOTAL               # a full film sets this where its own ending takes over (see Song 4's film)

# The campaign's nine expressions and their colours (heavenlymotherslove.org, style.css --rainbow1 to 9).
NINE = {"Greeting": "#FF4B5A", "Gratitude": "#FFAF4C", "Apology": "#FFCD01", "Inclusiveness": "#28BB4A",
        "Concession": "#3DB4FF", "Respect": "#637AFF", "Encouragement": "#A768FF", "Consideration": "#FF56AA",
        "Compliment": "#304D9B"}
EXPRESSION = "Gratitude"       # the expression this starter writes; a song uses its own, in the order of its music

# Every moment is named and timed here, from the music (fx.Cues can snap them to the song's real downbeats).
CUES = fx.Cues(lights=2.0, comet=6.6, arrive=9.0, word=11.0, small=13.2, leave=21.0)
HEART = Vector((0.0, 0.0, 0.62))
ss = fx.ss


def loud(t):
    """How strong the music is, 0 to 1. A song reads this from its music plan (project-docs/concert-bible/songs)."""
    return 0.35 + 0.65 * ss(CUES.at("arrive"), CUES.at("word") + 2.0, t) * (1 - 0.5 * ss(24.0, TOTAL, t))


def cam_at(t):
    """Where the camera is and what it looks at. It never stops: a slow arc with a gentle rise and a slow push in."""
    u = t / TOTAL
    a = math.radians(-24 + 42 * (u * u * (3 - 2 * u) * 0.5 + u * 0.5))
    r = 3.5 - 0.7 * u
    return (Vector((r * math.sin(a), -r * math.cos(a), 0.78 + 0.34 * u)),
            Vector((0.0, 0.0, 0.84 + 0.08 * math.sin(math.tau * t / 23.0))))


def comet_path(t):
    """The gold light's road to the heart: a soft curve that arrives at the cue and waits there."""
    u = min(1.0, max(0.0, (t - CUES.at("comet")) / (CUES.at("arrive") - CUES.at("comet"))))
    u = u * u * (3 - 2 * u)
    a, b, c = Vector((-3.4, 2.6, 2.3)), Vector((-0.9, 0.9, 2.0)), HEART + Vector((0, -0.03, 0.12))
    p = a.lerp(b, u).lerp(b.lerp(c, u), u)
    return (p.x, p.y, p.z)


class Film:
    def __init__(self, samples):
        self.sc = bpy.context.scene
        self.depth_composite = False
        kit.night_sky(self.sc, top="#0A0920", mid="#1B1840", horizon="#4E3A5C", strength=0.55, stars=0.5)
        eye, target = cam_at(0.0)
        self.cam = kit.camera(eye, target, lens=40, fstop=4.0, name="Camera")

        # the ground: dark and a little glossy, so every light has a reflection
        floor = bpy.data.meshes.new("Floor")
        floor.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        floor.materials.append(fx.paper("Floor", "#0C0B1D", rough=0.16))
        fx.link(bpy.data.objects.new("Floor", floor))

        # the hero: a folded paper heart, lit so the fold reads (video 08's three lights)
        self.heart_mat = fx.paper("Heart paper", "#FFE6C8", glow=0.0, rough=0.55)
        self.heart = fx.paper_heart("Paper heart", size=0.36, mat=self.heart_mat)
        self.heart.location = HEART
        fx.three_light(HEART, self.cam, key=240.0)
        side = bpy.data.lights.new("Side light on the fold", "AREA")
        side.size, side.color = 0.5, tuple(fx.rgb("#FFD2A0"))
        self.side = fx.link(bpy.data.objects.new("Side light on the fold", side))
        self.side.location = HEART + Vector((-1.5, -1.3, 0.5))
        self.side.rotation_euler = (HEART - self.side.location).to_track_quat("-Z", "Y").to_euler()
        self.patch, self.patch_power = fx.glow_patch("Warmth behind the heart", "#FFB877", 0.0)
        self.patch.location = HEART + Vector((0, 1.6, 0.25))
        self.patch.scale = (2.4, 1, 1.5)

        # the nine colours: nine small lights on a ring, each arriving while the last is still rising (video 07)
        ang = np.linspace(0, math.tau, 9, endpoint=False) + 0.35
        self.ring_home = np.stack([1.05 * np.sin(ang), 0.15 + 0.8 * np.cos(ang), np.full(9, 0.2)], axis=1)
        self.ring_cols = np.array([fx.rgb(c) for c in NINE.values()])
        self.ring = fx.Lights("Nine colours", self.ring_home, 0.026, strength=9.0, round=True)
        self.ring_starts = fx.stagger(9, CUES.at("lights"), 0.42)
        self.chosen = list(NINE).index(EXPRESSION)

        # the light that goes somewhere, and the glint where it lands
        self.comet = fx.Comet("Gold light", comet_path, "#FFD27A", head=0.026, seconds=1.0)
        self.glint = fx.Stars("Arrival glint", [HEART + Vector((0, -0.05, 0.12))], 0.16, fx.rgb("#FFE2A8"), self.cam,
                              eight=True)

        # sparkle in three sizes, far behind, following the music
        self.sparkle, self.sparkle_update = fx.sparkle_tiers(
            "Sparkle", (-4.5, 1.8, 0.25), (4.5, 7.5, 3.4), ["#FFE9C4", "#FFB8C6", "#C8B6FF", "#A9E5C0", "#FFD9A0"],
            far=30, fine=210, seed=11)

        # the words: the expression in its own colour, then one small line; both stay for more than four seconds
        serif = kit.FONTS / "cormorant-garamond-latin-600-normal.ttf"
        sans = kit.FONTS / "jost-latin-400-normal.ttf"
        self.word = fx.Line("Word " + EXPRESSION, EXPRESSION, serif, 0.21, (0.0, 0.25, 1.27),
                            core=NINE[EXPRESSION], accent="#FFF4E4", strength=3.2)
        self.small = fx.Line("Meaning line", "Thank you", sans, 0.085, (0.0, 0.25, 1.06),
                             core="#FFF4E4", accent=NINE[EXPRESSION], strength=2.4, spacing=1.12)

    # ------------------------------------------------------------------------------------------- render extras
    def motion_blur(self):
        return Shutter(self.sc, FPS, [self.heart, self.cam])

    def instance_particles(self):
        return None                # a song that wants the shared colour particles builds particles.Field here

    def update_particles(self, t, field):
        pass

    def select_emitters(self):
        """The lights the finishing glow should bloom (the --glow pass): the comet as the hero, then the ring."""
        passes.emitter(self.comet.lights.ob.data.materials[0], hero=True)
        passes.emitter(self.ring.ob.data.materials[0])

    # ------------------------------------------------------------------------------------------- one moment
    def frame(self, t):
        eye, target = cam_at(t)
        self.cam.location = eye
        self.cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.dof.focus_distance = (HEART - eye).length
        bpy.context.view_layer.update()

        # the nine lights rise in turn, breathe slowly, and step back for the chosen one while its word is up
        rise = np.array([ss(s, s + 1.3, t) for s in self.ring_starts])
        pos = self.ring_home.copy()
        pos[:, 2] += 0.16 * rise + 0.025 * np.sin(math.tau * (t / 7.0 + np.arange(9) / 9.0))
        self.ring.place(pos)
        reading = ss(CUES.at("word"), CUES.at("word") + 1.5, t) * (1 - ss(CUES.at("leave"), CUES.at("leave") + 1.5, t))
        self.ring.colour(self.ring_cols, rise * np.array(fx.spotlight(9, self.chosen, reading, dim=0.3)))

        # the gold light travels, lands, and hands its light to the heart
        arrive = CUES.at("arrive")
        self.comet.frame(t, gain=ss(CUES.at("comet") - 0.2, CUES.at("comet") + 0.2, t) * (1 - ss(arrive, arrive + 0.9, t)),
                         widen=1.0 + 1.5 * ss(arrive - 0.8, arrive, t))
        self.glint.face(self.cam)
        self.glint.gain(np.array([ss(arrive - 0.15, arrive + 0.1, t) * (1 - ss(arrive + 0.2, arrive + 1.4, t))]))
        warm = ss(arrive, arrive + 1.6, t)
        self.heart_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.22 * warm
        self.side.data.energy = 14.0 + 46.0 * warm
        self.patch_power.default_value = 1.1 * warm * (0.85 + 0.15 * math.sin(math.tau * t / 9.0))
        self.heart.rotation_euler = (0, 0, math.radians(7) * math.sin(math.tau * t / 17.0))

        # sparkle follows the music; each light keeps its own slow twinkle
        self.sparkle_update(t, level=loud(t))

        # the words
        self.word.write(t, CUES.at("word"), seconds=1.6)
        self.word.leave(t, CUES.at("leave"))
        self.small.write(t, CUES.at("small"), seconds=1.2)
        self.small.leave(t, CUES.at("leave") + 0.5)      # the big line leaves first, the small one after (video 11)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--outdir", default="frames")
    p.add_argument("--scale", type=float, default=0.75)     # rendered at 1440x810, scaled to 1920x1080 on encode
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--times", default="", help="comma-separated seconds instead of a frame range (review stills)")
    p.add_argument("--glow", action="store_true", help="export selected HDR emitters")
    p.add_argument("--depth", action="store_true", help="export Z and leave the world handoff to the compositor")
    p.add_argument("--motion-blur", action="store_true", help="enable a 180 degree Cycles shutter")
    p.add_argument("--instances", action="store_true", help="enable the expression colour particle instances")
    return p.parse_args(a)


def build(a):
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    sc.cycles.seed = 7
    sc.render.fps = FPS
    sc.render.use_persistent_data = not a.motion_blur
    sc.render.image_settings.color_depth = "8"
    film = Film(a.samples)
    film.depth_composite = a.depth
    if a.glow or a.depth:
        passes.setup(sc, glow=a.glow, depth=a.depth)
    if a.glow:
        film.select_emitters()
    motion = film.motion_blur() if a.motion_blur else None
    particles = film.instance_particles() if a.instances else None
    return sc, film, motion, particles


def main():
    a = args()
    passes.render_range(a, FPS, TOTAL + 1.0 if a.depth else FADE_END, build)


if __name__ == "__main__":
    main()

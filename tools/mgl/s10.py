"""Our Mother Saves the World (Song 10): a choir and orchestra of light, and the Earth receiving their light.

A round deck of midnight stone and gold floats in orbit on the night side of the Earth. On it an
orchestra sits in a fan round its conductor and a choir stands on four curved steps: every
player and singer is a body of thousands of glittering grains (robes, sleeves, folders, violins,
cellos, a harp, trumpets, music stands with their small lamps). The sections light up with the
music; their light leaves them as comets and ribbons that climb to the Earth, come in low over
the sea and land on a coast. From each landing the light spreads coast by coast and city by city
in the nine colours and gold, and crosses the oceans in arcs. At the last climax the sun rises
over the Earth's rim; the light the Earth received lifts off as two hearts that hold it, the
Earth becomes the emblem's globe and the sky turns to the pastel day.

Everything is a plain function of the time. The Earth's maps are small baked files in
data/s10 (Natural Earth, public domain; see SOURCES.txt there).
"""
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image, ImageFilter
import kit
import lettering
import s10_principals
from stars import NINE, NAMES, rgb, DUST_VERT, DUST_FRAG, RAYS_FRAG

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
DATA = Path(__file__).resolve().parent / "data" / "s10"

DECK, TREAD, RISER, HULL, GOLD = 0, 1, 2, 3, 4
BODY, STOLE, THING, LAMP, VOICE = 0, 1, 2, 3, 4

# ------------------------------------------------------------------ the Earth's turning

def turn_matrix(earth, t):
    """The Earth's own frame to the world at a time: spin about its axis, the axis tipped toward the stage."""
    lon = earth["lon0"] - earth["spin"] * t                      # the longitude that faces the stage
    w = earth.get("round")                                       # once round the world, eased in and out, while the light crosses the seas
    if w:
        u = min(max((t - w["t0"]) / (w["t1"] - w["t0"]), 0.0), 1.0); a = w.get("ramp", 0.15)
        g = u * u / (2 * a * (1 - a)) if u < a else (1 - (1 - u) ** 2 / (2 * a * (1 - a)) if u > 1 - a else (u - a / 2) / (1 - a))
        lon -= 360.0 * g
    th = math.radians(-90.0 - lon); ti = math.radians(earth["tilt"]); ro = math.radians(earth["roll"])
    c, s = math.cos(th), math.sin(th)
    ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    c, s = math.cos(ti), math.sin(ti)
    rx = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    c, s = math.cos(ro), math.sin(ro)
    rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return rz @ rx @ ry

def lonlat(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.sin(la), -np.cos(la) * np.sin(lo)], axis=-1)

# ------------------------------------------------------------------ bodies of light

def _ell(rng, c, r, n):
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    return np.asarray(c, float) + d * np.asarray(r, float)

def _tube(rng, a, b, ra, rb, n, squash=1.0, folds=0, fold=0.0):
    """Grains on a tapered tube from a to b; `squash` flattens it front to back, `folds` pleats it."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = rng.random(n); ang = rng.uniform(0, 2 * np.pi, n)
    ax = b - a; L = np.linalg.norm(ax); ax = ax / L
    ref = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    s = np.cross(ax, ref); s /= np.linalg.norm(s); w = np.cross(ax, s)
    r = (ra + (rb - ra) * u) * (1 + fold * np.sin(ang * folds))
    return a + ax * (u * L)[:, None] + (np.cos(ang) * r)[:, None] * s + (np.sin(ang) * r * squash)[:, None] * w

def _line(rng, a, b, n, thick=0.004):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * rng.random(n)[:, None] + rng.normal(0, thick, (n, 3))

def _plate(rng, c, ax_u, ax_v, n):
    return np.asarray(c, float) + rng.uniform(-1, 1, n)[:, None] * np.asarray(ax_u, float) + rng.uniform(-1, 1, n)[:, None] * np.asarray(ax_v, float)

def _waist(rng, c, axis, across, length, width, thick, n):
    """A violin or cello body: a slab with a waist, grains on both faces and round the rim."""
    c, axis, across = np.asarray(c, float), kit.unit(axis), kit.unit(across); nrm = np.cross(axis, across)
    u = rng.random(n); w = width * (1 - 0.34 * np.exp(-((u - 0.52) / 0.13) ** 2)) * np.sin(np.pi * np.clip(u * 0.96 + 0.02, 0, 1)) ** 0.35
    rim = rng.random(n) < 0.45
    x = np.where(rim, np.sign(rng.normal(size=n)), rng.uniform(-1, 1, n)) * w
    z = np.where(rim, rng.uniform(-1, 1, n), np.sign(rng.normal(size=n))) * thick
    return c + axis * ((u - 0.5) * length)[:, None] + across * x[:, None] + nrm * z[:, None]

class Body:
    def __init__(self, rng, density):
        self.rng = rng; self.k = density; self.rows = []
    def add(self, P, size=0.017, kind=BODY, group=0):
        n = len(P); r = self.rng
        self.rows.append(np.c_[P, size * r.uniform(0.6, 1.5, n), r.random(n), np.full(n, kind), np.full(n, group), r.random(n)])
    def n(self, count):
        return max(int(count * self.k), 4)
    def arm(self, sh, el, wr, r=(0.062, 0.066, 0.08), group=0, hand=True):
        rng = self.rng
        self.add(_ell(rng, sh, (0.075, 0.062, 0.075), self.n(70)), group=0)
        self.add(_tube(rng, sh, el, r[0], r[1], self.n(170)), group=0)
        self.add(_tube(rng, el, wr, r[1], r[2], self.n(190)), group=group)
        if hand:
            self.add(_ell(rng, np.asarray(wr, float) + kit.unit(np.subtract(wr, el)) * 0.05, (0.036, 0.045, 0.036), self.n(55)), group=group)
    def head(self, y, z=0.0):
        rng = self.rng
        self.add(_ell(rng, (0, y, z), (0.092, 0.115, 0.10), self.n(400)), group=5)
        # A brow, bridge and chin describe a profile when a player turns to listen.
        for a, b in [((-.064, .03, .070), (0, .035, .096)),
                     ((.064, .03, .070), (0, .035, .096)),
                     ((0, .035, .096), (0, -.015, .119)),
                     ((0, -.024, .105), (0, -.073, .072))]:
            origin = np.array([0., y, z])
            self.add(_line(rng, origin + a, origin + b, self.n(24), .0018),
                     size=.010, group=5)
        self.add(_tube(rng, (0, y - 0.18, z - 0.005), (0, y - 0.09, z), 0.05, 0.046, self.n(60)))
    def voice(self, y):
        P = np.tile(np.array([[0.0, y, 0.09]]), (self.n(150), 1))
        self.add(P, size=0.02, kind=VOICE)
    def done(self):
        rows = np.concatenate(self.rows).astype("f4")
        return rows[self.rng.permutation(len(rows))]          # shuffled, so the first part of the grains is the whole body, thinner

def singer(rng, density, pose):
    """A singer in a long robe with wide sleeves and a stole, holding a folder (pose 0) or with folded hands."""
    b = Body(rng, density)
    b.head(1.57)
    torso = _tube(rng, (0, 1.02, 0), (0, 1.43, 0), 0.185, 0.205, b.n(640), squash=0.62)
    stole = (torso[:, 2] > 0) & (np.abs(np.abs(torso[:, 0]) - (0.03 + (torso[:, 1] - 1.02) * 0.34)) < 0.03)
    b.add(torso[~stole]); b.add(torso[stole], size=0.02, kind=STOLE)
    robe = _tube(rng, (0, 0.03, 0), (0, 1.04, 0), 0.34, 0.19, b.n(1150), squash=0.84, folds=9, fold=0.07)
    hem = robe[:, 1] < 0.11
    b.add(robe[~hem]); b.add(robe[hem], size=0.02, kind=STOLE)
    for sx in (1, -1):
        if pose == 0:
            b.arm((sx * 0.215, 1.39, 0), (sx * 0.27, 1.13, 0.05), (sx * 0.14, 1.07, 0.27))
        else:
            b.arm((sx * 0.215, 1.39, 0), (sx * 0.275, 1.10, 0.03), (sx * 0.045, 0.94, 0.18))
    if pose == 0:                                             # the open folder
        for sx in (1, -1):
            b.add(_plate(rng, (sx * 0.085, 1.09, 0.33), (0.08, 0, sx * -0.022), (0, 0.095, 0.075), b.n(170)), size=0.015, kind=THING)
    # A spun thread follows each pleat from the shoulder of the robe into its hem.
    for azimuth in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        u = np.linspace(0, 1, b.n(62))
        angle = azimuth + .095 * np.sin(np.pi * u)
        radius = (.34 - .15 * u) * (1 + .07 * np.sin(9 * angle))
        seam = np.column_stack((radius * np.cos(angle), .04 + u,
                                .84 * radius * np.sin(angle)))
        b.add(seam, size=.010, kind=STOLE)
    b.voice(1.6)
    return b.done()

def conductor(rng, density):
    """Legs and a tail coat, both arms raised, a baton in the right hand. Groups 1 and 2 are the arms."""
    b = Body(rng, density)
    b.head(1.6)
    b.add(_tube(rng, (0, 0.86, 0), (0, 1.46, 0), 0.185, 0.21, b.n(760), squash=0.6))
    b.add(_tube(rng, (0, 0.50, -0.05), (0, 0.9, -0.02), 0.20, 0.19, b.n(260), squash=0.45))      # the coat's tails
    for sx in (1, -1):
        b.add(_tube(rng, (sx * 0.095, 0.04, 0), (sx * 0.10, 0.9, 0), 0.065, 0.09, b.n(380)))
        b.add(_ell(rng, (sx * 0.095, 0.035, 0.05), (0.05, 0.035, 0.11), b.n(60)))
    b.arm((0.215, 1.42, 0), (0.40, 1.34, 0.16), (0.36, 1.58, 0.36), r=(0.058, 0.052, 0.042), group=1)
    b.add(_line(rng, (0.36, 1.61, 0.40), (0.30, 1.80, 0.70), b.n(90), 0.003), size=0.016, kind=THING, group=1)
    b.arm((-0.215, 1.42, 0), (-0.42, 1.30, 0.14), (-0.40, 1.50, 0.36), r=(0.058, 0.052, 0.042), group=2)
    ring = rng.uniform(0, 2 * np.pi, b.n(260))                # the podium's gold edge
    b.add(np.stack([0.62 * np.cos(ring), rng.choice([0.0, -0.16], len(ring)), 0.62 * np.sin(ring)], 1), size=0.015, kind=THING)
    return b.done()

def seated(b, rng, arms=True):
    """A player on a chair: head, coat, lap and legs."""
    b.head(1.21, 0.01)
    b.add(_tube(rng, (0, 0.50, -0.03), (0, 1.07, 0), 0.17, 0.205, b.n(700), squash=0.62))
    for sx in (1, -1):
        b.add(_tube(rng, (sx * 0.10, 0.53, 0), (sx * 0.125, 0.50, 0.42), 0.09, 0.07, b.n(230)))
        b.add(_tube(rng, (sx * 0.125, 0.50, 0.42), (sx * 0.125, 0.05, 0.45), 0.062, 0.046, b.n(200)))
        b.add(_ell(rng, (sx * 0.125, 0.035, 0.50), (0.048, 0.035, 0.10), b.n(50)))
    a = rng.uniform(0, 2 * np.pi, b.n(120))                   # the chair: a seat ring, legs and a back
    b.add(np.stack([0.23 * np.cos(a), np.full(len(a), 0.45), -0.02 + 0.22 * np.sin(a)], 1), size=0.012)
    for sx in (1, -1):
        for sz in (0.14, -0.2):
            b.add(_line(rng, (sx * 0.19, 0.0, sz), (sx * 0.19, 0.45, sz), b.n(26)), size=0.011)
        b.add(_line(rng, (sx * 0.19, 0.45, -0.22), (sx * 0.18, 1.0, -0.27), b.n(34)), size=0.011)

def stand(b, rng, at):
    """A music stand with its page and a small warm lamp."""
    x, z = at
    b.add(_line(rng, (x, 0.0, z), (x, 1.0, z), b.n(60)), size=0.011)
    b.add(_plate(rng, (x, 1.14, z + 0.03), (0.21, 0, 0), (0, 0.13, 0.06), b.n(120)), size=0.011)
    b.add(_plate(rng, (x, 1.14, z + 0.022), (0.17, 0, 0), (0, 0.10, 0.046), b.n(70)), size=0.014, kind=LAMP)
    b.add(np.array([[x, 1.30, z + 0.02]] * 3), size=0.05, kind=LAMP)

def violinist(rng, density):
    b = Body(rng, density); seated(b, rng)
    axis = kit.unit((-0.52, -0.10, 0.85)); c = np.array([-0.16, 1.07, 0.16]) + axis * 0.19
    b.add(_waist(rng, c, axis, (0.82, 0.25, 0.52), 0.37, 0.10, 0.02, b.n(520)), size=0.014, kind=THING)
    b.add(_line(rng, c + axis * 0.18, c + axis * 0.46, b.n(80), 0.006), size=0.013, kind=THING)
    b.arm((-0.21, 1.04, 0), (-0.36, 0.84, 0.22), tuple(c + axis * 0.40), r=(0.058, 0.052, 0.042))
    b.arm((0.21, 1.04, 0), (0.37, 0.86, 0.20), (0.13, 1.06, 0.36), r=(0.058, 0.052, 0.042), group=3)
    b.add(_line(rng, (0.16, 1.05, 0.38), (-0.46, 1.19, 0.30), b.n(130), 0.003), size=0.013, kind=THING, group=3)
    stand(b, rng, (0.0, 0.95))
    return b.done(), dict(slide=(-0.96, 0.21, -0.12), amp=0.13)

def cellist(rng, density):
    b = Body(rng, density); seated(b, rng)
    axis = kit.unit((0.0, 0.96, -0.27)); c = np.array([0.0, 0.60, 0.40])
    b.add(_waist(rng, c, axis, (1, 0, 0), 0.76, 0.21, 0.058, b.n(900)), size=0.015, kind=THING)
    b.add(_line(rng, c + axis * 0.38, c + axis * 0.95, b.n(110), 0.008), size=0.013, kind=THING)
    b.add(_line(rng, c - axis * 0.38, (0.0, 0.0, 0.57), b.n(30), 0.003), size=0.012, kind=THING)
    b.arm((-0.21, 1.04, 0), (-0.33, 0.90, 0.16), tuple(c + axis * 0.72 + np.array([-0.03, 0, 0.03])), r=(0.058, 0.052, 0.042))
    b.arm((0.21, 1.04, 0), (0.42, 0.80, 0.22), (0.36, 0.62, 0.50), r=(0.058, 0.052, 0.042), group=3)
    b.add(_line(rng, (0.42, 0.62, 0.50), (-0.24, 0.66, 0.55), b.n(130), 0.003), size=0.013, kind=THING, group=3)
    stand(b, rng, (-0.48, 0.9))
    return b.done(), dict(slide=(-1.0, 0.05, 0.05), amp=0.16)

def trumpeter(rng, density):
    b = Body(rng, density); seated(b, rng)
    b.add(_tube(rng, (0, 1.22, 0.11), (0, 1.20, 0.58), 0.012, 0.013, b.n(120)), size=0.013, kind=THING)
    b.add(_tube(rng, (0, 1.20, 0.56), (0, 1.195, 0.70), 0.014, 0.075, b.n(260)), size=0.014, kind=THING)
    b.add(_ell(rng, (0, 1.19, 0.36), (0.03, 0.05, 0.05), b.n(110)), size=0.013, kind=THING)
    for sx in (1, -1):
        b.arm((sx * 0.21, 1.04, 0), (sx * 0.30, 0.90, 0.18), (sx * 0.05, 1.16, 0.34), r=(0.058, 0.052, 0.042))
    stand(b, rng, (0.34, 0.95))
    return b.done(), dict(slide=(0, 0, 0), amp=0.0)

def harpist(rng, density):
    b = Body(rng, density); seated(b, rng)
    hx = 0.12
    b.add(_tube(rng, (hx, 0.04, 1.02), (hx, 1.82, 0.98), 0.034, 0.028, b.n(420)), size=0.014, kind=THING)       # the column
    s = np.linspace(0, 1, 40)
    neck = np.stack([np.full(40, hx), 1.82 - 0.50 * s + 0.16 * np.sin(np.pi * s) * (1 - s), 0.98 - 0.60 * s], 1)   # the curved neck
    board = np.stack([np.full(40, hx), 0.10 + 1.16 * s ** 1.0, 1.00 - 0.60 * s ** 0.9], 1)[::-1]              # the sounding board
    for a_, b_ in zip(neck[:-1], neck[1:]):
        b.add(_tube(rng, a_, b_, 0.03, 0.03, b.n(14)), size=0.014, kind=THING)
    for a_, b_ in zip(board[:-1], board[1:]):
        b.add(_tube(rng, a_, b_, 0.045, 0.045, b.n(16), squash=0.5), size=0.014, kind=THING)
    b.add(_ell(rng, (hx, 1.86, 0.98), (0.05, 0.06, 0.05), b.n(80)), size=0.014, kind=THING)
    for i in range(26):                                                                                       # the strings
        u = 0.04 + 0.92 * i / 25
        top = np.array([hx, np.interp(u, s, neck[:, 1]), 0.98 - 0.60 * u]); bot = np.array([hx, np.interp(0.98 - 0.60 * u, board[:, 2], board[:, 1]), 0.98 - 0.60 * u])
        b.add(_line(rng, top, bot, b.n(34), 0.0015), size=0.010, kind=THING, group=4)
    b.arm((0.21, 1.04, 0), (0.33, 0.92, 0.22), (hx + 0.05, 1.05, 0.50), r=(0.058, 0.052, 0.042))
    b.arm((-0.21, 1.04, 0), (-0.28, 0.90, 0.24), (hx - 0.06, 0.92, 0.60), r=(0.058, 0.052, 0.042))
    stand(b, rng, (-0.55, 0.85))
    return b.done(), dict(slide=(0, 0, 0), amp=0.0)

# ------------------------------------------------------------------ shaders

SKY = kit.NOISE + """
uniform float t, night, day, sunGain; uniform vec3 SUN, sunCol, dayTop, dayMid, dayLow, dayUp;
// The sunrise gives way to an indigo vault as the threads settle into the emblem.
vec3 pastel(vec3 r){
 float h=clamp(dot(r,dayUp)*.5+.5,0.,1.);
 vec3 c=mix(mix(dayLow,dayMid,smoothstep(.22,.50,h)),dayTop,smoothstep(.50,.80,h));
 vec3 side=normalize(cross(dayUp,vec3(1.,0.,0.)));
 vec2 q=vec2(r.x,dot(r,side))/(abs(dot(r,dayUp))+.55);
 float f=fbm2(q*1.5+vec2(t*.022,2.)), f2=fbm2(q*3.7-vec2(t*.014,7.));
 float cl=smoothstep(.44,.78,f*.7+f2*.3);
 c=mix(c,mix(vec3(1.,.90,.84),vec3(1.,.97,.95),smoothstep(.3,.7,h)),cl*.62);
 c+=vec3(1.,.80,.58)*pow(max(dot(r,SUN),0.),5.)*.10;
 float settle=smoothstep(192.25,196.2,t);
 vec3 dusk=mix(vec3(.12,.043,.078),vec3(.014,.028,.085),smoothstep(.18,.61,h));
 vec3 veil=mix(dusk,vec3(.044,.077,.136),.25*cl);
 return mix(c,veil,settle);
}
// deep space: never plain black. A band of coloured cloud and stars in three sizes
vec3 space(vec3 r){
 vec3 c=vec3(.004,.007,.022)+vec3(.006,.010,.034)*pow(1.-abs(r.y),3.);
 vec3 gn=normalize(vec3(.42,.55,-.72)); float g=dot(r,gn);
 vec3 along=normalize(cross(gn,vec3(0,1,0)));
 vec2 arc=vec2(dot(r,along),dot(r,cross(gn,along)));
 float neb=fbm2(arc*2.2+vec2(3.,g*5.)); float neb2=fbm2(arc*5.+vec2(11.,g*11.));
 float band=exp(-g*g*12.);
 c+=band*(mix(vec3(.022,.035,.11),vec3(.10,.045,.10),neb2)*smoothstep(.2,.75,neb)*2.4+vec3(.012,.018,.045));
 for(int k=0;k<3;k++){
  float sc=k==0?70.:(k==1?150.:300.); vec3 q=r*sc; vec3 id=floor(q);
  float hsh=hash3(id+float(k)*7.3);
  if(hsh<.022+.05*band){
   vec3 f=fract(q)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
   float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hsh*900.);
   float sz=k==0?.085:(k==1?.11:.14);
   c+=mix(vec3(.75,.85,1.),vec3(1.,.86,.66),hash3(id+9.))*smoothstep(sz,0.,length(f))*tw*(k==0?4.:(k==1?1.8:.8));
  }
 }
 return c;
}
vec3 sky(vec3 r){
 if(day>=1.) return pastel(r);
 vec3 c=space(r)*night;
 float ts=max(dot(r,SUN),0.);
 c+=sunCol*sunGain*(pow(ts,24.)*.06+pow(ts,400.)*.9+smoothstep(.99988,.99997,ts)*26.);
 if(day<=0.) return c;
 return mix(c,pastel(r),day);
}
"""

SKY_FRAG = "#version 330\n" + SKY + """
in vec2 uv; out vec4 o; uniform vec3 fw, rt, up; uniform float tanfov, aspect, mirror;
uniform vec3 eye;
uniform sampler3D mistTex;
vec3 cloudShelf(vec3 ray, vec3 horizon){
 // Four cloud decks are intersected in world space. The nearest ridges
 // slide relative to the far horizon as the camera glides down the aisle.
 if(ray.y>-.014 || eye.y>125.) return horizon;
 float inScene=1.-smoothstep(43.,140.,length(eye-vec3(0.,0.,7.)));
 for(int i=3;i>=0;i--){
  float layer=float(i), h=-7.-layer*5.4;
  float dist=(h-eye.y)/ray.y;
  if(dist<=0. || dist>420.) continue;
  vec3 point=eye+dist*ray;
  vec3 q=vec3(point.x*.011+t*.00042,layer*.133+.33,point.z*.012);
  float broad=texture(mistTex,q).r;
  float fold=texture(mistTex,q*2.7+vec3(.21,.39,.03)).g;
  float grain=texture(mistTex,q*7.3).r;
  float mass=.65*broad+.27*fold+.08*grain;
  float distanceFade=1.-smoothstep(165.,420.,dist);
  float opacity=smoothstep(.39,.66,mass)*distanceFade*inScene;
  float facing=texture(mistTex,q+vec3(.018,0.,-.013)).r-broad;
  vec3 vapour=mix(vec3(.017,.025,.064),vec3(.18,.14,.33),smoothstep(.43,.72,mass));
  vapour+=vec3(.39,.32,.53)*smoothstep(-.02,.14,facing)*smoothstep(.44,.59,mass);
  horizon=mix(horizon,vapour,opacity*(.48+.07*layer));
 }
 return horizon;
}
void main(){
 vec2 q=uv*2.-1.;
 vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov); ray.y*=mirror;
 o=vec4(cloudShelf(ray,sky(ray)),3000.);
}
"""

EARTH_VERT = """#version 330
in vec3 pos; uniform mat4 vp; uniform vec3 E; uniform float R, mirror, grow;
out vec3 wp, n0;
void main(){n0=pos; wp=E+pos*R*grow; gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);}
"""

EARTH_FRAG = "#version 330\n" + SKY + """
in vec3 wp, n0; out vec4 color;
uniform vec3 eye, E, rt, moonCol, MOON; uniform mat3 M;
uniform float R, mirror, moonGain, earthGlow, cityGain, globe, earthFade, pulse, pxAngle, cloudT;
uniform sampler2D weatherTex, dayTex, landTex, nightTex, litTex; uniform sampler3D noiseTex;
// Bend the weather field along latitude bands and around two stationary pressure centres.
vec3 weather(vec3 d){
 float lat=d.y;
 float twist=.26*sin(9.*lat)+.11*sin(17.*lat+.7);
 vec2 cs=vec2(cos(twist),sin(twist));
 d.xz=mat2(cs.x,cs.y,-cs.y,cs.x)*d.xz;
 vec3 axis=normalize(vec3(.60,.42,-.69));
 float angle=3.8*exp(-13.*dot(d-axis,d-axis))-3.1*exp(-11.*dot(d+axis,d+axis));
 return d*cos(angle)+cross(axis,d)*sin(angle)+axis*dot(axis,d)*(1.-cos(angle));
}
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 vec3 n=normalize(n0); vec3 d=n*M;                       // the place on the globe
 float lon=atan(-d.z,d.x), lat=asin(clamp(d.y,-1.,1.));
 vec2 uv=vec2(lon/6.2831853+.5,.5-lat/3.14159265);
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist; float nv=clamp(dot(n,v),0.,1.);
 float lod=log2(max(dist*pxAngle/(R*6.2832/4096.)/max(nv,.25),1.));
 vec3 dayc=pow(textureLod(dayTex,uv,max(lod+.40,0.)).rgb,vec3(2.05));
 vec2 lc=textureLod(landTex,uv,max(lod-1.,0.)).rg;
 float city=textureLod(nightTex,uv,lod).r;
 vec4 lit=textureLod(litTex,uv,0.);
 // cloud: three sizes of weather drifting over the globe
 vec3 q=weather(d)*1.9;
 float c1=texture(noiseTex,q*.37+vec3(cloudT,0.,cloudT*.6)).r, c2=texture(noiseTex,q*1.13+vec3(0.,cloudT*1.7,0.)).g;
 float c3=texture(noiseTex,q*3.7).g, c4=texture(noiseTex,q*11.).g;
 // The satellite weather plate sits above the ground. Trace the viewing
 // ray to that altitude. Clouds move against the coast at a grazing angle.
 const float cloudRadius=1.0036;
 vec3 surfaceToEye=v*M;
 float projection=dot(d,surfaceToEye);
 float distanceToCloud=-projection+sqrt(projection*projection+cloudRadius*cloudRadius-1.);
 vec3 cloudN=normalize(d+distanceToCloud*surfaceToEye);
 vec2 weatherUV=vec2(atan(-cloudN.z,cloudN.x)/6.2831853+.5,
                     .5-asin(clamp(cloudN.y,-1.,1.))/3.14159265);
 weatherUV.x+=.026+cloudT*.028;
 float satellite=texture(weatherTex,weatherUV).r;
 float cloud=smoothstep(.07,.87,satellite)*(.92+.08*c3);
 float sd=dot(n,SUN); float dayAmt=smoothstep(-.08,.25,sd);
 vec3 sunL=sunCol*sunGain*max(sd+.04,0.)*mix(vec3(1.,.42,.18),vec3(1.,.96,.9),smoothstep(0.,.35,sd))*2.2;
 vec3 moonL=moonCol*moonGain*(.35+.65*max(dot(n,MOON),0.));
 float ocean=1.-lc.r;
 vec3 hh=normalize(v+SUN); float spec=pow(max(dot(n,hh),0.),70.)*ocean*1.5;
 vec3 surf=dayc*(sunL+moonL)+sunL*spec*(1.-cloud)+ocean*moonL*vec3(.3,.45,.9)*.3*pow(1.-nv,2.);
 // A displaced density sample darkens the leeward water under each cloud bank.
 vec3 lightDir=mix(MOON,SUN,dayAmt)*M;
 float upwind=texture(noiseTex,(q+.035*lightDir)*1.13+vec3(0.,cloudT*1.7,0.)).g;
 float relief=clamp(1.+(upwind-c2)*2.6,.66,1.30);
 vec2 tangent=vec2(dot(lightDir,normalize(vec3(-d.z,.0001,d.x))),-lightDir.y);
 float shadowCloud=texture(weatherTex,weatherUV+tangent*.0034).r;
 surf*=1.-.37*shadowCloud;
 vec3 cl=mix(vec3(.50,.64,.84),vec3(.97,.95,.88),cloud)*(sunL*1.05+moonL*1.15)*relief;
 vec3 c=mix(surf,cl,cloud*.9);
 // the cities of the night side
 float nightSide=1.-dayAmt;
 float glit=.55+.9*noise3(d*420.);
 c+=vec3(1.,.68,.30)*city*cityGain*nightSide*(1.-cloud*.65)*glit;
 // the light the Earth has received: it runs along the coasts and fills the cities
 float age=t-lit.a; float k=smoothstep(0.,3.5,age); float front=exp(-max(age,0.)*.55)*smoothstep(0.,1.2,age);
 float carry=lc.g*.25+city*2.05+lc.r*.038;
 vec3 got=lit.rgb*(k*carry*(1.+.35*pulse)+front*(lc.g*.65+lc.r*.20+city*1.4));
 c+=got*earthGlow*(1.-cloud*.5)*(.30+.70*nightSide);
 // the air seen edge on
 float rim=pow(1.-nv,3.5);
 c+=mix(vec3(1.,.45,.16),vec3(.25,.5,1.),smoothstep(-.1,.3,sd))*rim*smoothstep(-.3,.1,sd)*sunGain*.9+vec3(.10,.2,.5)*rim*moonGain*.5;
 if(globe>.001){                                          // the emblem's globe: orange to rose, with white lines
  vec3 gcol=mix(vec3(.84,.28,.065),vec3(.72,.14,.13),smoothstep(-.6,.6,dot(n,rt)))*(.75+.35*nv);
  float ln=min(abs(fract(lon/.5236+.5)-.5)*.5236*cos(lat),abs(fract(lat/.336+.5)-.5)*.336);
  float line=smoothstep(.024,.012,ln);
  c=mix(c,mix(gcol,vec3(1.),max(line,smoothstep(.93,.97,1.-nv))),globe);
 }
 if(earthFade>.001) c=mix(c,pastel(-v),earthFade);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(clamp(c,0.,24.),max(dist,.05));
}
"""

AIR_FRAG = "#version 330\n" + (DATA / "uhd/phase.glsl").read_text() + """
// The air round the Earth, seen edge on from outside: a thin shell of light, gold where the sun is behind it.
in vec3 wp, n0; out vec4 color;
uniform vec3 eye, E, SUN, sunCol; uniform float R, grow, sunGain, airGlow, moonGain, earthFade;
void main(){
 vec3 ray=normalize(wp-eye); vec3 oc=E-eye; float tca=dot(oc,ray);
 float b=sqrt(max(dot(oc,oc)-tca*tca,0.));
 if(b<R||tca<0.) discard;
 vec3 pc=normalize(eye+ray*tca-E);
 float hgt=(b-R)/(R*(grow-1.));
 float rayColumn=exp(-hgt*5.2)*(1.-smoothstep(.70,1.,hgt));
 float hazeColumn=exp(-hgt*21.);
 float sd=dot(pc,SUN),cosTheta=dot(ray,SUN);
 float sunlit=smoothstep(-.28,.10,sd);
 vec3 spectrum=mix(vec3(1.,.32,.080),vec3(.18,.46,1.),smoothstep(-.08,.30,sd));
 vec3 c=airGlow*sunGain*sunlit*(spectrum*rayColumn*rayleighPhase(cosTheta)*9.
       +sunCol*hazeColumn*miePhase(.76,cosTheta)*2.5);
 c+=vec3(.16,.29,.76)*rayColumn*(.13+.35*moonGain);
 color=vec4(c*(1.-earthFade)*.5,0.);
}
"""

FIG_VERT = "#version 330\n" + """
in vec4 pp;   // the grain's place in the body, its size
in vec4 pq;   // seed, kind, limb, another seed
in vec4 fa;   // the figure's feet, the way it faces
in vec4 fb;   // height, phase, colour, the time it is lit
in vec4 fc;   // gain, spare
uniform mat4 vp; uniform vec3 eye, KEY, keyCol, nine[10]; uniform float t, mirror, pxScale, level, voice, pulse, lamps, beat, fade, grain;
uniform vec4 limb1, limb2; uniform vec3 slide; uniform float slideAmp;
out vec3 col; out float dd, big;
float h1(float n){return fract(sin(n)*43758.5453123);}
vec3 rotx(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
void main(){
 vec3 q=pp.xyz; float grp=pq.z, ph=fb.y; float kind=pq.y;
 float lit=smoothstep(0.,2.4,t-fb.w); float flare=exp(-max(t-fb.w,0.)*.9)*smoothstep(0.,.45,t-fb.w);
 float bt=t*6.2831853/beat;
 if(grp>.5&&grp<1.5) q=limb1.xyz+rotx(q-limb1.xyz,limb1.w*(sin(bt*.5)+.35*sin(bt)));
 else if(grp<2.5&&grp>1.5) q=limb2.xyz+rotx(q-limb2.xyz,limb2.w*(sin(bt*.5+.6)+.3*sin(bt*.25)));
 else if(grp>2.5&&grp<3.5) q+=slide*slideAmp*sin(bt*.5+ph*1.7);
 else if(grp>3.5&&grp<4.5) q.x+=.004*sin(t*40.+pq.x*60.)*lit;
 // The principal gives the next desk its entrance. The second player looks
 // up, acknowledges it, then starts the answer on a separate bow stroke.
 float cue=smoothstep(19.4,21.8,t)*(1.-smoothstep(25.9,28.,t));
 float answer=smoothstep(21.9,23.7,t)*(1.-smoothstep(26.4,28.5,t));
 float role=fc.y;
 if(abs(role)>.5){
  float gesture=role>0.?cue:answer;
  if(grp>4.5){
   vec3 pivot=vec3(0.,1.115,.005);
   vec3 h=q-pivot;
   float yaw=role*.89*gesture;
   h.xz=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*h.xz;
   float nod=smoothstep(23.5,24.1,t)*(1.-smoothstep(24.2,25.1,t));
   q=pivot+rotx(h,role<0.?.32*nod:0.);
  }
  if(grp>2.5&&grp<3.5){
   vec3 elbow=vec3(.37,.86,.20);
   q=elbow+rotx(q-elbow,role>0.?-.92*cue:-.30*answer);
  }
 }
 float k=1.;
 if(kind>3.5){                                   // the voice: grains rising from the singer
  float life=fract(t*(.16+.10*pq.x)+pq.w*7.+ph);
  q+=vec3(sin(pq.x*40.+life*5.)*.14*life,life*(.9+.9*pq.w),.10*life+cos(pq.w*31.+life*4.)*.12*life);
  k=life*(1.-life)*4.*voice*lit;
 }
 q.x+=(sin(t*.9+ph)*.010+sin(t*.37+ph*2.3)*.008)*q.y; q.z+=sin(t*.6+ph*1.3)*.006*q.y;
 q*=fb.x;
 float cy=cos(fa.w),sy=sin(fa.w);
 vec3 wp=fa.xyz+vec3(q.x*cy+q.z*sy,q.y,-q.x*sy+q.z*cy);
 vec3 toEye=eye-wp; dd=length(toEye); vec3 v=toEye/dd;
 // each grain is a tiny facet: it flashes when it lines up between the light and the lens
 vec3 fn=normalize(vec3(h1(pq.x*91.7),h1(pq.x*37.3+pq.w),h1(pq.w*53.1))-.5);
 float g=pow(abs(dot(fn,normalize(v+KEY))),28.);
 float g2=pow(abs(dot(fn,normalize(v+vec3(0.,1.,0.)))),28.);
 float tw=pow(.5+.5*sin(t*(1.2+3.*pq.x)+pq.w*60.),4.);
 vec3 tone=nine[int(fb.z+.5)];
 float lv=lit*level+flare*.8;
 vec3 cool=vec3(.30,.44,.95)*(.05+.22*tw)+keyCol*g*1.8;
 vec3 warm=vec3(1.,.70,.30)*(.42+1.1*tw+5.*g2+.4*pulse)+keyCol*g*3.;
 if(kind>.5&&kind<1.5){cool=mix(cool,tone*.3,.6); warm=tone*(.9+1.6*tw+6.*g2+.5*pulse);}
 else if(kind>1.5&&kind<2.5){cool=vec3(.5,.55,.8)*(.10+.4*tw)+keyCol*g*3.; warm=vec3(1.,.78,.42)*(.5+1.2*tw+8.*g2);}
 else if(kind>2.5&&kind<3.5){cool=vec3(1.,.62,.26)*lamps*(1.2+.3*sin(t*3.+ph*9.)); warm=cool+vec3(1.,.7,.3)*.6;}
 else if(kind>3.5){cool=vec3(0.); warm=mix(vec3(1.,.82,.5),tone,.5)*2.2;}
 col=mix(cool,warm,clamp(lv,0.,1.))*(1.+max(lv-1.,0.))*k*fc.x*fade;
 // Shape the robes and coats with a side key. The instruments retain
 // their own amber tone against the cooler shadow of the player.
 if(kind<.5){
  vec2 side=pp.xz/max(length(pp.xz),.04);
  float key=.5+.5*dot(side,vec2(-.82,.57));
  vec3 dye=mix(vec3(.62,.72,.84),tone,.82);
  col=col*mix(vec3(.17,.24,.40),vec3(.98,.89,.75),key*key)
      +dye*(.14+.62*key)*lit*fade*fc.x;
 }else if(kind>1.5&&kind<2.5){
  col*=mix(vec3(.72,.35,.13),vec3(1.,.91,.64),clamp(3.*g2+g,0.,1.));
 }
 float px=pp.w*fb.x*grain/dd*pxScale;
 gl_PointSize=clamp(px,1.5,26.);
 col*=min(px*px/2.25,1.) * (kind<1.5 ? .37 : .74);
 // Let the cast surfaces and the faces read behind the filaments.
 float attention=smoothstep(18.5,21.5,t)*(1.-smoothstep(27.0,30.0,t));
 col*=mix(1.,abs(role)>.5?.38:.13,attention);
 big=smoothstep(4.,9.,px)*step(.5,g2+g);
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FIG_FRAG = """#version 330
in vec3 col; in float dd, big; out vec4 color;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=exp(-r2*3.6)*(1.-smoothstep(.75,1.,r2));
 a+=big*.5*exp(-abs(q.x*q.y)*90.)*(1.-smoothstep(.3,1.,r2));
 if(a<.04) discard;
 color=vec4(col*a,dd);
}
"""

PLAT_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror;
out vec3 wp, wn; out vec2 uv; flat out float fmat;
void main(){wp=pos; wn=nrm; uv=st; fmat=mat; gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);}
"""
PLAT_FRAG = "#version 330\n" + kit.NOISE + """
in vec3 wp, wn; in vec2 uv; flat in float fmat; out vec4 color;
uniform vec3 eye, SUN, sunCol, E, earthCol, A, skyAmb; uniform float sunGain, earthShine, level, mirror, t, glowK, deckR;
uniform float arcR[8], arcLit[8]; uniform sampler2D reflTex; uniform vec2 res; uniform float reflGain;
void main(){
 if(mirror<0.&&wp.y<.02) discard;
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(wn); if(dot(n,v)<0.) n=-n;
 vec2 pa=wp.xz-A.xz; float r=length(pa); float ang=atan(pa.x,-pa.y);
 float pool=0.; for(int i=0;i<8;i++){float x=r-arcR[i]; pool+=arcLit[i]*exp(-x*x*1.5);}
 pool*=smoothstep(1.35,1.0,abs(ang));
 vec3 warm=vec3(1.,.66,.28)*pool*glowK;
 vec3 toE=normalize(E-wp);
 vec3 base=vec3(.012,.018,.05); vec3 emit=vec3(0.); float gold=0.;
 float rr=length(wp.xz);
 if(fmat<.5){                    // the deck: polished midnight stone, inlaid with gold
  float fold=fbm2(wp.xz*.57);
  float strata=sin(dot(wp.xz,vec2(1.7,.62))+12.*fold);
  float seam=1.-smoothstep(.03,.14+fwidth(strata),abs(strata));
  base=mix(vec3(.014,.027,.046),vec3(.087,.145,.15),fold*fold+seam*.48);
  float ring=abs(fract(r/1.8+.42)-.5)*1.8;
  gold=smoothstep(.030,.016,ring)*step(r,10.2);
  float ray=abs(fract(ang/.2618+.5)-.5)*.2618*r;
  gold=max(gold,smoothstep(.028,.014,ray)*step(1.1,r)*step(r,2.5));
  float a2=atan(wp.x,wp.z); float ray2=abs(fract(a2/.1309+.5)-.5)*.1309*rr;
  gold=max(gold,smoothstep(.03,.015,ray2)*step(deckR-1.6,rr)*step(rr,deckR-.5));
  gold=max(gold,smoothstep(.05,.03,abs(rr-deckR+1.6))+smoothstep(.09,.06,abs(rr-deckR+.42)));
  gold=max(gold,smoothstep(.022,.010,abs(fract(rr/.9)-.5)*.9)*.0);
 }else if(fmat<1.5){             // a step's tread, with a gold nosing
  float vein=fbm2(wp.xz*1.1+7.);
  base=vec3(.012,.020,.056)*(.6+.7*vein);
  gold=smoothstep(.10,.07,uv.x)+smoothstep(.02,.008,abs(uv.x-.5))*.0;
 }else if(fmat<2.5){             // a step's face: fluted glass, lit from within
  float fl=.55+.45*cos(ang*r*13.);
  base=vec3(.02,.03,.08);
  emit=vec3(1.,.68,.30)*(.035+level*.42)*fl*(.25+.75*uv.x)*(.6+.8*pool);
  gold=smoothstep(.93,.96,uv.x);
 }else if(fmat<3.5){             // the hull beneath: dark metal with gold ribs
  float a2=atan(wp.x,wp.z); float rib=abs(fract(a2/.3927+.5)-.5)*.3927*rr;
  base=vec3(.014,.02,.05)*(.7+.5*noise3(wp*3.));
  gold=max(smoothstep(.07,.04,rib),smoothstep(.06,.03,abs(fract(wp.y/.8)-.5)*.8)*.8);
 }else gold=1.;
 vec3 gcol=vec3(1.,.72,.30)*(.8+.4*noise3(wp*38.));
 float sd=max(dot(n,SUN),0.), ed=max(dot(n,toE),0.);
 vec3 dif=sunCol*sunGain*sd*1.4+earthCol*earthShine*(ed*.8+.2)+skyAmb;
 vec3 hs=normalize(v+SUN), he=normalize(v+toE);
 vec3 c=base*(dif+warm*2.4)+(sunCol*sunGain*pow(max(dot(n,hs),0.),70.)*1.2+earthCol*earthShine*pow(max(dot(n,he),0.),18.)*.22);
 vec3 gc=gcol*(dif*1.3+warm*1.8+sunCol*sunGain*pow(max(dot(n,hs),0.),40.)*6.+earthCol*earthShine*pow(max(dot(n,he),0.),9.)*2.2+skyAmb*2.);
 c=mix(c,gc,clamp(gold,0.,1.))+emit;
 if(fmat<.5&&mirror>0.){        // the deck mirrors the players, the Earth and the sky
  float fres=.04+.96*pow(1.-clamp(dot(n,v),0.,1.),5.);
  vec3 rf=reflGain>0.?textureLod(reflTex,gl_FragCoord.xy/res,.6).rgb*reflGain:vec3(0.);   // nothing is read where the mirror was not drawn
  c=c*(1.-fres*.5)+min(rf,vec3(6.))*(fres*.85+.14)*mix(vec3(1.),gcol,clamp(gold,0.,1.));
 }
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(clamp(c,0.,24.),max(dist,.05));
}
"""

# light in flight: a comet and the ribbon of grains behind it, from the stage to a coast or over the sea
RIBBON_VERT = "#version 330\n" + """
in vec4 cs;   // its place in the stream, three random numbers
uniform mat4 vp; uniform vec3 eye, p0, p1, p2, p3, E; uniform float t, t0, dur, emit, pxScale, mode, spread, R, lift, mirror;
out float k, hot, dd;
vec3 path(float s){
 if(mode<.5){float u=1.-s; return u*u*u*p0+3.*u*u*s*p1+3.*u*s*s*p2+s*s*s*p3;}
 float om=acos(clamp(dot(p0,p3),-1.,1.)); float so=max(sin(om),1e-4);
 vec3 d=(sin((1.-s)*om)*p0+sin(s*om)*p3)/so;
 return E+normalize(d)*(R*(1.012+lift*sin(3.14159*s)));
}
void main(){
 float head=step(cs.x,.03);
 float born=t0+(head>.5?0.:cs.x*emit);
 float fly=dur*(head>.5?1.:(.94+.14*cs.y));
 float s=(t-born)/fly;
 k=0.; hot=head; vec3 p=mode<.5?p0:E+p0*R; float size=.1;
 if(s>0.&&s<1.){
  float e=mix(s,s*s*(3.-2.*s),.7);
  vec3 a=path(e), b=path(min(e+.012,1.));
  vec3 tn=normalize(b-a+vec3(1e-5)); vec3 sd=normalize(cross(tn,vec3(.13,1.,.21))); vec3 up_=cross(tn,sd);
  float ang=cs.w*6.2832+e*(8.+7.*cs.z)+t*.5;
  float wide=spread*(head>.5?.2*cs.z:(.2+cs.z))*(mode<.5?(.35+3.2*e)*smoothstep(1.,.86,e):sqrt(sin(3.14159*e)+.03));
  p=a+(sd*cos(ang)+up_*sin(ang)*.6)*wide;
  float tw=.4+.6*pow(.5+.5*sin(t*(5.+9.*cs.y)+cs.w*50.),2.);
  k=(head>.5?2.6:1.5)*tw*smoothstep(0.,.04,s)*smoothstep(1.,.95,s);
  size=(mode<.5?(.07+.85*e):.40)*(head>.5?2.6:(.5+cs.z*cs.z));
 }
 dd=length(p-eye);
 float px=size/dd*pxScale; gl_PointSize=clamp(px,1.5,head>.5?30.:13.);
 k*=min(px*px/2.25,1.);
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
RIBBON_FRAG = """#version 330
in float k, hot, dd; out vec4 color; uniform vec3 tone;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=(exp(-r2*8.)+.18*exp(-r2*2.2))*(1.-smoothstep(.7,1.,r2));
 if(a*k<.02) discard;
 color=vec4(mix(tone,vec3(1.,.9,.72),hot*.55+.12)*a*k,dd);
}
"""

# the glitter on the Earth where it has received the light: cities and coasts
GLINT_VERT = "#version 330\n" + """
in vec4 ga;   // the place on the globe, its size
in vec4 gb;   // colour, the time it is lit
in vec4 gd;   // two seeds
uniform mat4 vp; uniform mat3 M; uniform vec3 eye, E; uniform float t, R, pxScale, earthGlow, mirror, pulse;
out vec3 col;
void main(){
 vec3 n=M*ga.xyz; vec3 wp=E+n*R*1.004;
 vec3 v=eye-wp; float dist=length(v); float facing=dot(n,v/dist);
 float age=t-gb.w; float lit=smoothstep(0.,2.,age)+2.2*exp(-max(age,0.)*.8)*step(0.,age);
 float tw=pow(.5+.5*sin(t*(1.+3.*gd.x)+gd.y*90.),3.);
 float px=ga.w/dist*pxScale; gl_PointSize=clamp(px,1.4,8.);
 col=mix(gb.rgb,vec3(1.,.8,.5),.25)*lit*(.22+tw*(1.+.5*pulse))*min(px*px/1.96,1.)*smoothstep(0.02,.3,facing)*earthGlow;
 if(mirror<0.&&wp.y<0.) col=vec3(0.);
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
GLINT_FRAG = """#version 330
in vec3 col; out vec4 color;
void main(){vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q); float a=exp(-r2*4.)*(1.-smoothstep(.75,1.,r2)); color=vec4(col*a,0.);}
"""

# the light that lifts off the Earth and gathers into the two hearts of the emblem
HEART_VERT = "#version 330\n" + """
in vec4 ha;   // where it leaves the Earth, when
in vec4 hb;   // its place in the emblem, its size
in vec4 hc;   // its colour, a seed
uniform mat4 vp; uniform vec3 eye, E, emblemC; uniform float t, R, pxScale, heartT, heartDur, heartSpread, actors, mirror, freeT, day;
out vec3 col; out float solid;
void main(){
 float s=clamp((t-heartT-ha.w*heartSpread)/heartDur,0.,1.); float e=s*s*(3.-2.*s);
 vec3 a=E+ha.xyz*R*1.01;
 vec3 mid=E+normalize(ha.xyz+normalize(hb.xyz-E)*.9)*R*(1.3+.6*hc.w)+(a-E)*.25;
 vec3 p=mix(mix(a,mid,e),mix(mid,hb.xyz,e),e);
 p+=vec3(sin(t*.5+hc.w*40.),cos(t*.43+hc.w*31.),sin(t*.37+hc.w*17.))*.24*e;
 float stay=step(fract(hc.w*13.7),.22);                 // these stay afloat when the emblem has risen
 float u=clamp(freeT/16.,0.,1.); u=1.-(1.-u)*(1.-u);
 vec3 out_=normalize(hb.xyz-emblemC+vec3(1e-3));
 p+=(out_*(110.+230.*fract(hc.w*7.1))+vec3(sin(hc.w*50.+t*.11)*30.,36.*fract(hc.w*3.3)+cos(hc.w*23.+t*.13)*24.,0.))*u*stay;
 float dd=length(p-eye);
 float tw=.45+.55*pow(.5+.5*sin(t*(1.5+3.*hc.w)+hc.w*70.),2.);
 float px=hb.w*(1.+.6*sin(3.14159*e))/dd*pxScale; gl_PointSize=clamp(px,1.5,12.);
 // Let departing grains dissolve before the lettering settles onto the sky.
 float drift=.8*mix(1.,.035,smoothstep(0.,5.,freeT));
 float seen=mix(actors,max(actors,drift),stay);
 solid=day*smoothstep(0.,.25,e)*seen;                   // fades with its light, so a grain that has gone leaves no dark mark on the day sky
 col=mix(vec3(1.,.66,.26),hc.rgb,smoothstep(.15,.8,e))*smoothstep(0.,.06,s)*mix(tw,.75+.25*tw,solid)*seen*min(px*px/2.25,1.)*(1.+.5*sin(3.14159*e));
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
HEART_FRAG = """#version 330
in vec3 col; in float solid; out vec4 color;
void main(){vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q); float a=exp(-r2*1.7)*(1.-smoothstep(.7,1.,r2)); color=vec4(col*a,min(a*1.25,1.)*solid);}
"""

# ------------------------------------------------------------------ the scene

def arc_sheet(c, r0, y0, r1, y1, a0, a1, n, mat, facing):
    a = np.linspace(a0, a1, n); P = np.empty((2, n, 3))
    for i, (r, y) in enumerate(((r0, y0), (r1, y1))):
        P[i, :, 0] = c[0] + r * np.sin(a); P[i, :, 1] = y; P[i, :, 2] = c[2] - r * np.cos(a)
    uv = np.stack(np.broadcast_arrays(np.array([0.0, 1.0])[:, None], a[None, :]), axis=-1)
    return kit.sheet(P, mat, uv=uv, facing=facing)

# Each word is a separate textured piece on a shallow arc, measured in design
# pixels along its flight path. The camera, depth test and mirror
# see the same inscription from their respective positions.
INSCRIPTION_VERT = """#version 330
uniform mat4 vp;
uniform vec3 centre, rightStep, upStep, backStep;
uniform vec4 rect;
uniform float mirror, rise;
out vec2 uv;
out float along;
void main(){
 const vec2 corners[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));
 uv=corners[gl_VertexID];
 vec2 p=rect.xy+uv*rect.zw;
 along=p.x;
 float bend=p.x*p.x/5200.;
 vec3 world=centre+rightStep*p.x+upStep*(bend-p.y-rise)+backStep*bend;
 gl_Position=vp*vec4(world.x,world.y*mirror,world.z,1.);
}
"""
INSCRIPTION_FRAG = """#version 330
in vec2 uv;
in float along;
uniform sampler2D mask;
uniform vec3 hue;
uniform float opacity, pen, daylightInk, nameInk;
out vec4 color;
void main(){
 float edge=1.-smoothstep(pen-3.,pen+3.,along);
 float tip=exp(-abs(pen-along)/24.);
 vec2 ink=texture(mask,uv).rg;
 vec3 cream=mix(vec3(1.28,1.16,.94),vec3(.012,.018,.071),daylightInk);
 cream=mix(cream,mix(hue,vec3(1.22,1.13,.98),.46),nameInk*(1.-daylightInk));
 float a=ink.r*edge;
 vec3 rgb=mix(cream,hue*2.+.32,tip)*a;
 float shade=ink.g*.78*edge*(1.-daylightInk);
 color=vec4(rgb*opacity,max(a,shade)*opacity);
}
"""


# A hairline of city light joins each inscription to its geographical source.
# The expanding tip follows a cubic flight path; its wake subsides while reading.
CITY_THREAD_VERT = """#version 330
uniform mat4 vp;
uniform vec3 source, centre, rightStep, upStep, backStep;
uniform float mirror;
out float pathT, across;
void main(){
 pathT=float(gl_VertexID/2)/72.;
 across=float(gl_VertexID%2)*2.-1.;
 vec3 end=centre-rightStep*294.+upStep*127.;
 vec3 p1=mix(source,end,.26)+upStep*115.-backStep*45.;
 vec3 p2=end+rightStep*115.+upStep*158.;
 float u=1.-pathT;
 vec3 pos=u*u*u*source+3.*u*u*pathT*p1+3.*u*pathT*pathT*p2+pathT*pathT*pathT*end;
 vec3 tangent=u*u*(p1-source)+2.*u*pathT*(p2-p1)+pathT*pathT*(end-p2);
 vec3 side=cross(backStep,tangent);
 pos+=side/max(length(side),.00001)*length(upStep)*across*4.;
 gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);
}
"""
CITY_THREAD_FRAG = """#version 330
in float pathT, across;
uniform float progress, opacity;
uniform vec3 hue;
out vec4 color;
void main(){
 float wake=progress-pathT;
 float tip=exp(-abs(wake)*95.);
 float edge=1.-smoothstep(.015,.030,-wake);
 float filament=exp(-abs(across)*(6.-tip*3.));
 float a=edge*opacity*filament*(.18+.45*exp(-max(wake,0.)*10.)+.37*tip);
 color=vec4(mix(hue*1.35,vec3(2.2,1.8,1.2),tip)*a,a*.65);
}
"""

# A turned gold rim and domed enamel face share the lettering's coordinates.
# Raised gesture strokes perturb both the geometry and the reflected key light.
TOKEN_VERT = """#version 330
in vec2 disk;
uniform sampler2D mask;
uniform mat4 vp;
uniform vec3 centre, rightStep, upStep, backStep;
uniform float mirror, yaw;
uniform vec2 tokenAt;
out vec2 face;
out vec3 wp;
void main(){
 face=disk;
 float r=length(disk);
 float height=3.+5.*max(0.,1.-r*r)+2.*exp(-pow((r-.94)/.038,2.));
 height+=1.5*textureLod(mask,disk*.5+.5,0.).r;
 float x=49.*disk.x;
 wp=centre+rightStep*(tokenAt.x+x*cos(yaw)+height*sin(yaw))
          -upStep*(tokenAt.y+49.*disk.y)-backStep*(height*cos(yaw)-x*sin(yaw));
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
TOKEN_FRAG = """#version 330
in vec2 face; in vec3 wp;
uniform sampler2D mask;
uniform vec3 hue, eye, key;
uniform float opacity;
out vec4 color;
void main(){
 float r=length(face);
 vec2 uv=face*.5+.5;
 float carving=texture(mask,uv).r;
 vec3 normal=cross(dFdx(wp),dFdy(wp));
 normal*=inversesqrt(max(dot(normal,normal),1e-20));
 vec3 v=normalize(eye-wp);
 if(dot(normal,v)<0.) normal=-normal;
 float sheen=pow(max(dot(normal,normalize(key+v)),0.),46.);
 float rim=smoothstep(.86,.90,r);
 vec3 enamel=hue*(.52+.35*(1.-face.y))+vec3(.024,.019,.016);
 vec3 metal=mix(vec3(.65,.34,.095),vec3(1.40,.96,.50),.5+.5*sin(5.*atan(face.y,face.x)));
 vec3 lit=mix(enamel,metal,rim);
 lit=mix(lit,vec3(1.46,1.26,.90),carving)+sheen*vec3(.56,.45,.28);
 color=vec4(lit*opacity,opacity);
}
"""


class Inscriptions:
    def __init__(self, stage, letters, cfg, track):
        from p3d.brand import symbol_image

        self.timing = cfg["inscription_timing"]
        ctx = stage.ctx
        self.shader = ctx.program(vertex_shader=INSCRIPTION_VERT, fragment_shader=INSCRIPTION_FRAG)
        self.quad = ctx.vertex_array(self.shader, [])
        self.veil = ctx.program(vertex_shader=INSCRIPTION_VERT, fragment_shader="""#version 330
            in vec2 uv; uniform float opacity, daylightInk; out vec4 color;
            void main(){
                vec2 p=abs(2.*uv-1.);
                float density=1.-smoothstep(.40,1.,pow(pow(p.x,3.)+pow(p.y,3.),1./3.));
                float a=density*opacity;
                vec3 pigment=mix(vec3(.007,.011,.034),vec3(.70,.75,.82),daylightInk);
                color=vec4(pigment*a,a);
            }""")
        self.veil_quad = ctx.vertex_array(self.veil, [])
        self.thread = ctx.program(vertex_shader=CITY_THREAD_VERT, fragment_shader=CITY_THREAD_FRAG)
        self.thread_strip = ctx.vertex_array(self.thread, [])
        self.token = ctx.program(vertex_shader=TOKEN_VERT, fragment_shader=TOKEN_FRAG)
        # Concentric rings follow the dome and its rolled lip. More radial
        # samples near the rim preserve the narrow highlight at grazing angles.
        angles = np.arange(65) * 2 * np.pi / 64
        radii = np.r_[np.linspace(0, .84, 18), np.linspace(.87, 1., 9)]
        disk = np.stack([np.outer(radii, np.cos(angles)), np.outer(radii, np.sin(angles))], -1)
        strips = np.stack([disk[:-1], disk[1:]], axis=2).reshape(len(radii)-1, -1, 2)
        strips = np.concatenate([strips[:, :1], strips, strips[:, -1:]], axis=1)
        self.medal = ctx.vertex_array(self.token, [(ctx.buffer(strips.astype("f4").tobytes()), "2f", "disk")])

        self.cues = []
        for cue in cfg["inscriptions"]:
            start = cue["start"]
            stops = np.cumsum(cue["durations"])
            step = .125
            times = np.arange(start, start + stops[-1] + step, step)
            # Build a flight corridor from fixed world stations half a second
            # apart. The lazy cable hangs behind the carriage between stations.
            knots=np.arange(start-.5,times[-1]+.75,.5)
            stations=np.stack([self.placement(kit.lens_at(track,k,16/9),cue) for k in knots])
            path=[]
            for when in times:
                section=np.searchsorted(knots,when)-1
                phase=(when-knots[section])/(knots[section+1]-knots[section])
                eased=phase+.36*(phase*phase*(3.-2.*phase)-phase)
                path.append(stations[section]*(1-eased)+stations[section+1]*eased)
            path=np.asarray(path)
            ink = symbol_image(cue["name"], height=160, glow=False).getchannel("A")
            # Set the complete symbol inside the bezel without stretching it.
            ink.thumbnail((152, 152), Image.Resampling.LANCZOS)
            face = Image.new("L", (192, 192))
            face.paste(ink, ((192-ink.width)//2, (192-ink.height)//2))
            icon = ctx.texture(face.size, 1, face.tobytes())
            icon.build_mipmaps()
            icon.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            heading=self.typeset(letters,cue["name"].upper(),"sans-medium",38,-138,.14)
            pages=[]
            for index,line in enumerate(cue["lines"]):
                meaning=index==len(cue["lines"])-1
                pages.append(self.typeset(letters,line,"serif" if meaning else "serif-bold-italic",
                                          71 if meaning else 88,-40 if index==0 else -65))
            self.cues.append((cue, path, stops, heading, pages, icon))

    @staticmethod
    def typeset(letters, text, font, size, top, tracking=0.):
        from PIL import ImageFont
        while True:
            design=ImageFont.truetype(str(lettering.TYPE/(lettering.FONTS[font]+".ttf")),size)
            space=design.getlength(" ")+tracking*size
            lines=[[]]
            width=0.
            for word in text.split():
                advance=sum(design.getlength(ch) for ch in word)+tracking*size*len(word)
                if lines[-1] and width+space+advance>800:
                    lines.append([])
                    width=0.
                width+=advance+(space if lines[-1] else 0.)
                lines[-1].append((word,advance))
            if len(lines)<=2 or size<=43:
                break
            size-=2
        pieces=[]
        for line in lines:
            x=-.5*(sum(w for _,w in line)+space*(len(line)-1))
            for word,width in line:
                piece,_=letters.word(word,font,size,track=tracking)
                rect=(x-piece["pad"],top-piece["pad"],piece["w"],piece["h"])
                pieces.append((piece["tex"],rect))
                x+=width+space
            top+=size*1.12
        return pieces

    @staticmethod
    def placement(lens, cue):
        depth = cue["depth"]
        unit = depth * lens.tan / 540
        x, y = cue["at"]
        x=min(1350.,max(615.,x))
        y=max(305.,y)
        centre = lens.pos + lens.f * depth + unit * ((x-960)*lens.r + (540-y)*lens.u)
        return np.array([centre, lens.r*unit, lens.u*unit, lens.f*unit])

    def draw(self, lens, t, mirror, earth_centre, radius, rotation, landings):
        for cue, path, stops, heading, pages, icon in self.cues:
            age = t - cue["start"]
            if not 0 <= age < stops[-1]:
                continue
            sample = min(age * 8., len(path) - 1)
            i = int(sample)
            placement = path[i] + (sample-i)*(path[min(i+1,len(path)-1)]-path[i])
            basis = dict(zip(("centre","rightStep","upStep","backStep"), map(tuple,placement)))
            index = int(np.searchsorted(stops, age, side="right"))
            local = age - (stops[index-1] if index else 0.)
            duration=cue["durations"][index]
            # Minimum short-beat exposure is 5.25 - .26 - .65 - .24 = 4.10 s.
            # Longer city cues leave an open stage before and after the reading.
            rest=min(2.2,max(.26,duration-6.3))
            if index==0:
                rest=cue.get("first_rest",rest)
            if local < rest or local > rest+8.:
                continue
            # A reply sits farther along the cable: it has a different depth
            # and silhouette while still pointing back to the same city.
            if index:
                placement=placement.copy()
                along,up=(48,21 if index%2 else -21)
                if cue["name"]=="Encouragement":
                    along,up=-64,74
                placement[0] += placement[1]*along + placement[2]*up + placement[3]*38
                basis=dict(zip(("centre","rightStep","upStep","backStep"),map(tuple,placement)))
            local-=rest
            visible=min(duration-rest,8.)
            enter=np.clip(local/.65,0.,1.)
            leave=1-lettering.ease((visible-local)/.24)
            life=lettering.ease(enter)*(1-leave)
            hue = tuple(rgb(NINE[cue["colour"]-1]))
            source = earth_centre + 1.012*radius*(rotation@landings[cue["city"]])
            # The celestial inscription draws a local penumbra in the air behind
            # its words. The light thread and the medallion are drawn in front.
            ink = float(cue["name"] == "Compliment" and index >= 1)
            strength = .50 if cue["name"] == "Greeting" else .28
            kit.put(self.veil, **basis, vp=lens.vp, mirror=mirror, rect=(-490.,-169.,980.,395.),
                    rise=0., opacity=life*strength, daylightInk=ink)
            self.veil_quad.render(vertices=6)
            kit.put(self.thread, **basis, vp=lens.vp, mirror=mirror, source=tuple(source), hue=hue,
                    progress=lettering.ease(local/1.1), opacity=life*(.65 if index==0 else .17))
            self.thread_strip.render(gl.TRIANGLE_STRIP, vertices=146)
            icon.use(0)
            kit.put(self.token, **basis, vp=lens.vp, mirror=mirror, eye=tuple(lens.pos), hue=hue, mask=0,
                    tokenAt=(-331,-101), yaw=.24*math.cos(age*.24)-.37*(1-life),
                    key=tuple(kit.unit(earth_centre-lens.pos+np.array([-130,110,0]))), opacity=life*float(index==0))
            self.medal.render(gl.TRIANGLE_STRIP)
            # The name and enamel seal introduce the speaker on the first arc.
            kit.put(self.shader, **basis, vp=lens.vp, mirror=mirror, hue=hue, mask=0, daylightInk=ink)
            for texture, rect in heading if index==0 else ():
                texture.use(0)
                kit.put(self.shader, rect=rect, pen=1200., opacity=life, rise=0., nameInk=1.)
                self.quad.render(vertices=6)
            words = pages[index]
            for order,(texture,rect) in enumerate(words):
                texture.use(0)
                lag = .42*order/max(len(words)-1,1)
                q = lettering.ease((enter-lag)/(1-lag))
                travel = 14*(1-q)
                pen = 1200.
                if index == 0 and cue["arrival"] == "write":
                    pen = (lettering.ease(enter)-.5)*1000
                elif index == 0 and cue["arrival"] == "settle":
                    travel -= 7*math.sin(math.pi*q)
                kit.put(self.shader, rect=rect, pen=pen, rise=travel-4*leave, opacity=q*(1-leave), nameInk=0.)
                self.quad.render(vertices=6)


class Scene:
    # At the lens a copper staff line becomes a wide, defocused patch. Let
    # its light fall away before it crosses the musicians or fills the image.
    from flight_path import FRAG as _foil
    flight_material=_foil.replace("uniform vec3 eye,gold,rose;", "uniform vec3 eye,gold,rose,heading; uniform float metre;").replace(
        "if(a<.009)discard;",
        """float depth=dot(world-eye,heading)/metre;
           a*=smoothstep(.72,1.9,depth);
           c=c/(vec3(1.)+.38*c);
           if(a<.009)discard;""")
    blur_spin = 2.32
    mirrored = True

    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        self.earth = cfg["earth"]; self.E = np.array(self.earth["centre"], float); self.R = float(self.earth["radius"])
        self.st = cfg["stage"]; self.A = np.array(self.st["centre"], float)
        self.glows = np.array([[1.0, 0.62, 0.25]] + [0.55 * rgb(h) / max(rgb(h).max(), 1e-3) + np.array([0.45, 0.30, 0.14]) for h in NINE])
        self.glows[9] = [0.30, 0.46, 1.0]                       # Compliment's navy glows a lighter blue
        self.tones = np.array([[1.0, 0.70, 0.30]] + [0.8 * rgb(h) / max(rgb(h).max(), 1e-3) + 0.12 for h in NINE])
        self.tones[9] = [0.25, 0.42, 1.0]
        self.p_sky = stage.screen(SKY_FRAG)
        self.p_earth = C.program(vertex_shader=EARTH_VERT, fragment_shader=EARTH_FRAG)
        self.p_air = C.program(vertex_shader=EARTH_VERT, fragment_shader=AIR_FRAG)
        self.p_fig = C.program(vertex_shader=FIG_VERT, fragment_shader=FIG_FRAG)
        self.p_plat = C.program(vertex_shader=PLAT_VERT, fragment_shader=PLAT_FRAG)
        self.p_rib = C.program(vertex_shader=RIBBON_VERT, fragment_shader=RIBBON_FRAG)
        self.p_glint = C.program(vertex_shader=GLINT_VERT, fragment_shader=GLINT_FRAG)
        self.p_heart = C.program(vertex_shader=HEART_VERT, fragment_shader=HEART_FRAG)
        self.p_dust = C.program(vertex_shader=DUST_VERT, fragment_shader=DUST_FRAG)
        self.p_rays = stage.screen(RAYS_FRAG)
        self.p_fig["nine"].write(self.tones.astype("f4").tobytes())
        a = np.linspace(-np.pi / 2, np.pi / 2, 97)
        ball = kit.lathe([np.stack([np.cos(a), np.sin(a)], axis=1)], 192, 0)
        self.globe = stage.mesh(self.p_earth, ball); self.shell = stage.mesh(self.p_air, ball)
        self.build_maps(C)
        self.build_deck(stage)
        self.build_figures(stage)
        self.build_glints(C)
        self.build_hearts(C)
        self.forged_hearts = s10_principals.ForgedHearts(stage, *self.emblem_frame())
        rng = np.random.default_rng(9); ns = self.cfg["sky"].get("ribbon_grains", 5200)
        self.n_rib = ns
        self.ribs = C.vertex_array(self.p_rib, [(C.buffer(rng.random((ns, 4)).astype("f4").tobytes()), "4f", "cs")], skip_errors=True)
        rng = np.random.default_rng(5); nd = self.cfg["sky"].get("dust_count", 7000)
        dust = np.concatenate([rng.uniform(-12, 12, (nd, 3)), rng.uniform(0, 1000, (nd, 1))], axis=1)
        self.dust = C.vertex_array(self.p_dust, [(C.buffer(dust.astype("f4").tobytes()), "4f", "seed")], skip_errors=True)
        self.n_dust = nd
        self.setup_words(stage)
        self.inscriptions = Inscriptions(stage, self.letters, cfg, self.track) if cfg.get("inscriptions") else None
        print(f"s10: {self.n_figures} figures of {self.n_grains} grains, {self.n_glints} lights on the Earth, {self.n_hearts} in the hearts", flush=True)

    # ---- the Earth's maps, and the map of when each place receives the light
    def build_maps(self, C):
        def tex(a, comps):
            a = np.ascontiguousarray(a)
            tx = C.texture((a.shape[1], a.shape[0]), comps, a.tobytes())
            tx.build_mipmaps(); tx.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); tx.repeat_x = True; tx.repeat_y = False
            return tx
        day = np.asarray(Image.open(DATA / "uhd/bmng-december.jpg").convert("RGB"))
        land = Image.open(DATA / "land.png").convert("L")
        soft = np.asarray(land.filter(ImageFilter.GaussianBlur(2.2)), "f4") / 255
        coast = np.clip(4 * soft * (1 - soft), 0, 1) ** 1.5
        lc = np.stack([np.asarray(land, "f4") / 255, coast], -1)
        night = np.asarray(Image.open(DATA / "night.jpg").convert("L"))
        self.t_weather = tex(np.asarray(Image.open(DATA / "uhd/weather.jpg").convert("L")), 1)
        self.t_day = tex(day, 3); self.t_land = tex((lc * 255).astype("u1"), 2); self.t_night = tex(night, 1)
        self.land = lc; self.night = night.astype("f4") / 255
        puff = np.abs(2 * kit.fractal_noise((64, 64, 64), 2.3, 4) - 1) ** 0.8
        n3 = np.stack([kit.fractal_noise((64, 64, 64), 2.7, 3), puff], axis=-1)
        self.noise = C.texture3d((64, 64, 64), 2, n3.astype("f2").tobytes(), dtype="f2"); self.noise.filter = (gl.LINEAR, gl.LINEAR)
        # when the light reaches each place, and in which colour
        W, H = 1024, 512
        lon = (np.arange(W) + 0.5) / W * 360 - 180; lat = 90 - (np.arange(H) + 0.5) / H * 180
        D = lonlat(*np.meshgrid(lon, lat))
        arr = np.full((H, W), 1e6); col = np.zeros((H, W, 3)); wsum = np.zeros((H, W))
        each = []
        for L in self.cfg["landings"]:
            ang = np.degrees(np.arccos(np.clip(D @ lonlat(L["lon"], L["lat"]), -1, 1)))
            when = L["t"] + (ang / L["speed"]) ** L.get("curve", 1.0)
            reach = L.get("reach", 180.0)
            strength = np.clip((reach - ang) / (0.45 * reach), 0, 1); strength = strength * strength * (3 - 2 * strength)   # the light thins out toward the end of its reach
            each.append((when, self.glows[L.get("colour", 0)], strength)); arr = np.minimum(arr, np.where(strength > 0.02, when, 1e6))
        for when, c, strength in each:
            w = np.exp(-np.clip(when - arr, 0, 60) / 1.2) * strength; col += w[..., None] * c * strength[..., None]; wsum += w
        col /= np.maximum(wsum, 1e-6)[..., None]
        self.lit_map = np.concatenate([col, arr[..., None]], -1).astype("f4")
        self.t_lit = C.texture((W, H), 4, self.lit_map.tobytes(), dtype="f4")
        self.t_lit.filter = (gl.LINEAR, gl.LINEAR); self.t_lit.repeat_x = True; self.t_lit.repeat_y = False
        self.landing = {L["name"]: lonlat(L["lon"], L["lat"]) for L in self.cfg["landings"]}

    # ---- the deck, the steps and the hull
    def build_deck(self, stage):
        s = self.st; A = self.A; Rd = s["deck"]; up = (0, 1e4, 0); parts = []
        r = np.linspace(0.05, Rd, 26); a = np.linspace(0, 2 * np.pi, 121)
        P = np.stack([r[:, None] * np.sin(a)[None], 0 * r[:, None] * a[None], r[:, None] * np.cos(a)[None]], -1)
        parts.append(kit.sheet(P, DECK, facing=up))
        ring = np.stack([Rd * np.sin(a), 0 * a - 0.02, Rd * np.cos(a)], 1)
        parts.append(kit.tube(ring, 0.13, 8, GOLD))
        prof = kit.curve([(0.0, -4.6), (0.5, -3.9), (5.0, -3.1), (11.0, -1.9), (15.5, -0.8), (Rd, -0.06)], 40)
        parts.append(kit.lathe([prof], 96, HULL))
        # Repoussé flutes follow the bowl profile, catching the Earth along one
        # shoulder and the footlights along the other as the camera rises.
        flute = s["fluting"]
        u = np.linspace(0, 1, len(prof))
        for azimuth in np.linspace(0, 2 * np.pi, flute["count"], endpoint=False):
            angle = azimuth + flute["twist"] * u
            radius = prof[:, 0] + .035
            path = np.column_stack((radius * np.sin(angle), prof[:, 1], radius * np.cos(angle)))
            parts.append(kit.tube(path[4:], flute["radius"], 6, GOLD))
        parts.append(kit.lathe([np.array([(0.0, -6.4), (0.16, -5.6), (0.42, -4.9), (0.6, -4.4), (0.2, -4.0)])], 24, GOLD))
        rows, hs = s["choir_rows"], s["choir_heights"]; half = math.radians(s["choir_half"] + 3.0); back = rows[-1] + 0.9
        fronts = [rr - 0.62 for rr in rows] + [back]
        for i in range(len(rows)):
            y0 = hs[i - 1] if i else 0.0
            parts.append(arc_sheet(A, fronts[i], hs[i], fronts[i + 1], hs[i], -half, half, 72, TREAD, up))
            parts.append(arc_sheet(A, fronts[i], y0, fronts[i], hs[i], -half, half, 72, RISER, (A[0], 0.5, A[2])))
            for sg in (-1, 1):
                d = np.array([math.sin(sg * half), 0, -math.cos(sg * half)])
                p0, p1 = A + d * fronts[i], A + d * back
                parts.append(kit.quad(p0, p1, p1 + (0, hs[i], 0), p0 + (0, hs[i], 0), RISER, facing=p0 + np.cross(d, (0, 1, 0)) * -sg * 9 + (0, 1, 0)))
        parts.append(arc_sheet(A, back, 0.0, back, hs[-1], -half, half, 72, HULL, (A[0], 1.0, A[2] - 1e4)))
        # The pierced gallery has two bronze cords crossing at each opening.
        # These are physical ribs, visible in profile and in the reflected pass.
        for y, radius in ((.18, Rd-.13), (.63, Rd-.19), (.67, Rd-.19)):
            parts.append(kit.tube(np.column_stack((radius*np.sin(a),np.full_like(a,y),radius*np.cos(a))), .023, 8, GOLD))
        for sign in (-1,1):
            az=np.linspace(0.,2*np.pi,1345)
            height=.39+sign*.22*np.cos(36*az)
            pts=np.column_stack(((Rd-.15)*np.sin(az),height,(Rd-.15)*np.cos(az)))
            parts.append(kit.tube(pts,.024,6,GOLD))
        self.deck = stage.mesh(self.p_plat, kit.join(parts))
        self.arc_r = list(s["orch_rows"]) + list(rows)

    # ---- the players and singers
    def build_figures(self, stage):
        C = stage.ctx
        s = self.st; rng = np.random.default_rng(s.get("seed", 3)); dn = s.get("density", 1.0); A = self.A; sec = self.cfg["sections"]
        kinds = {"singer0": (singer(rng, dn, 0), dict(slide=(0, 0, 0), amp=0.0)), "singer1": (singer(rng, dn, 1), dict(slide=(0, 0, 0), amp=0.0)),
                 "violin": violinist(rng, dn), "cello": cellist(rng, dn), "trumpet": trumpeter(rng, dn), "harp": harpist(rng, dn),
                 "conductor": (conductor(rng, dn), dict(slide=(0, 0, 0), amp=0.0))}
        who = {k: [] for k in kinds}; self.anchor = {}
        def put(kind, r, phi, y, section, colour, height, delay, role=0):
            p = A + np.array([r * math.sin(phi), y, -r * math.cos(phi)])
            who[kind].append([*p, -phi, height, rng.uniform(0, 6.283), colour, sec[section] + delay, rng.uniform(0.85, 1.15), role, 0, 0])
        half = math.radians(s["orch_half"])
        for i, r in enumerate(s["orch_rows"]):
            n = max(int(2 * half * r / s["orch_gap"]), 2)
            for j in range(n):
                phi = -half + (j + 0.5) / n * 2 * half; deg = math.degrees(phi)
                # Leave an aisle between the principal desk and its listeners.
                if i == 0 and j < n // 2:
                    continue
                if i == len(s["orch_rows"]) - 1:
                    kind = "harp" if j == 0 else "trumpet"
                elif i == len(s["orch_rows"]) - 2:
                    kind = "violin" if deg < -24 else ("cello" if deg > 24 else "trumpet")
                else:
                    kind = "violin" if deg < 6 else "cello"
                section = {"violin": "violins", "cello": "cellos", "trumpet": "brass", "harp": "harp"}[kind]
                colour = 1 + min(int((phi + half) / (2 * half) * 9), 8)
                role = {1: 1, 2: -1}.get(j, 0) if i == 1 else 0
                put(kind, r, phi, 0.0, section, colour, rng.uniform(0.96, 1.04),
                    abs(phi) * 1.2 + i * .25, role)
        half = math.radians(s["choir_half"])
        for i, (r, y) in enumerate(zip(s["choir_rows"], s["choir_heights"])):
            n = max(int(2 * half * r / s["choir_gap"]), 2)
            for j in range(n):
                phi = -half + (j + 0.5) / n * 2 * half
                colour = 1 + min(int((phi + half) / (2 * half) * 9), 8)
                put("singer0" if (i + j) % 3 else "singer1", r, phi, y, f"choir{i}", colour, rng.uniform(0.94, 1.05), abs(phi) * 1.6)
        who["conductor"].append([A[0], 0.16, A[2], math.pi, 1.03, 0.0, 0, sec["conductor"], 1.2, 0, 0, 0])
        self.principal_program = C.program(vertex_shader=s10_principals.VERT, fragment_shader=s10_principals.FRAG)
        self.principal_mesh = stage.mesh(self.principal_program, s10_principals.seated_player(),
                                         (np.asarray(who["violin"], "f4"), "4f 4f 4f", "fa", "fb", "fc"))
        self.violin_count = len(who["violin"])
        self.principal_program["nine"].write(self.tones.astype("f4").tobytes())
        self.singer_meshes = []
        for pose in (0,1):
            cast = np.asarray(who[f"singer{pose}"], "f4")
            geometry = s10_principals.chorister(pose)
            mesh = stage.mesh(self.principal_program, geometry, (cast, "4f 4f 4f", "fa", "fb", "fc"))
            self.singer_meshes.append((mesh,len(cast)))
        self.figs = []; self.n_figures = 0; self.n_grains = 0
        for kind, (pts, mv) in kinds.items():
            inst = np.array(who[kind], "f4")
            if not len(inst):
                continue
            vao = C.vertex_array(self.p_fig, [(C.buffer(pts.tobytes()), "4f 4f", "pp", "pq"), (C.buffer(inst.tobytes()), "4f 4f 4f/i", "fa", "fb", "fc")], skip_errors=True)
            self.figs.append((vao, len(pts), len(inst), mv, kind)); self.n_figures += len(inst); self.n_grains += len(pts) * len(inst)
        top = s["choir_heights"][-1] + 2.2; rr = s["choir_rows"][-2]
        for name, deg, r, y in (("choirL", -40, rr, top), ("choirC", 0, rr, top), ("choirR", 40, rr, top), ("choirLL", -55, rr, top), ("choirRR", 55, rr, top),
                                ("orchL", -45, 6.0, 2.0), ("orchR", 45, 6.0, 2.0), ("orchC", 0, 7.0, 2.2), ("harp", -62, s["orch_rows"][-1], 2.4)):
            ph = math.radians(deg); self.anchor[name] = A + np.array([r * math.sin(ph), y, -r * math.cos(ph)])
        self.anchor["conductor"] = A + np.array([0, 2.2, 0])

    # ---- the glitter on the Earth: cities and coasts
    def build_glints(self, C):
        n = self.cfg["earth"].get("glints", 60000); rng = np.random.default_rng(21)
        H, W = self.land.shape[:2]
        small = self.night.reshape(H, 2, W, 2).mean((1, 3)) if self.night.shape[0] == 2 * H else self.night
        lat = 90 - (np.arange(H) + 0.5) / H * 180
        w = (small * 3.0 + self.land[..., 1] * 0.35 + self.land[..., 0] * 0.03) * np.cos(np.radians(lat))[:, None]
        idx = rng.choice(w.size, n, p=(w / w.sum()).ravel()); iy, ix = np.divmod(idx, W)
        lo = (ix + rng.random(n)) / W * 360 - 180; la = 90 - (iy + rng.random(n)) / H * 180
        D = lonlat(lo, la)
        ly = np.clip(((90 - la) / 180 * 512).astype(int), 0, 511); lx = ((lo + 180) / 360 * 1024).astype(int) % 1024
        lit = self.lit_map[ly, lx]
        size = 0.16 + 0.42 * rng.random(n) ** 3
        data = np.concatenate([D, size[:, None], lit[:, :3], lit[:, 3:4] + 7.0 * rng.random((n, 1)) ** 2, rng.random((n, 2)), np.zeros((n, 2))], 1).astype("f4")
        self.glints = C.vertex_array(self.p_glint, [(C.buffer(data.tobytes()), "4f 4f 4f", "ga", "gb", "gd")], skip_errors=True)
        self.n_glints = n

    # ---- the two hearts that hold the Earth: the emblem, with the Earth as its globe
    def emblem_frame(self):
        from p3d import brand
        sh = self.cfg["shapes"]
        f = kit.unit(self.E - np.array(sh["seen_from"], float)); r = kit.unit(np.cross(f, [0, 1, 0])); u = np.cross(r, f)
        height = self.R * sh.get("globe_fit", 1.03) / brand.GLOBE_RADIUS
        gx, gy = brand.GLOBE_CENTER
        centre = self.E - (r * gx + u * gy) * height
        return centre, r, u, f, height

    def build_hearts(self, C):
        from p3d import brand
        sh = self.cfg["shapes"]; rng = np.random.default_rng(31)
        centre, r, u, f, height = self.emblem_frame()
        self.emblem_centre, self.emblem_height = centre, height
        pts = brand.logo_points(n=sh.get("points", 26000), seed=7)
        keep = np.isin(pts["part"], [brand.PARTS.index(p) for p in ("heart_r", "heart_l", "ring", "branch_l", "branch_r")])
        idx = np.flatnonzero(keep); m = min(sh.get("count", 30000), len(idx))
        idx = rng.choice(idx, m, replace=False, p=pts["weight"][idx] / pts["weight"][idx].sum())
        x, y = pts["x"][idx], pts["y"][idx]
        target = centre + (x[:, None] * r + y[:, None] * u) * height + f * rng.normal(0, .31, m)[:, None]
        ecol = np.asarray(pts["rgb"], float)[idx]
        if ecol.max() > 1.5: ecol = ecol / 255.0
        # each leaves the Earth from the side of the globe nearest its place, on the half that faces the lens
        d = rng.normal(size=(m, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        d = kit.unit(-f)[None] * rng.uniform(0.15, 1.0, m)[:, None] + d * 0.8 + (target - self.E) / height * 2.2
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        size = sh.get("grain", 1.5) * rng.uniform(0.6, 1.4, m)
        data = np.concatenate([d, (.83 * (y-y.min())/max(np.ptp(y),1e-6) + .17*rng.random(m))[:, None], target, size[:, None], ecol ** 2.2 * 1.05, rng.random((m, 1))], 1).astype("f4")
        self.hearts = C.vertex_array(self.p_heart, [(C.buffer(data.tobytes()), "4f 4f 4f", "ha", "hb", "hc")], skip_errors=True)
        self.n_hearts = m

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = lettering.Lettering(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.emblem = L.picture(logo, 1.0)

    # ---- the values of a moment
    def pulse(self, t):
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.3) for h in self.cfg.get("hits", []) if 0 <= t - h[0] < 2.0))

    def values(self, t):
        L, k, e = self.look, self.cfg["sky"], self.earth
        M = turn_matrix(e, t)
        sun = kit.unit(L("sun_dir", t)); lv = L("level", t)
        day = L("day", t)
        lit = [lv * float(kit.smooth(0.0, 2.4, t - self.cfg["sections"][n])) for n in ("violins", "violins", "cellos", "brass", "choir0", "choir1", "choir2", "choir3")]
        return {"t": t, "M": M, "night": L("night", t), "day": day, "sunGain": L("sun", t), "SUN": tuple(sun), "sunCol": tuple(L("sun_colour", t)),
                "dayTop": tuple(k["day_top"]), "dayMid": tuple(k["day_mid"]), "dayLow": tuple(k["day_low"]), "dayUp": tuple(kit.unit(k["day_up"])), "E": tuple(self.E), "R": self.R,
                "moonGain": L("moon", t), "moonCol": tuple(k["moon_colour"]), "MOON": tuple(kit.unit(k["moon_toward"])),
                "earthGlow": L("earth", t), "cityGain": k["cities"], "globe": L("globe", t), "earthFade": L("earth_fade", t),
                "pulse": self.pulse(t), "cloudT": t * k.get("cloud_drift", 0.0008), "airGlow": L("air", t),
                "level": lv, "voice": L("voice", t), "lamps": L("lamps", t), "beat": self.cfg["music"]["beat"] * 2.0, "fade": L("figures", t),
                "KEY": tuple(kit.unit(kit.unit(self.E - self.A) * (1 - day) + sun * day + np.array([0, 0.2, 0]))),
                "keyCol": tuple(np.array(k["earth_colour"]) * (0.5 + L("moon", t)) + np.array(L("sun_colour", t)) * L("sun", t) * L("sun_stage", t) * 0.6),
                "earthCol": tuple(k["earth_colour"]), "earthShine": L("shine", t), "A": tuple(self.A), "deckR": self.st["deck"],
                "skyAmb": tuple(np.array(k["ambient"]) + np.array(k["day_low"]) * day * 0.55), "glowK": k.get("pool", 1.0),
                "arcR": np.array(self.arc_r, "f4"), "arcLit": np.array(lit, "f4"), "actors": L("actors", t), "grain": self.st.get("grain", 1.3),
                "heartT": self.cfg["shapes"]["heart_at"], "heartDur": self.cfg["shapes"]["heart_takes"], "heartSpread": self.cfg["shapes"]["heart_spread"]}

    def lens(self, t, aspect, jitter):
        tr = self.track
        # no sub-pixel jitter in this film: the Earth's cloud and coast edges are hard, and a half-pixel shift that
        # changes every frame made them shimmer (eight one-frame faults in the first draft's ending, none without it)
        lens = kit.Lens(tr("pos", t), tr("look", t), tr("fov", t), tr("focus", t), tr("blur", t), aspect,
                        roll=tr("roll", t), near=0.3, far=6000.0, jitter=(0, 0))
        self.mirrored = self.stage_seen(lens) and np.linalg.norm(lens.pos - self.A) < 160.0    # the deck's mirror only when it can be seen
        return lens

    def stage_seen(self, lens):
        """Whether any of the stage can be in the picture (with room to spare)."""
        to = np.array([0.0, 1.0, 0.0]) - lens.pos; d = np.linalg.norm(to)
        if d < 30.0:
            return True
        ang = math.degrees(math.acos(float(np.clip(to @ lens.f / d, -1, 1))))
        half = math.degrees(math.atan(lens.tan * math.hypot(1.0, lens.aspect)))
        return ang < half + math.degrees(math.asin(min(20.0 / d, 1.0))) + 6.0

    def place(self, where, M):
        """A place by name (a part of the stage, a landing on the Earth) or as written."""
        if isinstance(where, str):
            if where in self.anchor: return self.anchor[where]
            return self.E + (M @ self.landing[where]) * self.R * 1.006
        if len(where) == 2:
            return self.E + (M @ lonlat(*where)) * self.R * 1.006
        return np.array(where, float)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens, mirror); M = v.pop("M")
        m3 = M.T.astype("f4").tobytes()
        target = C.fbo; half = 1.0 if mirror > 0 else 0.5
        px = stage.H / (2 * lens.tan) * half
        self.t_weather.use(8); self.t_day.use(2); self.t_land.use(3); self.t_night.use(4); self.t_lit.use(5); self.noise.use(6); stage.mirror_tex.use(7)
        C.disable(gl.DEPTH_TEST)
        kit.put(self.p_sky[0], mistTex=6, **v, **lv); self.p_sky[1].render(vertices=3)
        C.enable(gl.DEPTH_TEST)
        kit.put(self.p_earth, grow=1.0, weatherTex=8, dayTex=2, landTex=3, nightTex=4, litTex=5, noiseTex=6, pxAngle=2 * lens.tan / (stage.H * half), **v, **lv)
        self.p_earth["M"].write(m3)
        if v["earthFade"] < 0.999:
            self.globe.render()
        seen = self.stage_seen(lens)
        if seen:
            # the mirror is drawn only within 160 m (see lens); its share fades out before that, so no frame reads an old one
            far = float(np.linalg.norm(lens.pos - self.A))
            kit.put(self.p_plat, reflTex=7, res=(stage.W, stage.H), reflGain=float(1.0 - kit.smooth(125.0, 158.0, far)), **v, **lv)
            self.p_plat["sunGain"].value = v["sunGain"] * self.look("sun_stage", t)
            self.deck.render()
            if v["fade"] > .02:
                kit.put(self.principal_program, **v, **lv)
                self.principal_mesh.render(instances=self.violin_count)
                for mesh, count in self.singer_meshes:
                    mesh.render(instances=count)
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE); target.depth_mask = False
        air = self.earth.get("air", 1.05)
        kit.put(self.p_air, grow=air, **v, **lv)
        self.shell.render()
        C.enable(gl.PROGRAM_POINT_SIZE)
        if v["earthGlow"] > 0.003:
            kit.put(self.p_glint, pxScale=px, **v, **lv); self.p_glint["M"].write(m3)
            self.glints.render(gl.POINTS, vertices=self.n_glints)
        # grains nearer than what is behind them take their own distance, so the lens focuses on them
        C.blend_equation = (gl.FUNC_ADD, gl.MIN)
        if v["fade"] > 0.003 and seen:
            # from far away, and in the mirror, a thinner share of each body's grains, each a little brighter
            share = float(np.clip(48.0 / np.linalg.norm(lens.pos - self.A), 0.25, 1.0)) * (1.0 if mirror > 0 else 0.5)
            v2 = dict(v, fade=v["fade"] / share ** 0.85)
            kit.put(self.p_fig, pxScale=px, **v2, **lv)
            for vao, n, count, mv, kind in self.figs:
                a1 = 0.32 if kind == "conductor" else 0.0
                kit.put(self.p_fig, limb1=(0.215, 1.42, 0.0, a1), limb2=(-0.215, 1.42, 0.0, a1 * 0.8), slide=tuple(mv["slide"]), slideAmp=mv["amp"] * min(v["level"] * 1.5, 1.0))
                vao.render(gl.POINTS, vertices=max(int(n * share), 1), instances=count)
        for rb in self.cfg.get("ribbons", []):
            emit = rb.get("emit", 5.0); dur = rb["takes"]
            if not (rb["t"] - 0.1 <= t <= rb["t"] + emit + dur * 1.1):
                continue
            tone = self.glows[rb.get("colour", 0)] * rb.get("gain", 1.0)
            if "over" in rb:                                  # an arc over the sea, coast to coast
                a, b = (M @ (self.landing[w] if isinstance(w, str) else lonlat(*w)) for w in rb["over"])
                kit.put(self.p_rib, mode=1.0, p0=tuple(a), p3=tuple(b), lift=rb.get("lift", 0.07), spread=rb.get("spread", 1.3), t0=rb["t"], dur=dur, emit=emit,
                        pxScale=px, tone=tuple(tone), **v, **lv)
            else:
                p0 = self.place(rb["from"], M); p3 = self.place(rb["to"], M); n3 = kit.unit(p3 - self.E)
                via = M @ lonlat(*rb["via"]) if "via" in rb else kit.unit(n3 + kit.unit(p0 - self.E) * 0.6)
                p1 = p0 + np.array(rb.get("rise", [0, 26, -18]), float)
                p2 = self.E + kit.unit(n3 * 0.8 + via * 0.6) * self.R * rb.get("skim", 1.22)
                kit.put(self.p_rib, mode=0.0, p0=tuple(p0), p1=tuple(p1), p2=tuple(p2), p3=tuple(p3), spread=rb.get("spread", 1.0), t0=rb["t"], dur=dur, emit=emit,
                        pxScale=px, tone=tuple(tone), **v, **lv)
            self.ribs.render(gl.POINTS, vertices=int(self.n_rib * rb.get("share", 1.0)))
        sh = self.cfg["shapes"]
        C.blend_equation = gl.FUNC_ADD
        if t >= sh["heart_at"]:
            C.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            self.forged_hearts.draw(lv, t, sh)
            kit.put(self.p_heart, pxScale=px, emblemC=tuple(self.emblem_centre), freeT=max(t - sh["card_at"], 0.0), **v, **lv)
            self.hearts.render(gl.POINTS, vertices=self.n_hearts)
            C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        if mirror > 0:
            k = self.cfg["sky"]
            kit.put(self.p_dust, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5, level=v["level"],
                    dustCol=tuple(k["dust_colour"]), dustGain=k["dust"] * (0.3 + 0.7 * v["level"]) * (1 - 0.6 * v["day"]) * (1. - float(kit.smooth(204., 208., t))), fade=1.0, t=t, **lv)
            self.dust.render(gl.POINTS, vertices=self.n_dust)
        if self.inscriptions:
            C.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            self.inscriptions.draw(lens, t, mirror, self.E, self.R, M, self.landing)
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        gain = self.look("rays", t)
        if gain <= 0.003:
            return
        sun = kit.unit(self.look("sun_dir", t)); z = sun @ lens.f
        if z <= 0.02:
            return
        at = (0.5 + 0.5 * (sun @ lens.r) / (z * lens.tan * lens.aspect), 0.5 + 0.5 * (sun @ lens.u) / (z * lens.tan))
        stage.hdr.use(0)
        stage.run(self.p_rays, stage.scratch_fbo, src=0, sunAt=at, gain=gain * kit.smooth(0.02, 0.3, z),
                  seedf=float(int(t * 6000) % 89), aspect=lens.aspect)
        stage.add_scratch()

    def over(self, stage, t):
        """The lettering and the emblem, laid sharp over the picture."""
        L = self.letters; L.exposure = self.track("exposure", t)
        sh = self.cfg["shapes"]
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        if show > 0:
            # the emblem stands where the hearts and the Earth made it, then rises to its place on the end card
            lens = self.lens(t, L.aspect, (0, 0)); c = self.emblem_centre - lens.pos
            z = c @ lens.f
            x = (0.5 + 0.5 * (c @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (c @ lens.u) / (z * lens.tan)) * 1080
            h = self.emblem_height * sh.get("mark_fit", 1.12) / (z * 2 * lens.tan) * 1080
            k = kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x + (cx - x) * k, y + (cy - y) * k, h + (ch - h) * k
            w = h * self.emblem["w"]
            glow = 1.0 + sh.get("mark_glow", 0.5) * math.exp(-((t - sh["mark_at"] - sh["mark_takes"]) / 1.2) ** 2)
            L.put(self.emblem, x - w / 2, y - h / 2, colour=(glow, glow, glow), alpha=float(show), w=w, h=h)
        for b in self.blocks.values():
            b.draw(t, self.blocks)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    from flight_path import directed
    from s10_flight_score import ROUTES, PALETTE, HOLDS
    kit.render("s10", directed(Scene, ROUTES, PALETTE, 10, HOLDS))

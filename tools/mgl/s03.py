"""I Reminisce About Your Love (Song 3): the keepsake table by the window.

Night, rain on the glass, one glass oil lamp with a living flame. On the wooden table lie the
things of memory: a stack of letters with deckled edges, a coral envelope sealed with a flower
of wax, a satin ribbon, a brass key and thimble, two old books, an inkwell, a folded paper heart.
A thread of gold light runs from the seal to the letters; one lifts and folds itself, crease by
crease, into a paper bird and circles in the lamp light. More follow in the nine colours. The
window swings open, the rain clears, and the birds stream out toward a rose dawn; at the last
climax the flock wheels in the first sun above the table, then settles into the emblem.

Every sheet is one square of paper folded by true hinges (a spine fold, two wing folds, the neck
and tail turned up), so the fold is a plain function of the time. Light is worked out per point
from the lamp (with soft shadows of the things and the birds near it), the sky through the window,
and at dawn the sun through the panes with the glazing bars' shadows.
"""
import math
import json
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image
import kit
import lettering
from s03_correspondents import Correspondents
from s03_flight import build_rail, lens_on, passage, InkLight
from s03_atelier import casement_detail, marquetry_window, lakeside
from s03_folio_render import ASSETS as INK_ASSETS
from s03_folio import Folio, PressedEmblem, endpaper, Frontispiece

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))

NINE = ["#FF4B5A", "#FFAF4C", "#FFCD01", "#28BB4A", "#3DB4FF", "#637AFF", "#A768FF", "#FF56AA", "#304D9B"]
NAMES = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
         "Consideration", "Compliment"]

def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2

(WOOD, WALL, FRAME, PAPER, ENVELOPE, WAX, BRASS, RIBBON, LEATHER, PAGES, INKGLASS, HEART, CURTAIN, FLOOR,
 STACKSIDE, THREAD0, THREAD1, THREAD2) = range(18)

WZ, WX, WY0, WY1 = -1.00, 0.90, 0.12, 1.72        # the window: wall plane, half width, sill and head
SHEET = 0.16                                       # a letter's side, metres
KEEL = 0.20                                        # the bird's keel, as a share of the sheet's half diagonal

# ------------------------------------------------------------------ the things on the table

def turned(mesh, at, turn=0.0, scale=1.0):
    return kit.move(mesh, at, turn, scale)

def flat_sheet(side, y, curl, seed, mat=PAPER, n=7):
    """A square sheet lying nearly flat, its corners lifting a little."""
    rng = np.random.default_rng(seed)
    u = np.linspace(-0.5, 0.5, n); U, V = np.meshgrid(u, u, indexing="ij")
    lift = curl * (np.abs(U * V) * 4) ** 1.5 * (0.5 + rng.random((1, 1))) + curl * 0.25 * np.sin(U * 5 + seed) * np.sin(V * 4 + seed * 2)
    P = np.stack([U * side, y + np.maximum(lift, -y * 0.5), V * side], axis=-1)
    return kit.sheet(P, mat, uv=np.stack([U, V], axis=-1), facing=(0, 9, 0))

def letter_stack(at, turn):
    parts = [kit.box((0, 0.013, 0), (SHEET * 0.985, 0.026, SHEET * 0.985), STACKSIDE)]
    rng = np.random.default_rng(31)
    for i in range(9):
        s = flat_sheet(SHEET, 0.0262 + i * 0.0011, 0.0035 + 0.002 * (i > 6), 40 + i)
        parts.append(kit.move(s, (rng.normal(0, 0.004), 0, rng.normal(0, 0.004)), rng.normal(0, 5.0)))
    return turned(kit.join(parts), at, turn)

def loose_letters():
    """A few letters lying about the table, one half under the envelope."""
    out = []
    for i, (x, z, turn) in enumerate([(-0.07, 0.30, 31), (0.20, -0.30, -18), (-0.30, -0.02, 62), (0.52, 0.16, 12)]):
        out.append(turned(flat_sheet(SHEET, 0.0012 + 0.0004 * i, 0.006, 70 + i), (x, 0, z), turn))
    return kit.join(out)

def envelope(at, turn):
    w, h = 0.23, 0.155
    u = np.linspace(-0.5, 0.5, 13); v = np.linspace(-0.5, 0.5, 9); U, V = np.meshgrid(u, v, indexing="ij")
    puff = 0.0035 + 0.006 * (1 - (2 * U) ** 2) * (1 - (2 * V) ** 2)
    P = np.stack([U * w, 0.0022 + puff, V * h], axis=-1)
    body = kit.sheet(P, ENVELOPE, uv=np.stack([U * w, V * h], axis=-1), facing=(0, 9, 0))
    # the seal: a small flower of wax, six raised petals round a boss
    petals = lambda ang, y, r: r * (1 + 0.20 * np.cos(6 * ang) * np.clip(r / 0.012, 0, 1))
    prof = kit.curve([(0.0195, 0.0), (0.0205, 0.0016), (0.0170, 0.0040), (0.0105, 0.0046), (0.0085, 0.0040),
                      (0.0070, 0.0058), (0.0035, 0.0074), (0.0, 0.0078)], 22)
    seal = kit.move(kit.lathe([prof], 60, WAX, petals), (0, 0.0118, -0.006))
    return turned(kit.join([body, seal]), at, turn)

def ribbon():
    pts = np.array([(-0.33, 0.004, 0.36), (-0.24, 0.016, 0.40), (-0.14, 0.004, 0.37), (-0.05, 0.003, 0.41), (0.04, 0.020, 0.46),
                    (0.12, 0.004, 0.43), (0.17, 0.003, 0.36), (0.13, 0.026, 0.31), (0.08, 0.004, 0.335), (0.12, 0.003, 0.39),
                    (0.21, 0.012, 0.44), (0.31, 0.003, 0.47), (0.40, 0.003, 0.44)])
    path = kit.curve(pts, 150)
    tan = np.gradient(path, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    side = np.cross(tan, [0, 1.0, 0]); side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, tan)
    twist = 0.5 * np.sin(np.linspace(0, 9, len(path)))
    s2 = side * np.cos(twist)[:, None] + up * np.sin(twist)[:, None]; u2 = np.cross(s2, tan)
    path = path + np.array([0, 0.004, 0]) * np.abs(np.sin(twist))[:, None]
    V, T = kit.sweep(path, s2, u2, [np.array([(-0.012, 0.0), (-0.004, 0.0006), (0.004, 0.0006), (0.012, 0.0)])], RIBBON)
    V[:, 3:6] *= np.where(V[:, 4:5] < 0, -1.0, 1.0)
    return V, T

def key(at, turn):
    a = np.linspace(0, 2 * np.pi, 33)
    bow = kit.tube(np.stack([-0.019 + 0.017 * np.cos(a), np.full_like(a, 0.0045), 0.017 * np.sin(a)], axis=1), 0.0032, 8, BRASS)
    inner = kit.tube(np.stack([-0.019 + 0.007 * np.cos(a), np.full_like(a, 0.0045), 0.007 * np.sin(a)], axis=1), 0.0018, 6, BRASS)
    shaft = kit.tube(np.array([(-0.002, 0.0045, 0), (0.03, 0.0045, 0), (0.06, 0.0045, 0), (0.088, 0.0045, 0)]), 0.0034, 10, BRASS)
    collar = kit.tube(np.array([(0.004, 0.0045, 0), (0.008, 0.0045, 0), (0.012, 0.0045, 0)]), 0.0052, 10, BRASS)
    bits = [kit.box((0.080, 0.0045, 0.008), (0.012, 0.004, 0.014), BRASS), kit.box((0.066, 0.0045, 0.0065), (0.008, 0.004, 0.011), BRASS)]
    return turned(kit.join([bow, inner, shaft, collar] + bits), at, turn)

def thimble(at):
    dimples = lambda ang, y, r: r * (1 - 0.035 * (np.cos(ang * 22) * np.cos(y * 2400) > 0.3) * (y > 0.006))
    prof = kit.curve([(0.0104, 0.0), (0.0112, 0.0012), (0.0104, 0.003), (0.0098, 0.010), (0.0088, 0.019), (0.0066, 0.0228), (0.003, 0.0242), (0.0, 0.0245)], 26)
    return turned(kit.lathe([prof], 44, BRASS, dimples), at)

def book(size, at, turn, y):
    w, h, d = size
    parts = [kit.box((0, y + 0.004, 0), (w, 0.008, d), LEATHER), kit.box((0, y + h - 0.004, 0), (w, 0.008, d), LEATHER),
             kit.box((0.004, y + h / 2, 0), (w - 0.022, h - 0.016, d - 0.016), PAGES)]
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)
    path = np.array([(-w / 2 + 0.004, y + h / 2, -d / 2), (-w / 2 + 0.004, y + h / 2, d / 2)])
    prof = np.stack([-0.010 * np.cos(a), (h / 2) * np.sin(a)], axis=1)
    parts.append(kit.sweep(path, np.tile([1.0, 0, 0], (2, 1)), np.tile([0, 1.0, 0], (2, 1)), [prof], LEATHER))
    return turned(kit.join(parts), at, turn)

def inkwell(at):
    glass = kit.lathe([kit.curve([(0.0, 0.0), (0.034, 0.0), (0.038, 0.004), (0.038, 0.030), (0.030, 0.040), (0.016, 0.044), (0.014, 0.052)], 22)], 40, INKGLASS)
    cap = kit.lathe([np.array([(0.0135, 0.050), (0.0185, 0.052), (0.0185, 0.060)]), kit.curve([(0.0185, 0.060), (0.015, 0.066), (0.006, 0.070), (0.0, 0.0705)], 8)], 28, BRASS)
    return turned(kit.join([glass, cap]), at)

HEART_W, HEART_TILT = 0.085, math.radians(32)

def heart_card(at, turn):
    """A paper heart folded down its middle, lying with the ridge up."""
    th = np.linspace(0.0, np.pi, 60)
    hx = 16 * np.sin(th) ** 3; hy = 13 * np.cos(th) - 5 * np.cos(2 * th) - 2 * np.cos(3 * th) - np.cos(4 * th)
    k = HEART_W / 16.0
    u = np.linspace(0, 1, 9)
    out = []
    ridge = HEART_W * math.sin(HEART_TILT) + 0.0015
    for sg in (1, -1):
        X = u[:, None] * hx[None, :] * k; Zc = -hy[None, :] * k * np.ones_like(X)
        P = np.stack([sg * X * math.cos(HEART_TILT), ridge - X * math.sin(HEART_TILT), Zc], axis=-1)
        uv = np.stack(np.broadcast_arrays(u[:, None], th[None, :] / np.pi), axis=-1)
        out.append(kit.sheet(P, HEART, uv=uv, facing=(sg * 2, 9, 0)))
    return turned(kit.join(out), at, turn)

def lamp_body():
    foot = [kit.curve([(0.088, 0.0), (0.090, 0.006), (0.078, 0.014), (0.052, 0.022), (0.030, 0.040), (0.021, 0.062), (0.024, 0.078), (0.034, 0.088)], 22),
            kit.curve([(0.034, 0.088), (0.066, 0.100), (0.086, 0.126), (0.088, 0.150), (0.074, 0.174), (0.046, 0.188), (0.036, 0.192)], 22),
            np.array([(0.036, 0.192), (0.040, 0.196), (0.040, 0.212), (0.047, 0.214), (0.047, 0.222), (0.034, 0.224), (0.030, 0.232)])]
    rings = lambda ang, y, r: r * (1 + 0.012 * np.cos(y * 900) * (y > 0.10) * (y < 0.175))
    parts = [kit.lathe(foot, 56, BRASS, rings)]
    # the wick knob on its little shaft
    parts.append(kit.tube(np.array([(0.036, 0.204, 0), (0.05, 0.204, 0), (0.062, 0.204, 0)]), 0.0022, 6, BRASS))
    b = np.linspace(-np.pi / 2, np.pi / 2, 9)
    knob = kit.lathe([np.stack([0.0075 * np.cos(b), 0.0040 * np.sin(b)], axis=1)], 14, BRASS)
    V, T = knob; V = V.copy(); V[:, [0, 1]] = V[:, [1, 0]]; V[:, [3, 4]] = V[:, [4, 3]]; V[:, 0] += 0.066; V[:, 1] += 0.204
    parts.append((V, T))
    return kit.join(parts)

def lamp_glass():
    prof = kit.curve([(0.034, 0.224), (0.040, 0.236), (0.058, 0.262), (0.060, 0.286), (0.046, 0.322), (0.033, 0.352), (0.029, 0.390), (0.029, 0.462)], 36)
    return kit.lathe([prof], 56, 0)

def flame_mesh():
    prof = kit.curve([(0.0, 0.0), (0.0052, 0.004), (0.0074, 0.013), (0.0058, 0.026), (0.0026, 0.040), (0.0, 0.052)], 18)
    return kit.lathe([prof], 20, 0)

def window_leaf():
    """The right-hand casement, closed: from the hinge at x = WX to the middle. The left one is its mirror."""
    z = WZ; t = 0.036; H = WY1 - WY0; yc = (WY0 + WY1) / 2
    parts = [kit.box((WX - 0.026, yc, z), (0.052, H, t), FRAME), kit.box((0.026, yc, z), (0.052, H, t), FRAME),
             kit.box((WX / 2, WY0 + 0.03, z), (WX, 0.06, t), FRAME), kit.box((WX / 2, WY1 - 0.026, z), (WX, 0.052, t), FRAME),
             kit.box((WX / 2, yc, z), (0.022, H, t * 0.7), FRAME)]
    for k in (1, 2, 3):
        parts.append(kit.box((WX / 2, WY0 + H * k / 4, z), (WX, 0.022, t * 0.7), FRAME))
    # a brass handle on the meeting stile
    parts.append(kit.tube(np.array([(0.03, yc - 0.05, z + 0.03), (0.03, yc, z + 0.045), (0.03, yc + 0.05, z + 0.03)]), 0.006, 8, BRASS))
    glass = kit.quad((0.0, WY0, z), (WX, WY0, z), (WX, WY1, z), (0.0, WY1, z), 0, facing=(0.4, 1, 5))
    parts.append(casement_detail(WX,WY0,WY1,WZ))
    return kit.join(parts), glass

def room():
    parts = [kit.box((0, -0.025, -0.06), (2.6, 0.05, 1.62), WOOD),
             kit.quad((-5, -1.2, WZ - 0.02), (5, -1.2, WZ - 0.02), (5, 3.6, WZ - 0.02), (-5, 3.6, WZ - 0.02), WALL, facing=(0, 1, 5)),
             kit.quad((-5, -0.95, WZ), (5, -0.95, WZ), (5, -0.95, 4), (-5, -0.95, 4), FLOOR, facing=(0, 9, 0)),
             kit.box((WX + 0.035, (WY0 + WY1) / 2, WZ), (0.07, WY1 - WY0 + 0.14, 0.13), FRAME),
             kit.box((-WX - 0.035, (WY0 + WY1) / 2, WZ), (0.07, WY1 - WY0 + 0.14, 0.13), FRAME),
             kit.box((0, WY1 + 0.035, WZ), (2 * WX + 0.14, 0.07, 0.13), FRAME),
             kit.box((0, WY0 - 0.02, WZ + 0.045), (2 * WX + 0.26, 0.04, 0.22), FRAME)]
    # linen curtains either side, in deep folds
    for sg in (1, -1):
        u = np.linspace(0, 1, 60); v = np.linspace(0, 1, 26); U, V = np.meshgrid(u, v, indexing="ij")
        x = sg * (WX + 0.10 + U * 0.62)
        zz = WZ + 0.10 + 0.045 * np.sin(U * 31 + 1.3 * sg) * (0.55 + 0.45 * V) + 0.02 * np.sin(U * 71)
        P = np.stack([x, 1.98 - V * 2.9, zz], axis=-1)
        parts.append(kit.sheet(P, CURTAIN, uv=np.stack([U, V], axis=-1), facing=(sg * 1.5, 1, 6)))
    rod = kit.tube(np.array([(-1.75, 2.0, WZ + 0.11), (0, 2.0, WZ + 0.11), (1.75, 2.0, WZ + 0.11)]), 0.011, 10, BRASS)
    parts.append(rod)
    return kit.join(parts)

def carnations():
    """Three coral paper carnations, with serrated flounces cut into each petal."""
    rng = np.random.default_rng(711)
    # A pierced brass flower frog seats all three stems inside the cut-glass bowl.
    centre=(-.301,0.,.088)
    profile=[(0.,.001),(.034,.001),(.044,.006),(.050,.019),(.049,.033),
             (.044,.041),(.041,.043),(.038,.039),(.040,.027),(.032,.009),(.001,.006)]
    facets=lambda a,y,r:r*(1.+.045*np.cos(16*a)*np.sin(np.pi*np.clip(y/.045,0,1)))
    parts=[kit.move(kit.lathe([profile],80,INKGLASS,facets),centre)]
    a=np.linspace(0.,2*np.pi,97)
    rim=np.stack([.043*np.cos(a),np.full_like(a,.042),.043*np.sin(a)],axis=1)
    parts.append(kit.move(kit.tube(rim,.0015,7,BRASS),centre))
    for x,y,z,k in ((-.33,.187,.024,1.),(-.369,.14,.048,.8),(-.302,.139,.077,.7)):
        base = np.array([x,y,z])
        parts.append(kit.tube([[x+.035,.009,z+.047],[x+.022,y*.47,z+.016],base],.0026,7,19))
        for layer,(reach,width,lift,count) in enumerate(((.042,.026,.009,13),(.034,.022,.023,12),
                                                       (.024,.018,.033,11),(.013,.013,.038,9))):
            for j in range(count):
                angle=2*np.pi*(j+.34*layer+rng.uniform(-.13,.13))/count
                r=np.array([np.cos(angle),0,np.sin(angle)])
                v=np.array([-r[2],0,r[0]])
                u,w=np.meshgrid(np.linspace(0,1,7),np.linspace(-1,1,18),indexing="ij")
                flute=np.cos(w*17+j)*.0026*u**2
                radius=reach*u+flute
                h=lift*u+.012*np.sin(u*np.pi)-.005*w*w*u+flute*1.5
                pos=base+k*(radius[...,None]*r + (width*w*(.10+.9*u))[:,:,None]*v + h[...,None]*[0,1,0])
                parts.append(kit.sheet(pos,18))
        for sg in (-1,1):
            u,w=np.meshgrid(np.linspace(0,1,12),np.linspace(-1,1,5),indexing="ij")
            pos=np.stack([x+.019+sg*.054*u,y*.43+.047*u+.008*np.sin(u*np.pi),
                          z+.022+.013*w*np.sin(np.pi*u)],-1)
            parts.append(kit.sheet(pos,19))
    return kit.join(parts)

def bird_sheet(nx=45):
    """One square of paper as the bird will fold it: x along the spine (nose to tail), s out from the spine."""
    xs = np.unique(np.concatenate([np.linspace(-1, 1, nx), [-(1 - KEEL), 1 - KEEL, 0.0]]))
    rows = [0.0, 0.5, 1.0, 1.0001, 1.34, 1.67, 2.0]          # 0..1 keel, 1..2 wing
    meshes = []
    for sg in (1.0, -1.0):
        P = np.zeros((len(xs), len(rows), 3)); M = np.zeros((len(xs), len(rows), 2))
        for j, q in enumerate(rows):
            w = 1.0 - np.abs(xs); kq = np.minimum(w, KEEL)
            s = kq * q if q <= 1.0 else kq + (w - kq) * (q - 1.0)
            P[:, j, 0] = xs; P[:, j, 1] = s; P[:, j, 2] = sg
            M[:, j, 0] = 0.0 if q <= 1.0 else 1.0
        V, T = kit.sheet(P, 0, uv=M)
        V[:, 0:3] = P.reshape(-1, 3)
        meshes.append((V, T))
    return kit.join(meshes)

# ------------------------------------------------------------------ shaders

DEFS = f"""
#define WZ {WZ}
#define WX {WX}
#define WY0 {WY0}
#define WY1 {WY1}
"""

LIGHT = DEFS + kit.NOISE + """
uniform vec3 eye, LAMP, lampCol, SUN, sunCol, skyAmb, fillCol, skyMid;
uniform float lampK, sunGain, t, openA, sealK, foldK;
uniform vec4 occ[24]; uniform int nocc;
float lampShadow(vec3 p){
 vec3 d=LAMP-p; float dl=length(d); vec3 l=d/dl; float s=1.;
 for(int i=0;i<nocc;i++){vec3 c=occ[i].xyz-p; float tt=clamp(dot(c,l),0.,dl); float dd=length(c-l*tt); float r=occ[i].w;
  s*=smoothstep(r*.5,r*1.2+tt*.14,dd);}
 return s;
}
// the glazing bars of the two casements, while they are shut (1 glass, 0 wood)
float panes(vec2 q){
 float ax=abs(q.x); float H=WY1-WY0;
 float m=smoothstep(.052,.062,ax)*smoothstep(.052,.062,WX-ax)*smoothstep(.011,.019,abs(ax-WX*.5));
 float fy=(q.y-WY0)/H*4.; float by=min(fract(fy),1.-fract(fy))*H*.25;
 m*=smoothstep(.011,.019,by)*smoothstep(.06,.07,q.y-WY0)*smoothstep(.052,.062,WY1-q.y);
 return mix(m,1.,smoothstep(.15,.7,openA));
}
float inWindow(vec2 q,float soft){return smoothstep(WX,WX-soft,abs(q.x))*smoothstep(WY0,WY0+soft,q.y)*smoothstep(WY1,WY1-soft,q.y);}
// the sun through the window: the panes' light on whatever is in the room
float sunThrough(vec3 p){
 if(SUN.z>-.05||sunGain<.002) return 0.;
 float s=(WZ-p.z)/SUN.z; if(s<=0.) return 1.;
 vec3 q=p+SUN*s;
 return inWindow(q.xy,.012+.01*s)*panes(q.xy);
}
vec3 skyLight(vec3 p,vec3 n){
 vec3 d=vec3(clamp(p.x,-.6,.6),1.0,WZ)-p; float dl=length(d); vec3 l=d/dl;
 float form=max(-l.z,0.)/(1.+dl*dl*.7);
 return skyAmb*form*max(dot(n,l)*.75+.25,0.);
}
// what a polished thing mirrors: the window's sky with its bars, the warm room elsewhere
vec3 envir(vec3 r,vec3 p){
 vec3 c=lampCol*lampK*(.05+.10*smoothstep(-.3,.8,r.y)+.12*pow(noise3(r*3.+p*2.),3.))+fillCol*.6;
 if(r.z<-.02){float s=(WZ-p.z)/r.z; vec3 q=p+r*s; c=mix(c,skyMid*(.35+.65*panes(q.xy)),inWindow(q.xy,.02));}
 vec3 tl=normalize(LAMP-p); c+=lampCol*lampK*pow(max(dot(r,tl),0.),90.)*2.5;
 return c;
}
vec3 shade(vec3 p,vec3 n,vec3 v,vec3 alb,float rough,float metal,float ao,float shadowed){
 vec3 d=LAMP-p; float d2=dot(d,d); vec3 l=d*inversesqrt(d2);
 float sh=shadowed>.5?lampShadow(p):1.;
 float ndl=max(dot(n,l),0.);
 vec3 E=lampCol*lampK/(d2+.03)*sh;
 float r2=rough*rough; float pw=clamp(2./(r2*r2+1e-3)-2.,2.,1400.); float nz=(pw+8.)/25.13;
 vec3 dif=E*ndl; vec3 spc=E*ndl*nz*pow(max(dot(n,normalize(l+v)),0.),pw);
 float sv=sunThrough(p)*sunGain; float nds=max(dot(n,SUN),0.);
 dif+=sunCol*sv*nds; spc+=sunCol*sv*nds*nz*pow(max(dot(n,normalize(SUN+v)),0.),pw);
 dif+=skyLight(p,n);
 vec3 amb=(fillCol*(.6+.4*n.y)+lampCol*lampK*.010)*ao;
 vec3 f0=mix(vec3(.04),alb,metal);
 vec3 c=alb*(1.-metal)*(dif+amb)+f0*spc;
 if(metal>.5) c+=f0*envir(reflect(-v,n),p)*ao*mix(1.,.4,rough);
 return c;
}
"""

SCRIPT = """
// handwriting: rows of a running, looping line with gaps between the words
float script(vec2 q,float seed){
 float ly=(q.y+.5)*14.; float row=floor(ly); float fy=fract(ly)-.5;
 float h=hash2(vec2(row,seed)); float x=q.x;
 float wave=sin(x*150.+h*40.)*.17+sin(x*67.+row*1.3)*.11+sin(x*260.+h*9.)*.06;
 float word=smoothstep(.10,.16,fract(x*6.+h*3.+sin(row*1.7+seed)));
 float ends=step(-.39,x)*step(x,.40-.30*h*step(.6,hash2(vec2(row+3.,seed))));
 float rows=step(1.5,row)*step(row,11.5);
 float fine=1.-smoothstep(.10,.38,fwidth(ly));
 return smoothstep(.085,.035,abs(fy-wave))*word*ends*rows*fine;
}
"""

ROOM_VERT = "#version 330\n" + DEFS + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform vec3 hinge; uniform float t, wind;
out vec3 wp, wn; out vec2 uv; flat out float fmat;
void main(){
 vec3 p=pos, n=nrm;
 if(hinge.x!=0.){
  float sg=hinge.x, c=cos(hinge.y), s=sin(hinge.y);
  if(sg<0.){p.x=-p.x; n.x=-n.x;}
  float u=-sg*(p.x-sg*WX), w=p.z-WZ; float nu=-sg*n.x, nw=n.z;
  p.x=sg*WX-sg*c*u-sg*s*w; p.z=WZ-s*u+c*w;
  n.x=-sg*c*nu-sg*s*nw; n.z=-s*nu+c*nw;
 }
 if(mat>11.5&&mat<12.5){
  float hang=clamp((1.98-p.y)/2.2,0.,1.);
  p.z+=(sin(t*.9+p.y*2.4+p.x*3.)*.5+sin(t*1.7+p.x*9.)*.2)*.05*wind*hang*hang+wind*.05*hang*hang;
  p.x+=sin(t*.6+p.y*3.)*.012*wind*hang;
 }
 wp=p; wn=n; uv=st; fmat=mat;
 gl_Position=vp*vec4(p,1.);
}
"""

ROOM_FRAG = "#version 330\n" + LIGHT + SCRIPT + """
in vec3 wp, wn; in vec2 uv; flat in float fmat;
uniform vec3 threadHead; uniform float threadK; uniform sampler2D hideNormal, textileMap;
out vec4 color;
float star8(vec2 p,float r){
 float k=.3926991; float a=mod(atan(p.y,p.x),2.*k)-k; vec2 q=length(p)*vec2(cos(a),abs(sin(a)));
 vec2 A=vec2(r,0.),B=r*.42*vec2(cos(k),sin(k)); vec2 e=B-A,w=q-A;
 return (e.x*w.y-e.y*w.x)/length(e);
}
void main(){
 vec3 n=normalize(wn); vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 if(dot(n,v)<0.) n=-n;
 int m=int(fmat+.5); vec3 c;
 float near=smoothstep(3.5,.9,dist);
 if(m==0){                                   // the table: walnut boards under an old varnish
  vec2 f=wp.xz; float board=floor((f.y+.87)/.172); float bh=hash1(board*7.31);
  float fz=fract((f.y+.87)/.172)*.172; float seam=smoothstep(.0,.0022,min(fz,.172-fz));
  float xx=f.x+bh*9.;
  float warp=noise2(vec2(xx*1.3,f.y*5.+board*3.))*2.-1.;
  float rings=.5+.5*sin((f.y*95.+warp*9.+noise2(vec2(xx*7.,f.y*30.))*1.6));
  float pores=noise2(vec2(xx*46.,f.y*520.)); float fig=noise2(vec2(xx*3.4,f.y*22.+bh*5.));
  vec3 alb=mix(vec3(.105,.040,.016),vec3(.36,.165,.062),rings*.55+fig*.45);
  alb*=(.80+.3*bh)*(.84+.22*pores)*mix(.45,1.,seam);
  float knot=smoothstep(.05,.0,length((f-vec2(.71-bh,.33))*vec2(1.,2.6))); alb*=1.-.5*knot;
  float gx=(noise2(vec2(xx*46.+.6,f.y*520.))-pores)*.5, gz=(sin((f.y+.0015)*95.+warp*9.)-sin(f.y*95.+warp*9.))*.10;
  vec3 nn=abs(n.y)>.5?normalize(vec3(gx*.10*near,1.,gz*near+(1.-seam)*.4*sign(fz-.086))):n;
  float rough=.24+.22*pores-.06*rings;
  // A shaped leather skiver is let into the parquet top, then tooled and gilt.
  vec2 boardEdge=abs(f-vec2(-.06,.025))-vec2(.83,.35);
  float skiver=length(max(boardEdge,0.))+min(max(boardEdge.x,boardEdge.y),0.)-.047;
  float lineWidth=max(fwidth(skiver)*.8,.00038);
  float rule=1.-smoothstep(.0006,.0006+lineWidth,min(abs(skiver+.006),abs(skiver+.013)));
  float border=1.-smoothstep(.0025,.0035+lineWidth,abs(skiver+.026));
  float tooling=.5+.5*cos((f.x+f.y)*720.);
  vec3 hide=mix(vec3(.044,.052,.044),vec3(.080,.109,.085),noise2(f*24.))*(.86+.23*pores);
  hide=mix(hide,vec3(.43,.248,.09),.78*rule+.54*border*tooling);
  float inset=1.-smoothstep(-lineWidth,lineWidth,skiver);
  alb=mix(alb,hide,inset); rough=mix(rough,.43+.12*pores,inset);
  vec2 hideSlope=texture(hideNormal,f*3.9).rg*2.-1.;
  nn=normalize(mix(nn,n+vec3(hideSlope.x,0.,hideSlope.y)*.31,inset));
  // the things standing on it darken the wood round their feet
  float ao=1.;
  for(int i=0;i<nocc;i++){ if(occ[i].y<.2){ float dd=length(wp.xz-occ[i].xz); ao*=mix(.55,1.,smoothstep(occ[i].w*.75,occ[i].w*1.6,dd)); } }
  c=shade(wp,nn,v,alb,rough,0.,ao,1.);
  float fres=.035+.965*pow(1.-max(dot(nn,v),0.),5.);
  c+=envir(reflect(-v,nn),wp)*fres*(1.-rough)*ao*step(.5,n.y)*.9;
 }else if(m==1){                             // the wall: deep blue-green paper with small gold stars
  if(inWindow(wp.xy,.001)>.5) discard;
  vec2 g=wp.xy/vec2(.14,.14); g.x+=.5*mod(floor(g.y),2.); vec2 cell=floor(g); vec2 fr=fract(g)-.5;
  float sd=star8(fr*.14,.016+.006*hash2(cell));
  float gold=smoothstep(.0012,-.0012,sd)*near;
  float stripe=.5+.5*sin(wp.x*44.88);
  vec3 alb=mix(vec3(.040,.105,.130),vec3(.058,.140,.165),stripe*.6+.4*noise2(wp.xy*vec2(60.,7.)));
  alb*=.9+.2*noise2(wp.xy*240.);
  vec3 paper=shade(wp,n,v,alb,.75,0.,1.,0.)+alb*skyAmb*.10;
  vec3 leaf=shade(wp,n,v,vec3(1.,.74,.36),.34,1.,1.,0.)+vec3(1.,.74,.36)*shade(wp,n,v,vec3(.4),.9,0.,1.,0.)*.5;
  c=mix(paper,leaf,gold);
 }else if(m==2){                             // painted window joinery
  float brush=noise3(wp*vec3(30.,340.,30.))*.5+noise3(wp*vec3(300.,40.,300.))*.5;
  vec3 alb=vec3(.20,.23,.22)*(.86+.2*brush);
  c=shade(wp,n,v,alb,.42,0.,1.,0.);
  c+=envir(reflect(-v,n),wp)*.03;
 }else if(m==3||m==14){                      // letters: laid paper, deckled edges, lines of handwriting
  float seed=floor(wp.y*900.+.5)*.37+floor(wp.x*3.)*1.3;
  vec3 alb=vec3(.86,.80,.68);
  if(m==3){
   float e=.5-max(abs(uv.x),abs(uv.y));
   float dk=noise2(uv*46.+seed)*.6+noise2(uv*150.+seed)*.4;
   if(e<.0008+.0026*dk) discard;
   float fibre=noise2(wp.xz*vec2(900.,260.))*.5+noise2(wp.xz*1700.)*.5; float cloud=noise2(uv*5.+seed);
   float laid=.5+.5*sin(uv.x*520.);
   alb*=(.88+.14*fibre)*(.93+.1*cloud)*(.985+.03*laid*near);
   alb=mix(alb,vec3(.060,.040,.032),script(uv,seed)*.82);
   alb*=mix(.82,1.,smoothstep(.0,.03,e-.016*dk));
  }else{
   float lines=hash1(floor(wp.y*1500.)); alb*=.62+.38*lines; alb*=.8+.2*noise2(wp.xz*300.);
  }
  c=shade(wp,n,v,alb,.8,0.,1.,(m==3&&wp.y<.02)?1.:0.);
 }else if(m==4){                             // the coral envelope
  vec2 q=uv; float w=.115,h=.0775;
  float fibre=noise2(q*1400.)*.5+noise2(q*vec2(300.,2600.))*.5;
  vec3 alb=vec3(1.,.30,.215)*(.84+.2*fibre)*(.94+.1*noise2(q*18.));
  // the flap: two creases from the top corners down to the seal, the side seams below it
  float flap=abs((q.y+h)-(1.-abs(q.x)/w)*(h*.92+.004));
  float fl=smoothstep(.0016,.0004,flap)*step(-h,q.y);
  float side=abs((h-q.y)-(1.-abs(q.x)/w)*h*1.2); float sl=smoothstep(.0012,.0003,side)*step(q.y,h)*step((1.-abs(q.x)/w)*(h*.92)-h,q.y);
  alb*=1.-.35*fl-.22*sl;
  float under=step(q.y+h,(1.-abs(q.x)/w)*(h*.92+.004));
  alb*=mix(.93,1.04,under);
  float edge=min(w-abs(q.x),h-abs(q.y)); alb*=mix(.7,1.,smoothstep(0.,.004,edge));
  float lining=smoothstep(.0032,.0026,abs(edge-.007))*near;
  vec3 nn=normalize(n+vec3(0.,0.,1.)*fl*.5*sign((q.y+h)-(1.-abs(q.x)/w)*(h*.92)));
  c=shade(wp,nn,v,alb,.62,0.,1.,1.);
  c=mix(c,shade(wp,n,v,vec3(1.,.74,.36),.33,1.,1.,1.)+vec3(.9,.6,.25)*shade(wp,n,v,vec3(.4),.9,0.,1.,1.)*.6,lining*.9);
  c+=vec3(1.,.62,.22)*sealK*exp(-dot(q-vec2(0.,-.006),q-vec2(0.,-.006))/.0011)*.55;
 }else if(m==5){                             // sealing wax
  vec3 alb=vec3(.50,.035,.055)*(.85+.3*noise3(wp*700.));
  c=shade(wp,n,v,alb,.20,0.,1.,0.);
  vec3 l=normalize(LAMP-wp); c+=alb*lampCol*lampK/(dot(LAMP-wp,LAMP-wp)+.03)*(.35+.3*max(-dot(n,l),0.));
  c+=envir(reflect(-v,n),wp)*(.05+.5*pow(1.-max(dot(n,v),0.),4.));
  c+=vec3(1.,.66,.24)*sealK*(1.1+.5*sin(t*2.2))*(.35+.65*pow(1.-max(dot(n,v),0.),2.));
 }else if(m==6){                             // brass
  float brushed=noise3(wp*vec3(900.,120.,900.));
  vec3 alb=vec3(.96,.63,.29)*(.82+.25*brushed);
  c=shade(wp,n,v,alb,.24+.12*brushed,1.,1.,0.);
 }else if(m==7){                             // satin ribbon
  float weave=.5+.5*sin(uv.y*5200.); float along=noise2(vec2(uv.x*40.,uv.y*900.));
  vec3 alb=vec3(.74,.115,.20)*(.86+.14*weave*near)*(.9+.2*along);
  float sel=smoothstep(.0045,.0052,abs(uv.y-.0128))*0.;
  vec3 tg=normalize(cross(n,vec3(0.,1.,.3)));
  vec3 l=normalize(LAMP-wp); vec3 hh=normalize(l+v);
  float aniso=pow(max(1.-abs(dot(tg,hh)),0.),7.);
  c=shade(wp,n,v,alb,.5,0.,1.,0.)+(lampCol*lampK/(dot(LAMP-wp,LAMP-wp)+.03))*vec3(1.,.72,.62)*aniso*.5*max(dot(n,l),0.);
  c+=envir(reflect(-v,n),wp)*.04*(1.+sel);
 }else if(m==8){                             // book leather with a gilt line
  float grain=noise3(wp*520.)*.6+noise3(wp*1500.)*.4;
  vec3 base=wp.y>.052?vec3(.020,.050,.105):vec3(.022,.085,.060);
  vec3 alb=base*(.7+.6*grain);
  c=shade(wp,normalize(n+vec3(grain-.5)*.25*near),v,alb,.42,0.,1.,0.);
  c+=envir(reflect(-v,n),wp)*.035;
 }else if(m==9){                             // the books' page edges, gilded
  float lines=hash1(floor(wp.y*2600.))*.6+.4*noise2(wp.xz*900.);
  vec3 alb=vec3(1.,.76,.38)*(.6+.5*lines);
  c=shade(wp,n,v,alb,.36,1.,1.,0.)+alb*shade(wp,n,v,vec3(.45),.9,0.,1.,0.)*.5;
 }else if(m==10){                            // the inkwell's dark glass
  c=shade(wp,n,v,vec3(.012,.016,.035),.10,0.,1.,0.);
  float fr=.06+.94*pow(1.-max(dot(n,v),0.),4.);
  c+=envir(reflect(-v,n),wp)*fr*1.6;
  vec3 l=normalize(LAMP-wp); c+=vec3(.05,.10,.30)*lampCol*lampK/(dot(LAMP-wp,LAMP-wp)+.03)*pow(max(-dot(n,l),0.),2.)*.5;
 }else if(m==11){                            // the folded paper heart
  float fibre=noise3(wp*vec3(1300.,300.,1300.))*.5+noise3(wp*2600.)*.5;
  vec3 alb=vec3(.95,.42,.40)*(.86+.16*fibre)*(.94+.1*noise3(wp*40.));
  float foil=smoothstep(.90,.93,uv.x); float crease=smoothstep(.05,.0,uv.x);
  alb*=1.-.16*crease;
  c=shade(wp,n,v,alb,.7,0.,1.,0.);
  vec3 l=normalize(LAMP-wp); c+=alb*vec3(1.,.55,.4)*lampCol*lampK/(dot(LAMP-wp,LAMP-wp)+.03)*max(-dot(wn,l)*sign(dot(wn,v)),0.)*.5;
  c=mix(c,shade(wp,n,v,vec3(1.,.74,.36),.3,1.,1.,0.)+vec3(1.,.7,.3)*shade(wp,n,v,vec3(.4),.9,0.,1.,0.)*.6,foil);
  // light on the fold: it wakes along the crease and sweeps out across both halves
  float sweep=exp(-pow((uv.x-foldK*1.25)/.12,2.))*step(.001,foldK)*(1.-smoothstep(.85,1.15,foldK));
  c+=vec3(1.,.70,.30)*(sweep*1.3+crease*smoothstep(0.,.25,foldK)*(1.2+.3*sin(t*2.6+uv.y*30.)));
 }else if(m==12){                            // linen curtains
  float weave=noise2(uv*vec2(900.,2600.))*.5+noise2(uv*vec2(2400.,700.))*.5;
  vec2 textile=vec2(uv.x*7.5,uv.y*19.);
  textile.x+=.5*mod(floor(textile.y),2.);
  vec2 motif=fract(textile)-.5;
  float leaf=exp(-30.*abs(length(motif*vec2(1.7,.95))-.30));
  float sprig=exp(-40.*abs(abs(motif.x)-(.08+.14*cos(motif.y*7.))))*smoothstep(.46,.16,abs(motif.y));
  vec3 alb=mix(vec3(.088,.034,.045),vec3(.37,.19,.135),leaf*.54+sprig*.42)*(.88+.2*weave);
  float jacquard=dot(texture(textileMap,uv*vec2(1.55,5.15)).rgb,vec3(.299,.587,.114));
  alb*=.64+.83*jacquard;
  alb+=vec3(.24,.12,.046)*clamp((jacquard-.26)*2.2,0.,1.);
  alb+=vec3(.15,.073,.032)*pow(1.-abs(dot(v,n)),3.);
  c=shade(wp,n,v,alb,.9,0.,1.,0.)+alb*skyAmb*.35+alb*sunCol*sunGain*.10;
 }else if(m==13){
  c=shade(wp,n,v,vec3(.05,.03,.02),.6,0.,1.,0.);
 }else if(m==20){                            // aged satin bronze, with a narrow lit crown
  float weather=noise3(wp*77.);
  vec3 alloy=mix(vec3(.34,.16,.055),vec3(.77,.48,.22),weather);
  c=shade(wp,n,v,alloy,.29,1.,.94,0.)+.12*alloy*(skyAmb+lampCol*lampK);
 }else if(m==21){
  float grain=noise3(wp*vec3(31.,3.,171.));vec3 walnut=mix(vec3(.084,.034,.021),vec3(.24,.11,.046),grain);
  c=shade(wp,n,v,walnut,.32,0.,1.,0.)+walnut*(skyAmb*.18+.04);
 }else if(m==22 || m==24){                   // stone and cypress share the blue aerial fill
  float grit=noise3(wp*19.);float warm=max(dot(n,SUN),0.)*sunGain;
  vec3 lit=skyMid*.85+vec3(.017,.026,.057)+sunCol*(.035+.64*warm);
  vec3 stone=vec3(.35,.33,.31)*(.83+.19*grit);
  vec3 tree=mix(vec3(.042,.080,.067),vec3(.092,.124,.092),grit);
  c=(m==22?stone:tree)*lit+skyMid*.16;
 }else if(m==27){
  vec3 ink=vec3(.010,.017,.031);
  c=shade(wp,n,v,ink,.16,.23,1.,0.)+envir(reflect(-v,n),wp)*.13;
 }else if(m==23){
  c=vec3(1.,.50,.19)*(1.30-.84*sunGain);
 }else if(m==18 || m==19){
  float grain=.91+.09*noise3(wp*2300.);
  vec3 albedo=m==18?mix(vec3(.47,.014,.038),vec3(.92,.15,.19),uv.x):vec3(.064,.21,.088);
  c=shade(wp,n,v,albedo*grain,.74,0.,1.,0.)+albedo*.12;
  if(m==18) c+=albedo*(.038+.1*uv.x*uv.x)*lampK;
 }else{                                      // a thread of gold light
  int k=m-15; float head=threadHead[k];
  if(uv.x>head) discard;
  float lead=exp(-(head-uv.x)*26.);
  float bead=pow(noise2(vec2(uv.x*420.-t*1.4,float(k)*7.)),6.)*5.;
  c=vec3(1.,.66,.24)*(.9+lead*7.+bead)*threadK+vec3(1.,.9,.7)*lead*2.*threadK;
 }
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

BIRD_VERT = "#version 330\n" + f"#define D {KEEL}\n" + """
in vec3 pos;   // along the spine, out from the spine, which half
in vec4 ia;    // where it is, size
in vec4 ib;    // forward, wing fold
in vec4 ic;    // up, spine fold
in vec4 id;    // paper colour, neck and tail fold
in vec4 ie;    // how far the colour has come, seed, glow, beak fold
uniform mat4 vp;
out vec3 wp, sheet, tint; out float seed, inked, glow;
vec3 about(vec3 q,vec3 P,vec3 ax,float ang){
 vec3 r=q-P; float c=cos(ang),s=sin(ang);
 return P+r*c+cross(ax,r)*s+ax*dot(ax,r)*(1.-c);
}
void main(){
 float x=pos.x,s=pos.y,sg=pos.z; float a=ic.w,b=ib.w,c=id.w;
 float Y,Z;
 if(s<=D){Z=s*cos(a);Y=s*sin(a);}
 else{float ang=a-b; Z=D*cos(a)+(s-D)*cos(ang); Y=D*sin(a)+(s-D)*sin(ang);}
 vec3 q=vec3(x,Y,sg*(Z+.004*sin(a)));
 if(c>.001){
  vec2 k=vec2(x,min(s,D));
  // the beak first (it is folded last, but it rides the neck), then the neck, then the tail
  vec2 d0=vec2(.8499,.5270); vec2 r0=k-vec2(.83,0.);
  if(ie.w>.001&&d0.x*r0.y-d0.y*r0.x<0.) q=about(q,vec3(.83,0.,0.),vec3(d0,0.),-sg*ie.w);
  vec2 d1=normalize(vec2(.62,.20)); vec2 r1=k-vec2(.18,0.);
  if(d1.x*r1.y-d1.y*r1.x<0.) q=about(q,vec3(.18,0.,0.),vec3(d1,0.),-sg*c);
  vec2 d2=normalize(vec2(-.35,.20)); vec2 r2=k-vec2(-.45,0.);
  if(d2.x*r2.y-d2.y*r2.x>0.) q=about(q,vec3(-.45,0.,0.),vec3(d2,0.),sg*c);
 }
 // A reverse-fold gives the crane a long neck, a downturned beak,
 // a counterbalancing tail and two clearly separated pointed wings.
 float raised=smoothstep(.45,2.65,c);
 float neck=smoothstep(.18,.82,x);
 float beak=smoothstep(.77,1.,x);
 float tail=smoothstep(.12,.99,-x);
 float wing=max(s-D,0.);
 vec3 crane=vec3(.89*x-.18*neck+.24*beak,
        .95*neck-.41*beak+.56*tail+.36*min(s/D,1.)-.13+wing*(1.18*cos(b)+.32),
        sg*(.13*min(s/D,1.)+wing*(1.26+.40*sin(b))));
 crane.x-=.48*wing;
 // A diagonal mountain fold runs out from the shoulder into each wing.
 float shoulder=clamp((s-D)/.8,0.,1.);
 float wingPleat=abs(x+.24-.52*shoulder);
 crane.y+=shoulder*(.19*wingPleat-.11*x);
 crane.z*=1.-.13*shoulder*abs(x);
 q=mix(q,crane,raised);
 q.y-=D*sin(a)*.8;
 vec3 f=normalize(ib.xyz), u=ic.xyz; vec3 r=normalize(cross(f,u)); u=cross(r,f);
 wp=ia.xyz+(f*q.x+u*q.y+r*q.z)*ia.w;
 sheet=vec3(x,s,sg); tint=id.rgb; seed=ie.y; inked=ie.x; glow=ie.z;
 gl_Position=vp*vec4(wp,1.);
}
"""

BIRD_FRAG = "#version 330\n" + f"#define D {KEEL}\n" + LIGHT + SCRIPT + """
in vec3 wp, sheet, tint; in float seed, inked, glow;
out vec4 color;
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(cross(dFdx(wp),dFdy(wp))); if(dot(n,v)<0.) n=-n;
 float x=sheet.x,s=sheet.y,sg=sheet.z;
 vec2 q=vec2(x+sg*s,x-sg*s)*.5;                   // the square sheet, -0.5 to 0.5
 float e=.5-max(abs(q.x),abs(q.y));
 float near=smoothstep(3.,.7,dist);
 float dk=noise2(q*46.+seed*9.);
 if(e<.0008+.0026*dk) discard;
 float fibre=.5, cloud=.5, ink=0.;
 if(near>0.){fibre=noise2(q*vec2(700.,200.))*.5+noise2(q*1300.)*.5; cloud=noise2(q*5.+seed*7.); ink=script(q,seed*31.);}
 vec3 cream=vec3(.86,.80,.68);
 vec3 alb=mix(cream,tint,inked*.51)*(.88+.14*fibre*near)*(.93+.1*cloud);
 alb=mix(alb,mix(vec3(.060,.040,.032),alb*.25,inked*.5),ink*.43*mix(1.,.55,glow)*smoothstep(0.,.5,near));
 float valley=abs(x+.24-.52*max(s-D,0.)/.8);
 float crease=min(min(abs(s),abs(s-D)),mix(1.,valley,smoothstep(D,D+.05,s))); alb*=mix(.80,1.,smoothstep(0.,.012,crease));
 alb*=mix(.84,1.,smoothstep(0.,.03,e-.016*dk));
 // Narrow raw edge catches the window; the two paper faces carry different sizing.
 alb=mix(alb,cream, .46*(1.-smoothstep(.003,.017,e))+.11*max(0.,-sg));
 float foil=smoothstep(.0055,.0025,abs(e-.026))*near;
 vec3 c=shade(wp,n,v,alb,.78,0.,1.,0.);
 // the lamp and the sun come through thin paper
 vec3 d=LAMP-wp; vec3 l=normalize(d); vec3 E=lampCol*lampK/(dot(d,d)+.03);
 vec3 warm=mix(alb,vec3(1.,.72,.45),.25);
 c+=alb*warm*E*max(-dot(n,l),0.)*.62*(.8+.4*fibre);
 float sv=sunThrough(wp)*sunGain;
 c+=alb*warm*sunCol*sv*max(-dot(n,SUN),0.)*.7;
 vec3 gold=vec3(1.,.74,.34);
 vec3 foilc=gold*(E*(max(dot(n,l),0.)*.6+pow(max(dot(n,normalize(l+v)),0.),50.)*7.)+sunCol*sv*(max(dot(n,SUN),0.)*.6+pow(max(dot(n,normalize(SUN+v)),0.),50.)*7.)+skyLight(wp,n)+fillCol);
 c=mix(c,foilc,foil*.9);
 c+=alb*skyMid*(.55+.5*fibre)*smoothstep(WZ+.15,WZ-.5,wp.z);
 c+=tint*glow*.42*(.7+.3*abs(dot(n,v)));
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

SKY_VERT = """#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,1.,1.);}
"""
SKY_FRAG = "#version 330\n" + kit.NOISE + """
// The world outside: a sky that is never plain black, cloud that clears, a moon, hills with a few
// far lights, and at the end the dawn.
in vec2 uv; out vec4 o;
uniform vec3 fw, rt, up, SUN, sunCol, MOON, skyTop, skyLow, cloudCol; uniform float tanfov, aspect, t, night, moonK, dawn, sunK, cover, mistK;
vec3 sky(vec3 r){
 float h=max(r.y,0.); float toSun=max(dot(r,SUN),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.5));
 if(night>.01){
  float band=exp(-pow(dot(r,normalize(vec3(.3,.6,-.7))),2.)*10.);
  c+=night*band*mix(vec3(.020,.032,.10),vec3(.09,.04,.09),fbm2(r.xy*5.+3.))*1.6;
  for(int k=0;k<2;k++){
   vec3 g=r*(k==0?90.:190.); vec3 id=floor(g); float hs=hash3(id+float(k)*7.3);
   if(hs<.05+.05*band){
    vec3 f=fract(g)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
    float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hs*900.);
    c+=night*mix(vec3(.75,.85,1.),vec3(1.,.86,.66),hash3(id+9.))*smoothstep(k==0?.10:.14,0.,length(f))*tw*(k==0?5.:1.6);
   }
  }
 }
 if(moonK>.01){float m=dot(r,MOON);
  c+=moonK*(vec3(.92,.96,1.)*smoothstep(.99962,.99975,m)*5.+vec3(.22,.32,.6)*pow(max(m,0.),400.)*.9+vec3(.07,.11,.25)*pow(max(m,0.),24.)*.5);}
 c=mix(c,sunCol*vec3(1.05,.60,.40),exp(-h*5.5)*(.30+.70*pow(toSun,3.))*.9*dawn);
 c+=dawn*sunCol*vec3(1.,.72,.42)*(pow(toSun,18.)*.45+pow(toSun,160.)*1.2);
 c+=sunK*sunCol*smoothstep(.9996,.99985,toSun)*9.;
 if(r.y>.004){
  vec2 p=r.xz/(r.y+.10)*1.1+vec2(t*.010,t*.004);
  float f=fbm2(p*1.2), f2=fbm2(p*3.3+7.);
  float d=smoothstep(.98-cover*.95,1.22-cover*.95,f*.72+f2*.34+.12);
  vec3 lit=mix(cloudCol,mix(vec3(.98,.52,.50),sunCol*vec3(1.25,.86,.58),pow(toSun,2.)),dawn*(.35+.65*f2));
  lit+=moonK*vec3(.10,.14,.26)*pow(max(dot(r,MOON),0.),6.)*f2;
  c=mix(c,lit,d*smoothstep(.004,.10,r.y)*.92);
 }
 // far hills and trees, a few lamps among them, mist lying in front
 float az=atan(r.x,-r.z);
 float ridge=.060+.040*noise2(vec2(az*5.+2.,1.))+.014*noise2(vec2(az*34.,3.))+.006*noise2(vec2(az*140.,5.));
 float ridge2=.030+.030*noise2(vec2(az*9.+7.,2.))+.010*noise2(vec2(az*60.,9.));
 vec3 hill=mix(skyLow*.42,skyLow*.75,smoothstep(-.02,.09,r.y))+sunCol*dawn*.05;
 c=mix(hill,c,smoothstep(ridge-.003,ridge+.002,r.y));
 vec3 hill2=skyLow*.22+sunCol*dawn*.02;
 vec2 lg=vec2(az*90.,r.y*260.); vec2 lc=floor(lg); float lh=hash2(lc);
 float lampf=step(.955,lh)*smoothstep(.45,.0,length(fract(lg)-.5))*step(r.y,ridge2)*step(0.005,r.y)*(1.-.8*dawn)*(.7+.3*sin(t*1.3+lh*60.));
 c=mix(hill2,c,smoothstep(ridge2-.003,ridge2+.002,r.y));
 c+=vec3(1.,.62,.26)*lampf*.9;
 c=mix(c,skyLow*1.1+sunCol*dawn*.10,mistK*exp(-max(r.y,0.)*30.)*.45);
 return c;
}
void main(){
 vec2 q=uv*2.-1.;
 vec3 r=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 vec3 c;
 if(r.y>=0.) c=sky(r);
 else{                                          // a lake that holds the sky, ruffled near, glassy far
  float d=1./max(-r.y,2e-3); vec2 p=r.xz*d;
  float rip=(noise2(p*vec2(.35,2.6)+vec2(t*.03,t*.16))-.5)+(noise2(p*vec2(1.4,9.)+vec2(0.,t*.3))-.5)*.5;
  float calm=exp(-d*.045);
  vec3 rr=normalize(vec3(r.x+rip*.05*calm,-r.y*(1.+rip*1.4*calm)+.0015,r.z));
  float fres=.30+.70*pow(1.-min(-r.y,1.),5.);
  c=mix(skyLow*.08+skyTop*.42+vec3(.002,.004,.010),sky(rr)*.90,fres);
  c=mix(c,skyLow*1.1+sunCol*dawn*.10,mistK*exp(r.y*34.)*.45);
 }
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 o=vec4(c,3000.);
}
"""

GLASS_FRAG = "#version 330\n" + LIGHT + """
// Rain on the panes: beads that hold and beads that run, each catching the lamp and the sky. Added light only.
in vec3 wp, wn; in vec2 uv; flat in float fmat;
uniform float rain;
out vec4 color;
vec3 bead(vec2 g,float size,float run,float seedk){
 vec2 cell=floor(g); float h=hash2(cell+seedk); float col=hash1(cell.x*3.7+seedk);
 float slide=run*step(.62,col)*(t*(.05+.11*col)/size);
 g.y+=slide; cell=floor(g); h=hash2(cell+seedk);
 vec2 f=fract(g)-.5-(vec2(hash2(cell+3.1),hash2(cell+7.7))-.5)*.5;
 float r=.10+.22*hash2(cell+11.);
 float on=step(1.-rain*.34,h);
 float dd=length(f*vec2(1.,.82))/r;
 float body=smoothstep(1.,.75,dd)*on;
 float rim=smoothstep(.55,.95,dd)*body;
 return vec3(body,rim,f.x/r);
}
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec2 g=wp.xy+vec2(wp.z*.3,0.);
 vec3 b1=bead(g/.026,.026,1.,1.), b2=bead(g/.011+3.,.011,0.,5.);
 vec3 L=normalize(LAMP-wp);
 float side=clamp(.5+.5*sign(L.x)*b1.z,0.,1.);
 vec3 c=lampCol*lampK*(b1.y*side*.30+b1.x*.02)+skyMid*(b1.x*.55+b1.y*.5);
 c+=lampCol*lampK*b2.y*.05+skyMid*b2.x*.5;
 // the runs leave a faint wet track
 float trail=smoothstep(.75,1.,noise2(vec2(g.x*210.,g.y*2.5+t*.06)))*rain;
 c+=skyMid*trail*.35;
 c*=smoothstep(4.,1.,dist)*(.55+.45*panes(wp.xy+vec2(0.,0.)))*step(openA,.02)+0.;
 c=mix(c,lampCol*lampK*(b1.y*.3)+skyMid*(b1.x*.5),step(.02,openA));
 // the lamp mirrored in the glass
 vec3 M=vec3(LAMP.x,LAMP.y,2.*WZ-LAMP.z); float m=dot(normalize(wp-eye),normalize(M-eye));
 c+=lampCol*lampK*(pow(max(m,0.),9000.)*.9+pow(max(m,0.),900.)*.012)*(1.-smoothstep(0.,.3,openA));
 c+=fillCol*.05+vec3(.01,.012,.02)*pow(1.-abs(dot(v,normalize(wn))),3.);
 color=vec4(max(c,0.),0.);
}
"""

CHIMNEY_VERT = """#version 330
in vec3 pos; in vec3 nrm; uniform mat4 vp; uniform vec3 at; out vec3 wp, wn;
void main(){wp=pos+at; wn=nrm; gl_Position=vp*vec4(wp,1.);}
"""
CHIMNEY_FRAG = "#version 330\n" + LIGHT + """
in vec3 wp, wn; out vec4 color;
void main(){
 vec3 v=normalize(eye-wp); vec3 n=normalize(wn); float f=abs(dot(n,v));
 float fr=.03+.97*pow(1.-f,3.);
 vec3 c=envir(reflect(-v,n*sign(dot(n,v))),wp)*fr*1.3;
 float y=wp.y-LAMP.y;
 c+=lampCol*lampK*(.10*exp(-y*y/.004)+.05)*(.4+.6*fr)+lampCol*lampK*.03*noise3(wp*90.)*smoothstep(.06,.2,y);
 color=vec4(c,0.);
}
"""
FLAME_VERT = """#version 330
in vec3 pos; in vec3 nrm; uniform mat4 vp; uniform vec3 at; uniform float t, size; out vec3 lp, wn;
void main(){
 vec3 q=pos; float k=q.y/.052;
 q.y*=size; q.xz*=mix(1.,.8+.2*size,k);
 q.x+=k*k*(.0028*sin(t*5.3)+.0016*sin(t*11.1+1.)); q.z+=k*k*(.0024*sin(t*4.1+2.)+.0014*sin(t*9.3));
 lp=vec3(pos.x,k,pos.z); wn=nrm; gl_Position=vp*vec4(q+at,1.);
}
"""
FLAME_FRAG = """#version 330
in vec3 lp, wn; out vec4 color; uniform float lampK, dist;
void main(){
 float k=lp.y; float core=1.-smoothstep(.0,.0075,length(lp.xz));
 vec3 c=mix(vec3(.25,.45,1.)*.6,vec3(1.,.72,.30)*5.,smoothstep(.02,.30,k));
 c=mix(c,vec3(1.,.42,.10)*3.,smoothstep(.62,1.,k));
 c*=.55+.45*core;
 color=vec4(c*(.35+.65*min(lampK,1.3)),dist);
}
"""

HALO_VERT = """#version 330
in vec4 ha; in vec4 hb;
uniform mat4 vp; uniform vec3 rt, up; out vec2 q; out vec4 tone;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID]; tone=hb;
 gl_Position=vp*vec4(ha.xyz+(rt*q.x+up*q.y)*ha.w,1.);
}
"""
HALO_FRAG = """#version 330
in vec2 q; in vec4 tone; out vec4 color;
void main(){
 float r2=dot(q,q); float a=exp(-r2*30.)*.55+exp(-r2*6.)*.10+.014*(1.-smoothstep(.1,1.,r2));
 a*=1.-smoothstep(.6,1.,r2);
 color=vec4(tone.rgb*a*tone.a,0.);
}
"""

MOTE_VERT = "#version 330\n" + LIGHT + """
in vec4 seed;
uniform mat4 vp; uniform float focus, blurPx, pxScale, moteK;
out vec3 tone; out float soft;
void main(){
 float id=seed.w;
 vec3 vel=(vec3(hash1(id*1.3),hash1(id*2.7),hash1(id*4.1))-.5)*vec3(.016,.012,.016);
 vec3 p=seed.xyz+vel*t+vec3(sin(t*.31+id),cos(t*.23+id*1.7),sin(t*.27+id*.6))*.03;
 p=vec3(mod(p.x+1.4,2.8)-1.4,mod(p.y,1.7)+.02,mod(p.z+.75,2.6)-.75);
 vec3 d=LAMP-p; vec3 l=lampCol*lampK/(dot(d,d)+.05)*.5+sunCol*sunThrough(p)*sunGain*1.6+skyAmb*.4+fillCol*.3;
 float dist=length(p-eye);
 float coc=abs(dist-focus)/max(dist,.05)*blurPx;
 float size=(.0009+.0016*hash1(id*9.1+3.))/dist*pxScale;
 float px=max(size,1.2)+coc*1.6;
 tone=l*moteK*(size*size)/(px*px)*(.4+hash1(id*5.5))*smoothstep(.12,.4,dist);
 soft=coc/px;
 gl_Position=vp*vec4(p,1.); gl_PointSize=min(px,48.);
}
"""
MOTE_FRAG = """#version 330
in vec3 tone; in float soft; out vec4 color;
void main(){vec2 q=gl_PointCoord*2.-1.; float r=length(q);
 float a=mix(exp(-r*r*3.),smoothstep(1.,.82,r)*.75,clamp(soft*1.5,0.,1.));
 color=vec4(tone*a,0.);}
"""

RAYS_FRAG = """#version 330
// Shafts from the sun: brightness smeared away from the sun's place in the picture, so the window bars and birds cut it.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 sunAt; uniform float gain, seedf, aspect;
float hash2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
void main(){
 const int N=24; vec2 d=(sunAt-uv); float len=length(d*vec2(aspect,1.));
 vec2 stp=d/float(N)*min(1.,.8/max(len,1e-3));
 float j=hash2(gl_FragCoord.xy+seedf*3.1);
 vec3 acc=vec3(0.); float w=1.,ws=0.;
 for(int i=0;i<N;i++){
  vec3 s=texture(src,uv+stp*(float(i)+j)).rgb;
  if(any(isnan(s))||any(isinf(s))) s=vec3(0.);
  float l=max(s.r,max(s.g,s.b));
  acc+=min(s,vec3(10.))*smoothstep(.9,2.6,l)*w; ws+=w; w*=.94;
 }
 o=vec4(acc/ws*gain*smoothstep(1.6,.2,len),0.);
}
"""

def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ the scene

class Table:
    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; s = self.s = cfg["scene"]
        self.flight = kit.Track(build_rail())
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        self.lamp_at = np.array(s["lamp"], float); self.LAMP = self.lamp_at + [0, 0.262, 0]
        self.stack_at = np.array(s["stack"], float); self.stack_top = self.stack_at + [0, 0.040, 0]
        self.env_at = np.array(s["envelope"], float); self.heart_at = np.array(s["heart"], float)
        self.p_room = C.program(vertex_shader=ROOM_VERT, fragment_shader=ROOM_FRAG)
        folder=Path(__file__).parent/'assets'/'s03-atelier'
        self.material_maps=[]
        for name in ('Brown_Normal.webp','Paisley_BaseColor.webp'):
            with Image.open(folder/name) as source:
                rgb_image=source.convert('RGB')
                texture=C.texture(rgb_image.size,3,rgb_image.tobytes(),alignment=1)
            texture.build_mipmaps();texture.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            self.material_maps.append(texture)
        self.p_glass = C.program(vertex_shader=ROOM_VERT, fragment_shader=GLASS_FRAG)
        self.p_bird = C.program(vertex_shader=BIRD_VERT, fragment_shader=BIRD_FRAG)
        self.p_sky = C.program(vertex_shader=SKY_VERT, fragment_shader=SKY_FRAG); self.sky = C.vertex_array(self.p_sky, [])
        self.p_chim = C.program(vertex_shader=CHIMNEY_VERT, fragment_shader=CHIMNEY_FRAG)
        self.p_flame = C.program(vertex_shader=FLAME_VERT, fragment_shader=FLAME_FRAG)
        self.p_halo = C.program(vertex_shader=HALO_VERT, fragment_shader=HALO_FRAG)
        self.p_mote = C.program(vertex_shader=MOTE_VERT, fragment_shader=MOTE_FRAG)
        self.p_rays = stage.screen(RAYS_FRAG)
        things = [passage(),room(), marquetry_window(WZ,WY0,WY1,WX), lakeside(), kit.move(lamp_body(), self.lamp_at), letter_stack(self.stack_at, s["stack_turn"]), loose_letters(),
                  envelope(self.env_at, s["envelope_turn"]), carnations(), ribbon(), key(s["key"], -34), thimble(s["thimble"]),
                  book((0.31, 0.046, 0.215), s["books"], -14, 0.0), book((0.26, 0.036, 0.18), np.array(s["books"]) + [0.012, 0, 0.008], 9, 0.046),
                  inkwell(s["inkwell"]), heart_card(self.heart_at, s["heart_turn"])]
        self.threads = []
        for k, th in enumerate(cfg.get("threads", [])):
            path = kit.curve(self.thread_points(th), 260)
            run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
            things.append(kit.tube(path, 0.0013, 6, THREAD0 + k))
            self.threads.append((path, run, th))
        self.room = stage.mesh(self.p_room, kit.join(things))
        leaf, glass = window_leaf()
        self.leaf = stage.mesh(self.p_room, leaf); self.glass = stage.mesh(self.p_glass, glass)
        self.chimney = stage.mesh(self.p_chim, lamp_glass()); self.flame = stage.mesh(self.p_flame, flame_mesh())
        self.halo_buf = C.buffer(reserve=16 * 8 * 4, dynamic=True)
        self.halos = C.vertex_array(self.p_halo, [(self.halo_buf, "4f 4f/i", "ha", "hb")])
        rng = np.random.default_rng(5); nm = s.get("motes", 1500)
        seeds = np.concatenate([rng.uniform(-1.4, 1.4, (nm, 1)), rng.uniform(0, 1.7, (nm, 1)), rng.uniform(-0.75, 1.85, (nm, 1)), rng.uniform(0, 1000, (nm, 1))], axis=1)
        self.motes = C.vertex_array(self.p_mote, [(C.buffer(seeds.astype("f4").tobytes()), "4f", "seed")], skip_errors=True); self.n_motes = nm
        self.build_flock()
        self.bird_buf = C.buffer(reserve=self.n * 20 * 4, dynamic=True)
        V, T = bird_sheet()
        self.birds = C.vertex_array(self.p_bird, [(C.buffer(V.tobytes()), "3f 24x", "pos"),
                                                  (self.bird_buf, "4f 4f 4f 4f 4f/i", "ia", "ib", "ic", "id", "ie")],
                                    index_buffer=C.buffer(T.tobytes()), skip_errors=True)
        self.static_occ = [(*(self.lamp_at + [0, 0.135, 0]), 0.078), (*(np.array(s["inkwell"]) + [0, 0.03, 0]), 0.036),
                           (*(np.array(s["thimble"]) + [0, 0.012, 0]), 0.011), (*(np.array(s["books"]) + [-0.07, 0.03, 0.0]), 0.105),
                           (*(np.array(s["books"]) + [0.08, 0.03, 0.0]), 0.105), (*(self.stack_at + [0, 0.0, 0]), 0.085),
                           (*(self.heart_at + [0, 0.012, 0]), 0.05)]
        self.ink_light=InkLight(stage)
        self.correspondents=Correspondents(stage,cfg["performance"])
        self.action_cues=[interval for cue in cfg["correspondence"]
                          for interval in (cue["gesture"],cue.get("vignette"))
                          if interval and interval[2]!="letter"]
        self.folio=Folio(stage,cfg["correspondence"])
        self.frontispiece=Frontispiece(stage,INK_ASSETS)
        self.setup_words(stage)
        print(f"table: {self.n} letters that fold into birds, {len(self.threads)} threads of light", flush=True)

    # ---- the threads of gold light, lying on the table from the seal to what they wake
    def thread_points(self, th):
        seal = self.env_at + [0, 0.021, 0]
        ends = {"stack": self.stack_at + [-0.03, 0.036, 0.05], "heart": self.heart_at + [0, 0.036, 0.0]}
        pts = [seal, seal + [0.012, -0.004, -0.02]] + [np.array(p, float) for p in th["via"]]
        if th["to"] == "heart":
            c, sn = math.cos(math.radians(self.s["heart_turn"])), math.sin(math.radians(self.s["heart_turn"]))
            ridge = HEART_W * math.sin(HEART_TILT) + 0.0035
            for zc in (0.095, 0.07, 0.02, -0.02, -0.035):       # up over the tip and along the fold
                pts.append(self.heart_at + [sn * zc, ridge if zc < 0.08 else 0.004, c * zc])
        else:
            e = ends[th["to"]]; pts += [e + [-0.10, -0.031, 0.07], e + [-0.045, -0.006, 0.035], e]
        return np.array(pts)

    def thread_state(self, t):
        heads = np.zeros(3); spots = []
        for k, (path, run, th) in enumerate(self.threads):
            u = float(ease((t - th["t"]) / th["takes"])); heads[k] = u * run[-1]
            if 0 < u < 1:
                p = np.array([np.interp(heads[k], run, path[:, i]) for i in range(3)])
                spots.append((p, 0.035, (1.0, 0.70, 0.30), 2.2 * math.sin(math.pi * u) ** 0.5))
        return heads, spots

    # ---- the flock: when each letter lifts, where it flies and where it settles
    def build_flock(self):
        fl = self.cfg["flock"]; rng = np.random.default_rng(fl["seed"])
        B = np.array(self.cfg["birds"], float)                  # launch, paper, leaves the room, returns (or far)
        n = self.n = len(B)
        self.L, self.paper, self.out, self.back = B[:, 0], B[:, 1].astype(int), B[:, 2], B[:, 3]
        self.actor = self.back < 1e5
        r = lambda a, b: rng.uniform(a, b, n)
        self.hov = np.stack([r(-0.20, 0.24), r(0.16, 0.50), r(-0.16, 0.20)], axis=1)
        self.hov[0] = (0.02, 0.26, 0.05)
        self.yaw0 = r(0, 6.283); self.spin = r(-2.2, 2.2); self.yaw0[0] = 0.6; self.spin[0] = 1.6
        A = fl["lamp_circle"]; self.A = (np.array(A["centre"]), r(*A["radius"]), r(*A["height"]), r(*A["rate"]) * rng.choice([1, 1, 1, -1], n), r(0, 6.283))
        self.A[1][0], self.A[2][0], self.A[3][0], self.A[4][0] = 0.40, 0.06, 0.52, 2.4
        stays = (self.out > 230) & (self.L < 170)               # the few that keep the lamp company through the second hush stay close to it
        self.A[1][stays] = np.minimum(self.A[1][stays], 0.40)
        Bo = fl["outside"]; self.B = (np.array(Bo["centre"]), r(0.35, 1.0), r(*Bo["height"]), r(*Bo["rate"]), r(0, 6.283), np.array(Bo["radius"]))
        Cw = fl["wheel"]; outside = rng.random(n) < Cw["share_outside"]
        cen = np.array(Cw["centre"]) + np.where(outside[:, None], np.array(Cw["outside_offset"]), 0.0)
        self.C = (cen, r(*Cw["radius"]) * np.where(outside, Cw["outside_scale"], 1.0), r(*Cw["height"]) * np.where(outside, 1.5, 1.0), r(*Cw["rate"]), r(0, 6.283))
        self.gate1 = np.stack([r(-0.38, 0.38), r(0.55, 1.25), np.full(n, WZ)], axis=1)
        self.gate2 = np.stack([r(-0.38, 0.38), r(0.60, 1.30), np.full(n, WZ)], axis=1)
        self.gate2[outside] += [0, 0.4, -3.2]
        self.size = SHEET / math.sqrt(2) * r(0.9, 1.15); self.size[0] = SHEET / math.sqrt(2) * 1.15
        self.flap_rate = r(1.5, 2.3); self.flap_ph = r(0, 6.283); self.seed = r(0.05, 1.0)
        self.back_d = r(0, fl["back_spread"]); self.sway = r(0, 6.283)
        tints = [0.60 * rgb(h) + 0.40 * np.array([0.86, 0.80, 0.68]) for h in NINE]
        tints[7] = 0.6 * rgb("#FF7CC0") + 0.4 * np.array([0.9, 0.8, 0.85])
        tints[8] = 0.6 * rgb("#4A6AD0") + 0.4 * np.array([0.8, 0.8, 0.9])
        self.tint = np.array(tints)[self.paper]
        # the emblem: each returning bird's place on the two hearts, the globe and the branches
        from p3d import brand
        sh = self.cfg["shapes"]; m = int(self.actor.sum())
        pts = brand.logo_points(n=6000, seed=7)
        # Trace the heart rims and globe in order: random points through
        # both solid hearts left the contours of the mark disconnected.
        indices=[]
        weights=[.26,.26,.16,.02,.15,.075,.075]
        for part,share in enumerate(weights):
            pool=np.flatnonzero(pts["part"]==part)
            if part<2:
                pool=pool[pts["edge"][pool]>.66]
            count=round(m*share) if part<6 else m-len(indices)
            sample=pool[np.argsort(pts["order"][pool],kind="stable")]
            indices.extend(sample[np.linspace(0,len(sample)-1,count,dtype=int)])
        pick=np.array(indices)
        emb = np.stack([pts["x"][pick], pts["y"][pick], rng.normal(0, 0.0016, m)], axis=1) * sh["emblem_height"]
        ecol = np.asarray(pts["rgb"], float)[pick]
        if ecol.max() > 1.5: ecol = ecol / 255.0
        who = np.where(self.actor)[0]
        o_b = np.argsort(self.C[4][who]); o_e = np.argsort(np.arctan2(emb[:, 1], emb[:, 0]))
        self.E = np.zeros((n, 3)); self.Ecol = np.ones((n, 3))
        self.E[who[o_b]] = np.array(sh["centre"]) + emb[o_e]; self.Ecol[who[o_b]] = ecol[o_e] ** 2.2
        self.e_delay = rng.uniform(0, sh["emblem_spread"], n)

    def where(self, t):
        """Each bird's place at time t, and how far it has gone into the emblem."""
        fl = self.cfg["flock"]; sh = self.cfg["shapes"]
        c, rad, hgt, rate, ph = self.A; a = rate * t + ph
        A = c + np.stack([rad * np.cos(a), hgt + 0.05 * np.sin(t * 0.7 + ph * 3), rad * 0.8 * np.sin(a)], axis=1)
        c, k, hgt, rate, ph, R = self.B; a = rate * t + ph
        Bp = c + np.stack([R[0] * k * np.cos(a), hgt + 0.3 * np.sin(t * 0.31 + ph * 2), R[2] * k * np.sin(a)], axis=1)
        c, rad, hgt, rate, ph = self.C; a = rate * t + ph
        Cp = c + np.stack([rad * np.cos(a), hgt + 0.10 * np.sin(t * 0.9 + ph * 3), rad * 0.78 * np.sin(a)], axis=1)
        s1 = ease((t - self.out) / fl["out_takes"])[:, None]
        P = (1 - s1) ** 2 * A + 2 * s1 * (1 - s1) * self.gate1 + s1 ** 2 * Bp
        s2 = ease((t - self.back - self.back_d) / fl["back_takes"])[:, None]
        P = (1 - s2) ** 2 * P + 2 * s2 * (1 - s2) * self.gate2 + s2 ** 2 * Cp
        sE = np.where(self.actor, ease((t - sh["emblem_at"] - self.e_delay) / sh["emblem_takes"]), 0.0)
        settle = 1 - ease((t - sh["emblem_at"] - sh["emblem_takes"] - sh["emblem_spread"]) / 5.0)
        E = self.E + np.stack([np.sin(t * 0.5 + self.sway) * 0.006, np.sin(t * 0.4 + self.sway * 1.3) * 0.008, 0 * self.sway], axis=1) * (0.03 + 0.45 * settle)
        P = P + (E - P) * sE[:, None] + np.stack([np.cos(self.sway * 4) * 0.10, 0.10 + 0.05 * np.sin(self.sway * 5), 0.12 + 0.06 * np.sin(self.sway * 3)], axis=1) * np.sin(np.pi * sE)[:, None]
        tau = t - self.L
        up = ease(tau / 1.7)
        hover = self.stack_top + self.hov * up[:, None] + np.stack([0 * tau, 0.012 * np.sin(tau * 1.9) * up, 0 * tau], axis=1)
        # The received envelope supplies the exact starting point of the first crane.
        first = np.array(self.cfg["performance"]["anchor"])+self.cfg["performance"]["scale"]*np.array([.30,1.15,.14])
        hover[0]+=(first-self.stack_top)*(1.-up[0])
        s0 = ease((tau - 3.7) / 2.8)[:, None]
        # The flock flies up and out along the lake; keep a passage open
        # in front of the correspondents, ink and window ledge. The first
        # letter still folds at its place on the desk and the mark settles exactly.
        air=s0[:,0]*(1.-sE)
        spread=.29+.60*kit.smooth(145.,245.,t)
        P[:,0]+=air*(np.sin(self.sway*1.7)*spread)
        P[:,1]+=air*(.31+.53*kit.smooth(145.,240.,t)+.18*np.sin(self.sway))
        P[:,2]-=air*(.68+1.85*kit.smooth(145.,240.,t)+.50*np.cos(self.sway))
        return hover + (P - hover) * s0, sE, tau

    def flock(self, t):
        """The instance rows for every bird at time t (a plain function of the time)."""
        dt = 0.07
        P, sE, tau = self.where(t); Pa, _, _ = self.where(t - dt); Pb, _, _ = self.where(t + dt)
        vel = (Pb - Pa) / (2 * dt); acc = (Pb + Pa - 2 * P) / (dt * dt)
        sp = np.linalg.norm(vel, axis=1, keepdims=True)
        vdir = vel / np.maximum(sp, 1e-4)
        yaw = self.yaw0 + self.spin * ease(tau / 3.4)
        f0 = np.stack([np.cos(yaw), 0 * yaw, np.sin(yaw)], axis=1)
        s0 = ease((tau - 3.7) / 1.6)[:, None] * np.clip(sp / 0.05, 0, 1)
        f = f0 * (1 - s0) + vdir * s0
        f = f * (1 - sE[:, None]) + np.array([0.0, 1.0, 0.0]) * sE[:, None] + np.array([0.0, 1e-3, 0.0])
        f /= np.linalg.norm(f, axis=1, keepdims=True)
        lat = acc - vdir * np.sum(acc * vdir, axis=1, keepdims=True)
        up = np.array([0.0, 1.0, 0.0]) + np.clip(lat * 0.10, -0.8, 0.8) * s0
        up = up * (1 - sE[:, None]) + np.array([0.0, 0.0, 1.0]) * sE[:, None]
        up -= f * np.sum(up * f, axis=1, keepdims=True)
        up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-4)
        a = (math.pi / 2) * ease((tau - 0.9) / 1.3)
        fly = ease((tau - 3.2) / 1.2)
        amp = 0.50 * (1 - 0.8 * sE)
        b = 1.38 * ease((tau - 2.0) / 1.3) + fly * amp * np.sin(t * self.flap_rate * 6.283 + self.flap_ph)
        c = math.pi * ease((tau - 3.0) / 0.9); beak = math.pi * ease((tau - 3.75) / 0.6)
        size = self.size * (1 + (self.cfg["shapes"]["emblem_bird"] / (SHEET / math.sqrt(2)) - 1) * sE)
        size *= 1.-.43*ease((tau-2.)/4.)*(1.-sE)
        size = np.where(tau < 0, 0.0, size) * np.where(self.actor, self.look("actors", t), 1.0)
        ink = ease(tau / 2.6)
        tint = self.tint * (1 - sE[:, None]) + self.Ecol * sE[:, None]
        rows = np.concatenate([P, size[:, None], f, b[:, None], up, a[:, None], tint, c[:, None],
                               ink[:, None], self.seed[:, None], sE[:, None], beak[:, None]], axis=1)
        return rows.astype("f4"), P, tau

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = lettering.Lettering(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        light = {8: "#6F8CFF"}
        for i, (name, h) in enumerate(zip(NAMES, NINE)):
            c = rgb(light.get(i, h)); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.titles=[]
        origins=json.loads((INK_ASSETS/"titles.json").read_text())
        for spec in self.cfg.get("words",[]):
            key=spec["id"]
            if key in ("concert","title"): continue
            with Image.open(INK_ASSETS/f"title-{key}.png") as raw:
                image=np.asarray(raw.convert('RGBA'))
                tx=L.picture(image,raw.height/2)
            self.titles.append((spec,tx,*origins[key]))
        self.emblem = L.picture(logo, 1.0)
        self.endpaper = L.picture(endpaper(),1080.)
        self.relief = PressedEmblem(stage,brand.logo_rgba(height=480,pad=0))

    def pulse(self, t):
        hits = self.cfg.get("hits", [])
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.45) for h in hits if 0 <= t - h[0] < 3.0))

    def values(self, t):
        L = self.look
        el = math.radians(L("sun_height", t)); az = math.radians(self.s["sun_turn"])
        sun = (math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el))
        level = L("level", t)
        flick = 1 + 0.035 * math.sin(t * 9.1) + 0.025 * math.sin(t * 14.7 + 1.3) + 0.03 * math.sin(t * 3.3 + 0.4)
        lampK = level * flick * (1 + 0.16 * self.pulse(t))
        top, low = np.array(L("sky_top", t)), np.array(L("sky_low", t))
        return {"t": t, "LAMP": tuple(self.LAMP + [0, 0.012 * level, 0]), "lampCol": tuple(self.s["lamp_colour"]), "lampK": float(lampK),
                "SUN": sun, "sunCol": tuple(L("sun_colour", t)), "sunGain": L("sun", t), "skyAmb": tuple(L("amb", t)),
                "fillCol": tuple(L("fill", t)), "skyMid": tuple(0.5 * (top + low) + np.array(L("amb", t)) * 0.15),
                "openA": L("open", t), "sealK": L("seal", t), "foldK": L("fold", t), "level": level,
                "skyTop": tuple(top), "skyLow": tuple(low), "cloudCol": tuple(L("cloud", t)), "night": L("night", t),
                "moonK": L("moon", t), "dawn": L("dawn", t), "sunK": L("sun_disc", t), "cover": L("cover", t), "mistK": L("mist", t),
                "MOON": tuple(kit.unit(self.s["moon_toward"])), "rain": L("rain", t), "wind": L("wind", t), "threadK": L("thread", t)}

    def lens(self, t, aspect, jitter):
        return lens_on(self.flight,t,aspect,jitter)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens)
        rows, P, tau = self.flock(t)
        if 74.<t<337.6:
            # The air in front of the window rises. Its inner current gives
            # the letter and the welcoming hands a clear passage through the flock.
            rel=P-lens.pos
            z=rel@lens.f
            high=rel@lens.u
            half=np.maximum(z,.08)*lens.tan
            across=np.abs(rel@lens.r)/(half*lens.aspect)
            awake=ease((t-74.)/4.)*(1.-ease((t-326.)/11.6))
            forward=ease((z+.16)/.22)*(1.-ease((z-lens.focus-.12)/.50))
            centre=1.-ease((across-.75)/.55)
            lift=np.maximum(.72*half+rows[:,3]*1.7-high,0.)
            # In the low reading angles a flat slip is almost edge-on to the lens.
            # Let these leaves fold above the stack before the updraft catches
            # them. A flat sheet swept past the lens in under a second would
            # resemble a flashing horizontal sliver in the casement.
            catch = ease((tau - .2) / .9)
            slow_launch = ((self.L >= 78.) & (self.L < 122.)) | ((self.L >= 162.) & (self.L < 163.))
            catch[slow_launch] = ease((tau[slow_launch] - .9) / 3.15)
            wind=awake*centre*forward*catch
            P=P+wind[:,None]*lift[:,None]*lens.u
            rows[:,:3]=P
            scale=np.minimum(rows[:,3],.12*np.maximum(z,.018)+.004)
            rows[:,3]+=(scale-rows[:,3])*awake
        heads, spots = self.thread_state(t)
        # the nearest flying birds throw soft shadows from the lamp
        occ = list(self.static_occ)
        start,end=self.cfg["performance"]["present"]
        emergence=float(kit.smooth(start,start+4.,t)*(1-kit.smooth(end-5.,end,t)))
        if emergence>.001:
            origin=np.array(self.cfg["performance"]["anchor"])
            scale=self.cfg["performance"]["scale"]*emergence
            for x in (-.73,.77):
                occ.append((*(origin+scale*np.array([x,.82,0.])),scale*.17))
                occ.append((*(origin+scale*np.array([x,.04,.05])),scale*.13))
        d = np.linalg.norm(P - self.LAMP, axis=1); d[tau < 0.3] = 1e9
        for i in np.argsort(d)[:14]:
            if d[i] < 1.2: occ.append((*P[i], 0.42 * rows[i, 3]))
        count_occ = min(len(occ),24)
        occ = np.array(occ + [(0, 9, 0, 0)] * (24 - len(occ)), "f4")[:24]
        angle = math.radians(self.s["open_angle"]) * v["openA"]
        for p in (self.p_room, self.p_glass, self.p_bird, self.p_chim, self.p_mote):
            kit.put(p, **v, **lv)
            if "occ" in p: p["occ"].write(occ.tobytes())
            if "nocc" in p: p["nocc"].value = count_occ
        kit.put(self.p_room, hinge=(0.0, 0.0, 0.0), threadHead=tuple(heads))
        for slot,texture in enumerate(self.material_maps,8):
            texture.use(slot)
        kit.put(self.p_room,hideNormal=8,textileMap=9)
        self.room.render()
        self.correspondents.draw(lens,t,v["level"],self.LAMP)
        self.correspondents.welcome(lens,t,v["level"],self.LAMP)
        for cue in self.action_cues:
            if cue[0]<t<cue[1]:
                self.correspondents.draw_action(lens,t,v["level"],self.LAMP,cue)
                break
        for sg in (1.0, -1.0):
            kit.put(self.p_room, hinge=(sg, angle, 0.0)); self.leaf.render()
        kit.put(self.p_flame, vp=lens.vp, at=tuple(self.lamp_at + [0, 0.232, 0]), t=t, size=0.55 + 0.6 * v["level"], lampK=v["lampK"],
                dist=float(np.linalg.norm(self.LAMP - lens.pos)))
        self.flame.render()
        order = np.argsort(np.linalg.norm(P - lens.pos, axis=1))
        self.bird_buf.write(np.ascontiguousarray(rows[order]).tobytes())
        self.birds.render(instances=self.n)
        C.depth_func = "<="
        kit.put(self.p_sky, **v, **lv); self.sky.render(vertices=3)
        C.depth_func = "<"
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False
        for sg in (1.0, -1.0):
            kit.put(self.p_glass, hinge=(sg, angle, 0.0)); self.glass.render()
        kit.put(self.p_chim, at=tuple(self.lamp_at)); self.chimney.render()
        halos = [(self.LAMP, 0.30, self.s["lamp_colour"], 0.30 * v["lampK"])] + spots
        if v["sealK"] > 0.01:
            halos.append((self.env_at + [0, 0.02, 0], 0.07, (1.0, 0.66, 0.26), 0.9 * v["sealK"]))
        hb = np.array([(*p, sz, *col, g) for p, sz, col, g in halos], "f4")
        self.halo_buf.write(hb.tobytes())
        kit.put(self.p_halo, **lv); self.halos.render(gl.TRIANGLES, vertices=6, instances=len(halos))
        C.enable(gl.PROGRAM_POINT_SIZE)
        kit.put(self.p_mote, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5, pxScale=stage.H / (2 * lens.tan),
                moteK=self.s["mote_gain"])
        self.motes.render(gl.POINTS, vertices=self.n_motes)
        self.ink_light.draw(stage,lens,t)
        # Read the letter where it rises in the warm light of the lamp.
        C.blend_func=(gl.ONE, gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        self.frontispiece.draw(lens,t,self.LAMP)
        self.relief.draw(lens,t,self.cfg["shapes"])
        self.folio.draw(lens,t,self.LAMP,v["level"])
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        gain = self.look("rays", t)
        if gain <= 0.003:
            return
        sun = np.array(self.values(t)["SUN"]); z = sun @ lens.f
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
        paper = kit.smooth(343.,347.9,t)
        if paper>0:
            L.put(self.endpaper,0,0,alpha=float(paper),w=1920,h=1080)
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        if show > 0:
            lens = self.lens(t, L.aspect, (0, 0)); c = np.array(sh["centre"], float) - lens.pos
            z = c @ lens.f
            x = (0.5 + 0.5 * (c @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (c @ lens.u) / (z * lens.tan)) * 1080
            h = sh["emblem_height"] / (z * 2 * lens.tan) * 1080
            k = kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x + (cx - x) * k, y + (cy - y) * k, h + (ch - h) * k
            w = h * self.emblem["w"]
            glow = 1.0 + sh.get("mark_glow", 0.5) * math.exp(-((t - sh["mark_at"] - sh["mark_takes"]) / 1.2) ** 2)
            L.put(self.emblem, x - w / 2, y - h / 2, colour=(glow, glow, glow), alpha=float(show), w=w, h=h)
        for spec,texture,x,y in self.titles:
            start,end=spec["enter"],spec["exit"]
            enter=kit.smooth(start["t"],start["t"]+start["takes"],t)
            leave=kit.smooth(end["t"],end["t"]+end["takes"],t)
            alpha=enter*(1-leave)
            if alpha>.001:
                L.put(texture,x,y+18*(1-enter)-11*leave,alpha=alpha)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    from s03_folio_render import bake, ink_file, inscriptions
    _, cfg = kit.options("s03")
    required = (ink_file(kind, text)
                for cue in cfg["correspondence"]
                for kind, _, _, text in inscriptions(cue))
    if any(not path.is_file() for path in required):
        bake()
    kit.render("s03", Table)

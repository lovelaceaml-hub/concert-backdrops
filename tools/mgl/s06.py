"""Heavenly Mother Tells Us to Be Grains (Song 6): one grain becomes a field of wheat at sunrise.

Before dawn one grain of wheat, lit from inside like amber, falls through the cool air with a
comet of light. It lands in dark soil; warmth spreads from it through the cracks between the
clods and stays. A sprout rises, grows into a stalk and an ear, and then stalk by stalk a
whole field grows outward from it and moves in waves of wind. At the last climax the sun
clears the hills, the field turns to gold, and the grains lift from the ears and become the
emblem above the field.

Every stalk is built part by part: a jointed stem, folded leaves with dew, an ear of husked
spikelets with the kernel showing between the glumes, and a long awn from each. Near the lens
the full ear is drawn; farther away the same ear in fewer pieces.
"""
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
import kit
import lettering
from measured_sky import SKY_PROBE, load_probe
from s06_harvest import Harvesters
from s06_flight import FlyingKernel, kernel_position, presence
from s06_terraces import BANKS, STEPS, Terraces, field_height
from s06_lettering import FieldLetters
from stars import NINE, NAMES, rgb

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))

STEM, LEAF, SPIKE, AWN, DEW, KERNEL, HUSK = range(7)
H = 0.92                    # height of a grown stem to the foot of its ear (metres)
EAR = 0.098                 # length of the ear
TILE, CLOD = 0.62, 0.020     # the soil's height picture: metres a tile, height of the clods
PATCH = 1.4                 # half width of the modelled soil round the grain

# ------------------------------------------------------------------ building the wheat

def rot(axis, ang):
    a = kit.unit(axis); c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K

def xform(mesh, R=None, offset=(0, 0, 0), scale=1.0):
    V, T = mesh[0].copy(), mesh[1]
    if R is not None:
        V[:, 0:3] = V[:, 0:3] @ R.T.astype("f4"); V[:, 3:6] = V[:, 3:6] @ R.T.astype("f4")
    V[:, 0:3] = V[:, 0:3] * scale + np.asarray(offset, "f4")
    return V, T

def tag(mesh, pivot, birth):
    """Add what the growth needs: the point a part grows from, and how far grown the plant is when it starts."""
    V, T = mesh
    piv = np.broadcast_to(np.asarray(pivot, "f4"), (len(V), 3)) if np.ndim(pivot) == 1 else np.asarray(pivot, "f4")
    return np.concatenate([V, piv, np.full((len(V), 1), birth, "f4")], axis=1).astype("f4"), T

def body(length, radius, around, rows, mat, crease=0.3):
    """One husked grain: an egg shape with a groove down one side. uv: round it, and along it (0 to 1)."""
    s = np.linspace(0, 1, rows)
    r = radius * np.sin(np.pi * (0.05 + 0.92 * s)) ** 0.8 * (1 - 0.22 * s)
    def groove(ang, y, rr):
        d = np.angle(np.exp(1j * (ang - np.pi)))
        return rr * (1 - crease * np.exp(-(d / 0.42) ** 2) + 0.05 * np.exp(-((np.abs(d) - 0.75) / 0.4) ** 2))
    V, T = kit.lathe([np.stack([r, s * length], 1)], around, mat, groove if around >= 6 else None)
    V[:, 7] = V[:, 1] / length
    return V, T

def leaf(length, width, turn, rng, along=10, mat=LEAF):
    """A folded blade that rises from the stem, arcs out and droops. Returns the mesh and places for dew."""
    u = np.linspace(0, 1, along)
    phi = 0.30 + 1.75 * u ** 1.3 + rng.uniform(-0.1, 0.1)
    seg = length / (along - 1)
    out = np.concatenate([[0], np.cumsum(np.sin(phi[:-1]) * seg)]); up = np.concatenate([[0], np.cumsum(np.cos(phi[:-1]) * seg)])
    w = width * np.sin(np.pi * (0.10 + 0.90 * u)) ** 0.6 * (1 - u) ** 0.35 + 0.0004
    twist = rng.uniform(-0.5, 0.5) * u
    c, s = math.cos(turn), math.sin(turn)
    P = np.zeros((along, 3, 3))
    for j, side in enumerate((-1.0, 0.0, 1.0)):
        lift = 0.35 * w * abs(side) + side * w * np.sin(twist)        # the edges fold up from the midrib
        x = out - lift * np.cos(phi); y = up + lift * np.sin(phi); z = side * w * np.cos(twist)
        P[:, j] = np.stack([x * c + z * s, y, -x * s + z * c], 1)
    uv = np.stack(np.meshgrid(u, np.array([0.0, 0.5, 1.0]), indexing="ij"), axis=-1)
    V, T = kit.sheet(P, mat, uv=uv)
    return (V, T), P[:, 1], w

def bead(at, radius):
    b = np.linspace(-np.pi / 2, np.pi / 2, 5)
    return xform(kit.lathe([np.stack([radius * np.cos(b), radius * np.sin(b)], 1)], 7, DEW), offset=at)

def ear(level, rng):
    """The ear, its foot at the origin: spikelets up both sides of the rachis, each with its awn."""
    parts = []
    nodes = 20 if level < 2 else 0
    span = EAR - 0.018
    for n in range(nodes):
        side = 1.0 if n % 2 == 0 else -1.0
        f = n / (nodes - 1)
        y = 0.003 + f * span
        full = 0.78 + 0.34 * math.sin(math.pi * min(f * 0.9 + 0.12, 1.0))
        Rz = rot((0, 0, 1), -side * math.radians(21 - 7 * f))
        florets = (-1.0, 1.0) if level == 0 else (0.0,)
        for fz in florets:
            ln, rd = 0.0128 * full * rng.uniform(0.94, 1.06), 0.0031 * full
            if level == 0:
                b = body(ln, rd, 6, 5, SPIKE)
            else:
                b = body(ln, rd * 1.25, 4, 3, SPIKE); b[0][:, 2] *= 1.7
            R = Rz @ rot((1, 0, 0), fz * 0.24) @ rot((0, 1, 0), fz * math.pi / 2 if fz else side * math.pi / 2)
            off = np.array([side * 0.0022, y, fz * 0.0028])
            parts.append(xform(b, R, off))
            for az in ((fz,) if level == 0 else (-1.0, 1.0)):
                tip = R @ np.array([0, ln * 0.95, 0]) + off + (np.array([0, 0, az * 0.002]) if level else 0)
                d = kit.unit(R @ np.array([0, 1, 0]) * 0.55 + np.array([side * 0.10, 1.0, az * 0.16]) + rng.normal(0, 0.05, 3))
                la = (0.062 + 0.045 * math.sin(math.pi * f)) * rng.uniform(0.85, 1.15)
                uu = np.linspace(0, 1, 4 if level == 0 else 2)[:, None]
                bow = np.array([side * 0.012, -0.004, az * 0.008]) * rng.uniform(0.5, 1.5)
                path = tip + d * uu * la + bow * uu ** 2
                if level == 0:
                    parts.append(kit.tube(path, np.array([0.00042, 0.00034, 0.00024, 0.00008]), 3, AWN))
                else:
                    wide = kit.unit(np.cross(d, rng.normal(0, 1, 3))) * 0.0006
                    V, T = kit.quad(path[0] - wide, path[0] + wide, path[1] + wide * 0.2, path[1] - wide * 0.2, AWN)
                    parts.append((V, T))
    if level < 2:
        b = body(0.013, 0.003, 6 if level == 0 else 4, 5 if level == 0 else 3, SPIKE)
        parts.append(xform(b, None, (0, EAR - 0.016, 0)))
        parts.append(kit.tube(np.array([(0, 0, 0), (0.0006, EAR * 0.5, 0), (0, EAR - 0.014, 0)]), 0.0011, 4, STEM))
    else:
        # far away: one scalloped spindle and a fan of awns
        rows = 6 if level == 2 else 3
        s = np.linspace(0, 1, rows)
        r = 0.0068 * np.sin(np.pi * (0.06 + 0.9 * s)) ** 0.7 * (1 - 0.3 * s)
        V, T = kit.lathe([np.stack([r, s * EAR], 1)], 4, SPIKE); V[:, 7] = V[:, 1] / EAR; V[:, 2] *= 0.6
        parts.append((V, T))
        for i in range(8 if level == 2 else 3):
            a = rng.uniform(0, 6.283); y0 = EAR * rng.uniform(0.2, 0.9)
            d = kit.unit([math.cos(a) * 0.3, 1.0, math.sin(a) * 0.3]); la = rng.uniform(0.07, 0.11)
            p0 = np.array([0, y0, 0]); p1 = p0 + d * la
            wide = kit.unit(np.cross(d, [math.sin(a), 0.3, -math.cos(a)])) * (0.0009 if level == 2 else 0.0016)
            parts.append(kit.quad(p0 - wide, p0 + wide, p1 + wide * 0.15, p1 - wide * 0.15, AWN))
    return kit.join(parts)

def plant(level, seed=6):
    """One wheat plant, full grown and standing straight: 13 numbers a vertex (the kit's 9, pivot, birth)."""
    rng = np.random.default_rng(seed)
    out = []
    # the stem, with its joints
    n = (13, 5, 3, 2)[level]; sides = (6, 4, 3, 2)[level]
    y = np.linspace(0, H, n)
    rad = 0.0021 - 0.0009 * y / H
    if level == 0:
        for j in (0.24, 0.50, 0.74):
            rad = rad + 0.0009 * np.exp(-((y / H - j) / 0.012) ** 2)
    if level < 3:
        st = kit.tube(np.stack([0 * y, y, 0 * y], 1), rad * (1.0, 1.15, 1.6)[level], sides, STEM)
    else:
        st = kit.join([kit.quad((-0.003, 0, 0), (0.003, 0, 0), (0.002, H, 0), (-0.002, H, 0), STEM),
                       kit.quad((0, 0, -0.003), (0, 0, 0.003), (0, H, 0.002), (0, H, -0.002), STEM)])
    V = st[0]; piv = np.stack([0 * V[:, 1], V[:, 1], 0 * V[:, 1]], 1)
    out.append(tag(st, piv, -1.0))
    # the leaves, each a little later than the one below
    spots = [(0.05, 0.20, 0.0), (0.24, 0.27, 0.10), (0.50, 0.29, 0.24), (0.74, 0.21, 0.40)]
    if level >= 2:
        spots = spots[1:3] if level == 2 else spots[2:3]
    for i, (hy, ln, birth) in enumerate(spots):
        turn = i * 2.4 + rng.uniform(-0.4, 0.4)
        (lv, lt), mid, w = leaf(ln * rng.uniform(0.9, 1.1), 0.0078 * (1.0 if level < 2 else 1.8), turn, rng,
                                along=(10, 6, 4, 3)[level])
        pv = np.array([0, hy * H, 0])
        out.append(tag(xform((lv, lt), None, pv), pv, birth))
        if level == 0:
            for j in rng.choice(np.arange(2, 9), 5, replace=False):
                r = rng.uniform(0.0014, 0.0030)
                out.append(tag(bead(mid[j] + pv + np.array([0, r * 0.8, 0]), r), pv, birth))
    e = ear(level, rng)
    if level == 0:
        for _ in range(4):
            r = rng.uniform(0.0008, 0.0014)
            e = kit.join([e, bead(np.array([rng.uniform(-0.006, 0.006), rng.uniform(0.01, 0.09), rng.choice([-1, 1]) * 0.0062]), r)])
    out.append(tag(xform(e, None, (0, H, 0)), np.array([0, H, 0]), 0.55))
    V, T = kit.join(out)
    return V.reshape(-1, 13), T

def clump(level):
    """Far away one place holds three stalks: the plant and two companions (their birth is marked 10 and over)."""
    out = [plant(level, 6)]
    for sd, (dx, dz, size, turn) in ((7, (0.21, 0.09, 0.93, 2.0)), (8, (-0.12, 0.2, 1.05, 4.1))):
        V, T = plant(level, sd)
        V = V.copy(); R = rot((0, 1, 0), turn).astype("f4")
        for a in (0, 3, 9):
            V[:, a:a + 3] = V[:, a:a + 3] @ R.T
        V[:, 0:3] *= size; V[:, 9:12] *= size
        V[:, 0] += dx; V[:, 2] += dz; V[:, 9] += dx; V[:, 11] += dz
        V[:, 12] += 10.0
        out.append((V, T))
    V, T = kit.join(out)
    return V.reshape(-1, 13), T

def hero_grain():
    """The grain that falls: a kernel with its crease and brush, in an opening husk. One unit long."""
    rng = np.random.default_rng(2)
    s = np.linspace(0, 1, 26)
    r = 0.255 * np.sin(np.pi * (0.035 + 0.94 * s)) ** 0.72 * (1 - 0.16 * s)
    def groove(ang, y, rr):
        d = np.angle(np.exp(1j * (ang - np.pi)))
        return rr * (1 - 0.46 * np.exp(-(d / 0.20) ** 2) + 0.07 * np.exp(-((np.abs(d) - 0.55) / 0.3) ** 2))
    K, T = kit.lathe([np.stack([r, s - 0.5], 1)], 44, KERNEL, groove); K[:, 7] = K[:, 1] + 0.5
    parts = [(K, T)]
    for i in range(16):                                   # the brush at the top
        a = rng.uniform(0, 6.283); d = kit.unit([math.cos(a) * 0.45, 1.0, math.sin(a) * 0.45])
        p0 = np.array([math.cos(a) * 0.035, 0.485, math.sin(a) * 0.035])
        parts.append(kit.tube(np.array([p0, p0 + d * 0.05, p0 + d * rng.uniform(0.08, 0.12)]), np.array([0.006, 0.004, 0.001]), 3, AWN))
    def shell(open_by, half, back):                        # a papery glume: a boat-shaped shell beside the kernel
        u = np.linspace(-0.02, 1.16, 16); a = np.linspace(-half, half, 13)
        rr = 0.275 * np.sin(np.pi * np.clip(0.05 + 0.80 * u, 0, 1)) ** 0.6 + 0.012
        P = np.zeros((16, 13, 3))
        for i in range(16):
            edge = 1 + 0.10 * (a / half) ** 2
            P[i] = np.stack([rr[i] * np.cos(a + back) * edge, np.full(13, u[i] - 0.5), rr[i] * np.sin(a + back) * edge], 1)
        uv = np.stack(np.meshgrid(u, a / half * 0.5 + 0.5, indexing="ij"), axis=-1)
        V, T = kit.sheet(P, HUSK, uv=uv)
        hinge = np.array([0.0, -0.5, 0.0])
        axis = np.array([-math.sin(back), 0, math.cos(back)])
        V[:, 0:3] -= hinge
        return xform((V, T), rot(axis, -open_by), hinge)
    parts.append(shell(0.50, 1.15, 0.0)); parts.append(shell(0.95, 0.95, math.pi))
    tipd = kit.unit([0.25, 1, 0.0])
    parts.append(kit.tube(np.array([(0.24, 0.62, 0), np.array([0.24, 0.62, 0]) + tipd * 0.35, np.array([0.27, 0.62, 0]) + tipd * 0.8]),
                          np.array([0.012, 0.007, 0.002]), 4, AWN))
    return kit.join(parts)

# ------------------------------------------------------------------ shaders

TERRAIN = STEPS + """
// Long folded shoulders of the valley. Keep the original macro set level near the seed.
float fieldHeight(vec2 p){
 float r=length(p);
 float swale=sin(p.x*.043+p.y*.026+.8*sin(p.y*.071))*.48+sin(p.y*.051-p.x*.012)*.31;
 float foothill=(.52+.24*sin(p.x*.023+p.y*.017)+.24*cos(p.y*.032-p.x*.009));
 return smoothstep(12.,45.,r)*swale+smoothstep(46.,170.,r)*foothill*4.8+bankHeight(p);
}
// A gust has a rolling crown, a broader trough and a break where the next gust catches it.
float cropCoverage(vec2 p){
 float u=bankPlace(p)+.36;
 float d=min(min(abs(u-15.8),abs(u-27.5)),min(abs(u-47.),abs(u-76.)));
 return smoothstep(.66,1.28,d);
}
float windCrown(vec2 p,float clock){
 float along=dot(p,vec2(.91,.42)), across=dot(p,vec2(-.42,.91));
 return .5+.5*sin(along*.73-clock*1.55+1.65*sin(across*.24+clock*.19)+.44*sin(along*.17-across*.57));
}
"""

WIND = TERRAIN + """
uniform float t, windBase, windGust, listen; uniform vec2 windDir;
uniform vec4 lane, laneNow;      // start and direction of the lane; where the light is along it, its width, how far it opens
// how far and which way a stalk bends (radians at its top): steady wind, travelling gusts, its own sway,
// the lane that opens for the passing light, and the lean toward the first ear when the field listens
vec2 windAt(vec2 p,float seed){
 vec2 D=windDir, Q=vec2(-D.y,D.x); float ph=dot(p,D), pq=dot(p,Q);
 float g=.5+.5*sin(ph*.55-t*1.9+1.7*sin(pq*.21+t*.31));
 g*=.55+.45*sin(ph*.13+pq*.07-t*.63+2.);
 float slow=.6+.4*sin(pq*.05+ph*.031-t*.17);
 vec2 w=D*(windBase+windGust*g*slow)+Q*windGust*.22*sin(ph*.9+t*1.3+pq*.4);
 w+=.03*vec2(sin(t*2.1+seed*40.),cos(t*1.7+seed*31.))*(1.+2.*windGust)+(vec2(fract(seed*7.3),fract(seed*13.7))-.5)*.16;
 vec2 rel=p-lane.xy, ld=lane.zw; float s=dot(rel,ld), d=dot(rel,vec2(-ld.y,ld.x)), al=s-laneNow.x;
 float open=smoothstep(10.,2.,al)*smoothstep(-34.,-10.,al)*laneNow.z, wd=laneNow.y;
 w=w*(1.-.75*open*exp(-d*d/(wd*wd*5.)))+vec2(-ld.y,ld.x)*(d<0.?-1.:1.)*open*exp(-d*d/(wd*wd))*1.05;
 float r=length(p);
 if(r>.05){
  float turn=smoothstep(.08,.65,r)*exp(-r/11.);
  w=mix(w,-p/r*(.98+.10*sin(t*.67-r*.55)),listen*turn);
 }
 return w;
}
"""

SKYLIB = SKY_PROBE + kit.NOISE + """
uniform vec3 eye, SUN, sunCol, skyTop, skyLow, mistCol;
uniform float sunGain, night, dawn, haze, mist, sunUp, amb;
// Two ribbons of raking light carry the first gesture beyond the far stone courses.
float valleyGlow(vec2 p,float clock){
 float on=smoothstep(60.8,65.8,clock)*(1.-smoothstep(77.5,84.,clock));
 float travelled=-p.y;
 float front=(clock-60.8)*8.5+24.;
 float path=p.x-4.9*sin(travelled*.082)-8.7*sin(travelled*.027);
 float open=smoothstep(-3.,9.,front-travelled)*smoothstep(18.,42.,travelled);
 float inner=exp(-path*path/58.);
 float reflected=exp(-pow((path+11.3+2.4*sin(travelled*.055))/6.1,2.));
 return on*open*(.72*inner+.26*reflected)*(.62+.38*noise2(p*.21));
}
vec3 hazeCol(vec3 ray){
 vec3 fs=normalize(vec3(SUN.x,0.,SUN.z)); float az=max(dot(normalize(vec3(ray.x,0.,ray.z)+1e-5),fs),0.);
 return mix(skyLow,sunCol*vec3(1.05,.6,.34),dawn*(.08+.72*pow(az,3.)));
}
// the air between the lens and a place: haze with distance, and a low mist lying in the field
vec3 fogged(vec3 c,vec3 wp){
 vec3 d=wp-eye; float dist=length(d); vec3 ray=d/dist;
 float ry=abs(ray.y)<1e-3?1e-3:ray.y, hm=1.1;
 float lay=exp(-max(eye.y,0.)/hm)*(1.-exp(-dist*ry/hm))*hm/ry;
 float f=1.-exp(-dist*haze-mist*max(lay,0.));
 return mix(c,mix(hazeCol(ray),mistCol,mist/(mist+haze*40.+1e-4)*.6),f);
}
"""

SKY_FRAG = "#version 330\n" + SKYLIB + """
// The sky before and at dawn: stars, thin high cloud, the glow where the sun will rise, two ranges of far hills.
in vec2 uv; out vec4 o; uniform vec3 fw, rt, up; uniform float tanfov, aspect, t;
float ridge(float a,float k){return fbm2(vec2(a*k,k*1.7));}
void main(){
 vec2 q=uv*2.-1.;
 vec3 r=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 float h=max(r.y,0.); float toSun=max(dot(r,SUN),0.);
 vec3 fs=normalize(vec3(SUN.x,0.,SUN.z)); float az=max(dot(normalize(vec3(r.x,0.,r.z)+1e-5),fs),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.45));
 c+=measuredSky(r,SUN,0.)*(.003+.105*dawn)*mix(vec3(.30,.43,.82),vec3(1.,.82,.72),dawn);
 if(night>.003){
  for(int k=0;k<3;k++){
   float sc=k==0?80.:(k==1?160.:300.); vec3 p=r*sc; vec3 id=floor(p);
   float hsh=hash3(id+float(k)*7.3);
   if(hsh<.035){
    vec3 f=fract(p)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
    float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hsh*900.);
    float sz=k==0?.085:(k==1?.11:.14);
    c+=night*mix(vec3(.75,.85,1.),vec3(1.,.86,.66),hash3(id+9.))*smoothstep(sz,0.,length(f))*tw*(k==0?3.:(k==1?1.4:.6))*smoothstep(.02,.2,r.y);
   }
  }
 }
 c=mix(c,sunCol*vec3(1.05,.6,.34),exp(-h*9.)*(.05+.95*pow(az,3.))*.9*dawn);
 c+=dawn*sunCol*vec3(1.,.7,.4)*(pow(toSun,20.)*.45+pow(toSun,180.)*1.3)*(.25+.75*sunUp);
 c+=sunCol*smoothstep(.99982,.99994,toSun)*12.*sunUp;
 if(r.y>.012){                                   // thin high cloud, lit from below by the dawn
  vec2 p=r.xz/r.y; float f=fbm2(p*vec2(.5,1.6)+vec2(t*.006,3.)); float f2=fbm2(p*vec2(1.3,3.1)+vec2(7.,t*.004));
  float streak=smoothstep(.46,.82,f*.7+f2*.3)*smoothstep(.012,.14,r.y);
  vec3 lit=mix(skyTop*1.6+vec3(.012,.016,.03),mix(vec3(.95,.52,.50),sunCol*vec3(1.25,.85,.55),pow(toSun,2.)),dawn*(.3+.7*az));
  c=mix(c,lit,streak*.55);
 }
 // far hills, the nearer range darker; the sun rises from behind them
 float lon=atan(r.x,-r.z);
 float h1=.010+.050*ridge(lon,3.1)*(.45+.55*smoothstep(.0,.5,abs(lon-atan(SUN.x,-SUN.z))+.15));
 float h2=.004+.022*ridge(lon+4.,7.3)+.004*noise2(vec2(lon*150.,2.))+.003*noise2(vec2(lon*520.,7.));
 vec3 hz=hazeCol(r);
 float highRidge=h1*1.65+.011*ridge(lon+1.7,12.);
 float nearRidge=h2*1.58+.006*ridge(lon,16.);
 vec3 slate=mix(vec3(.018,.035,.074),vec3(.136,.087,.097),dawn);
 float folds=noise2(vec2(lon*73.+r.y*128.,lon*6.-r.y*88.));
 if(r.y<highRidge) c=mix(slate,hz,.39)+sunCol*dawn*(.028+.042*folds)*smoothstep(highRidge-.035,highRidge,r.y);

 if(r.y<nearRidge) c=mix(slate*.44,hz,.12)+vec3(.026,.016,.012)*dawn*folds;
 c=mix(c,mix(hz,mistCol,.3),min(mist*2.,.2)*exp(-max(r.y,0.)*110.));
 o=vec4(c,3000.);
}
"""

HARVEST_CARD = """#version 330
in vec2 uv; out vec4 color; uniform float amount;
void main(){
 vec2 p=uv-vec2(.50,.55);
 float horizon=exp(-7.*abs(uv.y-.20))*(.4+.6*smoothstep(.12,.94,uv.x));
 float pool=exp(-dot(p*vec2(2.6,2.4),p*vec2(2.6,2.4)));
 vec3 pigment=mix(vec3(.009,.019,.037),vec3(.041,.065,.084),pool);
 pigment+=horizon*vec3(.068,.033,.016);
 color=vec4(pigment*amount,amount);
}
"""

BACK_FRAG = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D src;
void main(){vec2 px=.5/vec2(textureSize(src,0));
 o=(texture(src,uv+px*vec2(1,1))+texture(src,uv+px*vec2(-1,1))+texture(src,uv+px*vec2(1,-1))+texture(src,uv+px*vec2(-1,-1)))*.25;
 o.a=3000.; gl_FragDepth=.999999;}
"""

FIELD = """
uniform vec4 grow;        // when the field starts to grow, how fast it spreads (m/s), the curve, how long one plant takes
uniform vec4 ripples[4];  // waves of glow from the first ear: when, speed, strength, 0
uniform vec4 bands[3];    // a band of colour passing with the wind: direction xz, where it is now, width
uniform vec4 bandCol[3];
uniform float level, pulse;
float flare(vec2 p){float r=length(p), s=0.; for(int i=0;i<4;i++){ if(ripples[i].z<=0.) continue;
  float x=(t-ripples[i].x-r/ripples[i].y)/.5; s+=ripples[i].z*exp(-x*x);} return s;}
vec4 banded(vec2 p){vec4 s=vec4(0.); for(int i=0;i<3;i++){ if(bandCol[i].a<=0.) continue;
  float x=(dot(p,bands[i].xy)-bands[i].z)/bands[i].w; float k=exp(-x*x)*bandCol[i].a; s+=vec4(bandCol[i].rgb*k,k);} return s;}
"""

PLANT_VERT = "#version 330\n" + WIND + FIELD + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat; in vec3 piv; in float birth;
in vec4 ia;   // foot x, foot z, size, turn
in vec4 ib;   // when it starts to grow, seed, when its ear is lit, kind (0 one stalk, 1 a clump, 2 the first)
uniform mat4 vp; uniform float heroK, heroGlow, H, fat; uniform vec3 SUN;
out vec3 wp, vn, lp, tint; out vec2 uv; out float part, seed, hrel, glow, sheen, band;
void main(){
 float b=birth; bool mate=b>5.; if(mate) b-=10.;
 if(mate&&ib.w<.5){gl_Position=vec4(0.,0.,2.,1.); return;}
 float k=ib.w>1.5?heroK:clamp((t-ib.x)/grow.w,0.,1.); if(ib.w<1.5) k=k*k*(3.-2.*k);
 float stemS=pow(k,1.25), rad=mix(.4,1.,k)*smoothstep(0.,.03,k);
 float ps=b<0.?rad:pow(smoothstep(b,b+.34,k),.7);
 vec3 off=pos-piv;
 if(mat<.5||mat>1.5) off.xz*=fat;                  // far away the stalk and ear are drawn a little stouter, so they do not flicker
 if(mat>.5&&mat<1.5){                              // a young blade stands up; it arcs over as it grows
  float lay=smoothstep(b+.12,b+.7,k); off=mix(vec3(off.x*.6,mix(off.y,length(off),.7),off.z*.6),off,lay);
 }
 vec3 q=piv+off*ps; q.y=piv.y*stemS+(q.y-piv.y);
 vec3 n=nrm;
 float cy=cos(ia.w), sy=sin(ia.w);
 q=vec3(q.x*cy+q.z*sy,q.y,-q.x*sy+q.z*cy)*ia.z; n=vec3(n.x*cy+n.z*sy,n.y,-n.x*sy+n.z*cy);
 vec2 foot=ia.xy;
 vec2 w=windAt(foot,ib.y)*(.25+.75*k)*(mat>.5&&mat<1.5?1.25:1.);
 float wl=max(length(w),1e-4); vec2 wd=w/wl;
 float kap=wl/(H*ia.z), a=kap*q.y, ca=cos(a), sa=sin(a);
 float od=dot(q.xz,wd); vec2 op=q.xz-wd*od;
 vec3 P=vec3(wd.x*((1.-ca)/kap+od*ca)+op.x, sa/kap-od*sa, wd.y*((1.-ca)/kap+od*ca)+op.y);
 float nd=dot(n.xz,wd); vec2 np=n.xz-wd*nd;
 vec3 N=vec3(wd.x*(nd*ca+n.y*sa)+np.x, -nd*sa+n.y*ca, wd.y*(nd*ca+n.y*sa)+np.y);
 wp=P+vec3(foot.x,fieldHeight(foot),foot.y); vn=N; lp=pos; uv=st; part=mat; seed=ib.y; hrel=q.y/(H*ia.z);
 glow=level*smoothstep(0.,1.6,t-ib.z)*(1.+.25*pulse)+flare(foot)*step(ib.z,t);
 if(ib.w>1.5) glow=max(glow,heroGlow*smoothstep(0.,1.6,t-ib.z));
 vec2 fs=normalize(SUN.xz+1e-5); sheen=dot(w,fs);
 vec4 bd=banded(foot); tint=bd.rgb; band=bd.a*smoothstep(.5,.9,k);
 gl_Position=vp*vec4(wp,1.);
}
"""

OBJ_VERT = """#version 330
// One built thing placed by hand: the grain that falls.
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform mat3 turn; uniform vec3 at; uniform float size, objGlow;
out vec3 wp, vn, lp, tint; out vec2 uv; out float part, seed, hrel, glow, sheen, band;
void main(){
 wp=at+turn*pos*size; vn=turn*nrm; lp=pos; uv=st; part=mat; seed=.37; hrel=1.; glow=objGlow; sheen=0.; tint=vec3(0.); band=0.;
 gl_Position=vp*vec4(wp,1.);
}
"""

FLY_VERT = """#version 330
// The grains that lift from the ears and gather into the emblem.
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
in vec4 fa;   // the ear it leaves, when it sets off
in vec4 fb;   // its place in the emblem, seed
in vec4 fc;   // its colour there
uniform mat4 vp; uniform float t, emblemT, emblemDur, size0, size1, actorFade, objGlow;
out vec3 wp, vn, lp, tint; out vec2 uv; out float part, seed, hrel, glow, sheen, band;
void main(){
 float s=clamp((t-emblemT-fa.w)/emblemDur,0.,1.); float e=s*s*(3.-2.*s);
 float sd=fb.w;
 vec3 c=mix(fa.xyz,fb.xyz,e)+vec3(sin(sd*31.)*2.2,3.2+2.*sin(sd*17.),cos(sd*23.)*1.6)*sin(3.14159*e)*.6;
 c+=vec3(sin(t*.5+sd*40.),sin(t*.4+sd*23.),0.)*.03*e*(1.-smoothstep(0.,4.,t-emblemT-emblemDur-2.));
 float size=mix(size0,size1*(.8+.4*fract(sd*7.3)),smoothstep(0.,.7,e))*step(.0001,s)*actorFade;
 float a1=sd*20.+t*(1.5+sd)*(1.-e), a2=sd*9.+t*1.1*(1.-e)+1.2*e;
 float c1=cos(a1), s1=sin(a1), c2=cos(a2), s2=sin(a2);
 vec3 q=pos, n=nrm;
 q=vec3(q.x,q.y*c2-q.z*s2,q.y*s2+q.z*c2); n=vec3(n.x,n.y*c2-n.z*s2,n.y*s2+n.z*c2);
 q=vec3(q.x*c1+q.y*s1,-q.x*s1+q.y*c1,q.z); n=vec3(n.x*c1+n.y*s1,-n.x*s1+n.y*c1,n.z);
 wp=c+q*size; vn=n; lp=pos; uv=st; part=mat; seed=sd; hrel=1.; glow=objGlow*smoothstep(0.,.25,s); sheen=0.;
 tint=fc.rgb; band=smoothstep(.1,.8,e);
 gl_Position=vp*vec4(wp,1.);
}
"""

PLANT_FRAG = "#version 330\n" + SKYLIB + """
in vec3 wp, vn, lp, tint; in vec2 uv; in float part, seed, hrel, glow, sheen, band;
uniform float ripe, canopy, warm, dewGain, fade, sheenGain, t, H;
uniform vec3 warmCol, glowCol, dewCol; uniform vec4 lightPos[2]; uniform vec3 lightCol[2];
out vec4 color;
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(vn); if(dot(n,v)<0.) n=-n;
 int m=int(part+.5);
 float rk=clamp(ripe*(.75+.5*fract(seed*5.3)),0.,1.);
 vec3 green=vec3(.064,.143,.088), gold=vec3(.66,.42,.13), straw=vec3(.72,.56,.28);
 vec3 alb=green; float trans=.2, specP=24., specG=.15, emis=0., ride=0.;
 if(m==0){
  alb=mix(green*vec3(.9,1.,.85),straw*.8,rk)*(.85+.25*noise2(vec2(lp.y*70.,seed*9.)));
  alb*=1.-.35*exp(-pow((fract(lp.y/H*3.9+.03)-.5)/.03,2.));
  trans=.2; specG=.35; specP=30.;
 }else if(m==1){
  float rib=.84+.16*sin(uv.y*3.14159*9.)*(1.-smoothstep(.7,1.,uv.x));
  alb=mix(green*(1.+.5*uv.x),straw*.78,rk*.9)*rib*(.9+.2*noise2(uv*vec2(40.,6.)+seed*7.));
  trans=.6; specG=.3;
 }else if(m==2){
  float a=abs(uv.x-.5)*2.;
  float slit=smoothstep(.36,.16,a)*smoothstep(.05,.25,uv.y)*smoothstep(1.,.72,uv.y);
  float stripe=.80+.20*sin(uv.x*6.2832*8.);
  vec3 husk=mix(green*vec3(1.3,1.2,.9),gold,rk)*stripe*(.78+.34*uv.y);
  vec3 kern=mix(vec3(.26,.32,.09),vec3(.62,.32,.06),rk);
  alb=mix(husk,kern,slit); trans=.4; specG=.4; specP=18.; emis=.30+.70*slit; ride=1.;
 }else if(m==3){
  alb=mix(green*1.7,vec3(.90,.72,.38),rk); trans=1.; specG=1.6; specP=48.; emis=.10; ride=.8;
 }else if(m==4){
  alb=vec3(.02,.03,.04); trans=0.; specG=6.; specP=90.; ride=1.2;
 }else if(m==5){
  float a=abs(uv.x-.5)*2.;
  float crease=smoothstep(.10,.0,a)*smoothstep(.02,.12,uv.y)*smoothstep(1.,.88,uv.y);
  float skin=.85+.15*noise3(lp*42.)+.06*sin(uv.y*70.+noise3(lp*9.)*8.);
  alb=vec3(.60,.30,.055)*skin*(1.-.55*crease); alb=mix(alb,vec3(.50,.36,.16),smoothstep(.12,.0,uv.y)*.7);
  trans=.5; specG=1.1; specP=38.; emis=(.16+1.1*pow(max(dot(n,v),0.),2.2))*(1.-.6*crease)*skin; ride=1.;
 }else{
  float vein=.78+.22*sin(uv.y*6.2832*11.)+.08*noise2(uv*vec2(9.,60.));
  alb=mix(vec3(.50,.52,.30),vec3(.78,.62,.34),rk)*vein*(.75+.3*uv.x);
  trans=.85; specG=.6; emis=.10*vein*(.4+.6*uv.x); ride=.6;
 }
 // light: the sky all round, the warm soil below, the sun (which only reaches the heads inside a standing field)
 float ao=mix(1.,mix(.22,1.,smoothstep(.0,.95,hrel)),canopy);
 float nearSoil=warm/(1.+dot(wp.xz,wp.xz)*.5)*exp(-wp.y*1.6);
 vec3 skyAmb=(skyTop*1.5+skyLow*.55)*amb+vec3(.003,.005,.010);
 skyAmb+=measuredSky(n,SUN,5.5)*amb*(.014+.11*dawn);
 vec3 amb=mix(skyLow*.22+warmCol*nearSoil*1.6,skyAmb,.5+.5*n.y)*ao+warmCol*nearSoil*(.5+.5*max(-n.y,0.));
 float sunVis=mix(1.,smoothstep(.30,.92,hrel),canopy)*(1.+sheenGain*sheen);
 float ns=dot(n,SUN);
 vec3 sun=sunCol*sunGain*sunVis*(max(ns,0.)+trans*(max(-ns,0.)*.8+.2));
 vec3 hh=normalize(v+SUN);
 float back=pow(max(dot(-v,SUN),0.),6.);
 vec3 c=alb*(amb+sun);
 c+=sunCol*sunGain*sunVis*(pow(max(dot(n,hh),0.),specP)*specG+back*trans*alb*1.5+back*specG*.14);
 float fr=pow(1.-max(dot(n,v),0.),3.);
 c+=(skyLow+skyTop)*fr*specG*.55*ao;
 for(int i=0;i<2;i++){
  if(lightCol[i].r+lightCol[i].g+lightCol[i].b<=0.) continue;
  vec3 L=lightPos[i].xyz-wp; float d2=dot(L,L), rr=lightPos[i].w; vec3 l=L*inversesqrt(d2+1e-9);
  float f=1./(1.+d2/(rr*rr));
  c+=lightCol[i]*f*(alb*(.35+.65*max(dot(n,l),0.)+trans*.5)+.035*ride+specG*pow(max(dot(n,normalize(v+l)),0.),specP)*.6);
 }
 if(m==4){                                         // a bead of dew: dark glass with the sky, the sun and its own colour in it
  float tw=.6+.4*sin(t*(2.+3.*fract(seed*91.))+lp.y*900.+lp.x*700.);
  c=skyLow*.4+(skyTop+skyLow)*fr*1.5+dewCol*dewGain*(.25+2.2*pow(max(dot(n,normalize(v+vec3(.2,.9,.3))),0.),14.)*tw+fr*.9);
  c+=sunCol*sunGain*sunVis*(pow(max(dot(n,hh),0.),90.)*8.+back*1.5);
 }
 // Filled ears acquire one broad rim as the wind turns them, so a group reads as a
 // swath of grain even where individual hairs are smaller than a screen pixel.
 float crest=.5+.5*sin(dot(wp.xz,vec2(.91,.42))*.73-t*1.55+1.65*sin(dot(wp.xz,vec2(-.42,.91))*.24+t*.19));
 float tipLight=smoothstep(.38,.96,hrel)*canopy*(.018+.052*crest)*glow;
 c+=glowCol*tipLight*vec3(.96,.78,.5);
 emis*=mix(1.,.38+.35*crest,smoothstep(3.2,12.,dist));
 c+=mix(glowCol,tint*1.25,clamp(band,0.,1.)*.85)*glow*emis*(.55+.45*pow(max(dot(n,v),0.),1.4));
 c+=tint*band*ride*(.22+.5*fr);
 // Lit awns echo the passing seed across successive rows like folded lengths of silk.
 float passing=smoothstep(51.8,54.9,t)*(1.-smoothstep(67.5,73.,t));
 vec2 fromKernel=wp.xz-lightPos[0].xz;
 float wake=exp(-.082*abs(fromKernel.x)) * exp(-.20*abs(fromKernel.y));
 float rimLane=pow(.5+.5*cos(.74*fromKernel.y+.23*fromKernel.x),8.);
 c+=vec3(.86,.47,.12)*passing*wake*rimLane*(.04+.57*smoothstep(.78,1.,hrel));
 c+=vec3(.92,.49,.17)*valleyGlow(wp.xz,t)*(.031+.58*smoothstep(.76,1.,hrel));
 c=fogged(c,wp);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c*fade,dist);
}
"""

GROUND_VERT = "#version 330\n" + TERRAIN + """
in vec3 pos; uniform mat4 vp; uniform vec4 grow; uniform float t, canopy, windGust; out vec3 wp;
void main(){
 wp=pos;
 float r=length(wp.xz);
 float grown=smoothstep(0.,grow.w,t-grow.x-pow(min(r,90.)/grow.y,grow.z));
 float crown=windCrown(wp.xz,t);
 wp.y+=fieldHeight(wp.xz)+grown*canopy*cropCoverage(wp.xz)*smoothstep(3.2,12.,r)*(.68+.12*crown-.20*windGust*(1.-crown));
 gl_Position=vp*vec4(wp,1.);
}
"""

GROUND_FRAG = "#version 330\n" + SKYLIB + WIND + FIELD + """
// The soil: clods and furrows near the lens, the warmth that spreads from the grain through the cracks,
// and far away the standing field itself, moving in the same wind.
in vec3 wp; out vec4 color;
uniform float harvestLight; uniform sampler2D heightTex; uniform float warm, warmR, ripe, canopy, sheenGain, tile, clod, litAt, litSpeed;
uniform vec3 warmCol, glowCol; uniform vec4 lightPos[2]; uniform vec3 lightCol[2];
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec2 p=wp.xz; float r=length(p);
 float near=exp(-dist/7.);
 vec2 q=p/tile; float e=1.5/512.;
 float h0=texture(heightTex,q).r;
 vec2 g=vec2(texture(heightTex,q+vec2(e,0.)).r-texture(heightTex,q-vec2(e,0.)).r,
             texture(heightTex,q+vec2(0.,e)).r-texture(heightTex,q-vec2(0.,e)).r)*clod/(2.*e*tile);
 float h1=texture(heightTex,q*6.3+.37).g;
 vec2 g1=vec2(texture(heightTex,q*6.3+.37+vec2(e,0.)).g-h1,texture(heightTex,q*6.3+.37+vec2(0.,e)).g-h1)*clod*.5/(e*tile);
 float crumbs=smoothstep(3.,.3,dist);
 vec3 n=normalize(vec3(-(g.x*1.6+g1.x*crumbs)*near,1.,-(g.y*1.6+g1.y*crumbs)*near-.25*sin(p.y*33.)*near*smoothstep(.6,3.,r)));
 float crack=smoothstep(.30,.05,h0)*(.45+.55*h1);
 vec3 alb=mix(vec3(.016,.012,.010),vec3(.085,.060,.044),h0)*(.7+.6*h1);
 alb+=vec3(.05,.045,.04)*smoothstep(.93,.99,texture(heightTex,q*9.1+.7).g)*near;            // small pale stones
 // the field far away, where single stalks can no longer be told apart
 float grown=smoothstep(0.,grow.w,t-grow.x-pow(min(r,90.)/grow.y,grow.z));
 float carpet=smoothstep(2.7,10.,r)*grown*smoothstep(2.,9.,dist)*cropCoverage(p);
 float under=grown*smoothstep(.8,3.,r)*canopy;
 vec3 skyAmb=(skyTop*1.5+skyLow*.55)*amb+vec3(.003,.005,.010);
 skyAmb+=measuredSky(n,SUN,5.5)*amb*(.014+.11*dawn);
 float ns=max(dot(n,SUN),0.);
 vec3 c=alb*(skyAmb*(.35+.65*n.y)*(1.-.55*under)+sunCol*sunGain*ns*(1.-.85*under));
 float bed=.5+.5*sin(p.y*4.9+2.*noise2(p*.13));
 c*=mix(1.,.45+.8*bed,exp(-dist/110.)*smoothstep(2.,12.,dist));
 float rk0=clamp(ripe,0.,1.);
 c=mix(c,mix(vec3(.085,.20,.055),vec3(.60,.42,.16),rk0)*(skyAmb*.55+sunCol*sunGain*.10)*(.6+.8*h1),under*.85*smoothstep(1.5,5.,dist));
 float fr=pow(1.-max(dot(n,v),0.),4.);
 c+=(skyLow+skyTop)*(fr*.5+pow(max(dot(n,normalize(v+vec3(0.,1.,-.4))),0.),24.)*.35)*(1.-.6*under)*(.3+.7*h0);                                      // damp soil catches the sky
 for(int i=0;i<2;i++){
  vec3 L=lightPos[i].xyz-wp; float d2=dot(L,L), rr=lightPos[i].w; vec3 l=L*inversesqrt(d2+1e-9);
  c+=lightCol[i]/(1.+d2/(rr*rr))*(alb*1.6*max(dot(n,l),0.)+.012*pow(max(dot(n,normalize(v+l)),0.),20.));
 }
 // warmth: it runs out through the cracks from where the grain lies, and stays
 float edge=r*(1.+.35*(h1-.5))+.02*h0;
 float inside=smoothstep(warmR,warmR*.55,edge);
 float core=1./(1.+r*r*14.)+.2/(1.+r*r*.6)+.06;
 float front=exp(-pow((edge-warmR*.92)/(.06+warmR*.07),2.))*.5/(1.+warmR*.6);
 c+=warmCol*vec3(1.,.72,.5)*warm*crack*(inside*core*.9+front)*(near*.85+.15)+warmCol*warm*alb*inside*core*2.2*(1.-h0*.5);
 if(carpet>.001){
  // Neighbouring stands have different orientations and maturity. At long range keep
  // the soft, broken reflected patch from a gust while the individual awns average out.
  float patch=noise2(p*.055+vec2(2.,7.));
  float grainField=noise2(p*vec2(2.5,.47)+3.7*patch);
  float smaller=noise2(p*vec2(11.2,5.7)+grainField*.31);
  float azimuth=.32+.78*noise2(p*.026);
  vec2 axis=vec2(cos(azimuth),sin(azimuth));
  float bend=3.4*noise2(p*.091)+.75*noise2(p*.37);
  float gust=.5+.5*sin(dot(p,axis)*.56-t*1.29+bend);
  float crest=smoothstep(.40,.96,gust)*(.22+.78*noise2(p*.13-t*.052));
  float rowSharp=1.-smoothstep(.07,.6,length(fwidth(p)));
  float ears=(.60*grainField+.40*smaller)*rowSharp+(1.-rowSharp)*patch;
  float silk=.28+.33*patch+.18*ears+.17*crest;
  vec3 shade=mix(vec3(.052,.058,.061),vec3(.16,.088,.047),ripe);
  vec3 tip=mix(vec3(.33,.25,.144),vec3(.61,.36,.149),ripe);
  vec3 wheat=mix(shade,tip,silk);
  vec3 f=wheat*(skyAmb*.91+sunCol*sunGain*(.53+.31*max(SUN.y*4.,0.)))*(.83+.29*ears);
  float gl=level*smoothstep(0.,1.6,t-litAt-r/litSpeed)+flare(p);
  f+=glowCol*gl*(.021+.023*ears+.034*crest)*(.83+.25*patch);
  f+=vec3(.41,.194,.059)*valleyGlow(p,t)*(.24+.76*ears);
  vec4 bd=banded(p); f+=bd.rgb*bd.a*(.1+.32*crest);
  c=mix(c,f,carpet);
 }
 // At a grazing angle the valley floor and the foot of the hills share one air colour.
 float distant=smoothstep(35.,370.,dist);
 vec3 valleyAir=mix(vec3(.010,.019,.039),vec3(.076,.044,.040),dawn);
 c=mix(fogged(c,wp),valleyAir*(.83+.25*noise2(p*.015)),distant*.96);
 vec2 feetA=p-vec2(-.57,-2.49),feetB=p-vec2(.83,-2.57);
 float shadow=exp(-dot(feetA,feetA)*16.)+exp(-dot(feetB,feetB)*16.);
 c*=1.-clamp(shadow*harvestLight*.7,0.,.70);
 c+=harvestLight*(vec3(.115,.036,.009)*exp(-dot(feetA,feetA)*2.2)+vec3(.10,.014,.038)*exp(-dot(feetB,feetB)*2.2));
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# motes and chaff in the air round the lens, at two scales
MOTE_VERT = "#version 330\n" + kit.NOISE + """
in vec4 seed;
uniform mat4 vp; uniform vec3 eye, SUN; uniform float t, pxScale, focus, blurPx, box, grainSize, lift, warm;
out float a, soft, sunward, warmth, hue;
void main(){
 float id=seed.w;
 vec3 vel=(vec3(hash1(id*1.3),hash1(id*2.7),hash1(id*4.1))-.5)*vec3(.10,.05,.10)+vec3(.03,0.,0.);
 vec3 p=(seed.xyz+vel*t+vec3(0.,lift*(.4+hash1(id*6.3))*2./box,0.)+vec3(sin(t*.31+id),cos(t*.23+id*1.7),sin(t*.27+id*.6))*.05)*box;
 p=eye+mod(p-eye+box,2.*box)-box;
 float dist=length(p-eye);
 float coc=abs(dist-focus)/max(dist,.02)*blurPx;
 float size=grainSize*(.4+.9*hash1(id*9.1+3.))/dist*pxScale;
 float px=max(size+coc,1.3);
 gl_PointSize=min(px,34.);
 p.y=max(p.y,min(px,34.)*.6*dist/pxScale+.004);
 float tw=.35+.65*pow(.5+.5*sin(t*(1.+2.*hash1(id*5.))+id*40.),3.);
 a=size*size/(px*px)*tw*smoothstep(box,box*.75,dist)*smoothstep(box*.02,box*.06,dist);
 soft=px; sunward=pow(max(dot(normalize(p-eye),SUN),0.),8.);
 warmth=warm/(1.+dot(p.xz,p.xz)*1.2)*exp(-p.y*1.2); hue=hash1(id*17.3);
 gl_Position=vp*vec4(p,1.);
}
"""
MOTE_FRAG = """#version 330
in float a, soft, sunward, warmth, hue; out vec4 color; uniform vec3 moteCol, sunCol, warmCol, hueCol; uniform float moteGain, sunGain, hueGain;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float d=soft>3.?smoothstep(1.,.72,r2)*(.8+.2*r2):exp(-r2*2.5);
 vec3 c=moteCol+sunCol*sunGain*sunward*5.+warmCol*warmth*3.+hueCol*hueGain*step(.55,hue)*2.;
 color=vec4(c*d*a*moteGain,0.);
}
"""

# the comet of light with the falling grain, the light that runs through the lane, bursts of glitter, the ring
SPARK_VERT = """#version 330
in vec4 cs;   // when along the flight the grain of light is shed (below 0: the head), three random numbers
uniform mat4 vp; uniform vec3 eye, p0, p1, p2, rt, up; uniform float t, t0, dur, pxScale, life, mode, spread, scale, head, core;
out float k, hot;
float ease(float s){return mode<.5?.4*s+.6*(2.*s-s*s):s;}
vec3 path(float s){float e=ease(s); return mix(mix(p0,p1,e),mix(p1,p2,e),e);}
void main(){
 vec3 rnd=cs.yzw-.5; vec3 p; float size; k=0.; hot=0.;
 if(mode<1.5){                                  // 0: the falling comet; 1: a light that runs along a path
  if(cs.x<0.){
   float s=clamp((t-t0)/dur,0.,1.); p=path(s);
   k=step(t0,t)*smoothstep(dur+life*.5,dur,t-t0)*5.; size=head; hot=1.;
  }else{
   float age=t-(t0+dur*cs.x); float mine=life*(.35+cs.y);
   p=path(cs.x)+(rnd*spread*(.12+age*1.1)+vec3(0.,-.16*age*age+.10*age,0.))*scale;
   if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*2.4*(.5+.5*sin(age*(9.+14.*cs.z)+cs.w*40.)); hot=f*f;}
   size=(.045+.10*cs.z*cs.z)*scale;
  }
 }else if(mode<2.5){                            // 2: glitter thrown out from a point, slowing and sinking
  float age=t-t0-cs.y*.12; float mine=life*(.4+.6*cs.z);
  vec3 dir=normalize(rnd+vec3(0.,.25,0.)+vec3(1e-3)); float sp=spread*(.25+cs.x*cs.x);
  p=p0+(dir*sp*(1.-exp(-age*1.7))/1.7+vec3(0.,-.35*age*age,0.))*scale;
  if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*3.*pow(.5+.5*sin(age*(8.+16.*cs.w)+cs.z*60.),2.); hot=f;}
  size=(.05+.13*cs.w*cs.w)*scale;
 }else{                                         // 3: a ring of light that opens round a point and turns
  float age=t-t0; float f=clamp(age/life,0.,1.);
  float R=spread*(1.-exp(-age*2.2))*(1.+.06*sin(cs.y*40.+t*3.))+(cs.z-.5)*spread*.10*f;
  float an=cs.x*6.2832+t*(.7+.5*cs.w)+cs.y*.3;
  p=p0+(rt*cos(an)+up*sin(an))*R+rnd*spread*.05;
  if(age>0.&&age<life){k=sin(3.14159*pow(f,.6))*2.6*pow(.5+.5*sin(age*(7.+12.*cs.w)+cs.z*60.),2.); hot=1.-f;}
  size=(.03+.09*cs.w*cs.w)*scale;
 }
 float dist=length(p-eye);
 float px=size/dist*pxScale; gl_PointSize=clamp(px,1.5,cs.x<0.?90.:30.);
 k*=min(px*px/2.2,1.);
 if(core>.5) gl_PointSize=max(gl_PointSize*.5,1.5);
 gl_Position=vp*vec4(p,1.);
}
"""
SPARK_FRAG = """#version 330
in float k, hot; out vec4 color; uniform vec3 tone; uniform float core;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 if(core>.5){ if(r2>.5||k<.4) discard; color=vec4(0.,0.,0.,gl_FragCoord.w>0.?1./gl_FragCoord.w:1.); return; }
 float a=(exp(-r2*9.)+.16*exp(-r2*2.2))*(1.-smoothstep(.7,1.,r2));
 color=vec4(mix(tone,vec3(1.,.9,.72),hot*.6)*a*k,0.);
}
"""

HALO_VERT = """#version 330
uniform mat4 vp; uniform vec3 at, rt, up; uniform float size; out vec2 q;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID]; gl_Position=vp*vec4(at+(rt*q.x+up*q.y)*size,1.);
}
"""
HALO_FRAG = """#version 330
in vec2 q; out vec4 color; uniform vec3 tone; uniform float ring, gain;
void main(){
 float r2=dot(q,q), r=sqrt(r2);
 float a=exp(-r2*26.)*.55+exp(-r2*6.)*.10+.012*(1.-smoothstep(.1,1.,r2));
 a+=ring*(exp(-pow((r-.62)/.035,2.))*.9+exp(-pow((r-.62)/.14,2.))*.16);
 a*=1.-smoothstep(.6,1.,r2);
 color=vec4(tone*a*gain,0.);
}
"""

RAYS_FRAG = """#version 330
// Shafts from the sun: brightness smeared away from the sun's place in the picture, so the ears and awns cut it.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 sunAt; uniform float gain, seedf, aspect;
float hash2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
void main(){
 const int N=28; vec2 d=(sunAt-uv); float len=length(d*vec2(aspect,1.));
 vec2 stp=d/float(N)*min(1.,.8/max(len,1e-3));
 float j=hash2(gl_FragCoord.xy+seedf*3.1);
 vec3 acc=vec3(0.); float w=1.,ws=0.;
 for(int i=0;i<N;i++){
  vec3 s=texture(src,uv+stp*(float(i)+j)).rgb;
  if(any(isnan(s))||any(isinf(s))) s=vec3(0.);
  float l=max(s.r,max(s.g,s.b));
  acc+=min(s,vec3(12.))*smoothstep(.9,2.6,l)*w; ws+=w; w*=.94;
 }
 o=vec4(acc/ws*gain*smoothstep(1.6,.2,len),0.);
}
"""

# ------------------------------------------------------------------ the scene

class Grains:
    # the lens blur's pattern is held still: turning from frame to frame it made the out-of-focus ears boil
    # (seven one-frame faults in the first full render, at 47.9 s and 116.5 to 117.8 s)
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; f = self.f = cfg["field"]
        self.sky_probe,self.source_key=load_probe(C,"s06")
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        clods = np.abs(2 * kit.fractal_noise((512, 512), 1.9, 5) - 1) ** 0.55      # rounded clods with cracks between them
        clods = np.clip(clods * 0.75 + 0.25 * kit.fractal_noise((512, 512), 2.6, 8), 0, 1)
        self.h2 = np.stack([clods, kit.fractal_noise((512, 512), 1.5, 6)], axis=-1)
        self.height = C.texture((512, 512), 2, self.h2.astype("f2").tobytes(), dtype="f2")
        self.height.build_mipmaps(); self.height.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.p_card = stage.screen(HARVEST_CARD)
        self.p_sky = stage.screen(SKY_FRAG); self.p_back = stage.screen(BACK_FRAG); self.p_rays = stage.screen(RAYS_FRAG)
        self.p_plant = C.program(vertex_shader=PLANT_VERT, fragment_shader=PLANT_FRAG)
        self.p_obj = C.program(vertex_shader=OBJ_VERT, fragment_shader=PLANT_FRAG)
        self.p_fly = C.program(vertex_shader=FLY_VERT, fragment_shader=PLANT_FRAG)
        self.p_ground = C.program(vertex_shader=GROUND_VERT, fragment_shader=GROUND_FRAG)
        self.p_mote = C.program(vertex_shader=MOTE_VERT, fragment_shader=MOTE_FRAG)
        self.p_spark = C.program(vertex_shader=SPARK_VERT, fragment_shader=SPARK_FRAG)
        self.p_halo = C.program(vertex_shader=HALO_VERT, fragment_shader=HALO_FRAG)
        self.halo = C.vertex_array(self.p_halo, [])
        # how far the motes have risen by each moment (the rising is quicker when the grains lift)
        self.lift_t = np.arange(0, cfg["output"]["seconds"] + 0.2, 0.1)
        self.lift_sum = np.cumsum([self.look("lift", t) * 0.1 for t in self.lift_t])
        self.build_field(stage)
        self.build_ground(stage)
        self.terraces = Terraces(stage)
        self.grain = stage.mesh(self.p_obj, hero_grain())
        self.harvesters = Harvesters(C)
        self.flying_kernel = FlyingKernel(stage)
        srng = np.random.default_rng(9); ns = 2600
        sp = srng.random((ns, 4)); sp[0, 0] = -1.0
        self.sparks = C.vertex_array(self.p_spark, [(C.buffer(sp.astype("f4").tobytes()), "4f", "cs")], skip_errors=True)
        self.n_sparks = ns
        rng = np.random.default_rng(5); nd = f.get("motes", 7000)
        dust = np.concatenate([rng.uniform(-1, 1, (nd, 3)), rng.uniform(0, 1000, (nd, 1))], axis=1)
        self.motes = C.vertex_array(self.p_mote, [(C.buffer(dust.astype("f4").tobytes()), "4f", "seed")], skip_errors=True)
        self.n_motes = nd
        self.build_emblem(stage)
        self.setup_words(stage)
        print(f"grains: {len(self.inst)} plants, {self.n_fly} grains for the emblem", flush=True)

    # ---- the field: where each plant stands, when it grows and when its ear is lit
    def build_field(self, stage):
        C = stage.ctx; f = self.f; rng = np.random.default_rng(f["seed"])
        rows = []
        for r0, r1, per, kind in f["rings"]:               # inner radius, outer radius, plants a square metre, clump or not
            n = int(math.pi * (r1 * r1 - r0 * r0) * per)
            r = np.sqrt(rng.uniform(r0 * r0, r1 * r1, n)); a = rng.uniform(0, 2 * np.pi, n)
            rows.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, float(kind))], 1))
        # The flying lens crosses the original 52 m crop disk. Keep real clumps beneath
        # the elevated view, including the distant fields on the far side of the olive row.
        valley_rng=np.random.default_rng(6709)
        valley=np.column_stack((valley_rng.uniform(-85,85,28300),
                                valley_rng.uniform(-131,-35,28300),np.ones(28300)))
        rows.append(valley[np.hypot(valley[:,0],valley[:,1])>f["rings"][-1][1]])
        P = np.concatenate(rows); P = P[np.hypot(P[:, 0], P[:, 1]) > f.get("clear", 0.11)]
        # sown in rows, a little unevenly
        row = f.get("row", 0.16); P[:, 1] = np.round(P[:, 1] / row) * row + rng.normal(0, row * 0.16, len(P))
        # Leave the watercourses clear of stems so the stones have a visible waterline.
        along = -P[:,1] + 3.8*np.sin(P[:,0]*.083) + .94*np.sin(P[:,0]*.27+.6)
        bank = np.min(np.abs(along[:,None] + .36 - np.array([d for d,_ in BANKS])),axis=1)
        P = P[bank > .85]
        # the field thins toward its edge, and the air along the camera's low passes is kept clear
        rr = np.hypot(P[:, 0], P[:, 1]); edge = np.clip((rr - f.get("thin_from", 38.0)) / (136. - f.get("thin_from", 38.0)), 0, 1)
        P = P[rng.random(len(P)) > 0.85 * edge * edge * (3 - 2 * edge)]
        keep = np.ones(len(P), bool)
        for t in np.arange(self.cfg["grow"]["t"], self.cfg["output"]["seconds"], 0.25):
            c = self.track("pos", t)
            if c[1]-field_height(c[0],c[2]) < f.get("clear_below", 1.75):
                keep &= np.hypot(P[:, 0] - c[0], P[:, 1] - c[2]) > f.get("clear_path", 0.55)
        P = P[keep]
        P = np.concatenate([[[0.0, 0.0, 2.0]], P]); n = len(P)
        r = np.hypot(P[:, 0], P[:, 1]); g = self.cfg["grow"]
        size = rng.uniform(0.86, 1.10, n); size[0] = f.get("hero_size", 1.22)
        turn = rng.uniform(0, 6.283, n); turn[0] = f.get("hero_turn", 0.6)
        seed = rng.uniform(0.02, 1.0, n); seed[0] = 0.5
        grow = g["t"] + (r / g["speed"]) ** g["curve"] + rng.uniform(0, g["scatter"], n); grow[0] = -1e3
        gl_ = self.cfg["glow"]
        lit = gl_["t"] + r / gl_["speed"] + rng.uniform(0, 0.8, n); lit[0] = gl_["hero"]
        self.inst = np.stack([P[:, 0], P[:, 1], size, turn, grow, seed, lit, P[:, 2]], 1).astype("f4")
        self.plant_y = (field_height(P[:,0],P[:,1]) + .55*size).astype("f4")
        self.r = r
        self.lods = []
        caps = f["lod"]                                    # how many plants are drawn at each level of detail
        for level, many in ((0, 0), (1, 0), (2, 0), (2, 1), (3, 0), (3, 1)):     # far away a place may hold a clump of three
            V, T = clump(level) if many else plant(level)
            cap = caps[level] if level < 3 else n
            ibuf = C.buffer(reserve=cap * 32, dynamic=True)
            vao = C.vertex_array(self.p_plant, [(C.buffer(V.tobytes()), "3f 3f 2f 1f 3f 1f", "pos", "nrm", "st", "mat", "piv", "birth"),
                                                (ibuf, "4f 4f/i", "ia", "ib")], index_buffer=C.buffer(T.astype("i4").tobytes()), skip_errors=True)
            self.lods.append((vao, ibuf, cap, len(T), f.get("stout", [1.0, 1.0, 1.5, 2.4])[level]))
        self.tris = [l[3] for l in self.lods]

    def soil(self, x, z):
        """Height of the modelled soil at a place (the same picture the ground shader reads)."""
        u = (np.asarray(x) / TILE % 1.0) * 512 - 0.5; v = (np.asarray(z) / TILE % 1.0) * 512 - 0.5
        i0 = np.floor(u).astype(int); j0 = np.floor(v).astype(int); fu = u - i0; fv = v - j0
        h = self.h2[..., 0]
        at = lambda j, i: h[j % 512, i % 512]
        s = at(j0, i0) * (1 - fu) * (1 - fv) + at(j0, i0 + 1) * fu * (1 - fv) + at(j0 + 1, i0) * (1 - fu) * fv + at(j0 + 1, i0 + 1) * fu * fv
        r = np.hypot(x, z)
        edge = np.clip((PATCH - np.maximum(np.abs(x), np.abs(z))) / 0.35, 0, 1); edge = edge * edge * (3 - 2 * edge)
        return CLOD * (s - 0.5) * edge * (1 - 0.85 * np.exp(-(r / 0.045) ** 2)) - 0.005 * np.exp(-(r / 0.035) ** 2)

    def build_ground(self, stage):
        C = stage.ctx; n = 300
        a = np.linspace(-1, 1, n); a = np.sign(a) * np.abs(a) ** 1.6 * PATCH; X, Z = np.meshgrid(a, a, indexing="ij")
        P = np.stack([X, self.soil(X, Z), Z], axis=-1)
        V, T = kit.sheet(P, 0)
        # Concentric square rings join the macro soil without gaps. Offset their vertices in
        # the shader so the wheat canopy has a travelling silhouette in the crane shot.
        # Keep the narrow terrace lip and watercourse on the same slope at grazing angles.
        radii = np.unique(np.r_[np.geomspace(PATCH, 4000., 165), np.arange(10.,94.,.23)])
        side = np.linspace(-1., 1., 126, endpoint=False)
        edge = np.concatenate([np.stack([side, -np.ones_like(side)], 1),
                               np.stack([np.ones_like(side), side], 1),
                               np.stack([-side, np.ones_like(side)], 1),
                               np.stack([-np.ones_like(side), -side], 1)])
        edge = np.vstack([edge, edge[0]])
        perimeter = radii[:, None, None] * edge[None, :, :]
        outer = np.stack([perimeter[..., 0], np.zeros_like(perimeter[..., 0]), perimeter[..., 1]], -1)
        Vq, Tq = kit.sheet(outer, 0)
        pos = np.concatenate([V[:, 0:3], Vq[:, 0:3]]).astype("f4"); tri = np.concatenate([T, Tq + len(V)]).astype("i4")
        self.ground = C.vertex_array(self.p_ground, [(C.buffer(pos.tobytes()), "3f", "pos")], index_buffer=C.buffer(tri.tobytes()))

    def build_emblem(self, stage):
        """The grains that leave the ears and make the emblem: each ear's place and its place in the emblem."""
        from p3d import brand
        C = stage.ctx; sh = self.cfg["shapes"]; m = sh["count"]; rng = np.random.default_rng(21)
        c = np.array(sh["centre"], float); x, z = self.inst[:, 0].astype(float), self.inst[:, 1].astype(float)
        d = np.hypot((x - c[0]) / sh.get("wide", 1.6), z - sh.get("from_z", c[2] * 0.5)); d[z > sh.get("ahead_of", -4.0)] = 1e9
        who = np.argsort(d + rng.uniform(0, 6, len(d)))[:m]
        start = np.stack([x[who], (H + EAR * 0.5) * self.inst[who, 2], z[who]], 1)
        pts = brand.logo_points(n=6000, seed=7)
        pick = rng.choice(len(pts["x"]), m, replace=False, p=pts["weight"] / pts["weight"].sum())
        emblem = np.stack([pts["x"][pick], pts["y"][pick], rng.normal(0, 0.006, m)], axis=1) * sh["emblem_height"]
        ecol = np.asarray(pts["rgb"], float)[pick]
        if ecol.max() > 1.5: ecol = ecol / 255.0
        o_s = np.argsort(start[:, 0]); o_e = np.argsort(emblem[:, 0])
        end = np.empty((m, 3)); col = np.empty((m, 3)); end[o_s] = emblem[o_e]; col[o_s] = ecol[o_e]
        data = np.concatenate([start, rng.uniform(0, sh.get("spread", 2.6), (m, 1)), c + end, rng.uniform(0.02, 1, (m, 1)),
                               col ** 2.2, np.zeros((m, 1))], axis=1)
        self.fly = stage.mesh(self.p_fly, body(1.0, 0.27, 8, 6, KERNEL, crease=0.4), (data, "4f 4f 4f", "fa", "fb", "fc"))
        # the same grains as small lights, so the emblem glows while it is made
        self.fly_data = data; self.n_fly = m

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = FieldLetters(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        for name, h in zip(NAMES, NINE):
            c = rgb(h); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.letter_planes = {}
        for name, cue in self.cfg["word_planes"].items():
            for key in cue["blocks"]:
                block = self.blocks[key]
                middle = (block.enter["t"] + block.exit["t"]) * .5
                reference = self.lens(middle, L.aspect, (0, 0))
                self.letter_planes[key] = (reference, cue["metres"], cols[name])
        self.emblem = L.picture(logo, 1.0)

    # ---- things that are a plain function of the time
    def grain_at(self, t):
        g = self.cfg["grain"]; s = float(np.clip((t - g["t"]) / g["takes"], 0, 1)); e = 0.4 * s + 0.6 * (2 * s - s * s)
        p0, p1, p2 = (np.array(g[k], float) for k in ("from", "via", "to"))
        a = p0 + (p1 - p0) * e; b = p1 + (p2 - p1) * e; p = a + (b - a) * e
        p = p - np.array([0, g.get("sink", 0.004) * kit.smooth(g["t"] + g["takes"], g["t"] + g["takes"] + 4, t), 0])
        w = (1 - s) ** 1.4
        R = rot((0, 1, 0), g["rest"][0] + g["turns"][0] * 6.283 * w) @ rot((1, 0, 0), g["rest"][1] + g["turns"][1] * 6.283 * w) \
            @ rot((0, 0, 1), g["rest"][2] + g["turns"][2] * 6.283 * w)
        return p, R

    def hero_ear(self, t):
        """Where the first ear is, bent by the wind: the same sums as the shader's, at the field's middle."""
        v = self.values(t); D = np.array(v["windDir"]); Q = np.array([-D[1], D[0]]); sd = 0.5; f = self.f
        g = 0.5 + 0.5 * math.sin(-t * 1.9 + 1.7 * math.sin(t * 0.31)); g *= 0.55 + 0.45 * math.sin(-t * 0.63 + 2.0)
        slow = 0.6 + 0.4 * math.sin(-t * 0.17)
        w = D * (v["windBase"] + v["windGust"] * g * slow) + Q * v["windGust"] * 0.22 * math.sin(t * 1.3)
        w = w + 0.03 * np.array([math.sin(t * 2.1 + sd * 40), math.cos(t * 1.7 + sd * 31)]) * (1 + 2 * v["windGust"]) \
            + (np.array([(sd * 7.3) % 1, (sd * 13.7) % 1]) - 0.5) * 0.16
        lane, now = v["lane"], v["laneNow"]; ld = np.array(lane[2:]); lp = np.array([-ld[1], ld[0]]); rel = -np.array(lane[:2])
        d = rel @ lp; al = rel @ ld - now[0]; wd = now[1]
        opened = kit.smooth(10, 2, al) * kit.smooth(-34, -10, al) * now[2]
        w = w * (1 - 0.75 * opened * math.exp(-d * d / (wd * wd * 5))) + lp * (-1 if d < 0 else 1) * opened * math.exp(-d * d / (wd * wd)) * 1.05
        k = v["heroK"]; w = w * (0.25 + 0.75 * k)
        size = f.get("hero_size", 1.22); wl = max(float(np.linalg.norm(w)), 1e-4); kap = wl / (H * size)
        y = (H * k ** 1.25 + EAR * 0.5 * kit.smooth(0.55, 0.87, k)) * size; a = kap * y
        side = w / wl * (1 - math.cos(a)) / kap
        return np.array([side[0], math.sin(a) / kap, side[1]])

    def pulse(self, t):
        hits = self.cfg.get("hits", [])
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.28) for h in hits if 0 <= t - h[0] < 2.0))

    def lane_now(self, t):
        ln = self.cfg["lane"]; a = np.array(ln["from"], float); b = np.array(ln["to"], float); d = b - a; length = np.linalg.norm(d)
        s = (t - ln["t"]) / ln["takes"]
        amount = kit.smooth(-0.25, 0.0, s) * (1 - kit.smooth(1.0, 1.5, s))
        return (a[0], a[1], d[0] / length, d[1] / length), (float(s * length), ln["width"], float(amount), 0.0), a, d, length, s

    def values(self, t):
        L, k = self.look, self.cfg["sky"]
        el = math.radians(L("sun_height", t)); az = math.radians(k["sun_turn"])
        sun = (math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el))
        g = self.cfg["grow"]; gw = self.cfg["glow"]; wd = math.radians(k["wind_turn"])
        lane, lane_now, *_ = self.lane_now(t)
        start, *_, finish = self.cfg["harvest_times"]
        harvest = kit.smooth(start, start+1.6, t) * (1.-kit.smooth(finish-1.6, finish, t))
        return {"harvestLight": harvest, "t": t, "SUN": sun, "sunCol": tuple(L("sun_colour", t)), "sunGain": L("sun", t), "sunUp": kit.smooth(-1.2, 1.8, L("sun_height", t)),
                "night": L("night", t), "dawn": L("dawn", t), "amb": L("amb", t), "haze": L("haze", t), "mist": L("mist", t), "mistCol": tuple(L("mist_colour", t)),
                "skyProbe": 11, "sourceKey": self.source_key, "skyTop": tuple(L("sky_top", t)), "skyLow": tuple(L("sky_low", t)),
                "windBase": L("wind", t), "windGust": L("gust", t), "windDir": (math.sin(wd), -math.cos(wd)), "listen": L("listen", t),
                "lane": lane, "laneNow": lane_now, "grow": (g["t"], g["speed"], g["curve"], g["takes"]),
                "level": L("level", t), "pulse": self.pulse(t), "heroK": L("hero", t), "heroGlow": L("hero_glow", t), "H": H,
                "ripe": L("ripe", t), "canopy": L("canopy", t), "warm": L("warm", t), "warmR": L("warm_r", t),
                "warmCol": tuple(k["warm_colour"]), "glowCol": tuple(k["glow_colour"]), "dewCol": tuple(L("dew_colour", t)), "dewGain": L("dew", t),
                "sheenGain": k.get("sheen", 0.9), "fade": 1.0, "tile": TILE, "clod": CLOD, "litAt": gw["t"], "litSpeed": gw["speed"], "heightTex": 3}

    def arrays(self, t):
        """The waves of glow, the bands of colour and the two moving lights at this moment."""
        R = np.zeros((4, 4), "f4")
        act = [w for w in self.cfg.get("ripples", []) if w["t"] - 1 <= t <= w["t"] + w.get("lasts", 9.0)]
        for i, w in enumerate(sorted(act, key=lambda w: -w["t"])[:4]):
            R[i] = (w["t"], w["speed"], w.get("gain", 0.8), 0)
        B = np.zeros((3, 4), "f4"); BC = np.zeros((3, 4), "f4")
        act = [b for b in self.cfg.get("bands", []) if b["t"] <= t <= b["t"] + b["takes"]]
        for i, b in enumerate(act[:3]):
            a = math.radians(b.get("turn", self.cfg["sky"]["wind_turn"])); s = (t - b["t"]) / b["takes"]
            B[i] = (math.sin(a), -math.cos(a), b["from"] + (b["to"] - b["from"]) * s, b.get("width", 5.0))
            BC[i, :3] = rgb(b["colour"]) / max(rgb(b["colour"]).max(), 1e-3); BC[i, 3] = b.get("gain", 1.0) * math.sin(math.pi * min(max(s, 0), 1)) ** 0.5
        LP = np.zeros((2, 4), "f4"); LC = np.zeros((2, 3), "f4"); LP[:, 3] = 1.0
        g = self.cfg["grain"]; p, _ = self.grain_at(t)
        LP[0] = (*p, g.get("reach", 0.12)); LC[0] = np.array(self.cfg["sky"]["glow_colour"]) * self.look("comet", t)
        lane, now, a, d, length, s = self.lane_now(t)
        if -0.1 < s < 1.2:
            q = a + d * s; ln = self.cfg["lane"]
            LP[1] = (q[0], ln.get("height", 1.1), q[1], ln.get("reach", 3.0)); LC[1] = rgb(ln["colour"]) / rgb(ln["colour"]).max() * ln.get("light", 3.0) * now[2]
        for rg in self.cfg.get("rings", []):
            if rg["t"] <= t <= rg["t"] + rg["life"]:
                f = (t - rg["t"]) / rg["life"]
                LP[1] = (*self.hero_ear(t), rg.get("reach", 1.2)); LC[1] = np.array(rg["tone"]) * rg.get("light", 2.0) * math.sin(math.pi * f ** 0.6)
        flight = presence(t)
        if flight>0:
            LP[0] = (*kernel_position(t), 2.15)
            LC[0] = np.array([1.,.50,.16])*.96*flight
        return R, B, BC, LP, LC

    def lens(self, t, aspect, jitter):
        return self.harvest_lens(self.track, t, aspect, jitter)

    @staticmethod
    def harvest_lens(tr, t, aspect, jitter=(0,0)):
        return kit.Lens(tr("pos",t),tr("look",t),tr("fov",t),tr("focus",t),
                        tr("blur",t),aspect,roll=tr("roll",t),near=.012,far=6000.,jitter=jitter)

    def choose(self, lens, t):
        """Which plants are in the picture, and how finely each is drawn: the nearest in full, the rest in fewer pieces."""
        I = self.inst; g = self.cfg["grow"]
        up = (I[:, 4] < t) | (I[:, 7] > 1.5)
        rel = np.stack([I[:, 0] - lens.pos[0], self.plant_y-lens.pos[1], I[:, 1] - lens.pos[2]], 1)
        z = rel @ lens.f; x = rel @ lens.r; y = rel @ lens.u
        m = 0.9 + 0.5 * I[:, 7]
        see = up & (z > -m) & (np.abs(x) < np.maximum(z, 0) * lens.tan * lens.aspect + m) & (np.abs(y) < np.maximum(z, 0) * lens.tan + m)
        idx = np.nonzero(see)[0]
        d = np.linalg.norm(rel[idx], axis=1) * (0.85 + 0.3 * I[idx, 5]); d[idx == 0] = 0.0
        order = idx[np.argsort(d)]; out = []; a = 0
        caps = self.f["lod"]
        reach = self.f.get("lod_reach", [2.6, 16.0, 42.0])
        ds = np.sort(d)
        for level in range(4):
            if level < 3:
                b = min(a + caps[level], int(np.searchsorted(ds, reach[level])), len(order)); b = max(b, a)
            else:
                b = len(order)
            who = order[a:b]; a = b
            if level < 2: out.append(who)
            else: out += [who[I[who, 7] < 0.5], who[I[who, 7] > 0.5]]
        return out

    def common(self, prog, v, lv, arr):
        kit.put(prog, **v, **lv)
        R, B, BC, LP, LC = arr
        for name, data in (("ripples", R), ("bands", B), ("bandCol", BC), ("lightPos", LP), ("lightCol", LC)):
            if name in prog: prog[name].write(data.tobytes())

    def draw(self, stage, lens, t, mirror):
        self.sky_probe.use(11)
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens); arr = self.arrays(t); L = self.look
        self.height.use(3)
        C.disable(gl.DEPTH_TEST)
        stage.run(self.p_sky, stage.scratch_fbo, **v, **lv)
        stage.ms.use(); C.enable(gl.DEPTH_TEST)
        stage.scratch.use(0)
        kit.put(self.p_back[0], src=0); self.p_back[1].render(vertices=3)
        self.common(self.p_ground, v, lv, arr); self.ground.render()
        self.terraces.draw(v, lens)
        # the wheat
        self.common(self.p_plant, v, lv, arr)
        self.drawn = []
        for (vao, ibuf, cap, ntri, fat), who in zip(self.lods, self.choose(lens, t)):
            self.drawn.append(len(who))
            if len(who):
                self.p_plant["fat"].value = fat
                ibuf.write(np.ascontiguousarray(self.inst[who]).tobytes()); vao.render(instances=len(who))
        self.harvesters.draw(lens, t, self.cfg["harvest_times"])
        self.flying_kernel.draw(lens,t,v)
        # the grain that falls, and lies where the first stalk grows
        g = self.cfg["grain"]; p, R = self.grain_at(t)
        self.common(self.p_obj, v, lv, arr)
        kit.put(self.p_obj, at=tuple(p), size=g["size"], objGlow=L("grain_glow", t), ripe=1.0, canopy=0.0)
        self.p_obj["turn"].write(R.T.astype("f4").tobytes())
        self.grain.render()
        sh = self.cfg["shapes"]; act = L("actors", t)
        if t > sh["emblem_at"] and act > 0.003:
            self.common(self.p_fly, v, lv, arr)
            kit.put(self.p_fly, emblemT=sh["emblem_at"], emblemDur=sh["emblem_takes"], size0=sh.get("grain0", 0.02), size1=sh.get("grain1", 0.16),
                    actorFade=act, objGlow=sh.get("glow", 1.6), ripe=1.0, canopy=0.0, warm=0.0, haze=v["haze"] * 0.3, mist=0.0)
            self.fly.render(instances=self.n_fly)
        # light in the air
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False
        C.enable(gl.PROGRAM_POINT_SIZE)
        px = stage.H / (2 * lens.tan)
        for box, size, gain in self.cfg["motes"]:
            kit.put(self.p_mote, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5, box=box, grainSize=size,
                    lift=float(np.interp(t, self.lift_t, self.lift_sum)), moteCol=tuple(L("mote_colour", t)), moteGain=L("mote", t) * gain, hueCol=tuple(L("dew_colour", t)),
                    hueGain=L("dew", t) * 0.5, **v, **lv)
            self.motes.render(gl.POINTS, vertices=self.n_motes)
        glow = np.array(self.cfg["sky"]["glow_colour"])
        def halo(at, size, tone, gain, ring=0.0):
            kit.put(self.p_halo, at=tuple(at), size=size, tone=tuple(tone), gain=gain, ring=ring, **lv)
            self.halo.render(gl.TRIANGLES, vertices=6)
        def sparks(mode, tone, share=1.0, **kw):
            kit.put(self.p_spark, mode=float(mode), pxScale=px, tone=tuple(tone), core=0.0, **kw, **v, **lv)
            self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * share))
            if kw.get("sharp"):                           # the sparks keep their own distance, so the lens holds them sharp
                C.blend_func = (gl.ZERO, gl.ONE, gl.ONE, gl.ZERO)
                self.p_spark["core"].value = 1.0
                self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * share))
                C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        cm = L("comet", t)
        if cm > 0.003:
            halo(p, g["size"] * g.get("halo", 5.0), glow, cm * g.get("halo_gain", 0.5))
        if t < g["t"] + g["takes"] + g.get("life", 2.4) * 1.4:
            sparks(0, glow * g.get("trail", 1.0), p0=tuple(g["from"]), p1=tuple(g["via"]), p2=tuple(g["to"]), t0=g["t"], dur=g["takes"],
                   life=g.get("life", 2.4), spread=g.get("spread", 0.5), scale=g.get("scale", 0.012), head=g["size"] * 1.6, sharp=True)
        ln = self.cfg["lane"]; _, now, a, d, length, s = self.lane_now(t)
        if -0.02 < s < 1.0 + ln.get("life", 2.6) / ln["takes"]:
            tone = rgb(ln["colour"]) / rgb(ln["colour"]).max() * ln.get("gain", 1.2)
            y = ln.get("height", 1.1)
            sparks(1, tone, p0=(a[0], y, a[1]), p1=(a[0] + d[0] / 2, y, a[1] + d[1] / 2), p2=(a[0] + d[0], y, a[1] + d[1]), t0=ln["t"], dur=ln["takes"],
                   life=ln.get("life", 2.6), spread=ln.get("spread", 0.9), scale=1.0, head=ln.get("head", 0.5))
        for b in self.cfg.get("bursts", []):
            if b["t"] <= t <= b["t"] + b.get("life", 3.0) + 0.2:
                sparks(2, np.array(b.get("tone", glow)) * b.get("gain", 1.0), share=b.get("share", 1.0), p0=tuple(b["at"]), t0=b["t"],
                       life=b.get("life", 3.0), spread=b.get("speed", 9.0), scale=b.get("scale", 1.0), sharp=b.get("sharp", False))
        flight = presence(t)
        if flight>.005:
            tip=kernel_position(t)
            # The husk travels first. Its very short trailing pearls resolve into the sky.
            halo(tip,.20,(1.,.65,.29),.074*flight)
            for trail in range(1,9):
                age=trail/9.
                pt=kernel_position(t-(.06+.28*age))
                pt[0]+=.045*age*math.sin(t*2.1+trail*.63)
                pt[1]+=.036*age*math.cos(t*1.3+trail*.73)
                halo(pt,.022+.025*age,(1.,.70,.42),.22*(1.-age)*flight)
        ear = self.hero_ear(t); hg = L("hero_glow", t) * kit.smooth(self.cfg["glow"]["hero"], self.cfg["glow"]["hero"] + 1.6, t)
        if hg > 0.003:                                     # the first ear keeps its own soft light
            halo(ear, 0.42, glow, hg * self.cfg["glow"].get("halo", 0.10))
        for rg in self.cfg.get("rings", []):
            if rg["t"] <= t <= rg["t"] + rg["life"]:
                f = (t - rg["t"]) / rg["life"]; R = rg["size"] * (1 - math.exp(-(t - rg["t"]) * 2.2))
                sparks(3, np.array(rg["tone"]) * rg.get("gain", 1.0), share=rg.get("share", 0.5), p0=tuple(ear), t0=rg["t"], life=rg["life"],
                       spread=rg["size"], scale=rg.get("scale", 0.2), sharp=True)
                halo(ear, R / 0.62, rg["tone"], rg.get("halo", 0.35) * math.sin(math.pi * f ** 0.6), ring=1.0)
        if t > sh["emblem_at"] and act > 0.003:            # a soft light with each grain of the emblem
            pass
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
        card = kit.smooth(sh["card_at"], self.cfg["card_solid"], t)
        if card:
            kit.put(self.p_card[0], amount=card)
            self.p_card[1].render(vertices=3)
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        if show > 0:
            # the emblem stands where the grains made it, then rises to its place on the end card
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
        lens = self.lens(t, L.aspect, (0, 0))
        for b in self.blocks.values():
            if b.enter["t"] <= t <= b.exit["t"] + b.exit["takes"]:
                if b.id in self.letter_planes:
                    L.field(lens, *self.letter_planes[b.id])
                    L.p_piece["outlined"].value=float(b.spec.get("outlined",False))
                    L.settle = b.spec.get("settle", False) and t < b.enter["t"] + b.enter["takes"]
                b.draw(t, self.blocks)
                L.screen()

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    from p3d import brand
    from s06_composite import render

    render(Grains, brand.logo_rgba)

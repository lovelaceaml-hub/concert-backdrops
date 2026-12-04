"""The Hall of Lamps: a long stone hall at night, one glass lamp glowing low. On the cue it
swells, and the light catches from lamp to lamp down the whole hall: the gold stars of the
vault, the brass in the floor and the fluted stone come out of the dark.

Everything is a real mesh turned or swept from a profile. Light is worked out per point from
the lamps near it (with the columns casting shadow), moonlight through the windows, and the
polished floor mirrors the hall.
"""
import math
import numpy as np
import moderngl as gl
import kit

BAY, CX, AX, VY = 5.0, 3.4, 7.2, 7.3      # bay length, column line, outer wall, vault foot
WALL = 0.27                                # half thickness of the wall over the arches
RA = BAY / 2 - 0.42                        # arch radius
RV = CX - WALL                             # vault radius
PER = 7                                    # lamps in a bay
FLOOR, ASHLAR, SHAFT, SMOOTH, GOLD, VAULT, WINDOWS, ENDWALL, BRASS, GLASS, ROD, CANOPY = range(12)
ROD0 = 0.335                               # where the rod leaves the lamp's cap (lamp units)

# ------------------------------------------------------------------ the building

def arc(r, y0, a0=0.0, a1=math.pi, n=10, r0=0.0, sy=1.0):
    a = np.linspace(a0, a1, n)
    return np.stack([r0 + r * np.sin(a), y0 + sy * r * (1 - np.cos(a))], axis=1)

def column():
    shaft_y = np.linspace(0.56, 4.02, 22)
    shaft = np.stack([0.36 - 0.055 * ((shaft_y - 0.56) / 3.46) ** 1.8, shaft_y], axis=1)
    stone = kit.lathe([
        arc(0.065, 0.22, r0=0.44, sy=0.07 / 0.065, n=12),                       # lower round
        kit.curve([(0.44, 0.36), (0.405, 0.385), (0.40, 0.42), (0.41, 0.44)], 8),  # hollow
        arc(0.04, 0.44, r0=0.41, n=10),                                          # upper round
        kit.curve([(0.41, 0.52), (0.375, 0.53), (0.36, 0.56)], 5),
        np.array([(0.305, 4.08), (0.305, 4.16)]),
        kit.curve([(0.305, 4.16), (0.34, 4.22), (0.43, 4.30), (0.50, 4.36), (0.52, 4.40)], 10),
    ], around=48, mat=SMOOTH)
    ring = kit.lathe([arc(0.03, 4.02, r0=0.305, n=8)], around=48, mat=GOLD)
    return kit.join([stone, ring, kit.lathe([shaft], around=48, mat=SHAFT),
                     kit.box((0, 0.11, 0), (0.98, 0.22, 0.98), SMOOTH),
                     kit.box((0, 4.50, 0), (1.10, 0.20, 1.10), SMOOTH)])

def arch():
    """The moulded arch between two columns, in the plane x = 0, from z = 0 to z = -BAY."""
    a = np.linspace(0, math.pi, 49)
    path = np.stack([np.zeros_like(a), 4.6 + RA * np.sin(a), -BAY / 2 + RA * np.cos(a)], axis=1)
    out = np.stack([np.zeros_like(a), np.sin(a), np.cos(a)], axis=1)       # away from the arch's centre
    across = np.tile([1.0, 0.0, 0.0], (len(a), 1))
    bead = lambda sx: np.stack([0.155 + 0.035 * -np.cos(np.linspace(0, math.pi, 8)),
                                sx * (0.33 + 0.035 * np.sin(np.linspace(0, math.pi, 8)))], axis=1)
    pieces = [np.array([(0, -0.33), (0, 0.33)])]; gold = []
    for sx in (1, -1):
        gold.append(bead(sx))
        pieces += [np.array([(0, sx * 0.33), (0.12, sx * 0.33)]),
                   np.array([(0.19, sx * 0.33), (0.30, sx * 0.33)]),
                   np.array([(0.30, sx * 0.33), (0.30, sx * 0.36)]),
                   np.array([(0.30, sx * 0.36), (0.36, sx * 0.36)])]
    pieces.append(np.array([(0.36, -0.36), (0.36, 0.36)]))
    return kit.join([kit.sweep(path, out, across, pieces, SMOOTH), kit.sweep(path, out, across, gold, GOLD)])

def bay():
    """One bay on the +x side of the hall and its mirror: columns at z = 0, arch to z = -BAY."""
    parts = []
    z = np.linspace(-BAY, 0, 65)
    foot = 4.6 + np.sqrt(np.maximum((RA + 0.36) ** 2 - (z + BAY / 2) ** 2, 0))
    for sx in (1, -1):
        parts.append(kit.move(column(), (sx * CX, 0, 0)))
        parts.append(kit.move(arch(), (sx * CX, 0, 0)))
        for face in (-1, 1):                         # the wall over the arch, both faces
            x = sx * (CX + face * WALL)
            P = np.stack([np.stack([np.full_like(z, x), foot, z], axis=1),
                          np.stack([np.full_like(z, x), np.full_like(z, VY), z], axis=1)])
            parts.append(kit.sheet(P, ASHLAR, facing=(sx * (CX + face * 9), 6, -BAY / 2)))
        # cornice at the vault's foot, with a gilded edge
        path = np.array([(sx * RV, VY, 0.0), (sx * RV, VY, -BAY)])
        inward = np.tile([-sx * 1.0, 0, 0], (2, 1)); up = np.tile([0, 1.0, 0], (2, 1))
        parts.append(kit.sweep(path, inward, up, [
            np.array([(0, -0.36), (0.03, -0.36)]), np.array([(0.03, -0.36), (0.03, -0.30)]),
            kit.curve([(0.03, -0.30), (0.06, -0.24), (0.13, -0.19), (0.17, -0.12)], 8),
            np.array([(0.17, -0.12), (0.17, -0.08)])], SMOOTH))
        parts.append(kit.sweep(path, inward, up, [
            np.array([(0.17, -0.08), (0.215, -0.08)]), np.array([(0.215, -0.08), (0.215, -0.01)]),
            np.array([(0.215, -0.01), (0.0, -0.01)])], GOLD))
        # outer wall with its window, the aisle's ceiling
        parts.append(kit.quad((sx * AX, 0, 0), (sx * AX, 0, -BAY), (sx * AX, VY, -BAY), (sx * AX, VY, 0), WINDOWS, facing=(0, 3, -BAY / 2)))
        parts.append(kit.quad((sx * (CX + WALL), VY, 0), (sx * (CX + WALL), VY, -BAY), (sx * AX, VY, -BAY), (sx * AX, VY, 0), ASHLAR, facing=(sx * 5, 0, -BAY / 2)))
        # a moulded surround to each window and a string course under the sills
        ua = np.linspace(0, math.pi, 25)
        outline = np.concatenate([np.stack([np.full(6, -0.85), np.linspace(2.0, 5.2, 6)], axis=1)[:-1],
                                  np.stack([-0.85 * np.cos(ua), 5.2 + 0.85 * np.sin(ua)], axis=1),
                                  np.stack([np.full(6, 0.85), np.linspace(5.2, 2.0, 6)], axis=1)[1:]])
        wpath = np.stack([np.full(len(outline), sx * AX), outline[:, 1], -BAY / 2 + outline[:, 0]], axis=1)
        tang = np.gradient(outline, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
        outw = np.stack([np.zeros(len(outline)), -tang[:, 0], tang[:, 1]], axis=1)      # away from the opening, in the wall
        if np.dot(outw[len(outw) // 2], [0, 1, 0]) < 0:
            outw = -outw
        into = np.tile([-sx * 1.0, 0, 0], (len(outline), 1))
        parts.append(kit.sweep(wpath, outw, into, [
            np.array([(-0.03, 0.0), (-0.03, 0.05)]), kit.curve([(-0.03, 0.05), (0.02, 0.10), (0.08, 0.11), (0.13, 0.08)], 7),
            np.array([(0.13, 0.08), (0.16, 0.08)]), np.array([(0.16, 0.08), (0.19, 0.03), (0.19, 0.0)])], SMOOTH))
        spath = np.array([(sx * AX, 1.86, 0.0), (sx * AX, 1.86, -BAY)])
        parts.append(kit.sweep(spath, np.tile([-sx * 1.0, 0, 0], (2, 1)), np.tile([0, 1.0, 0], (2, 1)), [
            np.array([(0, -0.10), (0.05, -0.10)]), kit.curve([(0.05, -0.10), (0.07, -0.05), (0.11, -0.02), (0.12, 0.02)], 6),
            np.array([(0.12, 0.02), (0.12, 0.06)]), np.array([(0.12, 0.06), (0.0, 0.08)])], SMOOTH))
    # the vault and the rib across it at the column line
    a = np.linspace(0, math.pi, 49)
    P = np.stack([np.stack([RV * np.cos(a), VY + RV * np.sin(a), np.full_like(a, zz)], axis=1) for zz in (0.0, -BAY)], axis=1)
    parts.append(kit.sheet(P, VAULT, facing=(0, VY, -BAY / 2)))
    path = np.stack([RV * np.cos(a), VY + RV * np.sin(a), np.zeros_like(a)], axis=1)
    inward = np.stack([-np.cos(a), -np.sin(a), np.zeros_like(a)], axis=1)
    along = np.tile([0, 0, 1.0], (len(a), 1))
    parts.append(kit.sweep(path, inward, along, [
        np.array([(0, -0.21), (0.09, -0.21)]), np.array([(0.09, -0.21), (0.09, -0.12)]),
        np.array([(0.09, 0.12), (0.09, 0.21)]), np.array([(0.09, 0.21), (0, 0.21)])], SMOOTH))
    parts.append(kit.sweep(path, inward, along, [
        np.array([(0.09, -0.12), (0.15, -0.10)]),
        np.stack([0.15 + 0.03 * np.sin(np.linspace(0, math.pi, 9)), -0.10 * np.cos(np.linspace(0, math.pi, 9))], axis=1),
        np.array([(0.15, 0.10), (0.09, 0.12)])], GOLD))
    return kit.join(parts)

def building(bays):
    one = bay()
    parts = [kit.move(one, (0, 0, -b * BAY)) for b in range(-1, bays)]
    zend = -bays * BAY
    parts.append(kit.quad((-AX, 0, zend), (AX, 0, zend), (AX, 11, zend), (-AX, 11, zend), ENDWALL, facing=(0, 3, 0)))
    floor = kit.quad((-AX, 0, 2 * BAY), (AX, 0, 2 * BAY), (AX, 0, zend), (-AX, 0, zend), FLOOR, facing=(0, 9, 0))
    return kit.join(parts), floor

# ------------------------------------------------------------------ a lamp

def lamp(around=84, rings=22, straps=True):
    body = kit.curve([(0.016, -0.200), (0.060, -0.186), (0.104, -0.135), (0.130, -0.045), (0.126, 0.035),
                      (0.097, 0.108), (0.064, 0.152), (0.050, 0.185)], rings)
    ribs = lambda ang, y, r: r * (1 + 0.05 * np.cos(14 * ang + y * 7.0) * np.clip((y + 0.19) * 14, 0, 1) * np.clip((0.18 - y) * 14, 0, 1))
    parts = [kit.lathe([body], around=around, mat=GLASS, bump=ribs)]
    cap = [np.array([(0.054, 0.176), (0.058, 0.180), (0.058, 0.200)]),
           np.array([(0.058, 0.200), (0.078, 0.204), (0.080, 0.214), (0.074, 0.222)]),
           kit.curve([(0.074, 0.222), (0.062, 0.250), (0.040, 0.275), (0.018, 0.292), (0.012, 0.300)], 9),
           np.array([(0.012, 0.300), (0.011, 0.318)]),
           arc(0.012, 0.318, r0=0.008, n=7),
           np.array([(0.007, 0.340), (0.007, ROD0 + 0.01)])]
    foot = [np.array([(0.002, -0.232), (0.012, -0.226), (0.016, -0.214), (0.010, -0.204)]),
            np.array([(0.010, -0.206), (0.034, -0.204), (0.036, -0.192), (0.026, -0.186)])]
    band = [np.stack([0.1335 + 0.0048 * np.sin(np.linspace(0, 2 * math.pi, 9)), -0.02 - 0.0048 * np.cos(np.linspace(0, 2 * math.pi, 9))], axis=1)]
    parts.append(kit.lathe(cap + foot + (band if straps else []), around=max(around // 3, 12), mat=BRASS))
    if straps:
        line = kit.curve([(0.032, -0.196), (0.062, -0.188), (0.108, -0.137), (0.1345, -0.045), (0.1305, 0.035),
                          (0.101, 0.108), (0.068, 0.152), (0.058, 0.182)], 20)
        for i in range(7):
            a = 2 * math.pi * i / 7
            path = np.stack([line[:, 0] * math.cos(a), line[:, 1], line[:, 0] * math.sin(a)], axis=1)
            parts.append(kit.tube(path, 0.0036, sides=6, mat=BRASS))
    # the rod up to the vault (stretched per lamp in the shader) and the cup where it meets the vault
    parts.append(kit.lathe([np.array([(0.0055, 0.0), (0.0055, 1.0)])], around=8, mat=ROD))
    parts.append(kit.lathe([kit.curve([(0.006, -0.10), (0.03, -0.07), (0.05, -0.02), (0.055, 0.0)], 6)], around=12, mat=CANOPY))
    return kit.join(parts)

def hang_lamps(cfg, track, bays):
    """Where each lamp hangs and when it catches. Row 0 is the bay behind the lens."""
    h = cfg["hall"]; rng = np.random.default_rng(h["seed"])
    hero = np.array(h["hero"]["at"], "f8")
    lens_path = np.array([track("pos", t) for t in np.linspace(0, cfg["output"]["seconds"], 160)])
    table = np.zeros((bays + 1, 8, 4), "f4"); table[..., 3] = 1e6; table[..., 1] = -50
    rows = []
    placed = [hero]
    for b in range(-1, bays):
        xs = (rng.permutation(PER) + rng.random(PER)) / PER * 4.9 - 2.45
        zs = -(b + (rng.permutation(PER) + rng.random(PER)) / PER) * BAY
        for i in range(PER):
            if b == 0 and i == 0:
                p, size = hero, h["hero"]["size"]
            else:
                for _ in range(60):
                    y = 2.5 + 3.9 * rng.random() ** 1.25
                    p = np.array([xs[i], min(y, VY + math.sqrt(RV**2 - xs[i]**2) - 1.1), zs[i]])
                    size = 0.9 + 0.5 * rng.random()
                    clear = np.min(np.linalg.norm(lens_path - p, axis=1)) > 0.75 and all(np.linalg.norm(p - q) > 1.0 for q in placed)
                    if clear:
                        break
                    xs[i] = rng.uniform(-2.45, 2.45); zs[i] = -(b + rng.random()) * BAY
                placed.append(p)
            d = np.linalg.norm((p - hero) * [0.4, 0.4, 1.0])
            when = h["cue"] + h["wave_delay"] + h["wave_seconds"] * (d / (bays * BAY)) ** h["wave_curve"] + rng.uniform(-0.09, 0.09)
            hero_one = b == 0 and i == 0
            table[b + 1, i] = (*p, -1000.0 if hero_one else when)
            rod = VY + math.sqrt(RV**2 - p[0]**2) - (p[1] + ROD0 * size)
            rows.append((*p, size, -1000.0 if hero_one else when, len(rows), rod, b))
    return table, np.array(rows, "f4")

# ------------------------------------------------------------------ shaders

DEFS = f"""
#define BAY {BAY}
#define CX {CX}
#define AX {AX}
#define VY {VY}
#define RA {RA}
#define RV {RV}
#define PER {PER}
#define ROD0 {ROD0}
"""

COMMON = DEFS + kit.NOISE + """
uniform sampler2D lampTex;
uniform float t, heroK, cue, waveDelay, waveSeconds, waveCurve, hallLen, heroZ, lampPower;
uniform int rows;
uniform vec3 MOON, lampCol, moonCol; uniform float ambient, fogGlow;

// how bright a lamp is, from when it catches: a quick swell, a flare, then steady with a faint flicker
float lampK(float w){
 if(w<-500.) return heroK*(1.+.03*sin(t*9.)+.02*sin(t*17.3));
 float a=t-w; if(a<=0.) return 0.;
 return smoothstep(0.,.22,a)*(1.+.7*exp(-a*2.6))*(1.+.03*sin(t*11.+w*37.)+.02*sin(t*23.+w*91.));
}
// how much of the hall near this depth is alight (0 dark, 1 lit)
float litAt(float z){
 float w=cue+waveDelay+waveSeconds*pow(abs(z-heroZ)/hallLen,waveCurve);
 return smoothstep(0.,.9,t-w);
}
float archOpen(float y,float z,float soft){
 float dz=abs(mod(-z,BAY)-BAY*.5);
 float between=smoothstep(BAY*.5-.34,BAY*.5-.34-soft,dz);
 float under=smoothstep(soft,-soft,length(vec2(dz,max(y-4.6,0.)))-RA);
 return y<4.6?between:under;
}
float windowShape(float y,float dz){return y<5.2?max(abs(dz)-.85,2.-y):length(vec2(dz,y-5.2))-.85;}
float windowLight(float y,float z,float soft){
 float dz=mod(-z,BAY)-BAY*.5;
 float m=smoothstep(soft,-soft,windowShape(y,dz));
 float bars=min(abs(dz),abs(fract(y/.8+.5)-.5)*.8);
 return m*smoothstep(.03-soft*.5,.03+soft,bars);
}
// moonlight through the windows of the -x wall and between the columns
float moon(vec3 p){
 float s2=(p.x+AX)/MOON.x; if(s2<=0.) return 0.;
 vec3 q=p-MOON*s2;
 float m=windowLight(q.y,q.z,.015+.011*s2);
 if(p.x>-CX+.4){vec3 a=p-MOON*((p.x+CX)/MOON.x); m*=archOpen(a.y,a.z,.03+.006*s2);}
 if(p.x>CX+.4){vec3 a=p-MOON*((p.x-CX)/MOON.x); m*=archOpen(a.y,a.z,.05);}
 return m;
}
"""

ARCH_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror;
out vec3 wp, wn, lp; out vec2 uv; flat out float fmat; flat out vec4 lampA; flat out vec2 lampB;
void main(){wp=pos;wn=nrm;uv=st;fmat=mat;lp=vec3(0);lampA=vec4(0);lampB=vec2(0);
 gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);}
"""

LAMP_VERT = "#version 330\n" + DEFS + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
in vec4 ia;   // where it hangs, size
in vec4 ib;   // when it catches, number, rod length, bay
uniform mat4 vp; uniform float mirror, t;
out vec3 wp, wn, lp; out vec2 uv; flat out float fmat; flat out vec4 lampA; flat out vec2 lampB;
void main(){
 vec3 q=pos;
 if(mat>9.5&&mat<10.5) q.y=ROD0+pos.y*ib.z/ia.w;
 else if(mat>10.5) q.y+=ROD0+ib.z/ia.w;
 lp=q;
 // each lamp sways a little from where its rod meets the vault
 vec3 top=vec3(0.,ROD0*ia.w+ib.z,0.);
 vec2 sw=vec2(.010*sin(t*.83+ib.y*1.7),.008*sin(t*.67+ib.y*2.9));
 vec3 r=q*ia.w-top;
 r=vec3(r.x-r.y*sw.x,r.y,r.z-r.y*sw.y);
 vec3 c=-top; c=vec3(c.x-c.y*sw.x,c.y,c.z-c.y*sw.y);
 wp=ia.xyz+top+r; wn=nrm; uv=st; fmat=mat;
 lampA=vec4(ia.xyz+top+c,ia.w); lampB=ib.xy;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

FRAG = "#version 330\n" + COMMON + """
in vec3 wp, wn, lp; in vec2 uv; flat in float fmat; flat in vec4 lampA; flat in vec2 lampB;
uniform vec3 eye; uniform float mirror, fogDensity; uniform sampler2D reflTex; uniform vec2 res;
out vec4 color;

float throughArches(vec3 p,vec3 L){   // light crossing a column line passes only between columns and under arches
 float s=1.;
 for(int sx=-1;sx<=1;sx+=2){
  float cx=float(sx)*CX; float a=p.x-cx,b=L.x-cx;
  if(a*b<0.&&abs(a)>.42){vec3 q=mix(p,L,a/(a-b)); s*=archOpen(q.y,q.z,.09);}
 }
 return s;
}
vec3 around(vec3 r,vec3 p){   // what a polished thing mirrors: cool windows to the sides, the lit hall when alight
 float side=smoothstep(.3,.95,abs(r.x))*(.4+.6*smoothstep(-.2,.5,r.y));
 float bars=.55+.45*cos(r.z/max(abs(r.x),.25)*3.1+p.z*1.26);
 vec3 c=moonCol*.10*side*bars*(r.x<0.?1.6:.5);
 c+=lampCol*litAt(p.z)*(.07+.16*smoothstep(-.3,.7,r.y)+.5*pow(noise3(r*4.+p*.15),4.));
 return c;
}
// light on a point: the lamps of this bay and its neighbours, moonlight, and the glow that fills a lit hall
vec3 light(vec3 p,vec3 n,vec3 v,vec3 alb,float rough,float metal,float ao,float skip){
 vec3 dif=vec3(0.),spc=vec3(0.);
 vec3 f0=mix(vec3(.04),alb,metal);
 float pw=clamp(2./(rough*rough*rough*rough+1e-3)-2.,2.,1800.);
 float nrm=(pw+8.)/25.13;
 int r0=int(floor(-p.z/BAY))+1;
 for(int dr=-1;dr<=1;dr++){
  int row=r0+dr; if(row<0||row>=rows) continue;
  for(int i=0;i<PER;i++){
   vec4 L=texelFetch(lampTex,ivec2(i,row),0);
   float k=lampK(L.w); if(k<.002) continue;
   float own=(abs(float(row*8+i)-skip)<.5)?.05:1.;
   vec3 d=L.xyz-p; float d2=dot(d,d); vec3 l=d*inversesqrt(d2);
   float ndl=dot(n,l); if(ndl<=0.) continue;
   float e=k*own*lampPower/(d2+.06)*throughArches(p,L.xyz);
   dif+=lampCol*e*ndl;
   vec3 hv=normalize(l+v);
   spc+=lampCol*e*ndl*nrm*pow(max(dot(n,hv),0.),pw);
  }
 }
 float ml=max(dot(n,-MOON),0.)*moon(p);
 dif+=moonCol*ml;
 spc+=moonCol*ml*nrm*pow(max(dot(n,normalize(v-MOON)),0.),pw);
 float lit=(litAt(p.z)+litAt(p.z-BAY*1.5)+litAt(p.z+BAY*1.5))/3.;
 vec3 amb=moonCol*.016*(.35+.65*abs(n.x))+lampCol*lit*ambient*(.75+.25*n.y);
 vec3 c=alb*(1.-metal)*(dif+amb*ao)+f0*spc;
 c+=f0*around(reflect(-v,n),p)*ao*mix(1.,.35,rough)*(metal>.5?1.:.25);
 return c;
}
float heightField(vec3 p){return noise3(p*34.)*.6+noise3(p*83.)*.4;}
vec3 rough3(vec3 p,vec3 n,float amt){
 float e=.004,h=heightField(p);
 vec3 g=(vec3(heightField(p+vec3(e,0,0)),heightField(p+vec3(0,e,0)),heightField(p+vec3(0,0,e)))-h)/e;
 g-=n*dot(g,n); return normalize(n-g*amt);
}
float star8(vec2 p,float r){
 float k=.3926991; float a=mod(atan(p.y,p.x),2.*k)-k; vec2 q=length(p)*vec2(cos(a),abs(sin(a)));
 vec2 A=vec2(r,0.),B=r*.46*vec2(cos(k),sin(k)); vec2 e=B-A,w=q-A;
 return (e.x*w.y-e.y*w.x)/length(e);
}
vec3 limestone(vec3 p){
 float f=fbm3(p*vec3(1.7,2.6,1.7)); float g=noise3(p*21.);
 vec3 a=mix(vec3(.50,.42,.33),vec3(.72,.64,.53),f);
 a=mix(a,vec3(.52,.42,.33),.35*smoothstep(.55,.75,fbm3(p*.7+9.)));
 return a*(.92+.16*g);
}
vec3 nightSky(vec2 q,float low,float high){
 vec3 c=mix(vec3(.060,.105,.27),vec3(.012,.024,.085),smoothstep(low,high,q.y));
 vec2 g=q*9.; vec2 cell=floor(g); vec2 f=fract(g)-.5-(vec2(hash2(cell),hash2(cell+5.3))-.5)*.7;
 c+=vec3(.7,.8,1.)*smoothstep(.93,1.,hash2(cell+1.7))*exp(-dot(f,f)*900.)*1.2;
 return c;
}
void main(){
 vec3 n=normalize(wn); vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 int m=int(fmat+.5);
 float far=smoothstep(55.,18.,dist);
 vec3 c;
 if(m==0){                                  // polished marble floor with brass inlay
  vec2 f=wp.xz;
  float runner=step(abs(f.x),1.25);
  vec2 tq=runner>.5?vec2(f.x+1.25,f.y)/1.25:(mat2(.7071,-.7071,.7071,.7071)*f)/.8839;
  float size=runner>.5?1.25:.8839;
  vec2 cell=floor(tq),fr=fract(tq);
  float edge=min(min(fr.x,1.-fr.x),min(fr.y,1.-fr.y))*size;
  float h=hash2(cell+runner*7.);
  float chk=mod(cell.x+cell.y,2.);
  float cloud=fbm2(f*.9+h*31.);
  float vein=smoothstep(.022,0.,abs(fbm2(f*1.6+h*13.)-.5))*.8+smoothstep(.01,0.,abs(fbm2(f*4.1-h*7.)-.47))*.4;
  vec3 alb=mix(vec3(.016,.026,.024),vec3(.058,.036,.026),chk)*(.6+.8*cloud);
  alb=mix(alb,vec3(.30,.27,.22),vein*.55*far);
  vec3 honey=mix(vec3(.20,.125,.062),vec3(.34,.24,.13),cloud)*(1.+.5*vein);
  alb=mix(alb,honey,runner);
  float rough=.05+.10*h*cloud;
  float brass=smoothstep(.0085,.0045,edge)*(1.-runner);
  brass=max(brass,smoothstep(.012,.006,abs(abs(f.x)-1.25)));
  brass=max(brass,smoothstep(.008,.004,abs(abs(f.x)-1.08)));
  vec2 md=vec2(f.x,mod(-f.y,BAY)-BAY*.5);       // a brass star set in each bay
  float sd=star8(md,.86), rr=length(md);
  brass=max(brass,smoothstep(.016,.008,abs(sd)));
  brass=max(brass,smoothstep(.012,.006,abs(rr-1.0)));
  brass=max(brass,smoothstep(.012,.006,abs(rr-.30)));
  alb=mix(alb,honey*.55,step(0.,sd)*step(.30,rr)*runner*.6);
  brass*=mix(.35,1.,far);
  vec3 bcol=vec3(.95,.66,.32);
  alb=mix(alb,bcol,brass); rough=mix(rough,.30,brass);
  vec2 tilt=(vec2(noise2(f*2.7),noise2(f*2.7+9.1))-.5)*.005+(vec2(h,hash2(cell+3.3))-.5)*.003;
  vec3 nn=normalize(vec3(tilt.x,1.,tilt.y));
  float ao=1.;
  for(int sx=-1;sx<=1;sx+=2){vec2 a=f-vec2(float(sx)*CX,-floor(-f.y/BAY+.5)*BAY);ao*=mix(.45,1.,smoothstep(.45,1.3,length(a)));}
  ao*=mix(.6,1.,smoothstep(0.,.9,AX-abs(f.x)));
  vec3 d=light(wp,nn,v,alb,max(rough,.25),brass,ao,-1.);
  float fres=mix(.045,.75,brass); fres=fres+(1.-fres)*pow(1.-max(dot(nn,v),0.),5.);
  vec2 suv=gl_FragCoord.xy/res+tilt*vec2(.9,1.6)*mix(1.,.25,smoothstep(4.,30.,dist));
  vec3 R=textureLod(reflTex,suv,rough*6.+.15).rgb;
  c=d*(1.-fres*.6)+R*fres*mix(vec3(1.),bcol,brass)*ao;
 }else if(m==1||m==2||m==3){                // stone: coursed wall, fluted shaft, mouldings
  vec3 alb=limestone(wp); float ao=1.;
  if(m==1){
   float row=floor(wp.y/.46); float along=(abs(n.x)>.5?wp.z:wp.x)+mod(row,2.)*.6;
   vec2 jf=vec2(fract(wp.y/.46)*.46,fract(along/1.2)*1.2);
   float joint=min(min(jf.x,.46-jf.x),min(jf.y,1.2-jf.y));
   float groove=1.-smoothstep(.002,.007,joint);
   float bh=hash2(vec2(row,floor(along/1.2)));
   alb*=(.86+.24*bh)*(1.-.32*groove*far); alb=mix(alb,alb*vec3(1.04,.98,.9),bh);
   ao*=1.-.25*groove;
  }
  if(m==2){
   vec2 q=wp.xz-vec2(sign(wp.x)*CX,-floor(-wp.z/BAY+.5)*BAY);
   float ang=atan(q.y,q.x); float f=cos(ang*20.);
   float g=smoothstep(.8,-.5,f);
   vec3 tg=normalize(vec3(-q.y,0.,q.x));
   n=normalize(n+tg*sin(ang*20.)*g*.62*mix(.3,1.,far));
   ao*=1.-.38*g;
   float drum=fract(wp.y/1.16)*1.16; alb*=1.-.4*(1.-smoothstep(.003,.009,min(drum,1.16-drum)))*far;
   ao*=mix(.55,1.,smoothstep(.56,1.1,wp.y))*mix(.6,1.,smoothstep(4.05,3.6,wp.y));
  }
  if(m==3) ao*=mix(.7,1.,smoothstep(0.,.25,wp.y))*(.85+.15*n.y);
  n=rough3(wp,n,.0045*far);
  ao*=mix(.55,1.,smoothstep(0.,.5,wp.y));
  c=light(wp,n,v,alb,.62,0.,ao,-1.);
 }else if(m==4){                            // gold leaf
  float leaf=hash2(floor(vec2(wp.z*11.,(wp.x+wp.y)*11.)));
  vec3 alb=vec3(1.,.74,.34)*(.82+.25*leaf);
  n=rough3(wp,n,.006*far);
  c=light(wp,n,v,alb,.34+.1*leaf,1.,1.,-1.)+alb*light(wp,n,v,vec3(.5),.9,0.,1.,-1.)*.5;
 }else if(m==5){                            // the vault: deep blue paint sown with gold stars
  float s=atan(wp.y-VY,wp.x)*RV;
  vec2 g=vec2(s,wp.z)/.66; vec2 cell=floor(g); vec2 fr=fract(g)-.5; float h=hash2(cell);
  vec2 off=(vec2(hash2(cell+3.1),hash2(cell+7.7))-.5)*.46;
  float ca=cos(h*6.283),sa=sin(h*6.283);
  float sd=star8(mat2(ca,-sa,sa,ca)*(fr-off)*.66,.07+.075*hash2(cell+11.));
  float gold=h<.74?smoothstep(-.004,.004,sd):0.;
  float zb=abs(mod(-wp.z+BAY*.5,BAY)-BAY*.5);
  gold=max(gold,smoothstep(.014,.006,abs(zb-.36))+smoothstep(.02,.01,abs(zb-.46)));
  float foot=min(s,3.14159*RV-s);
  gold=max(gold,smoothstep(.014,.006,abs(foot-.22))+smoothstep(.03,.015,abs(foot-.36)));
  gold=min(gold,1.)*mix(.5,1.,far);
  float brush=fbm2(g*vec2(1.2,5.));
  vec3 blue=mix(vec3(.030,.070,.27),vec3(.060,.130,.44),brush);
  float leaf=hash2(floor(vec2(s,wp.z)*13.));
  vec3 galb=vec3(1.,.76,.36)*(.8+.3*leaf);
  vec3 paint=light(wp,n,v,blue,.7,0.,1.,-1.);
  vec3 gl=light(wp,n,v,galb,.36,1.,1.,-1.)+galb*light(wp,n,v,vec3(.5),.9,0.,1.,-1.)*.55;
  c=mix(paint,gl,gold);
 }else if(m==6||m==7){                      // walls with windows on the night
  float dz,y=wp.y,sd,bars; vec3 sky; float lead;
  if(m==6){
   dz=mod(-wp.z,BAY)-BAY*.5; sd=windowShape(y,dz);
   bars=min(abs(dz),abs(fract(y/.8+.5)-.5)*.8);
   sky=nightSky(vec2(wp.z*.4,y),2.,6.)*(wp.x<0.?2.6:1.0);
   vec2 dq=vec2(dz+y,dz-y)/.21; lead=min(abs(fract(dq.x)-.5),abs(fract(dq.y)-.5))*.21;
  }else{
   dz=wp.x; sd=y<7.?max(abs(dz)-2.1,1.3-y):length(vec2(dz,y-7.))-2.1;
   float ra=atan(y-7.,dz), rl=length(vec2(dz,y-7.));
   bars=y<7.?min(abs(abs(dz)-.7),abs(fract(y/1.14+.5)-.5)*1.14)
            :min(min(abs(fract(ra/.3927+.5)-.5)*.3927*rl,abs(rl-1.05)),abs(rl-.42));
   bars=min(bars,abs(y-7.));
   sky=nightSky(vec2(dz*.4,y),1.,9.5)*2.3+vec3(.10,.045,.07)*smoothstep(4.5,1.3,y);
   vec2 dq=vec2(dz+y,dz-y)/.3; lead=min(abs(fract(dq.x)-.5),abs(fract(dq.y)-.5))*.3;
  }
  if(sd<0.){
   float glass=smoothstep(.028,.05,bars)*(.25+.75*smoothstep(.003,.011,lead)+.75*(1.-far))*smoothstep(0.,-.05,sd);
   c=sky*min(glass,1.)+lampCol*litAt(wp.z)*.012;
  }else{
   float row=floor(y/.46); float along=dz+mod(row,2.)*.6;
   vec2 jf=vec2(fract(y/.46)*.46,fract(along/1.2)*1.2);
   float groove=1.-smoothstep(.002,.007,min(min(jf.x,.46-jf.x),min(jf.y,1.2-jf.y)));
   vec3 alb=limestone(wp)*(.86+.24*hash2(vec2(row,floor(along/1.2))))*(1.-.32*groove*far);
   float ao=mix(.5,1.,smoothstep(0.,.16,sd))*mix(.55,1.,smoothstep(0.,.5,y));
   c=light(wp,rough3(wp,n,.0045*far),v,alb,.62,0.,ao,-1.);
  }
 }else if(m==9){                            // the lamp's glass: ribbed amber, lit from inside
  float k=lampK(lampB.x); vec3 C=lampA.xyz; float s=lampA.w;
  vec3 d=-v; float facing=max(dot(n,v),0.);
  vec3 bent=normalize(mix(d,refract(d,n,.72),.6));
  float dm=1e3;
  vec3 lick=vec3(.006*sin(t*7.3+lampB.y),0.,.006*sin(t*5.9+lampB.y*1.7));
  for(int i=0;i<4;i++){float fy=float(i)/3.; vec3 fp=C+(vec3(0.,mix(-.04,.05,fy),0.)+lick*fy)*s-wp; dm=min(dm,length(cross(fp,bent)));}
  dm/=s;
  float core=exp(-dm*dm/.00035), mid=exp(-dm*dm/.0022), wide=exp(-dm*dm/.02);
  float seeds=noise3(lp*95.); float bubble=smoothstep(.80,.9,noise3(lp*170.));
  float rib=.5+.5*cos(14.*atan(lp.z,lp.x)+lp.y*7.);
  vec3 deep=vec3(1.,.34,.05), amber=vec3(1.,.54,.15), gold=vec3(1.,.78,.40);
  vec3 em=deep*.15*(.35+.65*rib)+amber*wide*.70*(.55+.45*rib)+gold*mid*1.25+vec3(1.,.86,.6)*core*8.;
  em*=(.78+.44*seeds); em+=gold*bubble*.22*wide;
  em*=mix(.4,1.,pow(max(facing,1e-4),.6));
  em*=k;
  float fr=.045+.955*pow(1.-facing,5.);
  vec3 r=reflect(d,n);
  vec3 shine=light(wp,n,v,vec3(1.),.16,1.,1.,lampB.y)*.5;
  c=vec3(.010,.006,.004)+em+around(r,wp)*fr*2.2+shine*(.3+.7*fr);
 }else{                                     // brass: cap, cage, rod
  float brushed=noise3(lp*vec3(240.,30.,240.));
  vec3 alb=vec3(.96,.63,.30)*(.85+.2*brushed);
  float inner=lampK(lampB.x);
  c=light(wp,n,v,alb,.27+.1*brushed,1.,1.,lampB.y);
  if(m==8) c+=alb*vec3(1.,.5,.16)*inner*.20*smoothstep(.30,.0,abs(lp.y))*(.25+.75*max(-dot(n,normalize(lp+vec3(0,.02,0))),0.));
 }
 float lit=litAt(wp.z*.5+eye.z*.5);
 vec3 fog=mix(vec3(.010,.018,.040),lampCol*fogGlow,lit);
 c=mix(fog,c,exp(-dist*fogDensity));
 if(any(isnan(c))||any(isinf(c))) c=fog;    // a point where the light sums break (the tip of a turned shape) takes the air's colour
 color=vec4(c,dist);
}
"""

HALO_VERT = "#version 330\n" + COMMON + """
in vec4 ia; in vec4 ib;
uniform mat4 vp; uniform vec3 rt, up; uniform float mirror;
out vec2 q; out float k;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID];
 k=lampK(ib.x);
 vec3 p=ia.xyz+(rt*q.x+up*q.y)*1.5*ia.w;
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
HALO_FRAG = """#version 330
in vec2 q; in float k; out vec4 color; uniform vec3 lampCol; uniform float haloGain;
void main(){
 float r2=dot(q,q); float a=exp(-r2*26.)*.55+exp(-r2*5.5)*.10+.012*(1.-smoothstep(.2,1.,r2));
 a*=1.-smoothstep(.7,1.,r2);
 color=vec4(lampCol*a*k*haloGain,0.);
}
"""

MOTE_VERT = "#version 330\n" + COMMON + """
in vec4 seed;
uniform mat4 vp; uniform vec3 eye; uniform float focus, blurPx, pxScale, zNear, zFar;
out vec3 tone; out float soft;
void main(){
 float id=seed.w;
 vec3 vel=(vec3(hash1(id*1.3),hash1(id*2.7),hash1(id*4.1))-.5)*vec3(.09,.05,.09);
 vec3 p=seed.xyz+vel*t+vec3(sin(t*.31+id),cos(t*.23+id*1.7),sin(t*.27+id*.6))*.05;
 float span=zNear-zFar; p.z=zNear-mod(zNear-p.z,span);
 vec3 l=vec3(0.);
 int r0=int(floor(-p.z/BAY))+1;
 for(int dr=-1;dr<=1;dr++){int row=r0+dr; if(row<0||row>=rows) continue;
  for(int i=0;i<PER;i++){vec4 L=texelFetch(lampTex,ivec2(i,row),0); float k=lampK(L.w); if(k<.002) continue;
   vec3 d=L.xyz-p; l+=lampCol*k/(dot(d,d)+.25);}}
 l=l*1.4+moonCol*moon(p)*2.6;
 float dist=length(p-eye);
 float coc=abs(dist-focus)/max(dist,.05)*blurPx;
 float size=max(.0045*hash1(id*9.1+3.)+.0025,.0)/dist*pxScale;
 float px=max(size,1.3)+coc*2.;
 tone=l*(size*size)/(px*px)*(.5+hash1(id*5.5));
 soft=coc/px;
 gl_Position=vp*vec4(p,1.); gl_PointSize=px;
}
"""
MOTE_FRAG = """#version 330
in vec3 tone; in float soft; out vec4 color;
void main(){vec2 q=gl_PointCoord*2.-1.; float r=length(q);
 float a=mix(exp(-r*r*3.),smoothstep(1.,.82,r)*.75,clamp(soft*1.5,0.,1.));
 color=vec4(tone*a,0.);}
"""

AIR_FRAG = "#version 330\n" + COMMON + """
// Moonlight seen in the air: a march from the lens to whatever the picture shows.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec3 eye, fw, rt, up; uniform float tanfov, aspect, shaftGain, seedf;
void main(){
 vec2 q=uv*2.-1.;
 vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 float far=min(texture(src,uv).a,46.);
 float jit=hash2(gl_FragCoord.xy+seedf*13.7);
 float acc=0.; const int N=22;
 for(int i=0;i<N;i++){
  float s=(float(i)+jit)/float(N); float d=far*s*s; vec3 p=eye+ray*d;
  acc+=moon(p)*(far*2.*s/float(N))*(1.-.7*litAt(p.z))*exp(-d*.03);
 }
 float fwd=pow(max(dot(ray,MOON),0.)*.5+.5,3.);
 o=vec4(moonCol*acc*shaftGain*(.4+1.6*fwd),0.);
}
"""

# ------------------------------------------------------------------ the scene

class Hall:
    mirrored = True

    def __init__(self, stage, cfg):
        self.cfg = cfg; h = cfg["hall"]; C = stage.ctx
        self.track = kit.Track(cfg["camera"])
        bays = h["bays"]
        walls, floor = building(bays)
        self.p_arch = C.program(vertex_shader=ARCH_VERT, fragment_shader=FRAG)
        self.p_lamp = C.program(vertex_shader=LAMP_VERT, fragment_shader=FRAG)
        self.walls = stage.mesh(self.p_arch, walls)
        self.floor = stage.mesh(self.p_arch, floor)
        table, lamps = hang_lamps(cfg, self.track, bays)
        self.lamp_tex = C.texture((8, bays + 1), 4, table.tobytes(), dtype="f4")
        self.lamp_tex.filter = (gl.NEAREST, gl.NEAREST)
        inst = np.concatenate([lamps[:, 0:4], lamps[:, 4:5], (lamps[:, 7:8] + 1) * 8 + (lamps[:, 5:6] % PER), lamps[:, 6:7], lamps[:, 7:8]], axis=1)
        hero = lamps[:, 4] < -500
        near = (~hero) & (lamps[:, 7] <= h["near_bays"])
        far = (~hero) & ~near
        fmt = ("4f 4f", "ia", "ib")
        self.lamps = [
            (stage.mesh(self.p_lamp, lamp(around=168, rings=40), (inst[hero], *fmt)), int(hero.sum())),
            (stage.mesh(self.p_lamp, lamp(around=84, rings=22), (inst[near], *fmt)), int(near.sum())),
            (stage.mesh(self.p_lamp, lamp(around=28, rings=10, straps=False), (inst[far], *fmt)), int(far.sum())),
        ]
        self.count = len(lamps)
        self.p_halo = C.program(vertex_shader=HALO_VERT, fragment_shader=HALO_FRAG)
        self.halos = C.vertex_array(self.p_halo, [(C.buffer(inst.astype("f4").tobytes()), "4f 4f/i", "ia", "ib")])
        rng = np.random.default_rng(h["seed"] + 5)
        n = h["motes"]
        seeds = np.stack([rng.uniform(-3.0, 3.0, n), rng.uniform(0.15, 7.2, n), rng.uniform(-42, 3, n), rng.uniform(0, 1000, n)], axis=1)
        self.p_mote = C.program(vertex_shader=MOTE_VERT, fragment_shader=MOTE_FRAG)
        self.motes = C.vertex_array(self.p_mote, [(C.buffer(seeds.astype("f4").tobytes()), "4f", "seed")])
        self.n_motes = n
        self.p_air = stage.screen(AIR_FRAG)
        tris = (len(walls[1]) + len(floor[1])) // 1
        print(f"hall: {bays + 1} bays, {tris:,} triangles of stone, {self.count} lamps", flush=True)

    def values(self, t):
        h = self.cfg["hall"]; cue = h["cue"]
        hero = h["hero"]
        k = hero["ember"] + (hero["full"] - hero["ember"]) * kit.smooth(cue - hero["swell"], cue, t)
        k *= 1.0 + 0.5 * math.exp(-max(t - cue, 0) * 2.2) * kit.smooth(cue - 0.25, cue, t)
        return {"t": t, "heroK": float(k), "cue": cue, "waveDelay": h["wave_delay"], "waveSeconds": h["wave_seconds"],
                "waveCurve": h["wave_curve"], "hallLen": h["bays"] * BAY, "heroZ": hero["at"][2], "rows": h["bays"] + 1,
                "MOON": tuple(kit.unit(h["moon_travels"])), "lampCol": tuple(h["lamp_colour"]), "moonCol": tuple(h["moon_colour"]),
                "lampPower": h["lamp_power"], "fogDensity": h["fog"], "ambient": h["fill"], "fogGlow": h["fog_glow"], "lampTex": 0, "reflTex": 1}

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens, mirror)
        self.lamp_tex.use(0); stage.mirror_tex.use(1)
        res = (stage.W, stage.H)
        for prog in (self.p_arch, self.p_lamp):
            kit.put(prog, res=res, **v, **lv)
        self.walls.render()
        if mirror > 0:
            self.floor.render()
        for vao, count in self.lamps:
            if count:
                vao.render(instances=count)
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False      # light adds on top and hides nothing behind it
        kit.put(self.p_halo, haloGain=self.cfg["hall"]["halo"], **v, **lv)
        self.halos.render(gl.TRIANGLES, vertices=6, instances=self.count)
        if mirror > 0:
            C.enable(gl.PROGRAM_POINT_SIZE)
            kit.put(self.p_mote, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5,
                    pxScale=stage.H / (2 * lens.tan), zNear=3.0, zFar=-42.0, **v, **lv)
            self.motes.render(gl.POINTS, vertices=self.n_motes)
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        stage.hdr.use(0); self.lamp_tex.use(1)
        v = self.values(t); v["lampTex"] = 1
        stage.run(self.p_air, stage.scratch_fbo, src=0, shaftGain=self.cfg["hall"]["shafts"], seedf=float(int(t * 6000) % 89), **v, **kit.lens_values(lens))
        stage.add_scratch()

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    kit.render("hall", Hall)

"""Out of Heaven, Favor From God. A garden fed by a single thread of light."""
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np

import kit
import lettering

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
from p3d import brand

STONE, GOLD, WATER, SOIL, WALL, LEAF, PETAL, POLLEN, CYPRESS, CHANNEL = range(10)
STRIDE = 16

GLASS_COLOURS = ("#FFAF4C", "#304D9B", "#A768FF")
PHRASES = {
    "gratitude": ("Thank you.", "It's all thanks to you.", "You've worked hard."),
    "compliment": ("You're amazing.", "You're doing great!"),
    "encouragement": ("I'll pray (or root) for you.", "Everything will go well."),
}


def linear(hex_colour):
    return tuple((int(hex_colour[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


def tagged(mesh, basin):
    v, triangles = mesh
    v = v.copy()
    v[:, 8] += (basin + 1) * STRIDE
    return v, triangles


def basin_form(around):
    """Hollow fluted stone, two beaten-gold bands and a deep cupped foot."""
    rib = lambda a, y, r: r * (1 + .031 * np.cos(18 * a) * kit.smooth(-.68, -.23, y)
                               * (1 - kit.smooth(-.16, -.065, y)))
    shell = kit.lathe([
        kit.curve([(.34, -.88), (.44, -.85), (.45, -.80), (.33, -.75), (.29, -.65)], 10),
        kit.curve([(.29, -.65), (.37, -.48), (.62, -.42), (.82, -.28), (.99, -.11)], 13),
        kit.curve([(.99, -.11), (1.025, -.083), (1.025, .005), (.995, .054), (.942, .065)], 9),
        kit.curve([(.942, .065), (.890, .032), (.864, -.066), (.78, -.22), (.58, -.365),
                   (.31, -.402), (.002, -.402)], 17),
    ], around=around, mat=STONE, bump=rib)
    gilding = kit.lathe([
        [(1.021, -.084), (1.027, -.070), (1.029, -.052), (1.026, -.043)],
        [(.981, .062), (.966, .070), (.944, .069), (.932, .066)],
        [(.446, -.839), (.452, -.827), (.447, -.815)],
    ], around=around, mat=GOLD)
    disk = kit.lathe([[(.001, 0), (.45, 0), (.891, 0)]], around=around, mat=WATER, outward=False)
    return kit.join([shell, gilding]), disk


def petal_mesh():
    """Two whorls of spoon-shaped petals with ridges, a calyx and a pollen crown."""
    parts = []
    for count, extent, width, lift, offset in ((8, 1, .22, .24, 0), (6, .61, .17, .38, .19)):
        for i in range(count):
            a = i * math.tau / count + offset
            r, x = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 5), indexing="ij")
            spread = width * np.sin(np.pi * r) ** .75
            forward = (.055 + r * extent) * (1 - .11 * x * x)
            sideways = x * spread
            ly = lift * r ** 1.5 + .10 * x * x * np.sin(np.pi * r) - .07 * r
            p = np.stack([np.cos(a) * forward - np.sin(a) * sideways, ly,
                          np.sin(a) * forward + np.cos(a) * sideways], axis=-1)
            V, T = kit.sheet(p, PETAL, uv=np.stack([r, x], axis=-1), facing=(0, 2, 0))
            # A petal closes to a point at its root and its tip, so those two rows have no normal of their own
            # (a broken pixel, and one frame of a blown-out flower, on Linux): they take the next row's.
            G = np.ascontiguousarray(V).reshape(8, 5, -1)
            G[0, :, 3:6], G[-1, :, 3:6] = G[1, :, 3:6], G[-2, :, 3:6]
            parts.append((G.reshape(-1, G.shape[-1]), T))
    parts.append(kit.lathe([kit.curve([(.06, -.035), (.17, .017), (.15, .07), (.001, .107)], 8)],
                           around=16, mat=POLLEN))
    for i in range(12):
        a = i * math.tau / 12
        x, z = .095 * math.cos(a), .095 * math.sin(a)
        parts.append(kit.tube([(x * .6, .035, z * .6), (x, .125, z)], .016, sides=5, mat=POLLEN))
    parts.append(kit.tube([(0, -.42, -.16), (0, -.21, -.09), (0, 0, 0)], .028, sides=6, mat=LEAF))
    return kit.join(parts)


def earth_height(z, tiers, edges):
    return float(np.select([z > edges[0], z > edges[1]], np.asarray(tiers[:2]) - 1.38,
                           default=tiers[2] - 1.28))


def garden_mesh(cfg, rng):
    tiers, edges = cfg["levels"], cfg["boundaries"]
    garden = []
    x = np.linspace(-32, 32, 67)
    bands = [(-56, edges[1] - .03), (edges[1], edges[0] - .03), (edges[0], 25)]
    for j, (lo, hi) in enumerate(bands):
        base = tiers[2 - j] - (1.28 if j == 0 else 1.38)
        zz = np.linspace(lo, hi, max(7, round((hi - lo) * 1.3)))
        px, pz = np.meshgrid(x, zz, indexing="ij")
        edge_curve = .34 * np.cos(px * .28) + .15 * np.sin(px * .7)
        relief = .06 * np.sin(px * 2.6 + pz * .9) * np.cos(pz * 1.5)
        relief += .68 * kit.smooth(8, 18, abs(px)) * (1 + np.cos(px * .65 + pz * .9))
        py = base + relief
        garden.append(kit.sheet(np.stack([px, py, pz + edge_curve], -1), SOIL, facing=(0, 20, 0)))
        if j:
            zz = lo + .34 * np.cos(x * .28) + .15 * np.sin(x * .7)
            low = tiers[3 - j] - 1.45
            p = np.stack([np.stack([x, np.full_like(x, h), zz], -1) for h in (low, base + .06)], axis=1)
            garden.append(kit.sheet(p, WALL, facing=(0, base, -50)))
            for xx, z in zip(x, zz):
                garden.append(kit.box((xx, base + .018, z), (1.0, .18, .37), STONE))
    # Dark orchard silhouettes, with the middle garden kept open for the view from above.
    tree = kit.lathe([kit.curve([(.11, -.1), (.13, .34), (.33, .74), (.59, 1.38),
                               (.48, 2.1), (.37, 2.75), (.18, 3.33), (.015, 4.05)], 21)],
                     around=13, mat=CYPRESS,
                     bump=lambda a, y, r: r * (1 + .17 * np.sin(5 * a + y * 2.7) + .08 * np.sin(9 * a - y)))
    trees = []
    for side in (-1, 1):
        for i in range(43):
            z = rng.uniform(-43, 13)
            xx = side * rng.uniform(8.8, 27)
            sc = rng.uniform(.48, 1.37)
            trees.append(kit.move(tree, (xx, earth_height(z, tiers, edges), z), rng.uniform(0, 360), sc))
    for i in range(180):
        xx, z = rng.uniform(-13.4, 13.4), rng.uniform(-22, 13)
        if abs(xx) < 8 and -19 < z < -9:
            continue
        y = earth_height(z, tiers, edges) + .02
        a = rng.uniform(0, math.tau)
        tip = rng.uniform(.16, .52)
        side = np.array([math.cos(a), 0, math.sin(a)])
        root = np.array([xx, y, z])
        for f in (-1, 0, 1):
            p = [root, root + side * (.051 * f + .032) + [0, tip * .42, 0],
                 root + side * (.16 * f + .07) + [0, tip, 0]]
            garden.append(kit.sheet(np.stack([p, np.asarray(p) + np.outer([.052, .035, .001], side[::-1])], 1),
                                    LEAF, facing=(xx, y + 3, z + 1)))
    # Broken slate, low borders and little rock gardens introduce near-field relief.
    rock = kit.lathe([kit.curve([(.08, 0), (.68, .05), (.92, .31), (.76, .64),
                               (.44, .83), (.12, .93)], 12)], around=9, mat=STONE,
                     bump=lambda a, y, r: r * (1 + .24 * np.sin(a * 3 + y * 5)))
    for i in range(140):
        z = rng.uniform(-31, 17)
        side = 1 if i % 2 else -1
        xx = side * rng.uniform(5.0, 20)
        if -19 < z < -10 and abs(xx) < 9:
            continue
        y = earth_height(z, tiers, edges)
        sc = rng.uniform(.2, .62) * (1.7 if abs(xx) > 10 else 1.0)
        garden.append(kit.move(rock, (xx, y - .06, z), rng.uniform(0, 360), sc))
    # Each path is laid stone by stone, gently curving away from the water.
    for side in (-1, 1):
        for i, z in enumerate(np.linspace(-23, 14, 47)):
            xx = side * (7.3 + .45 * np.cos(z * .25) + .4 * np.sin(z * .48))
            if -19 < z < -10:
                xx += side * 1.4
            y = earth_height(z, tiers, edges) + .047
            for j in range(2):
                slab = kit.box((0, 0, 0), (.56 + rng.uniform(-.10, .13), .11, .68), CHANNEL)
                garden.append(kit.move(slab, (xx + .62 * j, y, z + .19 * j), rng.uniform(-10, 10)))
    return kit.join(garden), kit.join(trees)


def even_loop(points, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    u = np.linspace(0, d[-1], n, endpoint=False)
    return np.column_stack([np.interp(u, d, col) for col in points.T])


def place_basins(cfg):
    sh = cfg["shapes"]
    p = list(cfg["cascade"])
    heart = brand.heart_shape(220)
    loop = even_loop(heart * sh["heart_scale"], sh["heart_bowls"])
    groups = []
    for j, x in enumerate(sh["heart_centres"]):
        groups.append(list(range(len(p), len(p) + len(loop))))
        for i, (dx, dy) in enumerate(loop):
            p.append([x + dx, sh["centre"][1], sh["centre"][2] - dy, .39 + .06 * (i % 3),
                      sh["heart_at"][j] + (.74 + .12 * j) * i, 2 if j else 0])
    # Feed both outline loops from their uphill ends.
    edges = [(i, i + 1) for i in range(len(cfg["cascade"]) - 1)]
    # Each heart starts at the tip. Its right/left arms approach from separate spillways.
    for group in groups:
        nearest = min(group, key=lambda i: (p[i][0] - p[5][0]) ** 2 + (p[i][2] - p[5][2]) ** 2)
        edges.append((5, nearest))
        edges.extend(zip(group, group[1:] + group[:1]))
    return np.array(p, dtype="f4"), edges


SKY = """
uniform float dawn, level, t;
vec3 sunDir(){return normalize(mix(vec3(-.49,.44,-.75),vec3(-.46,.22,-.86),dawn));}
vec3 atmosphere(vec3 r){
    float e=max(r.y,0.);
    vec3 horizon=mix(vec3(.037,.024,.081),vec3(.78,.50,.46),dawn);
    vec3 zenith=mix(vec3(.006,.012,.037),vec3(.27,.48,.69),dawn);
    vec3 c=mix(horizon,zenith,pow(e,.32));
    float band=sin(r.x*22.0+r.y*43.0+sin(r.z*9.0)*2.0);
    band+=.45*sin(r.x*51.0-r.y*75.0+r.z*12.0);
    c+=vec3(.44,.18,.26)*smoothstep(.43,1.3,band)*exp(-5.8*e)*(.025+.17*dawn);
    float sun=max(dot(r,sunDir()),0.);
    c+=mix(vec3(.14,.20,.37),vec3(.94,.53,.24),dawn)
        *(pow(sun,28.)*(.19+.62*dawn)+pow(sun,820.)*(.20+1.35*dawn));
    float stars=fract(sin(dot(floor(r.xy*470.+r.z*vec2(377.,193.)),vec2(91.79,73.17)))*17432.165);
    vec2 cell=fract(r.xy*470.+r.z*vec2(377.,193.))-.5;
    c+=vec3(.30,.43,.61)*(1.-dawn)*step(.9988,stars)
        *(1.-smoothstep(.04,.50,length(cell)))*smoothstep(.02,.20,e);
    return c;
}
"""

SKY_FRAG = "#version 330\n" + SKY + """
in vec2 uv; out vec4 o;
uniform vec3 fw,rt,up; uniform float tanfov,aspect,reflection;
void main(){
    vec2 q=uv*2.-1.;
    vec3 r=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    if(reflection>.5) r.y=-r.y;
    o=vec4(atmosphere(r),1e4);
}
"""

WORLD_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform vec3 eye;
uniform float reflecting, plane;
out vec3 p,N; out vec2 uv; out float depth;
flat out int material, basin;
void main(){
    int tag=int(mat+.5);
    material=tag%16; basin=tag/16-1;
    p=pos; N=nrm; uv=st;
    vec3 q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
    depth=max(gl_Position.w,0.);
}
"""

FLOWER_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
in vec3 root; in vec3 settings;
uniform mat4 vp;
uniform float t,reflecting,plane,morph;
out vec3 p,N; out vec2 uv; out float depth;
flat out int material, basin;
void main(){
    material=int(mat+.5); basin=int(settings.z+.5); uv=st;
    float u=smoothstep(0.,2.5,t-settings.y)*(1.-.91*morph);
    float a=settings.x+.055*sin(t*1.35+settings.x*7.);
    mat2 turn=mat2(cos(a),sin(a),-sin(a),cos(a));
    vec3 q=pos;
    if(material==6){
        q.xz*=mix(.30,1.,u);
        q.y+=.83*(1.-u)*length(pos.xz);
    }
    p=root+q;
    p.y-=.30*(1.-smoothstep(-1.2,.55,t-settings.y))+.32*morph;
    p.xz=root.xz+turn*q.xz;
    N=vec3((turn*nrm.xz).x,nrm.y,(turn*nrm.xz).y);
    N=dot(N,N)>1e-10?normalize(N):vec3(0.,1.,0.);
    if(material==6){ N+=vec3(pos.x*(1.-u),0.,pos.z*(1.-u)); N=dot(N,N)>1e-10?normalize(N):vec3(0.,1.,0.); }
    q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.); depth=max(gl_Position.w,0.);
}
"""

WORLD_FRAG = "#version 330\n" + SKY + kit.NOISE + """
in vec3 p,N; in vec2 uv; in float depth; flat in int material,basin;
out vec4 o;
uniform sampler2D mirrorTop,mirrorMid,mirrorLow;
uniform vec3 eye; uniform vec2 res;
uniform float reflecting,plane,morph;
uniform vec4 lamps[POOL_COUNT], pools[POOL_COUNT];
uniform vec3 flowerColours[3];

vec3 distant(vec3 c){
    float f=1.-exp(-depth*(.017+.011*dawn));
    vec3 air=atmosphere(normalize(p-eye));
    float groundMist=exp(-max(p.y+4.25,0.)*.75);
    air+=vec3(.16,.17,.28)*level*groundMist*.11;
    return mix(c,air,f*(.84+.12*dawn));
}
vec3 mirrored(int tier,vec2 q,float lod){
    vec3 c=tier==0?textureLod(mirrorTop,q,lod).rgb:(tier==1?textureLod(mirrorMid,q,lod).rgb:textureLod(mirrorLow,q,lod).rgb);
    return (any(isnan(c))||any(isinf(c)))?vec3(-1.):clamp(c,0.,64.);      // a broken texel spreads to a block in the soft levels: leave it out
}
void main(){
    if(reflecting>.5 && p.y < plane+.019) discard;
    vec3 n=dot(N,N)>1e-10?normalize(N):vec3(0.,1.,0.), view=normalize(eye-p);
    if(material==2){
        vec4 vessel=pools[basin];
        vec4 light=lamps[basin];
        vec2 d=(p.xz-vessel.xz)/vessel.w;
        float rr=length(d);
        float a=t-light.w;
        float c0=length(d-vec2(.07,-.15)), c1=length(d-vec2(-.49,.24));
        float rings=sin(29.*c0-6.1*t)*exp(-.9*c0)+.41*sin(44.*c1-7.8*t)*exp(-1.4*c1);
        float w=.006+ .025*light.r;
        vec2 rough=w*(normalize(d+vec2(.0101,.0097))*rings+vec2(sin(p.z*8.+t),sin(p.x*9.-t*1.5))*.38);
        vec3 waterN=normalize(vec3(rough.x,1.,rough.y));
        float fresnel=.23+.72*pow(clamp(1.-dot(waterN,view),0.,1.),4.);
        vec3 ray=reflect(-view,waterN);
        int tier=p.y>-.8?0:(p.y>-2.5?1:2);
        vec2 q=gl_FragCoord.xy/res + rough*.14;
        vec3 reflection=mirrored(tier,clamp(q,.002,.998),.30+1.45*rr);
        vec3 skyRay=atmosphere(ray);
        reflection=mix(reflection.r<0.?skyRay:reflection,skyRay,.27);
        vec3 tint=flowerColours[int(light.g+.5)];
        vec3 body=mix(vec3(.011,.022,.048),vec3(.16,.21,.25),dawn);
        float ripple=(.5+.5*rings/1.44)*light.r;
        float edge=smoothstep(.72,.89,rr);
        float ringAt=c0-max(a,0.)*.60, travelAt=d.y-(.83-fract(a*.24)*1.65);      // squared by hand: pow() of a negative number is not defined
        float pulse=exp(-30.*ringAt*ringAt)*(1.-smoothstep(1.5,3.5,a));
        float reflectionTravel=exp(-36.*travelAt*travelAt)*.23;
        float sheen=pow(max(dot(ray,sunDir()),0.),80.)*(.23+.55*dawn);
        vec3 poolLight=distant(body*(1.-.52*fresnel)+reflection*fresnel+
                        (tint*.67+vec3(.34,.22,.085))*(.12*ripple+.11*edge*light.r+
                        pulse*.52*light.r+reflectionTravel*light.r)+sheen*vec3(1.,.77,.55));
        o=vec4(clamp(mix(poolLight,vec3(.28,.222,.209),.57*morph),0.,24.),max(depth,.05));
        return;
    }
    vec3 warm=vec3(1.0,.59,.28);
    vec3 moon=normalize(vec3(-.32,.78,.54));
    vec3 sky=mix(vec3(.15,.166,.33)*(.48+.63*level),vec3(.61,.65,.77),dawn);
    float f=dot(n,moon)*.5+.5;
    float direct=max(dot(n,sunDir()),0.);
    vec3 key=sky*(.12+.67*f)+warm*direct*(.09+.49*dawn+.16*level);
    float far_light=exp(-.045*abs(p.x))*exp(-.030*abs(p.z+10.));
    vec3 local=far_light*vec3(.53,.19,.13)*pow(max(level,0.),1.35)*.42;
    if(basin>=0){
        vec3 hit=pools[basin].xyz+vec3(-.10,.26,.25)-p;
        vec3 tint=flowerColours[int(lamps[basin].g+.5)];
        local+=(tint*.76+warm*.54)*lamps[basin].r*(.19+.81*abs(dot(normalize(hit),n)))
               /(1.+.8*dot(hit,hit));
    }
    float g=noise3(p*7.), detail=noise3(p*34.);
    vec3 base=vec3(.17,.113,.183);
    float polish=0.;
    if(material==0){
        float veins=smoothstep(.60,.88,noise3(p*vec3(2.4,13.,2.4)+g*.7));
        float chisel=.8+.2*sin(uv.x*113.1+uv.y*11.+3.3*g);
        if(basin>=0) veins*=chisel;
        base=(vec3(.265,.175,.218)*(.68+.46*g)+vec3(.15,.11,.11)*veins)*(.83+detail*.24);
        float moss=smoothstep(.51,.78,noise3(p*5.+17.))*(1.-smoothstep(-.68,-.18,p.y-pools[max(basin,0)].y));
        base=mix(base,vec3(.070,.102,.059),moss*.65);
        polish=.19;
    }else if(material==1){
        float chased=smoothstep(.38,.58,sin(uv.x*226.)*.45+g*.66);
        base=mix(vec3(.36,.15,.054),vec3(.82,.47,.16),chased);
        float dormant=basin>=6 ? (.18+.82*smoothstep(-.4,1.4,t-lamps[basin].w)) : 1.;
        base*=dormant*(1.-.54*morph);
        polish=.83*dormant;
    }else if(material==3){
        base=mix(vec3(.043,.029,.061),vec3(.079,.107,.077),noise3(p*2.1))*(.68+.53*detail);
        float walk=smoothstep(.48,.58,abs(fract(p.x*.69+g*.075)-.5));
        base*=1.-walk*.3;
    }else if(material==4){
        vec2 block=vec2(p.x*.85+.5*floor(p.y*3.15),p.y*3.15)+.05*g;
        vec2 seam=abs(fract(block)-.5);
        float grout=smoothstep(.425,.493,max(seam.x,seam.y));
        base=mix(vec3(.14,.107,.16)*(.70+.46*g+.13*detail),vec3(.029,.024,.046),grout);
    }else if(material==5 || material==8){
        base=mix(vec3(.018,.052,.039),vec3(.081,.145,.060),g)*(.67+.42*detail);
        polish=.12;
    }else if(material==6){
        vec3 tint=flowerColours[int(lamps[basin].g+.5)];
        float rib=exp(-abs(uv.y)*14.)*.25+ .08*cos(uv.y*26.+uv.x*8.);
        float margin=smoothstep(.47,1.,abs(uv.y))*uv.x;
        base=mix(tint*1.35+vec3(.043,.036,.07),vec3(.48,.28,.35)+tint*.32,margin* .65+rib);
        key+=vec3(.42,.32,.52)*pow(max(1.-abs(dot(n,view)),0.),2.)+local*.36;
        polish=.15;
    }else if(material==7){
        base=vec3(.56,.31,.060); polish=.33;
    }else{
        base=vec3(.113,.083,.122)*(g*.43+.68);
        polish=.28;
    }
    vec3 halfV=normalize(sunDir()+view);
    float shiny=pow(max(dot(n,halfV),0.),mix(18.,70.,polish));
    float grazing=pow(max(1.-abs(dot(n,view)),0.),3.);
    vec3 col=base*(key+local)+shiny*warm*polish*(.16+.66*dawn+.65*level)
             +grazing*polish*(sky*.12+local*.30);
    if(basin>=6){
        float unlit=1.-smoothstep(-.4,1.7,t-lamps[basin].w);
        col*=mix(1.,.43,unlit*(1.-dawn));
    }
    col=distant(col);
    if(material==9 || basin>=0){
        float morningFog=morph*(.66+.17*noise3(p*.3));
        col=mix(col,vec3(.27,.211,.196),morningFog);
    }
    if(reflecting>.5 && (any(isnan(col))||any(isinf(col)))) discard;      // a broken pixel in a mirror picture spreads to a block in its soft levels
    o=vec4(clamp(col,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value
}
"""


def stream_mesh(pools, edges, cfg):
    channels, streams, sprays = [], [], []
    paths = []
    for i, (a, b) in enumerate(edges):
        start, finish = pools[a, :3].astype(float), pools[b, :3].astype(float)
        d = finish - start
        d[1] = 0
        forward = kit.unit(d)
        p0 = start + pools[a, 3] * .92 * forward + [0, .02, 0]
        p3 = finish - pools[b, 3] * .52 * forward + [0, .03, 0]
        step = np.linalg.norm(d)
        angle = math.atan2(forward[2], forward[0])
        if abs(start[1] - finish[1]) < .1:
            # A spill lip feeds a recessed cut in the stone between equal-height basins.
            path = kit.curve([p0, p0 + .13 * d + [0, -.17, 0],
                              p3 - .15 * d + [0, -.19, 0], p3], 17)
            channels.append(kit.tube(path - [0, .07, 0], .113 if a < 6 else .078, 7, CHANNEL))
        else:
            # Between terraces the ribbon leaves a stone spout and falls into the next pool.
            p1 = p0 + d * .15 + [0, .025, 0]
            p2 = p0 + d * .47 + [0, -.30, 0]
            u = np.linspace(0, 1, 25)[:, None]
            path = (1-u)**3*p0 + 3*(1-u)**2*u*p1 + 3*(1-u)*u**2*p2 + u**3*p3
            channels.append(kit.tube([p0 - .10 * forward - [0, .055, 0],
                                      p0 + .10 * forward - [0, .055, 0]], .126, 9, CHANNEL))
        width = .083 if a < 6 else .050
        paths.append((path, max(pools[a, 4], pools[b, 4] - min(1.4, step * .30)),
                      int(pools[b, 5]), width))
        sprays.append((p3, angle, len(paths) - 1, 60 if a < 6 else 11))
    start = pools[0, :3].astype(float)
    end = start + [.06, .022, -.09]
    source = end + [-.46, cfg["garden"]["light_height"], .15]
    paths.append((kit.curve([source, source + [.18, -1.6, -.04], end + [.02, .80, 0], end], 25),
                  float(pools[0, 4] - .75), 0, .042))
    sprays.append((end, 0, len(paths) - 1, 115))
    for i, pool in enumerate(pools[6:]):
        end = pool[:3] + [0, .03, 0]
        source = end + [-.40, 6.5 + .17 * (i % 7), .11]
        paths.append((kit.curve([source, source + [.18, -2.4, -.07], end + [.02, 1.2, 0], end], 16),
                      cfg["shapes"]["reveal"] + 12.2 + .12 * (i % 9), int(pool[5]), .017))
        sprays.append((end, i * .87, len(paths) - 1, 10))
    for i, (path, when, colour, width) in enumerate(paths):
        radii = width * (1 + .17 * np.sin(np.linspace(0, 8, len(path)) + .7 * i))
        verts, faces = kit.tube(path, radii, 6)
        verts[:, 6] /= len(path) - 1
        verts[:, 8] = i
        streams.append((verts, faces))
    params = np.array([(when, colour, width, 0) for _, when, colour, width in paths], "f4")
    return kit.join(channels), kit.join(streams), params, sprays


STREAM_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float plane,reflecting,t;
out vec3 p,N; out vec2 uv; out float depth; flat out int idx;
void main(){
    p=pos; N=nrm; uv=st; idx=int(mat+.5);
    float belly=sin(3.14159*uv.x);
    p.xz+=belly*.019*vec2(sin(6.5*t-25.*uv.x+mat),cos(4.4*t-21.*uv.x+mat));
    vec3 q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
    depth=gl_Position.w;
}
"""

STREAM_FRAG = """#version 330
in vec3 p,N; in vec2 uv; in float depth; flat in int idx;
out vec4 o; uniform float t, level, dawn, plane, reflecting, morph;
uniform int sourceIndex;
uniform vec3 eye; uniform vec4 flow[FLOW_COUNT]; uniform vec3 flowerColours[3];
void main(){
    if(reflecting>.5 && p.y<plane+.015) discard;
    vec4 f=flow[idx];
    float age=t-f.x;
    float onset=smoothstep(uv.x-.12,uv.x+.20,age*.67);
    if(onset<.01) discard;
    vec3 v=normalize(eye-p);
    float rim=pow(max(1.-abs(dot(normalize(N),v)),0.),2.3);
    float wave=.52+.26*sin(uv.x*59.-t*9.+uv.y*3.)+.15*sin(uv.x*133.-t*14.+idx);
    float beads=smoothstep(.54,.84,wave);
    float source=idx>=sourceIndex?1.-morph:.95*(1.-morph);
    if(source<.045) discard;
    float energy=onset*source*(.12+.58*min(level,1.65))*(.56+rim*.7+beads*.65);
    vec3 c=mix(flowerColours[int(f.y+.5)],vec3(.78,.51,.26),.55);
    float fall=max(p.y+.35,0.);
    if(idx>=sourceIndex) energy*=exp(-fall*.22)*(1.-.58*dawn);
    if(idx==sourceIndex) energy*=.90+.10*sin(t*2.1);
    if(energy<.008) discard;
    vec3 lit=c*energy+vec3(.38,.36,.30)*rim*energy;
    if(reflecting>.5 && (any(isnan(lit))||any(isinf(lit)))) discard;
    o=vec4(clamp(lit,0.,24.),max(depth,.05));
}
"""

SPRAY_VERT = """#version 330
in vec3 root; in vec4 data; in vec2 extra;
uniform float t, level, height, morph;
uniform mat4 vp; uniform vec4 flow[FLOW_COUNT];
uniform vec3 flowerColours[3];
out vec3 col; out float opacity, z, vapour;
void main(){
    int idx=int(data.w+.5); vec4 f=flow[idx];
    float u=fract(t*(.52+.30*data.z)+data.x);
    float a=data.y;
    vapour=extra.x;
    float reach=(.20+.42*data.z)*u*(1.+vapour);
    vec3 p=root+vec3(cos(a)*reach,(.58+.59*data.z)*u*(1.-u)+.23*vapour*u,
                     sin(a)*reach*.8);
    gl_Position=vp*vec4(p,1.); z=gl_Position.w;
    float sz=height*(.012+.017*data.z+.20*vapour*u)/max(1.,z);
    gl_PointSize=clamp(sz,1.,22.);
    float arrival=smoothstep(.63,1.95,t-f.x);
    opacity=arrival*sin(3.14159*u)*extra.y*(.12+.45*level)*(1.-.78*morph);
    col=mix(flowerColours[int(f.y+.5)],vec3(.64,.44,.30),.55+.25*vapour);
}
"""

GRAIN_FRAG = """#version 330
in vec3 col; in float opacity,z,vapour; out vec4 o;
void main(){
    vec2 d=gl_PointCoord*2.-1.;
    float r2=dot(d,d);
    float a=exp(-mix(5.7,3.0,vapour)*r2)*(1.-smoothstep(.40,1.,r2))*opacity;
    if(a<.003) discard;
    o=vec4(col*a,a);
}
"""

EMBLEM_VERT = """#version 330
in vec3 root, target, colour;
in vec2 seed;
uniform mat4 vp;
uniform float t, morph, fade, height;
out vec3 col; out float opacity,z,vapour;
void main(){
    float step=smoothstep(seed.x*.24,.71+seed.x*.29,morph);
    vec3 p=mix(root,target,step);
    p.y+=sin(3.14159*step)*(.45+1.5*seed.y);
    p.xz+=sin(3.14159*step)*.15*vec2(sin(seed.x*310.),cos(seed.y*191.));
    gl_Position=vp*vec4(p,1.); z=gl_Position.w;
    gl_PointSize=clamp(height*(.072+.046*seed.y)/max(1.,z),1.30,12.);
    col=mix(vec3(1.2,.65,.29),.22+colour*1.36,step);
    opacity=fade*(.73+.18*cos(t*1.35+seed.x*39.))*smoothstep(0.,.10,morph);
    vapour=0.;
}
"""

GLOBE_VERT = """#version 330
in vec3 point;
uniform mat4 vp;
uniform vec3 centre;
uniform float t, amount, height;
out vec3 col; out float opacity,z,vapour;
void main(){
    float phase=.16*t;
    mat2 r=mat2(cos(phase), sin(phase), -sin(phase), cos(phase));
    vec3 p=point;
    p.xz=r*p.xz;
    vec3 world=centre+p;
    gl_Position=vp*vec4(world,1.);
    z=gl_Position.w;
    gl_PointSize=clamp(height*.099/max(z,1.),1.2,7.);
    col=mix(vec3(.59,.30,.12),vec3(.87,.83,.64),smoothstep(-.4,.8,p.y));
    opacity=amount*(.25+.75*smoothstep(-1.1,.80,p.y));
    vapour=0.;
}
"""


class Scene:
    blur_spin = 1.37

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.track = kit.Track(cfg["camera"])
        self.look = kit.Track(cfg["look"])
        self.shapes = cfg["shapes"]
        self.levels = cfg["garden"]["levels"]
        rng = np.random.default_rng(cfg["garden"]["seed"])
        C = stage.ctx
        self.pools, edges = place_basins(cfg)
        self.pool_data = self.pools[:, :4].copy()
        channels, streams, self.stream_data, sprays = stream_mesh(self.pools, edges, cfg)
        world_frag = WORLD_FRAG.replace("POOL_COUNT", str(len(self.pools)))
        flow_count = str(len(self.stream_data))
        self.sky = stage.screen(SKY_FRAG)
        self.surface = C.program(vertex_shader=WORLD_VERT, fragment_shader=world_frag)
        self.flora = C.program(vertex_shader=FLOWER_VERT, fragment_shader=world_frag)
        self.flow = C.program(vertex_shader=STREAM_VERT, fragment_shader=STREAM_FRAG.replace("FLOW_COUNT", flow_count))
        self.spray = C.program(vertex_shader=SPRAY_VERT.replace("FLOW_COUNT", flow_count), fragment_shader=GRAIN_FRAG)
        self.p_emblem = C.program(vertex_shader=EMBLEM_VERT, fragment_shader=GRAIN_FRAG)
        self.p_globe = C.program(vertex_shader=GLOBE_VERT, fragment_shader=GRAIN_FRAG)
        self.colours = np.array([linear(c) for c in GLASS_COLOURS], "f4")
        garden, trees = garden_mesh(cfg["garden"], rng)
        self.source_index = len(edges)
        self.streams = stage.mesh(self.flow, streams)
        self.terrain = stage.mesh(self.surface, kit.join([garden, channels, trees]))
        self.trees = stage.mesh(self.surface, trees)
        self.build_pools(stage, rng)
        self.build_spray(stage, rng, sprays)
        self.build_emblem(stage, rng)
        self.build_globe(stage)
        # These are planar renders of actual geometry reflected across each water level.
        self.reflections = [(stage.mirror_tex, stage.mirror)]
        for _ in self.levels[1:]:
            dims = (max(stage.W // 3, 40), max(stage.H // 3, 24))
            tex = C.texture(dims, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            self.reflections.append((tex, C.framebuffer([tex], C.depth_renderbuffer(dims))))
        self.black = C.texture((1, 1), 4, bytes(4))
        self.setup_words(stage)

    def build_pools(self, stage, rng):
        close = basin_form(100)
        far = basin_form(36)
        stone, water, blooms = [], [], []
        for i, (x, y, z, size, wake, _) in enumerate(self.pools):
            surface, disk = close if i < 6 else far
            at = np.array([x, y, z])
            rotation = float(rng.uniform(0, math.tau))
            stone.append(tagged(kit.move(surface, at, math.degrees(rotation), size), i))
            water.append(tagged(kit.move(disk, at, 0, size), i))
            garden = self.cfg["garden"]
            bottom = min(-.90 * size, earth_height(z, garden["levels"], garden["boundaries"]) - y - .03)
            top = -.80 * size
            pedestal = kit.lathe([
                [(.47 * size, bottom), (.52 * size, bottom + .045), (.46 * size, bottom + .086)],
                [(.46 * size, bottom + .086), (.25 * size, bottom + (top - bottom) * .36),
                 (.26 * size, top - .068), (.36 * size, top)],
            ], around=24 if i < 6 else 15, mat=STONE)
            stone.append(tagged(kit.move(pedestal, at), i))
            for j in range(13 if i < 6 else 3):
                a = rotation + j * math.tau / (13 if i < 6 else 3) + rng.uniform(-.09, .09)
                # Reserve both near and far spill lips on the feature basins.
                if i < 6 and abs(math.sin(a)) > .91:
                    continue
                root = at + np.array([math.cos(a) * 1.015 * size, .10 + .06 * rng.random(),
                                      math.sin(a) * 1.015 * size])
                blooms.append((*root, a, wake + .45 + .12 * j, i))
        self.stone = stage.mesh(self.surface, kit.join(stone))
        self.water = stage.mesh(self.surface, kit.join(water))
        self.flowers = stage.mesh(self.flora, kit.move(petal_mesh(), scale=.255),
                                  (np.asarray(blooms, "f4"), "3f 3f", "root", "settings"))
        self.flower_count = len(blooms)

    def build_spray(self, stage, rng, emitters):
        rows = []
        for root, angle, index, count in emitters:
            for j in range(count):
                phase, spread, size, strength = rng.random(4)
                rows.append((*root, phase, angle + spread * math.tau, size, index,
                             float(j % 5 == 0), .37 + .63 * strength))
        buf = stage.ctx.buffer(np.asarray(rows, "f4").tobytes())
        self.drops = stage.ctx.vertex_array(self.spray, [(buf, "3f 4f 2f", "root", "data", "extra")])

    def build_emblem(self, stage, rng):
        sh = self.shapes
        marks = brand.logo_points(n=6600, seed=19)
        xy = np.stack([marks["x"], marks["y"]], 1)
        put = np.stack([xy[:, 0], np.zeros(len(xy)), -xy[:, 1]], 1) * sh["height"]
        put += np.array(sh["centre"]) + [0, .13, 0]
        # The streams and basin rims supply the grains, with short sorted paths in the overhead view.
        count = len(put)
        idx = np.arange(count) % (len(self.pools) - 6) + 6
        angle = rng.uniform(0, math.tau, count)
        source = self.pools[idx, :3].copy()
        radius = self.pools[idx, 3] * rng.uniform(.35, 1., count)
        source[:, 0] += radius * np.cos(angle)
        source[:, 2] += radius * np.sin(angle)
        source[:, 1] += rng.uniform(.045, .17, count)
        rgb = np.asarray(marks["rgb"], float)
        if rgb.max() > 1.5:
            rgb /= 255
        order = np.argsort(put[:, 0])
        source = source[np.argsort(source[:, 0])]
        data = np.column_stack([source, put[order], rgb[order] ** 2.2, rng.random((count, 2))])
        buf = stage.ctx.buffer(data.astype("f4").tobytes())
        self.grains = stage.ctx.vertex_array(self.p_emblem,
                                            [(buf, "3f 3f 3f 2f", "root", "target", "colour", "seed")])

    def build_globe(self, stage):
        radius = self.shapes["globe"]
        p = np.linspace(-math.pi / 2, math.pi / 2, 64)
        rings = []
        for lon in np.linspace(0., math.tau, 14, endpoint=False):
            rings.append(np.column_stack([np.cos(p) * np.cos(lon), np.sin(p),
                                          np.cos(p) * np.sin(lon)]))
        a = np.linspace(0., math.tau, 96, endpoint=False)
        for lat in np.radians([-65, -45, -24, 0, 24, 45, 65]):
            rings.append(np.column_stack([np.cos(lat)*np.cos(a), np.full_like(a, np.sin(lat)),
                                          np.cos(lat)*np.sin(a)]))
        data = np.concatenate(rings) * radius
        buffer = stage.ctx.buffer(data.astype("f4").tobytes())
        self.globe = stage.ctx.vertex_array(self.p_globe, [(buffer, "3f", "point")])

    def setup_words(self, stage):
        L = self.letters = lettering.Lettering(stage)
        palette = dict(cream=(1, .93, .80), white=(1, .98, .94),
                       gold=(1, .76, .36), ink=(.02, .04, .16))
        for name, colour in zip(PHRASES, ("#FFAF4C", "#6F8CFF", "#A768FF")):
            palette[name] = tuple(.08 + .82 * x for x in linear(colour))
        logo = brand.logo_rgba(height=round(520 * L.k))
        self.emblem = L.picture(logo, 1.0)
        specs = list(self.cfg["words"])
        for spec in self.cfg["expressions"]:
            name = spec["id"]
            phrases = (name.upper(), *PHRASES[name])
            for i, (content, size) in enumerate(zip(phrases, (spec["name"], *spec["sizes"]))):
                start, stop = spec["times"][i:i+2]
                enter = 2.05 if spec["style"] == "gather" else 1.35
                spec_id = f"{name}-{i}"
                font = "sans-medium" if i == 0 else "serif-bold-italic"
                lines = [dict(text=content, font=font, size=size, colour=name if i == 0 else "cream")]
                if i == 0:
                    lines[0]["track"] = .42
                    lines.append(dict(rule=210, colour=name, space=13))
                x, y = spec["at"]
                specs.append(dict(id=spec_id, at=[x, y], align="left" if x < 960 else "right",
                                  grow=.012, shadow=.78, grains=2200,
                                  enter=dict(style=spec["style"], t=start, takes=enter, swirl=28, spread=.42),
                                  exit=dict(style=spec["exit"], t=stop - .85, takes=.85),
                                  lines=lines, _glint=palette[name]))
        self.blocks = {s["id"]: lettering.Block(L, s, palette, {"emblem": logo}) for s in specs}
        for b in self.blocks.values():
            if "glint" in b.spec:
                b.spec["_glint"] = palette[b.spec["glint"]]

    def lens(self, t, aspect, jitter):
        # No sub-pixel shift between shutter samples: on a slow move it made every petal and rim edge jump for one frame.
        return kit.lens_at(self.track, t, aspect, jitter=(0, 0))

    def grade(self, t):
        return dict(exposure=self.track("exposure", t))

    def light_values(self, t):
        level = self.look("level", t)
        dawn = self.look("dawn", t)
        p = self.pools
        lit = kit.smooth(0, 2.2, t - p[:, 4])
        wave = np.exp(-np.maximum(t - p[:, 4] - .5, 0.) * .55) * lit
        brightness = lit * (.05 + .71 * level) + wave * .27
        climax = kit.smooth(self.shapes["reveal"] + 12, self.shapes["morph"] - 1.2, t)
        brightness[6:] += climax * .56
        brightness *= (1. - .68 * dawn)
        lamps = np.column_stack([brightness, p[:, 5], np.zeros(len(p)), p[:, 4]])
        morph = float(kit.smooth(self.shapes["morph"], self.shapes["morph_end"], t))
        return level, dawn, lamps.astype("f4"), morph

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx
        level, dawn, lamps, morph = self.light_values(t)
        view = kit.lens_values(lens)
        sky = dict(t=t, level=level, dawn=dawn)
        scene = dict(**view, **sky, lamps=lamps, pools=self.pool_data, flowerColours=self.colours)
        flow = dict(**view, **sky, flow=self.stream_data, morph=morph, flowerColours=self.colours,
                    sourceIndex=self.source_index)
        for i in range(3):
            self.black.use(i)
        # Reflections get the same camera and shader time. Draw only above the plane.
        for i, (plane, (tex, fbo)) in enumerate(zip(self.levels, self.reflections)):
            fbo.use()
            fbo.clear(0, 0, 0, 1e4, depth=1)
            C.disable(gl.DEPTH_TEST)
            stage.run(self.sky, fbo, **view, **sky, reflection=1.)
            C.enable(gl.DEPTH_TEST)
            reflected_eye = tuple(lens.pos * [1, -1, 1] + [0, 2 * plane, 0])
            uniforms = dict(scene, reflecting=1., plane=plane, eye=reflected_eye, morph=morph)
            kit.put(self.surface, **uniforms)
            self.trees.render()
            self.stone.render()
            kit.put(self.flora, **uniforms)
            self.flowers.render(instances=self.flower_count)
            kit.put(self.flow, **dict(flow, reflecting=1., plane=plane, eye=reflected_eye))
            self.streams.render()
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)

        stage.ms.use()
        C.disable(gl.DEPTH_TEST)
        stage.run(self.sky, stage.ms, **view, **sky, reflection=0.)
        C.enable(gl.DEPTH_TEST)
        for i, (tex, _) in enumerate(self.reflections):
            tex.use(i)
        scene.update(reflecting=0., plane=0., res=(stage.W, stage.H), morph=morph,
                     mirrorTop=0, mirrorMid=1, mirrorLow=2)
        kit.put(self.surface, **scene)
        self.terrain.render()
        self.stone.render()
        self.water.render()
        kit.put(self.flora, **scene)
        self.flowers.render(instances=self.flower_count)
        kit.put(self.flow, **flow, reflecting=0., plane=0.)
        self.streams.render()
        C.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        stage.ms.depth_mask = False
        kit.put(self.spray, **flow, height=float(stage.H))
        self.drops.render(gl.POINTS)
        globe_light = float(kit.smooth(self.shapes["morph"] - .5, self.shapes["morph"] + 2.2, t)
                            * (1. - kit.smooth(self.shapes["morph_end"] - 2., self.shapes["morph_end"], t)))
        if globe_light > 0:
            sphere_centre = tuple(np.array(self.shapes["centre"]) + [0., 1.65, -.60])
            kit.put(self.p_globe, **view, t=t, amount=globe_light, centre=sphere_centre, height=float(stage.H))
            self.globe.render(gl.POINTS)
        if morph > 0:
            fade = 1. - float(kit.smooth(self.shapes["mark"], self.shapes["morph_end"] + .95, t))
            kit.put(self.p_emblem, **view, t=t, morph=morph, fade=fade, height=float(stage.H))
            self.grains.render(gl.POINTS)
        stage.ms.depth_mask = True
        C.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def over(self, stage, t):
        L = self.letters
        L.exposure = self.track("exposure", t)
        sh = self.shapes
        show = float(kit.smooth(sh["mark"], sh["morph_end"] + .95, t))
        if show > 0:
            lens = self.lens(t, L.aspect, (0, 0))
            p = np.array(sh["centre"]) + [0, .13, 0] - lens.pos
            z = p @ lens.f
            x = (0.5 + 0.5 * (p @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (p @ lens.u) / (z * lens.tan)) * 1080
            h = sh["height"] / (z * 2 * lens.tan) * 1080
            rise = float(kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t))
            x, y, h = (a + rise * (b - a) for a, b in zip((x, y, h), sh["card"]))
            w = h * self.emblem["w"]
            L.put(self.emblem, x - w / 2, y - h / 2, alpha=show, w=w, h=h)
        for block in self.blocks.values():
            block.draw(t, self.blocks)


if __name__ == "__main__":
    kit.render("s08", Scene)

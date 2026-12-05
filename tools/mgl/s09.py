"""Let's Save the World, a piano-driven puzzle Earth in the ModernGL shot kit."""
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
import lettering
from stars import NAMES, NINE, rgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand  # noqa: E402

EXPRESSIONS = [
    (0, "write", "wipe", ("How are you?",)),
    (1, "rise", "up", ("Thank you.", "It's all thanks to you.", "You've worked hard.")),
    (3, "gather", "leave", ("It's okay. I understand.",)),
    (4, "drop", "wipe", ("Please, after you.",)),
]
FACES = [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
GRID = 3


def normalize(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def rotate_y(v, angle):
    c, s = math.cos(angle), math.sin(angle)
    return v @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def tile_outline(face, i, j, steps):
    """Both neighbours trace one shared curve before each is inset for the seam."""
    p = np.linspace(0, 1, steps + 1)
    # Parametric shoulders let the head overhang its neck. Both sides of
    # the seam see the same knob, including its two undercut corners.
    q = np.array([0, .22, .30, .36, .41, .47, .52, .58, .64, .70, .78, 1.])
    along = np.array([0, .30, .40, .431, .389, .422, .50, .578, .611, .569, .67, 1.])
    out = np.array([0, 0, 0, .037, .115, .195, .217, .195, .115, .037, 0, 0])
    along = kit._pchip_many(q, along[:, None], p)
    out = kit._pchip_many(q, out[:, None], p)

    def edge(vertical, fixed, segment):
        sign = 1 if (face * 3 + fixed + segment + int(vertical)) % 2 else -1
        inside = 0 < fixed < GRID
        bend = fixed + sign * out if inside else np.full_like(p, fixed)
        traverse = segment + (along if inside else p)
        return np.column_stack([bend, traverse] if vertical else [traverse, bend])

    return (np.concatenate([edge(False, j, i)[:-1], edge(True, i+1, j)[:-1],
                            edge(False, j+1, i)[:0:-1], edge(True, i, j)[:0:-1]])
            * (2 / GRID) - 1)


def cross2(a, b):
    return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]


def ear_triangles(poly):
    """Triangulate the concave knobs without spanning the socket with a fan."""
    loop = np.arange(len(poly))
    triangles = []
    while len(loop) > 3:
        a, b, c = (poly[np.roll(loop, shift)] for shift in (1, 0, -1))
        for k in np.flatnonzero(cross2(b-a, c-b) > 1e-12):
            edges = (cross2(b[k]-a[k], poly[loop]-a[k]),
                     cross2(c[k]-b[k], poly[loop]-b[k]),
                     cross2(a[k]-c[k], poly[loop]-c[k]))
            inside = np.logical_and.reduce([e >= -1e-12 for e in edges])
            if inside.sum() == 3:
                triangles.append(loop[[(k-1) % len(loop), k, (k+1) % len(loop)]])
                loop = np.delete(loop, k)
                break
        else:
            raise ValueError("puzzle outline cannot be triangulated")
    return poly[np.array(triangles+[loop])]


def bisect_loop(poly):
    return np.stack([poly, (poly+np.roll(poly, -1, axis=0))*.5], axis=1).reshape(-1, 2)



def globe_mesh(spec):
    """Raised enamel faces, rolled foil shoulders, card plies, and a lined back."""
    verts, faces, centres, sources = [], [], [], []
    count = 0
    R, depth, gap, bevel = (spec[k] for k in ("radius", "depth", "gap", "bevel"))

    for f, n in enumerate(map(np.asarray, FACES)):
        up = np.array([0, 1, 0] if n[1] == 0 else [0, 0, -n[1]])
        right = np.cross(up, n)
        for j in range(GRID):
            for i in range(GRID):
                tile = len(centres)
                outer = tile_outline(f, i, j, spec["face_steps"])
                mid = np.array([(i+.5) * 2/GRID - 1, (j+.5) * 2/GRID - 1])
                to_sphere = lambda uv: normalize(n + uv[:, :1] * right + uv[:, 1:] * up)
                centres.append(to_sphere(mid[None, :])[0])
                tangent = normalize(np.roll(outer, -1, axis=0) - np.roll(outer, 1, axis=0))
                inward = np.column_stack([-tangent[:, 1], tangent[:, 0]])
                sources.append(to_sphere(outer) * R)

                def ring(uv, radius, normals, edge, ply, material):
                    nonlocal count
                    w = len(uv)
                    directions = to_sphere(uv)
                    wall_tangent = normalize(np.roll(directions, -1, axis=0) -
                                             np.roll(directions, 1, axis=0))
                    wall = normalize(np.cross(wall_tangent, directions))
                    nrm = normalize(normals[0] * directions + normals[1] * wall)
                    first = count
                    count += w
                    attrs = np.broadcast_to([edge, ply, material, tile], (w, 4))
                    verts.append(np.column_stack([radius * directions, nrm, attrs]))
                    return np.arange(first, first+w)

                def bridge(a, b):
                    an, bn = np.roll(a, -1), np.roll(b, -1)
                    faces.extend([np.column_stack([a, an, b]), np.column_stack([an, bn, b])])

                def cap(tri, poly, radius, material, sign):
                    nonlocal count
                    a, b, c = tri.transpose(1, 0, 2)
                    ab, bc, ca = (a+b)*.5, (b+c)*.5, (c+a)*.5
                    mesh = np.stack([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca], axis=1)
                    uv, indices = np.unique(mesh.reshape(-1, 2), axis=0, return_inverse=True)
                    seg = np.roll(poly, -1, axis=0)-poly
                    delta = uv[:, None]-poly
                    u = np.clip(np.sum(delta*seg, axis=2)/np.sum(seg**2, axis=1), 0, 1)
                    distance = np.linalg.norm(delta-u[..., None]*seg, axis=2).min(axis=1)
                    directions = to_sphere(uv)
                    attrs = np.column_stack([np.maximum(0., 1.-3.5*distance),
                                             np.zeros(len(uv)),
                                             np.full(len(uv), material),
                                             np.full(len(uv), tile)])
                    verts.append(np.column_stack([radius*directions, sign*directions, attrs]))
                    faces.append(indices.reshape(-1, 3)+count)
                    count += len(uv)

                # Start with a real gap in the shared border, then carry the
                # same new midpoints through the bevel and the curved faces.
                margin = gap * np.linalg.norm(n + mid[0]*right + mid[1]*up) / R
                wall = outer + margin * inward
                lip = wall + bevel / R * inward
                face_tri = ear_triangles(lip)
                cap(face_tri, lip, R, 0, 1)
                lip = bisect_loop(lip)
                shoulder = bisect_loop(wall+.25*bevel/R*inward)
                wall = bisect_loop(wall)
                bridge(ring(lip, R, (.99, .13), 1, 0, 1),
                       ring(shoulder, R-.20*bevel, (.68, .74), 1, .35, 1))
                bridge(ring(shoulder, R-.20*bevel, (.68, .74), 1, .35, 1),
                       ring(wall, R-.88*bevel, (.12, .99), 1, 1, 1))
                bridge(ring(wall, R-.88*bevel, (.12, .99), 1, 0, 2),
                       ring(wall, R-depth+.50*bevel, (0, 1), 1, 1, 2))
                bridge(ring(wall, R-depth+.50*bevel, (0, 1), 1, 0, 3),
                       ring(lip, R-depth, (-.94, .36), 1, 1, 3))
                cap(face_tri, lip[::2], R-depth, 4, -1)

    return (np.concatenate(verts).astype("f4"), np.concatenate(faces).astype("i4"),
            np.array(centres), np.concatenate(sources))


PUZZLE_VERT = """#version 330
in vec3 p, n;
in vec4 attr;
out vec3 surface, normal, materialPoint;
out vec3 seamTone;
out vec2 detail;
out float seam;
flat out int material;
uniform mat4 vp;
uniform sampler2D poses;
uniform float spin, shrink, time, allLit, seamLevel, waveSpeed;
uniform vec4 waves[12];
uniform vec3 colours[4];
uniform vec3 eye;

vec3 yaw(vec3 v, float a) {
    float s=sin(a), c=cos(a);
    return vec3(c*v.x+s*v.z,v.y,-s*v.x+c*v.z);
}
vec3 axisTurn(vec3 v,vec3 a,float angle) {
    float c=cos(angle),s=sin(angle);
    return v*c+cross(a,v)*s+a*dot(a,v)*(1.-c);
}
void main() {
    int id = int(attr.w+.5);
    vec4 drift = texelFetch(poses,ivec2(id,0),0);
    vec4 pivot = texelFetch(poses,ivec2(id,1),0);
    vec4 axis = texelFetch(poses,ivec2(id,2),0);
    vec3 direction = normalize(p);
    vec3 shift = axisTurn(p-pivot.xyz,axis.xyz,drift.w)*pivot.w+pivot.xyz+drift.xyz;
    surface = yaw(shrink * shift, spin);
    normal = yaw(axisTurn(n,axis.xyz,drift.w),spin);
    materialPoint = p;
    detail = attr.xy;
    material = int(attr.z+.5);
    vec3 warm = vec3(1.,.46,.12);
    vec3 tone = mix(warm,colours[int(axis.w+.5)],.42);
    float strength = (.037 + .13*seamLevel + .40*allLit)*smoothstep(.55,.99,pivot.w);
    for (int j=0;j<12;j++) {                             // three waves for each of the four colours, so a new one never cuts an older one off
        vec4 wave = waves[j];
        float delay = (1.-clamp(dot(direction,wave.xyz),-1.,1.));
        float dt = time-wave.w-sqrt(2.*delay)/waveSpeed;
        float ripple = smoothstep(-.22,.32,dt)*(1.-smoothstep(.38,2.30,dt));
        tone += colours[j/3]*ripple*.76;
        strength += ripple*.54;
    }
    seamTone = tone;
    seam = strength;
    gl_Position=vp*vec4(surface,1.);
}
"""

PUZZLE_FRAG = """#version 330
in vec3 surface, normal, materialPoint;
in vec3 seamTone;
in vec2 detail;
in float seam;
flat in int material;
out vec4 o;
uniform sampler2D earthDay, earthNight, earthLand, grainTex;
uniform vec3 eye, sun, key;
uniform float level, dawn, chamber, shellDim;

void main() {
    vec3 V=normalize(eye-surface);
    vec3 N=normalize(normal);
    vec3 radial=normalize(materialPoint);
    // Longitude increases to the viewer's right on the outward-facing map.
    vec2 uv=vec2(fract(.1555556-atan(radial.z,radial.x)/6.2831853),
                  .5-asin(clamp(radial.y,-1.,1.))/3.14159265);
    // Unwrap the longitude derivative across the international date line.
    vec2 ux=dFdx(uv), uy=dFdy(uv);
    ux.x-=round(ux.x); uy.x-=round(uy.x);
    float grain=texture(grainTex,materialPoint.xz*.34+materialPoint.y*.19).r;
    float L=max(dot(N,key),0.);
    float rim=pow(clamp(1.-dot(N,V),0.,1.),3.3);
    float warm=max(dot(N,sun),0.);
    float spec=pow(max(dot(N,normalize(key+V)),0.),28.);
    float hotSpec=pow(max(dot(N,normalize(sun+V)),0.),36.);
    vec3 brass=vec3(.67,.34,.105);
    vec3 litSeam=seam*seamTone;
    vec3 c;
    if(material==0){
        vec3 day=pow(textureGrad(earthDay,uv,ux,uy).rgb,vec3(1.85));
        float land=textureGrad(earthLand,uv,ux,uy).r;
        vec3 city=pow(textureGrad(earthNight,uv,ux,uy).rgb,vec3(2.25));
        vec3 enamel=mix(day*vec3(.55,1.29,1.39)+vec3(.009,.034,.068),
                        day*vec3(1.03,1.045,.96)+vec3(.030,.029,.021),land);
        c=enamel*(.145+min(level,1.58)*(.37+.69*L)+dawn*warm*.60);
        c+=vec3(.90,.56,.23)*(city.r*.55+city.g*.26)*(1.-smoothstep(.15,.84,L))*.46;
        c+=vec3(.30,.55,.76)*rim*(.038+.13*level);
        c+=vec3(.65,.76,.85)*spec*(.045+.07*(1.-land))*level;
        c+=vec3(1.,.64,.26)*dawn*(rim*warm*.44+hotSpec*.13);
        c*=mix(.84,1.14,grain);
    } else if(material==1){
        c=brass*((.034+.29*L+.32*spec)*level+.12*warm*dawn);
        c+=litSeam*mix(.85,.27,detail.y)+vec3(1.,.65,.28)*dawn*hotSpec*.39;
        c*=mix(.76,1.25,grain);
    } else if(material==2){
        float ply=.60+.40*smoothstep(-.8,.66,cos(31.4*detail.y+.21*grain));
        c=vec3(.185,.087,.036)*ply*(.17+.42*level*L+.42*chamber);
        c+=litSeam*.32*smoothstep(.2,.97,detail.y);
    } else {
        float angle=atan(materialPoint.x,materialPoint.y);
        float bands=.5+.5*cos(116.*angle+.12*sin(materialPoint.z*17.));
        float tooling=pow(bands,22.) * (.4+.6*grain);
        float amber=(.12+.38*chamber)*(.72+.28*sin(materialPoint.y*1.3+.5));
        float warmEdge=smoothstep(.74,1.,detail.x);
        c=brass*(.10+.37*spec*level+amber)*(.62+.24*grain+.18*tooling);
        c+=vec3(.68,.17,.036)*(.038+chamber*.24*warmEdge)*(1.+.2*tooling);
        c+=litSeam*warmEdge*(material==3?.62:.27);
    }
    o=vec4(clamp(c*shellDim,0.,24.),length(eye-surface));      // a piece's side seen edge-on can give one sample a wild value
}
"""

SKY_FRAG = """#version 330
in vec2 uv;
out vec4 o;
uniform sampler2D clouds;
uniform vec3 eye, fw, rt, up, sun;
uniform float tanfov, aspect, level, pastel, sunGain, t, radius, skyDist;
void main(){
    vec3 ray=normalize(fw+(uv.x-.5)*2.*tanfov*aspect*rt+(uv.y-.5)*2.*tanfov*up);
    vec2 sphere=vec2(atan(ray.z,ray.x)/6.2831853+.5,.5+asin(ray.y)/3.14159265);
    vec2 f=texture(clouds,sphere*vec2(1.6,2.3)+vec2(.000022*t,0.)).rg;
    vec2 g=texture(clouds,sphere*vec2(3.2,4.6)+vec2(.12,.42)).rg;
    float beltAt=dot(ray,normalize(vec3(.45,1.,-.38)))*4.1;
    float belt=exp(-beltAt*beltAt);
    float nebula=belt*pow(clamp(.5*f.r+.5*g.g,0.,1.),2.4);
    vec3 night=vec3(.0031,.0047,.014);
    night+=vec3(.024,.023,.061)*nebula*(.46+.54*level);
    night+=vec3(.041,.023,.034)*belt*smoothstep(.46,.74,f.g)*.40;
    night+=vec3(.008,.014,.035)*pow(max(0.,ray.y+.39),2.);
    float sunDist=length(ray-sun);
    vec3 corona=vec3(1.,.51,.20)*exp(-sunDist*8.)*.78;
    corona+=vec3(1.,.78,.54)*exp(-sunDist*26.)*.74;
    corona+=vec3(1.,.89,.70)*exp(-sunDist*220.)*.73;
    float impact=length(cross(eye,ray));
    float rim=exp(-max(impact-radius,0.)*7.2)*
              smoothstep(radius-.19,radius+.02,impact);
    float outside=smoothstep(radius+.4,radius+1.5,length(eye));
    night+=outside*rim*(vec3(.018,.050,.092)+vec3(.55,.24,.08)*sunGain*
           exp(-sunDist*6.))*(.30+.70*level)*(1.-pastel);
    night+=sunGain*corona;
    // Broad layers of rose, cream and sky-blue take over smoothly at the coda.
    float lift=clamp(.22+uv.y*.49+ray.y*.38,0.,1.);
    vec3 day=mix(vec3(.64,.33,.38),vec3(.34,.48,.72),smoothstep(.12,.92,lift));
    day=mix(day,vec3(.94,.73,.57),
            exp(-((lift-.43)*2.7)*((lift-.43)*2.7))*(.30+.26*f.r));
    float haze=pow(clamp(.62*f.g+.38*g.r,0.,1.),2.1);
    day+=vec3(.22,.15,.16)*haze;
    o=vec4(mix(night,day,pastel),skyDist);
}
"""

POINT_VERT = """#version 330
in vec4 point;
out vec3 tint;
out float intensity, soft;
uniform mat4 vp;
uniform vec3 eye;
uniform float t, pxScale, pastel, level;
void main(){
    vec3 p=point.xyz;
    float s=point.w;
    float isDust=float(dot(p,p)<150.);
    p+=isDust*vec3(.37*sin(.032*t+s*50.),.22*sin(.043*t+s*120.),.21*cos(.027*t+s*37.));
    float d=length(p-eye);
    float alpha=smoothstep(1.65,3.8,d);
    gl_Position=vp*vec4(p,1.);
    float physical=mix(.042,.022,isDust)*(1.+1.8*pow(s,6.0));
    float pixels=pxScale*physical/max(d,.5);
    gl_PointSize=clamp(pixels*4.0,1.,11.);
    float pulse=.77+.23*sin(.50*t+100.*s+p.x);
    intensity=alpha*min(1.,pow(pixels,1.2))*pulse*(.23+.26*level+.35*pow(s,9.));
    intensity*=mix(1.,.12,pastel)*(1.-.35*isDust);
    tint=mix(vec3(.46,.69,.98),vec3(1.,.70,.45),smoothstep(.36,.72,s));
    soft=.37+.32*isDust;
}
"""

ACTOR_VERT = """#version 330
in vec3 source;
in vec3 heart;
in vec3 emblem;
in vec3 colour;
in vec2 setup;
out vec3 tint;
out float intensity, soft;
uniform mat4 vp;
uniform vec3 eye, right, up, forward;
uniform float t, pxScale, spin, heartAt, heartEnd, emblemAt, emblemEnd, pastel, shell;
void main(){
    float lag=setup.x, k=setup.y;
    float a=smoothstep(heartAt+1.6*lag,heartEnd+lag,t);
    float b=smoothstep(emblemAt+1.3*lag,emblemEnd+.4*lag,t);
    float si=sin(spin),co=cos(spin);
    vec3 start=vec3(co*source.x+si*source.z,source.y,-si*source.x+co*source.z);
    vec3 h=heart;
    h.x+=sign(h.x)*(1.-a)*2.8;
    h.z+=(1.-a)*(lag-.5)*1.6;
    vec3 model=mix(h,emblem,b);
    vec3 spot=right*model.x+up*model.y+forward*model.z;
    vec3 p=mix(start*shell,spot,a);
    float d=length(eye-p);
    gl_Position=vp*vec4(p,1.);
    float r=pxScale*mix(.018,.030,k)/max(1.,d);
    gl_PointSize=clamp(4.6*r,1.,12.);
    tint=mix(mix(vec3(1.,.19,.30),vec3(1.,.52,.13),step(0.,h.x)),colour,b);
    intensity=smoothstep(heartAt+lag,heartAt+2.4+lag,t)*(.28+.58*a)*(.62+.38*k);
    intensity*=mix(.30,1.,min(1.,r))*(1.-pastel*.82);
    soft=.44;
}
"""

POINT_FRAG = """#version 330
in vec3 tint;
in float intensity, soft;
out vec4 o;
void main(){
    vec2 xy=2.*gl_PointCoord-1.;
    float d=dot(xy,xy);
    float core=exp(-d/(soft*soft))*(1.-smoothstep(.59,1.,d));
    o=vec4(tint*intensity*core,0.);
}
"""


class Scene:
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.track = kit.Track(cfg["camera"])
        self.look = kit.Track(cfg["look"])
        self.spec = spec = cfg["puzzle"]
        self.shape = shape = cfg["shapes"]
        ctx = stage.ctx
        self.sky = stage.screen(SKY_FRAG)
        self.puzzle = ctx.program(vertex_shader=PUZZLE_VERT, fragment_shader=PUZZLE_FRAG)
        v, tris, self.directions, seams = globe_mesh(spec)
        self.globe = ctx.vertex_array(
            self.puzzle, [(ctx.buffer(v.tobytes()), "3f 3f 4f", "p", "n", "attr")],
            index_buffer=ctx.buffer(tris.tobytes()))
        size = len(self.directions)
        rng = np.random.default_rng(shape["seed"])
        self.axes = normalize(np.cross(self.directions, rng.normal(size=(size, 3))))
        self.lateral = normalize(np.cross(self.directions, self.axes))
        self.phase = rng.uniform(0, math.tau, size)
        self.poses = ctx.texture((size, 3), 4, dtype="f4")
        self.poses.filter = (gl.NEAREST, gl.NEAREST)
        self.table = np.zeros((3, size, 4), "f4")
        self.table[1, :, :3] = spec["radius"] * self.directions
        self.table[2, :, :3] = self.axes

        self.placed = np.full(size, -100.)
        self.approach = np.ones(size)
        self.waves = [[], [], [], []]
        for tile, when, approach, expression in spec["placements"]:
            self.placed[tile], self.approach[tile] = when, approach
            self.waves[expression].append((when, tile))
        anchors = [5, 12, 4, 20]
        self.table[2, :, 3] = np.argmax(self.directions @ self.directions[anchors].T, axis=1)
        for tile, _, _, expression in spec["placements"]:
            self.table[2, tile, 3] = expression
        self.puzzle["colours"].write(np.array([rgb(NINE[x[0]]) for x in EXPRESSIONS], "f4").tobytes())

        self.textures = [
            self.map_texture(ctx, name, channels, spec["map_size"])
            for name, channels in (("day_8192.jpg", 3), ("night_4096.jpg", 3), ("land_4096.png", 1))
        ]
        noise = np.stack([kit.fractal_noise((256, 512), 2.2, shape["seed"]),
                          kit.fractal_noise((256, 512), 2.5, shape["seed"]+1)], axis=-1)
        clouds = ctx.texture((512, 256), 2, (noise*255).astype("u1").tobytes(), dtype="f1")
        clouds.build_mipmaps()
        self.textures.append(clouds)

        self.stars_p = ctx.program(vertex_shader=POINT_VERT, fragment_shader=POINT_FRAG)
        n = shape["star_count"]
        stars = normalize(rng.normal(size=(n, 3))) * rng.uniform(39, 145, (n, 1))
        dust = normalize(rng.normal(size=(n//12, 3))) * rng.uniform(5.8, 11.1, (n//12, 1))
        # Open the front aperture's camera corridor and keep near points to the sides.
        dust = dust[(abs(dust[:, 0]) > 3.8) | (abs(dust[:, 1]) > 3.3)]
        points = np.concatenate([stars, dust])
        field = np.column_stack([points, rng.random(len(points))]).astype("f4")
        self.stars = ctx.vertex_array(self.stars_p, [(ctx.buffer(field.tobytes()), "4f", "point")])

        self.actors_p = ctx.program(vertex_shader=ACTOR_VERT, fragment_shader=POINT_FRAG)
        self.actors = self.make_actors(ctx, rng, seams)
        phi = math.radians(shape["tilt"])
        self.right = (math.cos(phi), 0., -math.sin(phi))
        self.forward = (math.sin(phi), 0., math.cos(phi))
        self.setup_words(stage)
        print(f"Song 9: {size} layered pieces, {len(tris):,} triangles", flush=True)

    @staticmethod
    def map_texture(ctx, name, channels, width):
        with Image.open(ROOT / "assets" / "earth" / name) as src:
            src = src.convert("L" if channels == 1 else "RGB")
            src.thumbnail((width, width//2), Image.Resampling.LANCZOS)
            tex = ctx.texture(src.size, channels, src.tobytes(), alignment=1)
        tex.repeat_y = False
        tex.build_mipmaps()
        return tex

    def make_actors(self, ctx, rng, seams):
        sh = self.shape
        logo = brand.logo_points(n=sh["actor_count"], seed=sh["seed"])
        visible = logo["weight"]*(1.-logo["covered"].max(axis=1))
        keep = np.flatnonzero(visible > .32)
        n = len(keep)
        final = np.column_stack([logo["x"][keep], logo["y"][keep], logo["z"][keep]])*sh["height"]
        tone = np.asarray(logo["rgb"][keep], float)
        if tone.max() > 1.5:
            tone /= 255.
        seam = seams[rng.integers(len(seams), size=n)] * rng.uniform(1.001, 1.013, (n, 1))
        # The two outline bands close together, then take the actual emblem paths.
        theta = np.linspace(0, math.tau, 2049)
        hx = 16*np.sin(theta)**3
        hy = 13*np.cos(theta)-5*np.cos(2*theta)-2*np.cos(3*theta)-np.cos(4*theta)
        distance = np.r_[0., np.cumsum(np.hypot(np.diff(hx), np.diff(hy)))]
        p = rng.random(n) * distance[-1]
        hand = np.where(final[:, 0] < 0, -1., 1.)
        x = np.interp(p, distance, hx)*.138
        y = (np.interp(p, distance, hy)+2.2)*.178
        heart = np.column_stack([hand*2.28 + x + .22*hand*y, .28+y, .49-abs(x)*.38])
        heart += rng.normal(0, .045, heart.shape)
        order = np.argsort(final[:, 0])
        seam[order] = seam[np.argsort(seam @ np.array([-.985, 0, .165]))]
        buf = np.column_stack([seam, heart, final, tone**2.2, rng.random((n, 2))]).astype("f4")
        return ctx.vertex_array(self.actors_p, [
            (ctx.buffer(buf.tobytes()), "3f 3f 3f 3f 2f", "source", "heart", "emblem", "colour", "setup")])

    def update_pieces(self, t):
        q = (t-self.placed+self.approach) / self.approach
        approach = np.clip(q, 0, 1)
        ease = approach**2 * (3-2*approach)
        until = 1.-ease
        appear = np.clip((q+.02)/.30, 0, 1)
        appear = appear**2*(3-2*appear)
        age = np.maximum(t-self.placed, 0.)
        settle = .029*np.sin(age*8.)**2*np.exp(-age*5.5)
        lateral = self.lateral*(1.04*until*np.cos(self.phase+t*.29))[:, None]
        lift = (.49+1.15*until+ .13*np.sin(self.phase+t*.37))*until+settle
        self.table[0, :, :3] = self.directions*lift[:, None]+lateral
        self.table[0, :, 3] = until*(.21+.35*np.sin(self.phase+t*.33))
        self.table[1, :, 3] = appear
        self.poses.write(self.table.tobytes())
        waves = np.zeros((12, 4), "f4")
        waves[:, 3] = -1000.
        for i, entries in enumerate(self.waves):
            live = [(at, tile) for at, tile in entries if at-.22 <= t <= at+self.spec["wave_life"]][-3:]
            for k, (at, tile) in enumerate(live):                  # each wave keeps running to its own end
                waves[i*3+k, :3], waves[i*3+k, 3] = self.directions[tile], at
        return waves

    def setup_words(self, stage):
        L = self.letters = lettering.Lettering(stage)
        colours = dict(cream=(1., .94, .82), white=(1., .98, .95), gold=(1., .77, .39),
                       ink=(.010, .021, .061))
        rose = brand.logo_rgba(height=int(520*L.k))
        self.emblem = L.picture(rose, 1.)
        blocks = list(self.cfg["words"])
        for expression, at, say, end, x, size in self.spec["expressions"]:
            idx, enter, exit_, phrases = EXPRESSIONS[expression]
            colour = NAMES[idx].lower()
            tint = rgb(NINE[idx])
            colours[colour] = tuple(.82*tint/max(tint)+.18)
            blocks.append(dict(id=colour, at=[x, 490], enter=dict(style=enter, t=at, takes=1.4),
                               exit=dict(style=exit_, t=say-.95, takes=.75), glint=colour,
                               lines=[dict(text=NAMES[idx].upper(), font="sans-medium", track=.47,
                                           size=34, colour=colour),
                                      dict(rule=194, colour=colour, space=16)]))
            span = (end-say)/len(phrases)
            for i, phrase in enumerate(phrases):
                blocks.append(dict(id=f"{colour}{i}", at=[x, 476], glint=colour, grains=5000,
                                   enter=dict(style=enter, t=say+i*span, takes=1.55, swirl=35, far=26),
                                   exit=dict(style=exit_, t=say+(i+1)*span-1., takes=.9),
                                   lines=[dict(text=phrase, font="serif-italic", size=size, colour="cream")]))
        self.blocks = {}
        for spec in blocks:
            b = lettering.Block(L, spec, colours, {"emblem": rose})
            if "glint" in spec:
                b.spec["_glint"] = colours[spec["glint"]]
            self.blocks[spec["id"]] = b

    def lens(self, t, aspect, jitter):
        # Keep the coastline and foil pinstripes in place between shutter samples.
        return kit.lens_at(self.track, t, aspect, jitter=(0, 0))

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx
        level, dawn = self.look("level", t), self.look("dawn", t)
        sh = self.shape
        pastel = kit.smooth(sh["rise"][0]-.35, sh["rise"][1], t)
        rebuilt = kit.smooth(*self.spec["sunrise"], t)
        shell = 1.-.999*kit.smooth(sh["emblem"][0], sh["emblem"][1]+.2, t)
        radius = self.spec["radius"]
        theta = math.radians(self.track("turn", t))
        # The source starts hidden and clears the upper left rim on the last chord build.
        limb = kit.smooth(self.spec["sunrise"][0], self.spec["sunrise"][1], t)
        sun = kit.unit(-lens.pos+lens.r*(-2.0-1.43*limb)+lens.u*(1.42+.42*limb))
        gain = (.15*dawn + .97*rebuilt)*(1.-.88*kit.smooth(225., 246., t))*(1.-pastel)
        entry, exit_ = self.spec["windows"]
        chamber = kit.smooth(entry-8.8, entry+2.2, t)*(1.-kit.smooth(exit_-6.7, exit_+5.3, t))
        camera = kit.lens_values(lens)
        self.textures[3].use(3)
        C.disable(gl.DEPTH_TEST)
        kit.put(self.sky[0], **camera, clouds=3, sun=tuple(sun), level=level,
                pastel=pastel, sunGain=gain, t=t, radius=radius*shell, skyDist=lens.focus)
        self.sky[1].render(vertices=3)
        C.enable(gl.DEPTH_TEST)
        if shell > .003:
            for i, tex in enumerate(self.textures[:3]):
                tex.use(i)
            self.poses.use(4)
            waves = self.update_pieces(t)
            self.puzzle["waves"].write(waves.tobytes())
            key = kit.unit(lens.pos + 4.0*lens.u - 5.2*lens.r)
            kit.put(self.puzzle, **camera, earthDay=0, earthNight=1, earthLand=2, grainTex=3,
                    poses=4, time=t, spin=theta, shrink=shell, waveSpeed=self.spec["wave_speed"],
                    level=level, allLit=rebuilt*(.44+.56*gain), seamLevel=level,
                    dawn=gain, sun=tuple(sun), key=tuple(key), chamber=chamber,
                    shellDim=1.-.58*kit.smooth(sh["emblem"][0], sh["emblem"][1], t))
            self.globe.render()
        C.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        stage.ms.depth_mask = False
        point = dict(**camera, t=t, pxScale=stage.H/(2*lens.tan), pastel=pastel, level=level)
        kit.put(self.stars_p, **point)
        self.stars.render(gl.POINTS)
        if t > sh["heart"][0] and pastel < .9999:
            kit.put(self.actors_p, **{**point, "up": (0., 1., 0.)}, right=self.right,
                    forward=self.forward, heartAt=sh["heart"][0], heartEnd=sh["heart"][1],
                    emblemAt=sh["emblem"][0], emblemEnd=sh["emblem"][1], spin=theta, shell=shell)
            self.actors.render(gl.POINTS)
        stage.ms.depth_mask = True
        C.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def over(self, stage, t):
        L, sh = self.letters, self.shape
        L.exposure = self.track("exposure", t)
        show = kit.smooth(*sh["mark"], t)
        if show > 0:
            lens = kit.lens_at(self.track, t, L.aspect)
            d = -lens.pos
            z = d @ lens.f
            x = (0.5 + .5*(d @ lens.r)/(z*lens.tan*lens.aspect))*1080*L.aspect
            y = (0.5 - .5*(d @ lens.u)/(z*lens.tan))*1080
            h = sh["height"]*1080/(2*z*lens.tan)
            k = kit.smooth(*sh["rise"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x+(cx-x)*k, y+(cy-y)*k, h+(ch-h)*k
            w = h*self.emblem["w"]
            L.put(self.emblem, x-w/2, y-h/2, colour=(1., 1., 1.), alpha=show, w=w, h=h)
        for b in self.blocks.values():
            b.draw(t, self.blocks)

    def grade(self, t):
        dawn = kit.smooth(*self.shape["rise"], t)
        return {"exposure": self.track("exposure", t),
                "glowAmount": self.cfg["grade"]["glow"]*(1.-.96*dawn)}


if __name__ == "__main__":
    kit.render("s09", Scene)

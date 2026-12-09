"""Let's Save the World, a piano-driven puzzle Earth in the ModernGL shot kit."""
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
from stars import NAMES, NINE, rgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand  # noqa: E402
from s09_flight import Flight
from s09_inscriptions import Inscriptions
from s09_reading import verify
from s09_people import Performances  # noqa: E402

EXPRESSIONS = [
    (0, ("How are you?",), ("The first phrase to peace.",), (
        "The neighbor you meet in the elevator, the friend you pass in the hallway,",
        "the grateful people who take care of and protect the neighborhood…",
        "Greet those you see every day or pass by casually with a hearfelt hello.")),
    (1, ("Thank you.", "It's all thanks to you.", "You've worked hard."), (
        "Express gratitude even for", "small efforts and acts of kindness."), (
        "Express your gratitude for the hands that prepared a warm meal for you",
        "and the kindness that drove you safely to your destination.",
        "As warm hearts come and go, happiness blooms in your familiar daily life.")),
    (3, ("It's okay. I understand.",), (
        "A phrase of forgivness", "that embraces faults."), (
        "Anyone can make mistakes. Kindly embrace those in awkward situations with generosity.",)),
    (4, ("Please, after you.",), (
        "When feeling impatient,", "take a breath and yield to others."), (
        "At the subway turnstile, supermarket checkout, or behind the wheel…",
        "try yielding first in busy situations. A moment of patience brings peace to your day.")),
]
CAMPAIGN_LINES = ("Today, achieve peace through the", "‘Words of Mother's Love.'")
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


def refine_profile(poly, steps):
    """Add a rounded midpoint to each profile segment, retaining the four corners."""
    before = np.roll(poly, 1, axis=0)
    after = np.roll(poly, -1, axis=0)
    tangent = .5*(after-before)
    chord = after-poly
    ends = np.arange(len(poly)) % steps == 0
    outgoing = np.where(ends[:, None], chord, tangent)
    incoming = np.where(np.roll(ends, -1)[:, None], chord, np.roll(tangent, -1, axis=0))
    mid = .5*(poly+after)+.10*(outgoing-incoming)
    return np.stack([poly, mid], axis=1).reshape(-1, 2)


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
                    straight = bisect_loop(poly)[1::2]
                    curved = refine_profile(poly, spec["face_steps"])[1::2]
                    collar = dict(zip(map(tuple, straight), curved))
                    ab, bc, ca = (np.array([collar.get(tuple(mid), mid) for mid in pair])
                                  for pair in ((a+b)*.5, (b+c)*.5, (c+a)*.5))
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
                lip = refine_profile(lip, spec["face_steps"])
                shoulder = refine_profile(wall+.25*bevel/R*inward, spec["face_steps"])
                wall = refine_profile(wall, spec["face_steps"])
                bridge(ring(lip, R, (.99, .13), 1, 0, 1),
                       ring(shoulder, R-.20*bevel, (.68, .74), 1, .35, 1))
                bridge(ring(shoulder, R-.20*bevel, (.68, .74), 1, .35, 1),
                       ring(wall, R-.88*bevel, (.12, .99), 1, 1, 1))
                bridge(ring(wall, R-.88*bevel, (.12, .99), 1, 0, 2),
                       ring(wall, R-depth+.50*bevel, (0, 1), 1, 1, 2))
                bridge(ring(wall, R-depth+.50*bevel, (0, 1), 1, 0, 3),
                       ring(lip, R-depth, (-.94, .36), 1, 1, 3))
                cap(face_tri, lip[::2], R-depth, 4, -1)

    vertices = np.concatenate(verts).astype("f4")
    indices = np.concatenate(faces).astype("i4")
    xyz = vertices[indices, :3]
    normals = vertices[indices, 3:6].sum(axis=1)
    backwards = np.einsum("ij,ij->i", np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0]), normals) < 0
    indices[backwards] = indices[backwards, ::-1]
    return vertices, indices, np.array(centres), np.concatenate(sources)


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
uniform vec3 waveColours[12], colours[4];
uniform int waveCount;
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
    for (int j=0;j<waveCount;j++) {
        vec4 wave = waves[j];
        float delay = (1.-clamp(dot(direction,wave.xyz),-1.,1.));
        float dt = time-wave.w-sqrt(2.*delay)/waveSpeed;
        float ripple = smoothstep(-.22,.32,dt)*(1.-smoothstep(.38,2.30,dt));
        tone += waveColours[j]*ripple*.76;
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
uniform sampler2D earthColour, earthDetail, grainTex;
uniform vec3 eye, sun, key, fill;
uniform float level, dawn, chamber, shellDim, time;

float specular(vec3 N, vec3 V, vec3 L, float roughness) {
    vec3 H=normalize(V+L);
    float nh=max(dot(N,H),0.);
    float nl=max(dot(N,L),0.);
    float nv=max(dot(N,V),.08);
    float a2=pow(roughness,4.);
    float d=nh*nh*(a2-1.)+1.;
    float smith=mix(.28,1.,sqrt(nv));
    return min(a2/max(.000006,d*d)*nl*smith,4.);
}

void main() {
    vec3 V=normalize(eye-surface);
    vec3 N=normalize(normal);
    vec3 radial=normalize(materialPoint);
    // Longitude increases to the viewer's right on the outward-facing map.
    vec2 uv=vec2(fract(.1555556-atan(radial.z,radial.x)/6.2831853),
                  .5-asin(clamp(radial.y,-1.,1.))/3.14159265);
    vec2 ux=dFdx(uv), uy=dFdy(uv);
    ux.x-=round(ux.x); uy.x-=round(uy.x);
    vec2 stock=texture(grainTex,materialPoint.xz*.62+materialPoint.y*.23).rg;
    float grain=texture(grainTex,materialPoint.zy*2.1+materialPoint.x*.47).r;
    float brushed=.78+.22*grain;
    float frontal=max(dot(N,key),0.);
    float bounced=max(dot(N,fill)*.8+.2,0.);
    float solar=max(dot(N,sun),0.);
    float rim=pow(clamp(1.-dot(N,V),0.,1.),3.5);
    vec3 cream=vec3(1.,.74,.45);
    vec3 cold=vec3(.25,.45,.89);
    vec3 litSeam=seam*seamTone;
    vec3 c;
    if(material==0){
        vec4 colourSample=textureGrad(earthColour,uv,ux,uy);
        vec3 day=pow(colourSample.rgb,vec3(1.8));
        float land=colourSample.a;
        // Geographic paint and relief are separate. The relief receives the
        // same grazing key as the neighbouring tile's metal shoulder.
        vec3 topo=textureGrad(earthDetail,uv,ux,uy).rgb;
        topo.rg=(topo.rg-.5)*.64;
        vec3 along=normalize(cross(vec3(0.,1.,0.),N)+vec3(.00001,0.,.00001));
        vec3 towardPole=cross(N,along);
        vec3 reliefN=normalize(N+(.25+.32*land)*(along*topo.r+towardPole*topo.g));
        float reliefLit=max(dot(reliefN,key),0.);
        float heights=dot(day,vec3(.29,.57,.14));
        float geology=smoothstep(.025,.63,heights);
        vec3 ocean=mix(vec3(.008,.023,.061),vec3(.024,.126,.191),smoothstep(.018,.24,day.b));
        // Fine engraved curves appear at a raking angle, with an analytic
        // footprint filter so they disappear smoothly before becoming subpixel.
        float etchAt=materialPoint.y*66.5+8.3*stock.g+1.8*sin(materialPoint.x*2.4);
        float etch=(.5+.5*cos(etchAt))*exp(-.52*pow(fwidth(etchAt),2.));
        ocean*=(.75+.28*stock.r+.19*stock.g)*(1.-.11*etch);
        vec3 continents=mix(vec3(.034,.099,.084),vec3(.47,.51,.36),geology);
        continents=mix(continents,vec3(.64,.69,.64),smoothstep(.59,.94,heights)*.77);
        continents=mix(continents,day,.23);
        vec3 base=mix(ocean,continents,land);
        float coast=clamp(4.*land*(1.-land),0.,1.);
        float rough=mix(.24,.51,land)+.12*(stock.r-.5);
        vec3 diff=vec3(.155,.193,.27)+level*(.58*reliefLit*vec3(.94,.83,.73)+.44*bounced*cold);
        diff+=dawn*solar*cream*.72;
        c=base*diff*(.84+.27*grain);
        c+=vec3(1.,.53,.21)*topo.b*(1.-smoothstep(.24,.98,frontal))*.48;
        c+=cold*(.012+.042*level)*rim;
        c+=vec3(.57,.76,.89)*specular(reliefN,V,key,rough)*(.025+.045*(1.-land))*level;
        c+=vec3(.24,.33,.48)*etch*rim*(1.-land)*.019;
        c+=cream*(.018*specular(N,V,sun,rough)+.14*solar*rim)*dawn;
        c+=coast*vec3(.17,.17,.10)*(.11+.19*level);
    } else if(material==1){
        // Light catches a polished return, then a darker band under the inlay.
        float band=(detail.y-.57)*13.;
        float groove=exp(-band*band);
        float edge=1.-smoothstep(.05,.39,detail.y);
        vec3 metal=mix(vec3(.12,.032,.009),vec3(.61,.28,.064),brushed);
        float rough=.28+.13*stock.r+.11*groove;
        c=metal*(.105+.38*frontal*level+.28*bounced+.23*solar*dawn)*(1.-.62*groove);
        c+=cream*specular(N,V,key,rough)*(.18+.21*edge)*level;
        c+=cold*.14*specular(N,V,fill,.34)*level;
        c+=cream*.40*specular(N,V,sun,.31)*dawn;
        c+=litSeam*(.34+.59*edge+.64*groove);
    } else if(material==2){
        float ply=.55+.45*smoothstep(-.53,.71,cos(43.98*detail.y+.32*grain));
        c=vec3(.127,.059,.025)*ply*(.20+.46*level*frontal+.33*chamber);
        c+=vec3(.30,.14,.045)*specular(N,V,key,.49)*.30;
        c+=litSeam*.37*smoothstep(.32,.99,detail.y);
    } else {
        // A dark-backed lining with fine lathe incisions and a warm channel around the opening.
        float concentric=cos(101.*materialPoint.y+13.*sin(materialPoint.z*.72));
        float tooling=pow(.5+.5*concentric,16.)*(.54+.46*grain);
        float rimInset=material==3?1.:0.;
        float ir=.5+.5*sin(materialPoint.x*.87 + materialPoint.y*.99 - .11*time);
        vec3 shell=mix(vec3(.079,.039,.023),vec3(.24,.107,.038),.42*ir+.25*stock.r);
        float practical=chamber*(.27+.40*ir);
        c=shell*(.21+.31*frontal*level+.28*bounced+practical)*(1.-.28*tooling);
        c+=vec3(.80,.36,.098)*(.042+practical*.43)*tooling;
        c+=cream*.16*specular(N,V,key,.48)*(.36+practical);
        c+=vec3(.85,.38,.09)*rimInset*rimInset*(.047+practical*.28);
        c+=litSeam*rimInset*(material==3?.68:.14);
    }
    o=vec4(clamp(c*shellDim,0.,24.),max(length(eye-surface),.05));
}
"""

SKY_FRAG = """#version 330
in vec2 uv;
out vec4 o;
uniform sampler2D clouds;
uniform vec3 eye, fw, rt, up, sun, readPocket;
uniform float tanfov, aspect, level, pastel, sunGain, t, radius, skyDist;
void main(){
    vec3 ray=normalize(fw+(uv.x-.5)*2.*tanfov*aspect*rt+(uv.y-.5)*2.*tanfov*up);
    // Two widely separated sky shells preserve parallax as the camera approaches the globe.
    vec3 farDir=normalize(eye+ray*123.);
    vec3 nearDir=normalize(eye+ray*52.);
    vec2 farUV=vec2(atan(farDir.z,farDir.x)*.15915494,.5+asin(farDir.y)*.31830989);
    vec2 nearUV=vec2(atan(nearDir.z,nearDir.x)*.15915494,.5+asin(nearDir.y)*.31830989);
    vec2 f=texture(clouds,farUV*vec2(1.82,2.21)+vec2(.31,.027)).rg;
    vec2 g=texture(clouds,nearUV*vec2(2.6,4.1)+.139*f+vec2(.004+t*.00005,.29)).rg;
    float mid=dot(ray,normalize(vec3(.45,1.,-.38)))+.31*(f.r-.5);
    float laneWidth=mid*3.8;
    float belt=exp(-laneWidth*laneWidth);
    float cloud=belt*pow(clamp(.54*f.g+.46*g.r,0.,1.),2.25);
    float darkLane=smoothstep(.43,.73,g.g)*belt;
    vec3 night=vec3(.0017,.00265,.0082);
    night+=cloud*(.63+.42*level)*mix(vec3(.009,.028,.069),vec3(.101,.036,.077),g.g);
    night*=1.-.48*darkLane;
    float lace=texture(clouds,nearUV*vec2(7.4,11.6)+g*.27).g;
    float ribbon=exp(-pow((mid-.08+.17*g.g)*7.,2.));
    night+=ribbon*(.045+.18*level)*pow(f.r*g.g,1.3)*mix(vec3(.038,.14,.23),vec3(.22,.082,.065),lace);
    night+=vec3(.018,.010,.028)*pow(max(0.,ray.y+.33),2.);
    float sunDist=length(ray-sun);
    vec3 corona=vec3(.62,.26,.10)*exp(-sunDist*6.3)*.69;
    corona+=vec3(1.,.61,.31)*exp(-sunDist*22.)*.79;
    corona+=vec3(1.,.87,.65)*exp(-sunDist*140.)*1.28;
    float impact=length(cross(eye,ray));
    float rim=smoothstep(radius-.07,radius+.032,impact);
    float atmosphere=rim*(.12*exp(-max(impact-radius,0.)*4.0)+.35*exp(-max(impact-radius,0.)*15.));
    float outside=smoothstep(radius+.30,radius+1.32,length(eye));
    vec3 duskRim=vec3(.021,.097,.235)*( .47+.30*level);
    vec3 sunRim=vec3(1.,.48,.15)*sunGain*exp(-sunDist*4.1);
    night+=outside*atmosphere*(duskRim+sunRim)*(1.-pastel)+sunGain*corona;
    vec2 pocket=(uv-readPocket.xy)*vec2(3.3,2.0);
    night*=1.-.41*readPocket.z*exp(-dot(pocket,pocket));
    float altitude=clamp(.22+uv.y*.50+ray.y*.38,0.,1.);
    vec3 day=mix(vec3(.73,.34,.39),vec3(.31,.43,.73),smoothstep(.10,.94,altitude));
    float fold=(altitude-.45+.075*(g.r-.5))*3.0;
    float veil=exp(-fold*fold);
    day=mix(day,vec3(.96,.73,.52),veil*(.41+.44*f.r));
    day+=vec3(.34,.16,.14)*cloud+vec3(.12,.13,.18)*smoothstep(.38,.7,g.g);
    o=vec4(clamp(mix(night,day,pastel),0.,24.),max(skyDist,.05));
}
"""

AIR_FRAG = """#version 330
in vec2 uv;
out vec4 o;
uniform sampler2D src, cloudTex;
uniform sampler3D vapour;
uniform vec2 sunAt;
uniform vec3 eye, fw, rt, up, source;
uniform float tanfov, cloudLight, pastel;
uniform float gain, skyDistance, aspect, t;
void main() {
    vec2 dir=(sunAt-uv);
    vec2 scaled=dir*vec2(aspect,1.);
    float d=length(scaled);
    float shoulder=exp(-d*3.8);
    float blocker=0.;
    float scatter=0.;
    for (int i=1; gain>.012 && i<=10; ++i) {
        float k=float(i)/10.;
        vec2 at=uv+dir*k*.92;
        vec4 px=texture(src,at);
        float sky=smoothstep(skyDistance*.65,skyDistance*.94,px.a);
        float gold=clamp(px.r-.55*px.b,0.,1.);
        scatter+=sky*(.12+.72*gold)*(1.-k*.45);
        blocker+=1.-sky;
    }
    float lane=texture(cloudTex,uv*vec2(2.4,1.75)+vec2(t*.0008,.71)).r;
    float beams=abs(sin(atan(scaled.y,scaled.x)*5.+.56))*lane;
    float feather=.21+.60*beams;
    vec3 light=vec3(1.,.61,.32)*scatter*.10*shoulder*feather;
    light*=.68+.32*smoothstep(2.,7.,blocker);
    // March emissive dust behind the sculpture. The shell and the moving pieces
    // occlude it, so the view through a vacant socket reaches the same world.
    float depth=texture(src,uv).a;
    float farField=smoothstep(skyDistance*.54,skyDistance*.96,depth);
    vec3 mist=vec3(0.);
    if (farField>.01 && cloudLight>.03) {
        vec3 view=normalize(fw+(uv.x-.5)*2.*tanfov*aspect*rt+(uv.y-.5)*2.*tanfov*up);
        float tau=1.;
        for (int i=0; i<10; i++) {
            float stepDist=14.+float(i)*3.1;
            vec3 p=eye+view*stepDist;
            vec3 drift=vec3(.0035*t,.014*t,-.009*t);
            vec3 q=(p+drift)*vec3(.086,.123,.091);
            vec2 n=texture(vapour,q).rg;
            vec2 f=texture(vapour,q*2.07+vec3(.13,.29,.4)).rg;
            float band=exp(-abs(p.y+.27*p.x-.24*p.z+1.8+4.*(n.g-.5))*.27);
            float density=smoothstep(.38,.73,n.r*.73+f.r*.27)*band;
            float folds=smoothstep(.22,.72,n.g*.64+f.g*.36);
            float solar=pow(max(dot(view,source),0.),9.0);
            vec3 hue=mix(vec3(.033,.055,.146),vec3(.146,.049,.118),folds);
            hue+=vec3(.40,.19,.072)*solar*gain;
            hue=mix(hue,vec3(.34,.21,.34),pastel*.65);
            mist+=hue*density*tau*.37;
            tau*=1.-density*.26;
        }
    }
    vec3 haze=light*gain+mist*farField*cloudLight;
    if (any(isnan(haze)) || any(isinf(haze))) discard;
    o=vec4(clamp(haze,0.,24.),0.);
}
"""

STREAM_VERT = """#version 330
uniform mat4 vp;
uniform vec3 rt, up, fw, tint;
uniform vec4 window;
uniform float t, kind;
out vec2 arc;
out vec3 ink;
out float strength;

void main(){
    int ring=gl_InstanceID/3;
    int strand=gl_InstanceID%3;
    float row=float(ring);
    float braid=float(strand)-1.;
    float side=gl_VertexID%2==0?-1.:1.;
    float u=float(gl_VertexID/2)/192.;
    float life=clamp((t-window.x)/(window.y-window.x),0.,1.);
    float sweep=smoothstep(0.,.58,life);
    float surge=smoothstep(0.,.55,life)*(1.-smoothstep(.52,1.,life));
    vec3 p;
    if (kind < .5) {
        float seed=window.z+row*.407;
        float phi=(u-.5)*mix(2.35,3.75,sweep)+seed+.18*life;
        float turn=window.w+row*.29;
        vec3 a=vec3(cos(turn),.27*sin(row*1.4),sin(turn));
        vec3 b=normalize(cross(a,vec3(.11,.95,.30)));
        a=normalize(a);
        vec3 axis=normalize(cross(a,b));
        float width=(.082+.21*surge)*sin(3.14159*u);
        float spread=sin(2.*phi+row*.78-1.7*life);
        float offset=(.09+.29*sweep)*sin(3.14159*u)+.19*spread;
        float r=3.16+offset+.21*row+.064*braid*sin(14.*u+row);
        p=(a*cos(phi)+b*sin(phi))*r +
            axis*(.32*sin(phi-row)+.24*row + width*(side+braid*.58));
        strength=surge*(.26+.74*sin(3.14159*u))/(1.+.42*row);
        strength*=.76+.24*abs(braid);
        ink=mix(tint,vec3(1.,.78,.52),.23+smoothstep(0.,1.,u)*.36);
    } else {
        float hand=ring==0?-1.:1.;
        float theta=6.283185*u;
        float x=16.*pow(abs(sin(theta)),3.)*sign(sin(theta))*.138;
        float y=(13.*cos(theta)-5.*cos(2.*theta)-2.*cos(3.*theta)-cos(4.*theta)+2.2)*.178;
        float slack=1.-smoothstep(0.,.72,life);
        vec3 heart=vec3(x+hand*(2.28+.22*y+2.05*slack),
                        .28+y+braid*.039*cos(theta*5.),
                        .49-abs(x)*.38+braid*.058*sin(theta*3.));
        float width=(.018+.028*surge)*(1.+.22*cos(theta*6.));
        heart.z+=side*width;
        p=rt*heart.x+up*(heart.y+side*width*.72)-fw*heart.z;
        float draw=smoothstep(u-.14,u+.02,min(1.1,life*2.22-.09*row));
        strength=(1.-smoothstep(.88,1.,life))*draw*(.34+.38*sin(theta*.5));
        ink=mix(vec3(1.,.18,.31),vec3(1.,.60,.22),float(ring==1));
    }
    arc=vec2(u,side);
    gl_Position=vp*vec4(p,1.);
}
"""

STREAM_FRAG = """#version 330
in vec2 arc;
in vec3 ink;
in float strength;
out vec4 o;
uniform float t;
void main(){
    float width=abs(arc.y);
    float edge=1.-smoothstep(.54,1.,width);
    float fold=arc.y-.16*sin(24.*arc.x-.47*t);
    float veil=.23*exp(-fold*fold*5.4);
    float filament=.60*exp(-fold*fold*105.);
    float shimmer=.70+.30*pow(.5+.5*cos(32.*arc.x-.68*t+5.*arc.y),2.);
    float tips=smoothstep(0.,.17,arc.x)*(1.-smoothstep(.83,1.,arc.x));
    vec3 hue=mix(ink,vec3(1.,.89,.72),.26*filament);
    o=vec4(hue*(veil+filament)*edge*strength*shimmer*tips,0.);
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
    float physical=mix(.022,.019,isDust)*(1.+2.6*pow(s,10.0));
    float pixels=pxScale*physical/max(d,.5);
    gl_PointSize=clamp(pixels*4.0,1.,11.);
    float pulse=.91+.09*sin(.43*t+100.*s+p.x);
    intensity=alpha*min(1.,pow(pixels,1.2))*pulse*(.17+.17*level+.33*pow(s,10.));
    intensity*=mix(1.,.12,pastel)*(1.-.35*isDust);
    tint=mix(vec3(.46,.69,.98),vec3(1.,.70,.45),smoothstep(.36,.72,s));
    soft=.30+.40*isDust;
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
uniform float t, pxScale, spin, heartAt, heartEnd, emblemAt, emblemEnd, pastel, shell, markBlend;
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
    intensity*=mix(.30,1.,min(1.,r))*(1.-pastel*.82)*(1.-markBlend);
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


LETTER_THREAD_VERT = """#version 330
uniform mat4 vp;
uniform vec3 origin, tip, above;
uniform float reach, weight;
out float along;
out float edge;
void main() {
    along=float(gl_VertexID/2)/48.;
    edge=gl_VertexID%2==0?-1.:1.;
    float u=along*reach, left=1.-u;
    vec3 bow=mix(origin,tip,.53)-above*.61;
    vec3 point=left*left*origin+2.*left*u*bow+u*u*tip;
    point+=above*edge*weight*(.35+.65*u);
    gl_Position=vp*vec4(point,1.);
}
"""

LETTER_THREAD_FRAG = """#version 330
in float along, edge;
uniform vec3 accent;
uniform float energy;
out vec4 o;
void main() {
    float tail=.12*smoothstep(.04,.48,along);
    float tip=.76*exp(-pow((1.-along)*13.,2.));
    o=vec4(accent*(tail+tip)*(1.-smoothstep(.12,1.,abs(edge)))*energy,0.);
}
"""


HEART_TIP_VERT = """#version 330
uniform mat4 vp;
uniform vec3 centre, across, above;
out vec2 uv;
void main() {
    const vec2 quad[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(-1,1),
                                vec2(-1,1),vec2(1,-1),vec2(1,1));
    uv=quad[gl_VertexID];
    gl_Position=vp*vec4(centre+uv.x*across+uv.y*above,1.);
}
"""

HEART_TIP_FRAG = """#version 330
in vec2 uv;
uniform vec3 accent;
uniform float energy;
out vec4 o;
void main() {
    vec2 p=uv*1.52-vec2(0.,.12);
    float a=dot(p,p)-1.;
    float h=a*a*a-p.x*p.x*p.y*p.y*p.y;
    float heart=1.-smoothstep(-.09,.14,h);
    float gleam=exp(-8.*dot(uv-vec2(-.24,.23),uv-vec2(-.24,.23)));
    o=vec4(accent*(.60*heart+.24*exp(-2.*dot(uv,uv)))*energy
           +vec3(1.,.85,.70)*gleam*heart*.52*energy,0.);
}
"""


class ExpressionLight:
    """In-world seam light. The lettering is composited in Remotion."""
    def __init__(self, stage, track, seams):
        seams = normalize(seams)
        C = stage.ctx
        self.trace = C.program(vertex_shader=LETTER_THREAD_VERT, fragment_shader=LETTER_THREAD_FRAG)
        self.ribbon = C.vertex_array(self.trace, [])
        self.heart = C.program(vertex_shader=HEART_TIP_VERT, fragment_shader=HEART_TIP_FRAG)
        self.heart_quad = C.vertex_array(self.heart, [])
        self.cues = []
        for index,schedule in enumerate(verify(EXPRESSIONS)):
            x,y=schedule["anchor"]
            pages=schedule["pages"]
            meaning=next(p for p in pages if p["kind"]=="meaning")
            beat=meaning["beat"]
            ref=kit.lens_at(track,beat[0],stage.W/stage.H)
            side=-1 if x<960 else 1
            directs=rotate_y(seams,math.radians(track("turn",beat[0])))
            sight=kit.unit(ref.pos*.63+ref.r*side*5.4+ref.u*.28)
            seam=seams[np.argmax(directs@sight)]
            self.cues.append((index,x,y,580.,seam,pages,beat))

    def dark_pocket(self, t):
        for _, x, y, _, _, pages, _ in self.cues:
            begin,end=pages[0]["beat"][0]-.65,pages[-1]["beat"][3]+.65
            if begin<t<end:
                fade=kit.smooth(begin,begin+.65,t)*(1.-kit.smooth(end-.65,end,t))
                current=next((page for page in pages
                              if page["beat"][0]<=t<=page["beat"][3]),None)
                if current and current["anchor"]:
                    px,py=current["anchor"]
                    ease=kit.smooth(current["beat"][0],current["beat"][1],t)
                    x,y=x+(px-x)*ease,y+(py-y)*ease
                return x/1920,1-y/1080,fade
        return .5,.5,0.

    def draw(self, stage, lens, t, spin, radius, performers):
        for index,x,y,width,seam,_,beat in self.cues:
            enter,ready,fade,leave=beat
            enter-=.84
            if not enter<=t<ready+.55:
                continue
            accent = rgb(NINE[EXPRESSIONS[index][0]])
            rise = kit.smooth(enter,ready,t)
            flow = math.sin(math.pi*rise)**2
            pitch = 2*lens.tan*lens.focus/1080
            plane = lens.pos+lens.f*lens.focus+lens.r*((x-540*lens.aspect)*pitch)
            plane += lens.u*((540-y)*pitch)
            toward = 1 if x < 960 else -1
            target = plane+lens.r*toward*(width*.5+21)*pitch-lens.u*.23
            world_seam=performers.palm_origin(index,t)
            if world_seam is None:
                world_seam=rotate_y(seam*radius*1.018,spin)
            reach = .13+.87*rise
            elbow = (world_seam+target)*.5-lens.u*.61
            leading = (1-reach)**2*world_seam+2*(1-reach)*reach*elbow+reach**2*target
            C = stage.ctx
            C.enable(gl.BLEND | gl.DEPTH_TEST)
            C.blend_func = (gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
            stage.ms.depth_mask = False
            energy=(flow+.10*kit.smooth(.90,1.,rise))*(1.-kit.smooth(ready,ready+.55,t))
            kit.put(self.trace,vp=lens.vp,origin=tuple(world_seam),tip=tuple(target),above=tuple(lens.u),
                    reach=reach,weight=.037,accent=tuple(accent),energy=energy)
            self.ribbon.render(gl.TRIANGLE_STRIP,vertices=98)
            if flow > .003:
                size = pitch*(21+9*flow)
                kit.put(self.heart,vp=lens.vp,centre=tuple(leading),across=tuple(lens.r*size),
                        above=tuple(lens.u*size),energy=flow,accent=tuple(accent))
                self.heart_quad.render(gl.TRIANGLES,vertices=6)
            stage.ms.depth_mask = True
            C.disable(gl.BLEND)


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
        self.scatter = stage.screen(AIR_FRAG)
        # The broad optical volume can be sampled at quarter size. The mesh,
        # engraved surfaces, lettering and final grade stay at the output size.
        self.air_image, self.air_target = stage._target(stage.W//4, stage.H//4)
        self.stream_p = ctx.program(vertex_shader=STREAM_VERT, fragment_shader=STREAM_FRAG)
        self.stream = ctx.vertex_array(self.stream_p, [])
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
        tile, _, distance, side, below = spec["foreground"]
        opening = kit.lens_at(self.track, 0., 16/9)
        staging = opening.pos+distance*opening.f+side*opening.r-below*opening.u
        self.foreground = (tile, staging, staging+np.array([.4, -1.02, -1.81]))
        anchors = [7, 12, 4, 20]
        self.table[2, :, 3] = np.argmax(self.directions @ self.directions[anchors].T, axis=1)
        for tile, _, _, expression in spec["placements"]:
            self.table[2, tile, 3] = expression
        self.palette = np.asarray([rgb(NINE[x[0]]) for x in EXPRESSIONS], "f4")
        self.puzzle["colours"].write(self.palette.tobytes())
        self.people = Performances(stage, self.track, spec.get("performances", ()), self.palette)
        self.flight=Flight(stage,self.people)
        self.inscriptions=Inscriptions(stage,[NAMES[x[0]] for x in EXPRESSIONS],self.palette)

        self.earth_colour, self.earth_detail = self.earth_maps(ctx, spec["map_size"])
        noise = np.stack([kit.fractal_noise((256, 512), 2.2, shape["seed"]),
                          kit.fractal_noise((256, 512), 2.5, shape["seed"]+1)], axis=-1)
        clouds = ctx.texture((512, 256), 2, (noise*255).astype("u1").tobytes(), dtype="f1")
        clouds.build_mipmaps()
        self.clouds = clouds
        cloud_shape = (64, 64, 64)
        cloud_bands = np.stack([kit.fractal_noise(cloud_shape, slope, shape["seed"]+offset)
                                for slope, offset in [(2.6, 9), (2.95, 10)]], axis=-1)
        self.vapour = ctx.texture3d(cloud_shape, 2, (cloud_bands*255).astype("u1").tobytes())
        self.vapour.filter = (gl.LINEAR, gl.LINEAR)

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
        self.expression_light = ExpressionLight(stage, self.track, seams)
        print(f"Song 9: {size} layered pieces, {len(tris):,} triangles", flush=True)

    @staticmethod
    def earth_maps(ctx, width):
        size = (width, width//2)

        def read(name, mode):
            with Image.open(ROOT / "assets" / "earth" / name) as src:
                return np.asarray(src.convert(mode).resize(size, Image.Resampling.LANCZOS))

        day = read("day_8192.jpg", "RGB")
        land = read("land_4096.png", "L")
        packed = np.dstack([day, land])
        colour = ctx.texture(size, 4, packed.tobytes(), dtype="f1")
        lum = (day @ np.array([.27, .54, .19], "f4")) / 255.
        east = .3*(np.roll(lum, -1, axis=1)-np.roll(lum, 1, axis=1))
        east += .7*(np.roll(lum, -2, axis=1)-np.roll(lum, 2, axis=1))
        rows = np.arange(size[1])
        north = .5*(lum[np.maximum(rows-1, 0)]-lum[np.minimum(rows+1, rows[-1])])
        north += .5*(lum[np.maximum(rows-2, 0)]-lum[np.minimum(rows+2, rows[-1])])
        night = read("night_4096.jpg", "RGB")
        city = .9*(night[..., 0].astype("f4")/255.)**2.35
        city += .23*(night[..., 1].astype("f4")/255.)**2.35
        encoded = np.dstack([.5+east/.64, .5+north/.64, city, np.zeros_like(city)])
        encoded = np.round(np.clip(encoded, 0, 1)*255).astype("u1")
        detail = ctx.texture(size, 4, encoded.tobytes(), dtype="f1")
        for tex in (colour, detail):
            tex.repeat_y = False
            tex.build_mipmaps()
        return colour, detail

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

    def update_pieces(self, t, spin):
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
        tile, staging, low_path = self.foreground
        if t < self.placed[tile]:
            first_move = self.spec["foreground"][1]
            settle_in = kit.smooth(first_move, self.placed[tile], t)
            pin = self.table[1, tile, :3]
            start = rotate_y(staging+np.array([.14*math.sin(.21*t), .10*math.sin(.18*t), 0]), -spin)
            control = rotate_y(low_path, -spin)
            w = 1.-settle_in
            position = w*w*start+2.*w*settle_in*control+settle_in**2*pin
            self.table[0, tile, :3] = position-pin
            self.table[0, tile, 3] = w*(.39+.18*math.sin(.19*t))
            self.table[1, tile, 3] = .81+.19*settle_in
        giving, move, aside, return_at, done, width = self.spec["concession_yield"]
        if move < t < done:
            open_space = kit.smooth(move,aside,t)*(1.-kit.smooth(return_at,done,t))
            self.table[0,giving,:3] += width*open_space*self.lateral[giving]
            self.table[0,giving,3] += .32*open_space
        self.poses.write(self.table.tobytes())
        waves = np.zeros((12, 4), "f4")
        tones = np.zeros((12, 3), "f4")
        count = 0
        for i, entries in enumerate(self.waves):
            for at, tile in entries:
                if at-.22 <= t <= at+self.spec["wave_life"]:
                    waves[count, :3], waves[count, 3] = self.directions[tile], at
                    tones[count] = self.palette[i]
                    count += 1
        return waves, tones, count

    def lens(self, t, aspect, jitter):
        # Keep the coastline and foil pinstripes in place between shutter samples.
        track = self.track
        on_people = self.people.focus(t)
        focus = (1. - on_people) * track("focus", t) + on_people * 4.36
        pos, look = np.array(track("pos", t)), np.array(track("look", t))
        if on_people > 0.:
            i = self.people.active(t)
            origin, across, facing = self.people.transforms[i]
            beat = self.people.takes[i]
            # A lateral dolly towards a two-shot. Pivot back towards the acting area
            # as the lens closes so that the expression's half of the frame stays open.
            time = np.clip((t-beat.start)/(beat.stop-beat.start),0.,1.)
            slide = (.12-.24*time)*across
            pos += on_people*(slide + kit.unit(look-pos)*.61)
            look += on_people*(slide*.25+across*beat.side*.35 + np.array([0.,-.035,0.]))

        base=kit.Lens(pos,look,track("fov",t)-1.4*on_people,focus,
                      track("blur",t),aspect,roll=track("roll",t))
        return self.flight.lens(base,t)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx
        level, dawn = self.look("level", t), self.look("dawn", t)
        sh = self.shape
        pastel = kit.smooth(sh["rise"][0]-.35, sh["rise"][1], t)
        rebuilt = kit.smooth(*self.spec["sunrise"], t)
        shell = 1.-.999*kit.smooth(sh["emblem"][0], sh["emblem"][1]+.2, t)
        radius = self.spec["radius"]
        theta = math.radians(self.track("turn", t))
        # Hold the shell in the eclipse while the foreground title is in focus.
        # The bevels return to full light as the song title leaves.
        title_clear = .34+.66*kit.smooth(*self.spec["title_clear"], t)
        sun, gain = self.sun(lens, t, rebuilt, dawn, pastel)
        entry, exit_ = self.spec["windows"]
        chamber = kit.smooth(entry-8.8, entry+2.2, t)*(1.-kit.smooth(exit_-6.7, exit_+5.3, t))
        camera = kit.lens_values(lens)
        self.clouds.use(3)
        C.disable(gl.DEPTH_TEST)
        kit.put(self.sky[0], **camera, clouds=3, sun=tuple(sun), level=level,
                pastel=pastel, sunGain=gain, t=t, radius=radius*shell, skyDist=180.,
                readPocket=self.expression_light.dark_pocket(t))
        self.sky[1].render(vertices=3)
        C.enable(gl.DEPTH_TEST)
        if shell > .003:
            self.earth_colour.use(0)
            self.earth_detail.use(1)
            self.poses.use(4)
            waves, tones, count = self.update_pieces(t, theta)
            self.puzzle["waves"].write(waves.tobytes())
            self.puzzle["waveColours"].write(tones.tobytes())
            key = kit.unit(.44*kit.unit(lens.pos) + np.array([-0.81, 0.63, .23]))
            fill = kit.unit(.42*kit.unit(lens.pos) + np.array([.57, .17, -.81]))
            kit.put(self.puzzle, **camera, earthColour=0, earthDetail=1, grainTex=3,
                    poses=4, time=t, spin=theta, shrink=shell, waveSpeed=self.spec["wave_speed"],
                    waveCount=count,
                    level=level, allLit=rebuilt*(.44+.56*gain), seamLevel=level,
                    dawn=gain, sun=tuple(sun), key=tuple(key), fill=tuple(fill), chamber=chamber,
                    shellDim=(1.-.77*self.people.focus(t))*title_clear*(1.-.58*kit.smooth(sh["emblem"][0], sh["emblem"][1], t)))
            C.enable(gl.CULL_FACE)
            self.globe.render()
            C.disable(gl.CULL_FACE)
        self.people.draw(lens, t)
        C.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        stage.ms.depth_mask = False
        point = dict(**camera, t=t, pxScale=stage.H/(2*lens.tan), pastel=pastel, level=level)
        kit.put(self.stars_p, **point)
        self.stars.render(gl.POINTS)
        self.draw_filaments(lens, t)
        if t > sh["heart"][0] and pastel < .9999:
            kit.put(self.actors_p, **{**point, "up": (0., 1., 0.)}, right=self.right,
                    forward=self.forward, heartAt=sh["heart"][0], heartEnd=sh["heart"][1],
                    emblemAt=sh["emblem"][0], emblemEnd=sh["emblem"][1], spin=theta, shell=shell,
                    markBlend=kit.smooth(sh["mark"][0], sh["rise"][0]+.5, t))
            self.actors.render(gl.POINTS)
        stage.ms.depth_mask = True
        C.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.expression_light.draw(stage,lens,t,theta,radius,self.people)
        self.flight.landscape(stage,lens,t)
        self.flight.props(stage,lens,t)

    def over(self,stage,t):
        self.inscriptions.draw(stage,self.lens(t,stage.W/stage.H,(0.,0.)),t,self.look("level",t))

    def draw_filaments(self, lens, t):
        # Arc sheets sit at different depths. The real shell occludes their far sides.
        for start, end, hand, tilt, bands, expression in self.spec["filaments"]:
            if start < t < end:
                tone = rgb(NINE[EXPRESSIONS[expression][0]])
                if expression == 3:
                    tone = .72*np.array([1., .62, .29])+.28*tone
                kit.put(self.stream_p, vp=lens.vp, tint=tuple(tone), t=t, kind=0.,
                        window=(start, end, hand, tilt))
                self.stream.render(gl.TRIANGLE_STRIP, vertices=386, instances=3*bands)
        start, end = self.shape["heart"][0]+.6, self.shape["emblem"][0]+1.5
        if start < t < end:
            kit.put(self.stream_p, vp=lens.vp, rt=self.right, up=(0., 1., 0.),
                    fw=tuple(-np.asarray(self.forward)), t=t, kind=1.,
                    window=(start, end, 0., 0.))
            self.stream.render(gl.TRIANGLE_STRIP, vertices=386, instances=6)

    def sun(self, lens, t, rebuilt, dawn, pastel):
        # Start behind the shell. At the last cue the visible photosphere clears its edge.
        reach = 3.18 * rebuilt
        direction = kit.unit(-lens.pos+lens.r*(-1.48-reach*.66)+lens.u*(1.06+reach*.35))
        strength = (.13*dawn+1.28*rebuilt)*(1.-.93*kit.smooth(226., 250., t))*(1.-pastel)
        return direction, strength

    def air(self, stage, lens, t):
        rebuilt = kit.smooth(*self.spec["sunrise"], t)
        pastel = kit.smooth(self.shape["rise"][0]-.35, self.shape["rise"][1], t)
        sun, gain = self.sun(lens, t, rebuilt, self.look("dawn", t), pastel)
        level = self.look("level", t)
        cloud_light = (.10+.33*min(level, 1.65))*(1.-.68*pastel)
        z = max(.1, sun @ lens.f)
        at = (.5+.5*(sun @ lens.r)/(z*lens.tan*lens.aspect),
              .5+.5*(sun @ lens.u)/(z*lens.tan))
        stage.hdr.use(0)
        self.clouds.use(3)
        self.vapour.use(5)
        stage.run(self.scatter, self.air_target, src=0, cloudTex=3, vapour=5,
                  sunAt=at, source=tuple(sun), gain=gain*.89, cloudLight=cloud_light,
                  skyDistance=180., pastel=pastel, t=t, **kit.lens_values(lens))
        self.air_image.use(0)
        stage.ctx.enable(gl.BLEND)
        stage.ctx.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        stage.run(stage.p_copy, stage.hdr_fbo, src=0)
        stage.ctx.disable(gl.BLEND)

    def grade(self, t):
        dawn = kit.smooth(*self.shape["rise"], t)
        noon = kit.smooth(*self.spec["sunrise"], t)*(1.-kit.smooth(226., 243., t))
        return {"exposure": self.track("exposure", t),
                "glowAmount": self.cfg["grade"]["glow"]*(1.+.21*noon)*(1.-.96*dawn)}


if __name__ == "__main__":
    if "--plate-only" in sys.argv:
        sys.argv.remove("--plate-only")
        kit.render("s09", Scene)
    else:
        from s09_composite import render
        render(Scene, EXPRESSIONS, CAMPAIGN_LINES, NAMES, NINE, brand.logo_rgba)

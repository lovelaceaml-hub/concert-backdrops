"""Two bronze and enamel performers on a piece of the Song 9 puzzle world."""
from dataclasses import dataclass
import math

import moderngl as gl
import numpy as np

import kit
from p3d.actor import Actor
from p3d.assets import Rig
from p3d.cloth import skirt
import s09_firelight as firelight

VERT = """#version 330
in vec3 p;
in vec3 n;
in vec3 rest;
in vec2 dress;
uniform mat4 vp;
uniform vec3 eye, fw, origin, across, facing;
out vec3 N, W, Q, local;
out vec2 cloth;
out float Z;
void main() {
    mat3 basis = mat3(across,vec3(0,1,0),facing);
    W = origin + basis*p;
    N = basis*n;
    Q = rest;
    local = p;
    cloth = dress;
    Z = dot(W-eye,fw);
    gl_Position = vp*vec4(W,1.);
}"""

FRAG = """#version 330
in vec3 N, W, Q, local;
in vec2 cloth;
in float Z;
uniform vec3 eye, key, bounce, dye, accent, skin;
uniform vec4 feet;
uniform float appear, cue, coatHem;
uniform int surface;
out vec4 frag;

float hash(vec3 x) {
    vec3 q=fract(x*.1031);
    q+=dot(q,q.zyx+31.32);
    return fract((q.x+q.y)*q.z);
}
float gaussian(vec2 p,vec2 c,vec2 r) {
    vec2 u=(p-c)/r;
    return exp(-dot(u,u));
}
float band(float x,float width) {
    return 1.-smoothstep(width,width+.012,abs(x));
}
vec3 unit(vec3 x) {
    return x*inversesqrt(max(dot(x,x),1e-9));
}
void main() {
    if ((surface==3 && local.y>coatHem) || appear < hash(floor(Q*270.))) discard;
    vec3 n=unit(N), v=unit(eye-W), h=unit(key+v);
    float direct=max(0.,dot(n,key)), indirect=max(0.,dot(n,bounce));
    float rim=pow(max(0.,1.-dot(n,v)),2.7);
    float grit=hash(floor(Q*370.));
    vec3 albedo;
    float sheen, rough, occlusion=1., inset=0.;
    if (surface==0) {
        // A raised gold apron, inset enamel and hairline tooling marks.
        float r=length(local.xz*vec2(1.,1.6));
        float metal=max(1.-smoothstep(-.15,-.10,local.y),band(r-2.04,.011));
        float ring=max(band(r-1.22,.006),band(r-1.29,.004));
        float grout=band(local.x+.15*sin(local.z*5.),.012);
        inset = max(ring*.17,grout*.34)*(1.-smoothstep(.75,1.40,r));
        albedo=mix(dye*(.68+.34*grit),vec3(.24,.11,.030),metal);
        albedo=mix(albedo,accent*.63 + vec3(.13,.060,.017),inset);
        occlusion=1.-.63*max(gaussian(local.xz,feet.xy,vec2(.23,.20)),
                            gaussian(local.xz,feet.zw,vec2(.24,.19)));
        rough=mix(70.,34.,metal);
        sheen=mix(.11,.65,metal);
    } else if (surface==2) {
        albedo=mix(vec3(.45,.22,.06),vec3(.70,.40,.14),clamp(local.y*9.+.5,0.,1.));
        rough=74.;
        sheen=.61;
        inset=.21*smoothstep(.05,.10,local.y);
    } else if (surface==4 || surface==5) {
        float laid=sin(local.y*53.+sin(local.x*77.)*.26);
        albedo=(surface==4?vec3(.067,.086,.13):vec3(.42,.23,.074))*(.86+.10*laid+.09*grit);
        rough=surface==4?39.:83.;
        sheen=surface==4?.22:.61;
        inset=surface==4?.02:.11;
    } else {
        float fabric=clamp(cloth.x,0.,1.);
        float hair=clamp(cloth.y,0.,1.);
        float grain=.9+.11*sin(250.*Q.y+6.*sin(Q.x*77.))+.04*(grit-.5);
        float seam=band(abs(Q.x)-.078-.023*sin(Q.y*8.),.005)
            *smoothstep(.76,1.0,Q.y)*(1.-smoothstep(1.34,1.43,Q.y))*step(.01,Q.z);
        float collar=band(Q.y-1.34+abs(Q.x)*.67,.010)*smoothstep(.09,.14,Q.z);
        vec3 embroidery=mix(dye*grain,accent*.28+dye*.75,min(.96,.62*seam+.54*collar));
        if (surface==3) collar=band(Q.y,.025);
        embroidery=mix(embroidery,vec3(.29,.15,.059),.52*collar);
        embroidery=mix(embroidery,vec3(.035,.047,.064),smoothstep(1.02,1.85,cloth.x));
        albedo=mix(skin*(.94+.08*grit),embroidery,fabric);
        albedo=mix(albedo,vec3(.065,.029,.021)*(.80+.25*grit),hair);
        rough=mix(47.,25.,fabric);
        sheen=mix(.23,.14,fabric);
    }
    float spec=pow(max(0.,dot(n,h)),rough);
    vec3 color=albedo*(vec3(.18,.24,.36)+vec3(1.65,1.19,.75)*direct+
                 vec3(.23,.42,.67)*indirect)*occlusion;
    color+=vec3(1.,.73,.43)*sheen*spec;
    color+=accent*(rim*(surface==0?.035:.07+cue*.22)+inset*(.2+cue*.59));
    if(surface==6) {
        // Matte opaque fabric, single hem, broad light. No sparkling anatomy on the coat.
        float hem=band(cloth.x-.060,.008);
        float collar=band(cloth.x-.960,.010);
        float weave=.5+.5*cos(cloth.y*190.*6.283)*cos(cloth.x*97.*6.283);
        float wave=(1.-smoothstep(.02,.46,cloth.x))*(.5+.5*cos(cloth.y*50.265));
        color=dye*(.43+.73*direct+.25*indirect)*(.93+.052*weave+.12*wave)
             +vec3(.39,.22,.10)*(.64*hem+.45*collar)+.062*rim;
    } else if(surface==1 || surface==3) {
        // A midnight interior gives the pin lights, knuckles and profiles breathing room.
        float contour=pow(clamp(1.-abs(dot(n,v)),0.,1.),4.);
        float weave=.5+.5*sin(Q.y*239.+5.*sin(Q.x*19.+Q.z*11.));
        float gilt=pow(weave,9.)*(.05+.45*contour);
        color=color*.52+vec3(.045,.061,.086)+vec3(1.,.67,.34)*(gilt+contour*.40);
    } else if(surface==4 || surface==5) {
        color *= surface==4?.91:.73;
    } else if(surface==0) {
        float spokes=pow(.5+.5*cos(atan(local.z*1.6,local.x)*64.),32.);
        float rimBand=1.-smoothstep(.16,.22,abs(length(local.xz*vec2(1.,1.6))-1.86));
        color=color*.70 + vec3(.25,.16,.075)*spokes*rimBand;
    }
    frag=vec4(clamp(color,0.,24.),max(.05,Z));
}"""


@dataclass(frozen=True)
class Take:
    start: float
    stop: float
    reference: float
    side: float
    beat: float
    color: tuple


class Mesh:
    def __init__(self, ctx, program, vertices, indices):
        self.vertices = np.asarray(vertices, dtype="f4")
        self.buffer = ctx.buffer(self.vertices.tobytes(), dynamic=True)
        indices = np.asarray(indices, dtype="i4")
        self.indices = indices
        self.vao = ctx.vertex_array(
            program, [(self.buffer, "3f 3f 3f 2f", "p", "n", "rest", "dress")],
            index_buffer=ctx.buffer(indices.tobytes()),
        )

    def update(self, points, normals):
        self.vertices[:, :3] = points
        self.vertices[:, 3:6] = normals
        self.buffer.write(self.vertices.tobytes())


def object_mesh(ctx, program, mesh, depth_scale=1.):
    vertices, indices = mesh
    pts = vertices[:, :3].copy()
    pts[:, 2] *= depth_scale
    normals = vertices[:, 3:6].copy()
    normals[:, 2] /= depth_scale
    return Mesh(ctx, program, np.column_stack((pts, normals, pts, np.zeros((len(pts), 2)))), indices)


def arch_profile(path, radius, sides):
    depth = np.broadcast_to((0.,0.,1.),path.shape)
    tangent = np.gradient(path,axis=0)
    inward = np.cross(depth,tangent)
    inward /= np.linalg.norm(inward,axis=1,keepdims=True)
    angle = np.linspace(0.,math.tau,sides+1)
    profile = radius*np.column_stack((np.cos(angle),np.sin(angle)))
    return kit.sweep(path,depth,inward,[profile])


def person_mesh(ctx, program, rig):
    rest = rig.verts0
    region = rig.bone_region[rig.vert_bone]
    cloth = np.isin(region, [2, 3, 4, 6, 7, 8, 9]).astype(float)
    cloth[region >= 7] += .86
    head = rig.head_centre
    scalp = np.asarray((rest[:, 1] > head[1]+.038)
                      | ((rest[:, 2] < head[2]+.009) & (rest[:, 1] > head[1]-.046)), dtype=float)
    hair = scalp * (region == 0)
    surface = np.column_stack((rest, rig.normals0, rest, cloth, hair))
    offset = np.isin(region, [2,3,4,6,7,8,9]) * .015 + hair*.012
    offset += (region == 3) * .011 + (region == 8)*.016
    # Head, neck, hands and limbs stay on the existing rig. Never render or sample
    # any original torso or pelvis triangle, even during the staggered dissolve.
    h=rest[:,1]/rig.height
    centre=(abs(rest[:,0])<rig.height*.135)&(h>.44)&(h<.84)
    covered=np.isin(region,[2,6])|centre
    tri=rig.tris.reshape(-1,3)
    tri=tri[~np.any(covered[tri],axis=1)]
    return Mesh(ctx, program, surface, tri), offset


class Tailoring:
    def __init__(self, ctx, program, rig, long):
        pattern = skirt(rig, top=.57 if long else .556, hem=.31 if long else .59,
                        flare=1.54 if long else 1.16, cols=72, rows=27, margin=.014,
                        open_front=not long)
        self.root = rig.idx["root"]
        self.legs = rig.idx["upperleg01.L"], rig.idx["upperleg01.R"]
        self.rest = pattern.rest
        if pattern.closed:
            self.rest = np.concatenate([self.rest, self.rest[:,:1]], axis=1)
        rows,cols = self.rest.shape[:2]
        u = np.linspace(0.,1.,rows)[:,None]
        fold = (np.sin(np.linspace(0.,16.*math.pi,cols)) + .24*np.sin(np.linspace(0.,32.*math.pi,cols)))
        self.rest[:,:,0] *= 1. + .085 * u * fold
        self.rest[:,:,2] *= 1. + .085 * u * fold
        self.leg_weight = np.clip((u-.18)*1.1,0.,.7)
        self.left_weight = np.clip(.50+self.rest[:,:,0]*3.2,0.,1.)
        self.closed = pattern.closed
        uv = np.zeros((rows,cols,2))
        uv[:,:,0] = 1.-u
        vertices, tris = kit._grid(self.rest, uv, 0, wrap=pattern.closed)
        normals = self.normals(self.rest).reshape((-1,3))
        detail = np.column_stack((np.sin(np.tile(np.linspace(0.,math.tau,cols),rows)),
                                 np.repeat(np.linspace(1.,0.,rows),cols),np.zeros(rows*cols)))
        self.mesh = Mesh(ctx,program,np.column_stack((vertices[:,:3],normals,detail,
                         np.ones(rows*cols),np.zeros(rows*cols))),tris)

    def normals(self, points):
        around = np.gradient(points,axis=1)
        if self.closed:
            around[:,0] = around[:,-1] = points[:,1]-points[:,-2]
        normal = np.cross(around,np.gradient(points,axis=0))
        outside = points - points.mean(axis=1,keepdims=True)
        normal *= np.where(np.sum(outside*normal,axis=-1,keepdims=True)>0.,1.,-1.)
        return normal/np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-8)

    def draw(self, matrices):
        m = matrices[self.root]
        at = self.rest @ m[:,:3].T + m[:,3]
        ml,mr = matrices[list(self.legs)]
        l = self.rest @ ml[:,:3].T + ml[:,3]
        r = self.rest @ mr[:,:3].T + mr[:,3]
        w = self.left_weight[...,None]
        points = at + self.leg_weight[...,None] * ((l*w+r*(1.-w))-at)
        self.mesh.update(points.reshape((-1,3)),self.normals(points).reshape((-1,3)))
        self.mesh.vao.render()


class Tunic(Tailoring):
    """A standalone flat-front coat. Its profile is independent of the body surface."""

    def __init__(self, ctx, program, rig):
        self.root=rig.idx["root"]
        spine=[i for key,i in rig.idx.items() if key.startswith("spine")]
        self.spine=max(spine,key=lambda i:rig.neutral_pos[i,1])
        self.closed=True
        bands=np.asarray([
            [-.23,.156,.101],[-.205,.154,.100],[0.,.142,.096],
            [.34,.138,.089],[.70,.132,.089],[.91,.129,.089],
            [1.00,.113,.074],[1.04,.073,.054],[1.07,.051,.044]
        ])
        rows,cols=41,65
        levels=np.linspace(bands[0,0],bands[-1,0],rows)
        widths,depths=(np.interp(levels,bands[:,0],bands[:,i])*rig.height for i in (1,2))
        # A rounded rectangular jacket has one broad, uninterrupted plane across the chest.
        turn=np.linspace(0.,math.tau,cols)
        sin,cos=np.sin(turn),np.cos(turn)
        form=lambda a: np.sign(a)*abs(a)**.72
        y=rig.hip_height+(rig.shoulder_height-rig.hip_height)*levels
        centre=rig.neutral_pos[self.spine,2]
        pleats=1.+.045*np.clip((.31-levels[:,None])/.54,0.,1.)*np.cos(turn*8.)
        self.rest=np.stack((pleats*widths[:,None]*form(sin),np.broadcast_to(y[:,None],(rows,cols)),
                            centre+pleats*depths[:,None]*form(cos)),-1)
        self.weight=np.clip((levels+.12)*1.18,0.,1.)[:,None,None]
        uv=np.zeros((rows,cols,2))
        uv[:,:,0]=np.linspace(0.,1.,rows)[:,None]
        uv[:,:,1]=turn/math.tau
        vertices,tris=kit._grid(self.rest,uv,0,wrap=True)
        self.mesh=Mesh(ctx,program,np.column_stack((vertices[:,:3],
                       self.normals(self.rest).reshape(-1,3),vertices[:,:3],
                       uv.reshape(-1,2))),tris)

    def draw(self, matrices):
        root,spine=matrices[[self.root,self.spine]]
        a=self.rest@root[:,:3].T+root[:,3]
        b=self.rest@spine[:,:3].T+spine[:,3]
        points=a+(b-a)*self.weight
        self.mesh.update(points.reshape(-1,3),self.normals(points).reshape(-1,3))
        self.mesh.vao.render()


def people_for(expression, first, second):
    left = (-.64, 0., .02)
    right = (.61, 0., -.06)
    if expression == 0:
        a = Actor(rig=first, at=left, facing=70., seed=.31,
                  gesture=[(23.4, 25.65, "wave", dict(side="L")),
                           (26.9, 28.4, "nod", dict(amount=7))])
        b = Actor(rig=second, at=right, facing=-69., seed=1.72,
                  gesture=[(23.8, 25.2, "lean_in"), (25.04, 27.25, "wave", dict(side="R")),
                           (28.1, 29.2, "nod")])
    elif expression == 1:
        table = (.02, 1.02, .07)
        a = Actor(rig=first, at=left, facing=79., seed=.45,
                  gesture=[(72.6, 75.2, "reach", dict(side="R", to=table, palm="up")),
                           (75.1, 77.6, "hand_on_heart"), (76.04, 77.82, "bow"), (84.37,86.50,"bow",dict(amount=11))])
        b = Actor(rig=second, at=right, facing=-76., seed=1.51,
                  gesture=[(71.7, 75.0, "reach", dict(side="L", to=table, palm="up")),
                           (77.0, 79.1, "nod", dict(amount=8)), (85.16,87.22,"hand_on_heart")])
    elif expression == 2:
        a = Actor(rig=first, at=[(151.0,left),(153.1,(-.53,0.,.06))], facing=70., seed=.42,
                  gesture=[(151.3, 153.23, "listen"),
                           (153.04, 156.55, "reach", dict(to=(.21,1.25,-.01),side="L")),
                           (155.2, 157.65, "nod")])
        b = Actor(rig=second, at=right, facing=-81., seed=1.06,
                  gesture=[(151.35, 153.9, "bow", dict(amount=15)),
                           (153.84, 156.2, "open_hands"), (156.2, 157.8, "nod")])
    else:
        a = Actor(rig=first, at=[(186.0,(-.92,0.,-.02)),(188.9,(-.50,0.,-.02)),
                                (192.84,(-.50,0.,-.02)),(194.0,(-.23,0.,.51))],
                  facing=[(187.0,76.),(192.85,76.),(194.0,42.)], seed=.65,
                  motion=[(186., "stand"),(192.72,"shuffle",dict(blend=.34)),
                          (194.04,"stand",dict(blend=.42))],
                  gesture=[(189.1, 190.46, "listen"),
                           (192.79, 195.52, "after_you", dict(side="L",to=(.10,1.10,-.43))),
                           (195.35, 197.02, "nod",dict(amount=7))])
        b = Actor(rig=second, at=[(186.0,(.94,0.,-.14)),(189.,(.55,0.,-.14)),
                                 (193.54,(.55,0.,-.14)),(195.48,(-.62,0.,-.49)),
                                 (196.85,(-1.19,0.,-.48))],
                  facing=[(186.,-82.),(193.6,-82.),(195.8,-115.)], seed=1.17,
                  motion=[(186., "stand"),(193.52,"shuffle",dict(blend=.3,rate=1.5,amount=.78)),
                          (196.60,"stand",dict(blend=.48))],
                  gesture=[(191.18, 192.39, "lean_in"), (193.55, 194.85,"nod",dict(amount=11))])
    return a, b


class Performances:
    def __init__(self, stage, track, cues, palette):
        self.program = stage.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.takes = []
        self.transforms = []
        for item, color in zip(cues, palette):
            cue = Take(*item, tuple(color))
            self.takes.append(cue)
            ref = kit.lens_at(track, cue.reference, 16/9)
            toward = kit.unit(np.array([-ref.f[0],0,-ref.f[2]]))
            across = np.cross([0.,1.,0.],toward)
            origin = ref.pos + 4.8 * ref.f + cue.side * 1.42 * across - 1.27 * ref.u
            self.transforms.append((origin, across, toward))
        self.rigs = Rig("woman",1.57), Rig("man",1.73,1.04)
        self.meshes = [person_mesh(stage.ctx, self.program, rig) for rig in self.rigs]
        self.tailoring = [Tailoring(stage.ctx,self.program,rig,i==0) for i,rig in enumerate(self.rigs)]
        self.tunics = [Tunic(stage.ctx,self.program,rig) for rig in self.rigs]
        self.ctx = stage.ctx
        self.stage_height = stage.H
        light = stage.ctx.program(vertex_shader=firelight.VERT, fragment_shader=firelight.FRAG)
        self.light = [(firelight.Firelight(stage.ctx,light,mesh,39000,190+i),
                       firelight.Firelight(stage.ctx,light,self.tailoring[i].mesh,8300,391+i))
                      for i,(mesh,offset) in enumerate(self.meshes)]
        self.actors = [people_for(i,*self.rigs) for i in range(len(cues))]
        self.deck = object_mesh(stage.ctx,self.program,kit.lathe([
            [(0.001,-.26),(1.75,-.26),(2.08,-.24),(2.15,-.19),(2.18,-.14),
             (2.19,-.09),(2.175,-.052),(2.12,-.027),(2.10,-.012),(2.03,0.),
             (.55,0.),(.001,0.)]], around=104), .65)
        arc = np.linspace(math.pi,0.,76)
        arch = np.column_stack((1.39*np.cos(arc),1.16+.93*np.sin(arc),np.full(len(arc),-.69)))
        portal = np.vstack(([-1.39,0.,-.69],[-1.39,1.01,-.69],arch,
                            [1.39,1.01,-.69],[1.39,0.,-.69]))
        self.arch = object_mesh(stage.ctx,self.program,arch_profile(portal,.107,20))
        front = portal.copy()
        front[:,2] += .100
        self.inlay = object_mesh(stage.ctx,self.program,arch_profile(front,.017,10))
        # Ribbed metal and a receding open arcade throw a longer perspective behind the pair.
        self.arch_ribs = []
        for z, span in [(-.19,1.06),(-.47,1.13),(-.76,1.19)]:
            rib = portal.copy()
            rib[:,0] *= span
            rib[:,1] *= span
            rib[:,2] += z
            self.arch_ribs.append(object_mesh(stage.ctx,self.program,arch_profile(rib,.023,12)))
        self.dish = object_mesh(stage.ctx,self.program,kit.lathe([
            [(.01,-.045),(.10,-.04),(.13,-.03),(.164,.012),(.188,.059),
             (.192,.073),(.182,.077),(.17,.061),(.12,.028),(.01,.01)]], around=64))

    def active(self, t):
        for i, take in enumerate(self.takes):
            if take.start < t < take.stop:
                return i
        return None

    def focus(self, t):
        i = self.active(t)
        if i is None:
            return 0.
        take = self.takes[i]
        return float(kit.smooth(take.start,take.start+1.8,t)*(1.-kit.smooth(take.stop-2.,take.stop,t)))

    def palm_origin(self, take, t):
        if self.active(t)!=take:
            return None
        origin,across,facing=self.transforms[take]
        side="R" if take==1 else "L"
        x,y,z=self.actors[take][0].where(t,"palm."+side)
        return origin+across*x+np.array([0.,y-.25*(1.-self.focus(t)),0.])+facing*z

    def draw(self, lens, t):
        i = self.active(t)
        if i is None:
            return
        take = self.takes[i]
        appear = self.focus(t)
        if appear < .004:
            return
        origin, across, facing = self.transforms[i]
        origin = origin - np.array([0.,.25*(1.-appear),0.])
        pair = self.actors[i]
        frames = [actor.frame(t) for actor in pair]
        feet = tuple(float(v) for frame in frames for v in frame["origin"][[0,2]])
        camera = kit.lens_values(lens)
        pose = dict(**camera, origin=tuple(origin), across=tuple(across), facing=tuple(facing),
                    key=tuple(kit.unit(.66*facing-.46*across+np.array([0.,.76,0.]))),
                    bounce=tuple(kit.unit(-.38*facing+.34*across+np.array([0.,.36,0.]))),
                    accent=take.color, feet=feet, appear=appear,
                    cue=math.exp(-.37*(t-take.beat)**2))
        kit.put(self.program, **pose, surface=0, dye=(.048,.078,.125), skin=(.19,.09,.048))
        self.deck.vao.render()
        kit.put(self.program,surface=4)
        self.arch.vao.render()
        kit.put(self.program,surface=5)
        self.inlay.vao.render()
        for rib in self.arch_ribs:
            rib.vao.render()
        for k, ((mesh, offset), rig, frame) in enumerate(zip(self.meshes,self.rigs,frames)):
            pos, nrm = rig.skin(frame["M"], with_normals=True)
            mesh.update(pos+nrm*offset[:,None],nrm)
            dye = (.069,.134,.176) if k == 0 else (.076,.063,.105)
            skin = (.39,.206,.126) if k == 0 else (.28,.134,.079)
            kit.put(self.program, surface=1,dye=dye,skin=skin)
            mesh.vao.render()
            body_root=frame["M"][self.tunics[k].root]
            hem_center=np.mean(self.tunics[k].rest[0],axis=0)
            hem=float((body_root[:,:3]@hem_center+body_root[:,3])[1])+.014
            kit.put(self.program,surface=3,coatHem=hem,dye=tuple(v*.79 for v in dye))
            self.tailoring[k].draw(frame["M"])
            kit.put(self.program,surface=6,dye=(.22,.43,.52) if k==0 else (.42,.31,.36))
            self.tunics[k].draw(frame["M"])
        self.ctx.enable(gl.PROGRAM_POINT_SIZE)
        for k,layers in enumerate(self.light):
            values = {**camera,"origin":tuple(origin),"across":tuple(across),"facing":tuple(facing),
                      "appear":appear,"pixelScale":self.stage_height/(2*lens.tan),
                      "shade":(.92,.53,.22) if k==0 else (.84,.66,.43)}
            for layer in layers:
                layer.draw(values)
        self.ctx.disable(gl.PROGRAM_POINT_SIZE)
        if i == 1 and 71.4 < t < 78.2:
            gain = float(kit.smooth(71.4,72.1,t)*(1.-kit.smooth(77.2,78.2,t)))
            handoff = float(kit.smooth(74.1,75.0,t))
            given = pair[1].where(t,"palm.L")
            received = pair[0].where(t,"palm.R")
            x,y,z = given*(1.-handoff)+received*handoff
            prop = origin+across*x+np.array([0.,y+.015,0.])+facing*z
            kit.put(self.program, origin=tuple(prop), surface=2, appear=appear*gain)
            self.dish.vao.render()

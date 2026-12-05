"""Two fully skinned meadow performers, evaluated at absolute song time."""

import math
from pathlib import Path

import moderngl as gl
import numpy as np

import kit
from light_figure import silhouette


VERTEX = """#version 330
in vec3 position, normal;
in vec4 joints, weights;
uniform mat4 bones[53], model, vp;
uniform bool reflected;
uniform float waterline;
out vec3 p,n,restP;
void main(){
    ivec4 j=ivec4(joints);
    mat4 skin=weights.x*bones[j.x]+weights.y*bones[j.y]+weights.z*bones[j.z]+weights.w*bones[j.w];
    vec4 at=model*skin*vec4(position,1.);
    p=at.xyz;
    restP=position;
    n=mat3(model)*mat3(skin)*normal;
    if(reflected) at.y=2.*waterline-at.y;
    gl_Position=vp*at;
}
"""

MATERIAL = """#version 330
in vec3 p,n,restP;
uniform sampler2D behindCast;
uniform vec2 viewport;
uniform bool hasPlate;
uniform vec3 eye,forward;
uniform float mist,waterline,time,persona;
uniform bool reflected,shadowOnly;
out vec4 outColour;
void main(){
    if(shadowOnly){outColour=vec4(1.); return;}
    if(reflected && p.y<waterline+.012) discard;
    float facing=clamp(abs(dot(normalize(n),normalize(eye-p))),0.,1.);
    float rim=pow(1.-facing,2.6);
    vec3 tint=mix(vec3(1.,.65,.59),vec3(.69,.74,1.),persona);
    vec3 white=vec3(1.,.94,.85);
    vec3 plate=hasPlate?texture(behindCast,gl_FragCoord.xy/viewport).rgb:vec3(.06,.07,.12);
    float drift=.94+.06*sin(restP.z*10.-time*.7);
    vec3 light = mix(plate,tint,.80)*(.36+.31*(1.-facing))*drift;
    light+=mix(tint,white,.65)*rim*1.68;
    light=mix(light,vec3(.27,.36,.49),clamp(length(p-eye)*.0035*mist,0.,.16));
    outColour=vec4(light,max(dot(p-eye,forward),.05));
}
"""

STAR_VERTEX = """#version 330
in vec3 position, normal;
in vec4 joints,weights;
in float seed;
uniform mat4 bones[53],model,vp;
uniform vec3 eye;
uniform float time,screenH,tanFov;
out float brightness;
out float tint;
void main(){
    ivec4 j=ivec4(joints);
    mat4 skin=weights.x*bones[j.x]+weights.y*bones[j.y]+weights.z*bones[j.z]+weights.w*bones[j.w];
    vec3 p=(model*skin*vec4(position,1.)).xyz;
    vec3 V=normalize(eye-p);
    vec3 N=normalize(mat3(model)*mat3(skin)*normal);
    float rim=pow(1.-clamp(abs(dot(N,V)),0.,1.),1.7);
    
    
    float pulse=.55+.45*pow(.5+.5*cos(seed*211.+time*(.68+.64*seed)),4.);
    brightness=(.045+rim*.58)*pulse;
    tint=seed;
    float size=.004+.012*rim+.008*pow(seed,13.);
    gl_Position=vp*vec4(p+V*.002,1.);
    gl_PointSize=clamp(screenH*size/(2.*tanFov*length(eye-p)),1.3,screenH*.026);
}
"""
STAR_FRAGMENT = """#version 330
in float brightness,tint;
out vec4 colour;
void main(){
    vec2 q=gl_PointCoord*2.-1.;
    float d=dot(q,q);
    float spike=exp(-abs(q.x)*27.-abs(q.y)*3.2)+exp(-abs(q.y)*27.-abs(q.x)*3.2);
    float a=brightness*(exp(-d*26.)*2.45+exp(-d*4.3)*.21+.23*spike)*(1.-smoothstep(.67,1.,d));
    colour=vec4(mix(vec3(1.65,.56,.36),vec3(1.78,1.47,1.12),tint)*a,0.);
}
"""


def axis_rotation(axis, angle):
    x, y, z = axis
    s, c = math.sin(angle), math.cos(angle)
    k = 1 - c
    return np.array(((c+x*x*k, x*y*k-z*s, x*z*k+y*s),
                     (y*x*k+z*s, c+y*y*k, y*z*k-x*s),
                     (z*x*k-y*s, z*y*k+x*s, c+z*z*k)))


def quaternion_rotation(q):
    v, w = q[:3], q[3]
    size = np.linalg.norm(v)
    return axis_rotation(v/size, 2*math.atan2(size,w)) if size > 1.e-8 else np.eye(3)


def norm(v):
    return v / max(1.e-8, np.linalg.norm(v))


def turn_toward(a, b):
    across = np.cross(a,b)
    sine = np.linalg.norm(across)
    cosine = np.clip(a@b, -1., 1.)
    if sine > 1.e-6:
        return axis_rotation(across/sine, math.atan2(sine,cosine))
    if cosine < 0:
        return axis_rotation(norm(np.cross(a,(0.,1.,0.))), math.pi)
    return np.eye(3)


def progress(t, bounds):
    start, up, hold, down = bounds
    return float(kit.smooth(start,up,t)*(1-kit.smooth(hold,down,t)))


def as_gl(m):
    return np.swapaxes(m,-1,-2).astype("f4").tobytes()


class Actor:
    def __init__(self, ctx, program, stars, name):
        rng=np.random.default_rng(752 if name=="flora" else 753)
        folder = Path(__file__).with_name("s05_assets")
        with np.load(folder / f"{name}.npz") as src:
            self.bones = {key:i for i,key in enumerate(src["names"])}
            self.parents = src["parents"]
            self.inverse = src["inverse"]
            self.rest = np.tile(np.eye(4), (len(self.parents), 1, 1))
            self.rest[:,:3,3] = src["translation"]
            for matrix, q in zip(self.rest,src["rotation"]):
                matrix[:3,:3] = quaternion_rotation(q)
        bind = self.absolute(self.rest)
        names = {"trunk":"spine_01", "chest":"spine_03", "head":"head"}
        for i, side in enumerate(("l", "r")):
            for key, candidates in {
                "shoulder":("upperarm",), "elbow":("lowerarm",), "wrist":("hand",),
                "finger":("middle_02","middle_01"), "hip":("thigh",),
                "knee":("calf","lowerleg","shin"), "ankle":("foot",), "toe":("ball","toe","foot")
            }.items():
                names[key+str(i)] = next((bone+"_"+side for bone in candidates
                    if bone+"_"+side in self.bones), None)
                if names[key+str(i)] is None:
                    raise ValueError(f"Missing {key} joint for meadow light figure")
        joints = {key:self.bones[bone] for key,bone in names.items()}
        points = {key:bind[joint,:3,3].copy() for key,joint in joints.items()}
        for i in ("0","1"):
            if np.linalg.norm(points["toe"+i]-points["ankle"+i]) < .03:
                points["toe"+i] = points["ankle"+i] + np.array([0.,-.13,-.025])
        rest, normals, bone, weight, faces = silhouette(points,joints,np.array([0.,0.,1.]),np.array([0.,-1.,0.]))
        bone = np.pad(bone,((0,0),(0,2)))
        weight = np.pad(weight,((0,0),(0,2)))
        vertices = np.ascontiguousarray(np.column_stack((rest,normals,bone,weight)),"f4")
        self.mesh = ctx.vertex_array(program,[(ctx.buffer(vertices.tobytes()),"3f 3f 4f 4f",
                    "position","normal","joints","weights")],ctx.buffer(faces.astype("i4").tobytes()))
        indices = rng.choice(len(vertices), 420, replace=False)
        points = np.ascontiguousarray(np.column_stack((vertices[indices],rng.random(len(indices)))),"f4")
        self.stars=ctx.vertex_array(stars,[(ctx.buffer(points.tobytes()),"3f 3f 4f 4f 1f",
                                          "position","normal","joints","weights","seed")])

    def absolute(self, local):
        # The bundled rig lists each parent before its children.
        world = local.copy()
        for i,parent in enumerate(self.parents):
            if parent >= 0:
                world[i] = world[parent] @ local[i]
        return world

    def aim(self, local, world, bone, child, point):
        head = world[bone,:3,3]
        aim = turn_toward(norm(world[child,:3,3]-head), norm(point-head))
        parent = world[self.parents[bone],:3,:3]
        local[bone,:3,:3] = parent.T @ aim @ world[bone,:3,:3]

    def set_arm(self, local, side, offset, curl, wrist):
        upper, lower, hand, finger = (self.bones[key + side] for key in
                                      ("upperarm_", "lowerarm_", "hand_", "middle_01_"))
        w = self.absolute(local)
        shoulder = w[upper,:3,3]
        u, v = (np.linalg.norm(self.rest[i,:3,3]) for i in (lower,hand))
        span = norm(offset)
        d = np.clip(np.linalg.norm(offset), .16, (u+v)*.98)
        goal = shoulder+span*d
        reach = (u*u + d*d - v*v)/(2*d)
        side_sign = 1 if side == "l" else -1
        pole = np.array([side_sign*.83,.24,-.63])
        bend = norm(pole - span*(span@pole))
        elbow = shoulder + reach*span + math.sqrt(max(.00001,u*u-reach*reach))*bend
        self.aim(local,w,upper,lower,elbow)
        w = self.absolute(local)
        self.aim(local,w,lower,hand,goal)
        w = self.absolute(local)
        forearm = norm(goal-elbow)
        finger_aim = norm(.83*forearm + wrist*np.array([.25*side_sign,0.,.42]))
        self.aim(local,w,hand,finger,w[hand,:3,3]+finger_aim)
        for digit in ("index","middle","ring","pinky"):
            for section in (1,2,3):
                bone = self.bones[f"{digit}_{section:02d}_{side}"]
                local[bone,:3,:3] @= axis_rotation((0.,0.,1.), side_sign*curl*(.63 if section==1 else 1.))

    def pose(self, t, gesture, response, supporting, step, gaze):
        local = self.rest.copy()
        # A small torso turn precedes the hand; a staggered nod resolves the response.
        motion = gesture if not supporting else response
        for key,scale in (("spine_01",.04),("spine_02",.057),("spine_03",.062)):
            bone = self.bones[key]
            local[bone,:3,:3] @= axis_rotation((0.,1.,0.), -scale*motion)
            local[bone,:3,:3] @= axis_rotation((0.,0.,1.), .027*math.sin(1.33*t))
        nod = response*(.42+.58*math.cos((t-24.6)*2.0)) if supporting else .18*gesture
        for key,amount in (("neck_01",.07),("head",.15)):
            bone = self.bones[key]
            local[bone,:3,:3] @= axis_rotation((1.,0.,0.), amount*nod)
            world = self.absolute(local)
            parent = world[self.parents[bone],:3,:3]
            turn = gaze * (.30 if key == "neck_01" else .70)
            local[bone,:3,:3] = parent.T @ axis_rotation((0.,0.,1.),turn) @ world[bone,:3,:3]
        forward = .012*math.sin(1.14*t)
        if step in ("blessing", "praise"):
            # The speaker opens the chest before extending both palms. The listener
            # receives the gesture against the breast and then rises into an answer.
            cue = response if supporting else gesture
            shoulderLift = cue*(.045 if supporting else .023)
            for side,sign in (("l",1),("r",-1)):
                sideCue = cue*(.98+.02*math.sin(t*1.7+sign))
                rest = np.array([sign*.105,.005+sign*forward,-.475])
                if supporting:
                    reach = np.array([-sign*.115,-.265,-.115+shoulderLift]) if step == "praise" else np.array([sign*.23,-.245,-.19])
                elif step == "blessing":
                    reach = np.array([-sign*.09,-.315,-.105])
                else:
                    # One sustained clap, then two diminishing applause beats.
                    beat = .5+.5*math.cos((t-114.10)*5.25)
                    reach = np.array([sign*(.15-.269*beat),-.365,-.105])
                self.set_arm(local,side,rest*(1-sideCue)+reach*sideCue,.23*(1-sideCue),.68*sideCue)
            for key,factor in (("spine_01",.055),("spine_02",.071),("spine_03",.048)):
                j=self.bones[key]
                local[j,:3,:3] @= axis_rotation((1.,0.,0.),factor*(.75-cue*1.48) if supporting else -factor*cue)
        elif supporting:
            acknowledgement = np.array([.13,-.28,.12]) if step == "greeting" else np.array([.07,-.32,-.17])
            left = np.array([.10,-.015+forward,-.47])*(1-response)+acknowledgement*response
            right = np.array([-.12,.005-forward,-.46])
            if step == "offer":
                left += np.array([.12,-.12,-.095])*response
            self.set_arm(local,"l",left,.17+.11*(1-response),response*.18)
            self.set_arm(local,"r",right,.27,0)
        else:
            wave = math.sin((t-21.6)*6.1)*.056*gesture
            open_hand = np.array([-.31+wave,-.25,.23]) if step == "greeting" else np.array([-.22,-.40,-.19])
            right = (1-gesture)*np.array([-.095,.016+forward,-.48])+gesture*open_hand
            self.set_arm(local,"r",right,.27*(1-gesture),gesture*.9)
            self.set_arm(local,"l",np.array([.13,-.014-forward,-.465]),.27,0)
        posed = self.absolute(local)
        hand = posed[self.bones["hand_l" if supporting else "hand_r"]]
        fingers = posed[self.bones["middle_01_l" if supporting else "middle_01_r"]]
        return posed @ self.inverse, hand[:3,3]*.48+fingers[:3,3]*.52


class MeadowPeople:
    def __init__(self, ctx, ground, scenes):
        self.ground = ground
        self.scenes = scenes
        self.program = ctx.program(vertex_shader=VERTEX,fragment_shader=MATERIAL)
        self.star_program=ctx.program(vertex_shader=STAR_VERTEX,fragment_shader=STAR_FRAGMENT)
        self.actors = [Actor(ctx,self.program,self.star_program,name) for name in ("flora","rowan")]
        self.pose_cache = None

    def at(self, t):
        scene = next((item for item in self.scenes if item["at"][0] <= t < item["at"][1]), None)
        if scene is None:
            return ()
        if self.pose_cache is not None and self.pose_cache[0] == t:
            return self.pose_cache[1]
        first = progress(t,scene["gesture"])
        reply = progress(t,scene["response"])
        attention = progress(t,scene["attention"])
        cast = []
        for i,(actor,mark) in enumerate(zip(self.actors,scene["marks"])):
            x,z,from_yaw,to_yaw = mark
            angle = math.radians(from_yaw+(to_yaw-from_yaw)*attention)
            other_x,other_z = scene["marks"][1-i][:2]
            facing = math.atan2(other_x-x,other_z-z)
            delta = facing-angle
            gaze = float(np.clip(math.atan2(math.sin(delta),math.cos(delta)),-.88,.88)) * attention
            solid = np.eye(4)
            solid[:3,:3] = axis_rotation((1.,0.,0.),-math.pi/2) @ axis_rotation((0.,0.,1.),angle)
            solid[:3,3] = (x,float(self.ground(x,z))-.016,z)
            bones, grip = actor.pose(t,first,reply,i==1,scene["kind"],gaze)
            grip = solid[:3,:3]@grip + solid[:3,3]
            cast.append((actor,as_gl(solid),as_gl(bones),np.array((x,solid[1,3]+.93,z)),grip))
        self.pose_cache = t,tuple(cast)
        return self.pose_cache[1]

    def draw(self, cast, values, *, shadow=None, reflection=False):
        if not cast:
            return
        render = self.program
        kit.put(render,vp=values["vp"] if shadow is None else shadow,shadowOnly=shadow is not None,
                reflected=reflection,waterline=values["waterline"],eye=values["eye"],
                forward=values["fw"],mist=values["mist"],behindCast=10,
                viewport=values.get("viewport",(1.,1.)),hasPlate=shadow is None and not reflection)
        for identity,(actor,model,bones,_,_) in enumerate(cast):
            kit.put(render,model=model,bones=bones,time=values["time"],persona=float(identity))

            actor.mesh.render()

    def draw_stars(self, stage, cast, lens, time):
        ctx=stage.ctx
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        stage.ms.depth_mask=False
        kit.put(self.star_program,vp=lens.vp,eye=tuple(lens.pos),time=time,
                screenH=float(stage.H),tanFov=lens.tan)
        for actor,model,bones,_,_ in cast:
            kit.put(self.star_program,model=model,bones=bones)
            actor.stars.render(gl.POINTS)
        stage.ms.depth_mask=True
        ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

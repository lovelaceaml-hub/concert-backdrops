"""Two fully skinned meadow performers, evaluated at absolute song time."""

from io import BytesIO
import math
from pathlib import Path

import numpy as np
from PIL import Image

import kit


VERTEX = """#version 330
in vec3 position, normal;
in vec2 uv;
in vec4 joints, weights;
uniform mat4 bones[53], model, vp;
uniform bool reflected;
uniform float waterline;
out vec3 p,n,restP;
out vec2 st;
void main(){
    ivec4 j=ivec4(joints);
    mat4 skin=weights.x*bones[j.x]+weights.y*bones[j.y]+weights.z*bones[j.z]+weights.w*bones[j.w];
    vec4 at=model*skin*vec4(position,1.);
    p=at.xyz;
    restP=position;
    n=mat3(model)*mat3(skin)*normal;
    st=uv;
    if(reflected) at.y=2.*waterline-at.y;
    gl_Position=vp*at;
}
"""

MATERIAL = """#version 330
in vec3 p,n,restP;
in vec2 st;
uniform sampler2D baseMap, normalMap;
uniform vec3 eye,sun,forward;
uniform vec4 surface;
uniform float warmth, light, mist, waterline, time, persona;
uniform bool reflected, bump, shadowOnly;
out vec4 outColour;
void main(){
    vec4 albedo=texture(baseMap,st);
    if(surface.x>.5 && albedo.a<.46) discard;
    if(shadowOnly){outColour=vec4(1.); return;}
    if(reflected && p.y<waterline+.012) discard;
    vec3 N=n*inversesqrt(max(dot(n,n),.000001));
    if(!gl_FrontFacing && surface.x>.5) N=-N;
    if(bump){
        vec3 dx=dFdx(p), dy=dFdy(p);
        vec2 tx=dFdx(st), ty=dFdy(st);
        vec3 a=cross(dy,N), b=cross(N,dx);
        vec3 T=a*tx.x+b*ty.x, B=a*tx.y+b*ty.y;
        float rescale=inversesqrt(max(max(dot(T,T),dot(B,B)),.000001));
        vec3 cloth=texture(normalMap,st).xyz*2.-1.;
        N=normalize(N*max(.36,cloth.z)+.58*rescale*(T*cloth.x+B*cloth.y));
    }
    vec3 V=normalize(eye-p);
    vec3 H=(sun+V)*inversesqrt(max(dot(sun+V,sun+V),.000001));
    float diffuse=max(dot(N,sun),0.);
    float sky=.33+.51*max(N.y,0.);
    float bounce=max(-N.y,0.);
    float rim=pow(max(1.-abs(dot(N,V)),0.),2.6)*max(dot(N,sun),0.);
    float shine=pow(max(dot(N,H),0.),mix(84.,13.,surface.w));
    vec3 base=pow(max(albedo.rgb,vec3(.001)),vec3(2.2));
    vec3 lightKey=mix(vec3(1.04,.91,.76),vec3(1.48,1.12,.71),warmth);
    vec3 day=base*(vec3(.60,.76,1.12)*sky + lightKey*(.64+light*.61)*diffuse
                    +vec3(.27,.37,.13)*bounce);
    day+=vec3(1.27,.88,.60)*rim*(.07+.25*surface.y);
    day+=vec3(1.14,.94,.77)*shine*(.05+.06*surface.y+.25*surface.z);
    // Gilding lies in bind space. The textile therefore folds with each joint.
    // The angular threads turn over shoulders, palms and cheeks; silhouette light is separate.
    float phi=atan(restP.y+.012,restP.x+.014);
    float z=restP.z;
    float weave=phi*2.0+z*3.6+3.1*restP.y+sin(z*5.8+phi)*.68;
    float scroll=weave+.23*sin(weave*1.6+z*1.8);
    float braid=scroll*4.35;
    float narrow=abs(fract(braid+.5)-.5);
    float aa=clamp(fwidth(braid)*.60,.013,.19);
    float line=1.-smoothstep(.017,.017+aa,narrow);
    float second=abs(fract(braid+.404)-.5);
    float shadowThread=1.-smoothstep(.008,.008+aa,second);
    float skin=surface.y, eyes=surface.z;
    float fres=pow(1.-clamp(abs(dot(N,V)),0.,1.),2.15);
    float filigree=.20+.8*smoothstep(.10,.95,.5+.5*cos(weave*1.62+z*2.7));
    float face=smoothstep(1.40,1.53,z);
    float mask=(1.-eyes)*mix(.69,.18,skin)*mix(1.,.14,face)*filigree;
    float topLight=dot(N,normalize(vec3(-.59,.55,.60)))*.5+.5;
    vec3 metal=mix(vec3(1.40,.41,.075),vec3(1.60,.90,.41),topLight);
    vec3 lacquer=mix(vec3(.102,.022,.044),vec3(.020,.082,.105),persona);
    float luma=dot(base,vec3(.2126,.7152,.0722));
    vec3 velvet=lacquer*(.60+2.75*sqrt(luma))*(.48+.64*topLight)+day*.22;
    day=mix(velvet,day,clamp(skin+eyes+surface.x*.72,0.,1.));
    vec3 faceKey=normalize(vec3(-.68,.53,.51));
    day+=base*vec3(.62,.40,.27)*max(dot(N,faceKey),0.)*skin;
    day+=vec3(.085,.031,.012)*pow(max(dot(N,H),0.),28.)*skin;
    float lantern=exp(-pow((z-1.13)*4.1,2.))*.36;
    float shimmer=.55+.45*pow(.5+.5*cos(scroll*1.82-z*6.+time*.83),5.);
    day+=metal*((line+.31*shadowThread)*mask*(.23+.36*shimmer)+fres*(.11+.40*topLight)+lantern*line*mask);
    float gem=pow(max(0.,cos(braid*6.28318)),42.)*
              pow(max(0.,cos(z*86.+phi*3.1)),18.)*(1.-smoothstep(.15,.45,fwidth(braid)));
    day+=vec3(1.72,1.16,.62)*gem*mask*shimmer;
    float d=length(p-eye);
    day=mix(day,vec3(.27,.36,.49),clamp(d*.0035*mist,0.,.20));
    outColour=vec4(clamp(day,0.,24.),max(dot(p-eye,forward),.05));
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
    def __init__(self, ctx, program, name):
        self.parts = []
        folder = Path(__file__).with_name("s05_assets")
        with np.load(folder / f"{name}.npz") as src:
            self.bones = {key:i for i,key in enumerate(src["names"])}
            self.parents = src["parents"]
            self.inverse = src["inverse"]
            self.rest = np.tile(np.eye(4), (len(self.parents), 1, 1))
            self.rest[:,:3,3] = src["translation"]
            for matrix, q in zip(self.rest,src["rotation"]):
                matrix[:3,:3] = quaternion_rotation(q)
            for i in range(int(src["mesh_count"])):
                vbo = ctx.buffer(src[f"vertices_{i}"].tobytes())
                ibo = ctx.buffer(src[f"elements_{i}"].tobytes())
                vao = ctx.vertex_array(program,[(vbo,"3f 3f 2f 4f 4f",
                                       "position","normal","uv","joints","weights")],ibo)
                base = self.texture(ctx,src[f"tex_{i}"])
                normal = self.texture(ctx,src[f"normal_{i}"]) if len(src[f"normal_{i}"]) else None
                self.parts.append((vao,base,normal,tuple(src[f"surface_{i}"])))

    @staticmethod
    def texture(ctx, data):
        image = Image.open(BytesIO(data.tobytes())).convert("RGBA")
        texture = ctx.texture(image.size, 4, image.tobytes())
        texture.repeat_x = texture.repeat_y = False
        texture.build_mipmaps()
        return texture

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
        self.actors = [Actor(ctx,self.program,name) for name in ("flora","rowan")]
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
                sun=values["sun"],forward=values["fw"],warmth=values["warm"],
                light=values["level"],mist=values["mist"],baseMap=8,normalMap=9)
        for identity,(actor,model,bones,_,_) in enumerate(cast):
            kit.put(render,model=model,bones=bones,time=values["time"],persona=float(identity))
            for mesh,base,normal,surface in actor.parts:
                base.use(8)
                if normal is not None:
                    normal.use(9)
                kit.put(render,surface=surface,bump=normal is not None)
                mesh.render()

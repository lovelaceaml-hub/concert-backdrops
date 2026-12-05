"""Two travellers on the lower terrace: the first turns and waits for the second."""

import math
import numpy as np
import moderngl as gl

import kit

VERTEX = """#version 330
in vec3 pos,nrm;
in float mat;
uniform vec3 anchor, eye, fw;
uniform mat4 vp;
uniform float yaw, glance, stride, offer, lean, stature, mirror, t, px;
in vec2 grain;
out float edgeLight, speck;
out vec3 normal, local, world;
out float finish, depth;
vec2 turn(vec2 v, float a) {
    float c=cos(a),s=sin(a);
    return vec2(c*v.x+s*v.y,-s*v.x+c*v.y);
}
void main() {
    vec3 p=pos, n=nrm;
    int part=int(mat+.1)/10;
    finish=mod(mat,10.);
    if(part==1) {
        p.xz=turn(p.xz,glance); n.xz=turn(n.xz,glance);
        float nod=.125*lean-.047*offer+.017*sin(t*1.13);
        p.yz=vec2(1.61,0.)+turn(p.yz-vec2(1.61,0.),-nod);
        n.yz=turn(n.yz,-nod);
    }
    if(part==2 || part==3) {
        float farArm=part==2 ? 1.0 : -1.0;
        float forearm=1.-smoothstep(1.09,1.23,pos.y);
        float elbow=farArm>0. ? offer*.36 : .28*offer;
        p.yz=vec2(1.18,.093)+turn(p.yz-vec2(1.18,.093),elbow*forearm);
        n.yz=turn(n.yz,elbow*forearm);
        float lift=part==2 ? offer*.68-.10*stride : .16*stride+.05;
        vec2 shoulder=vec2(1.53,.022);
        p.yz=shoulder+turn(p.yz-shoulder,lift);
        n.yz=turn(n.yz,lift);
    }
    if(part==4 || part==5) {
        float side=part==4 ? 1. : -1.;
        float knee=(1.-smoothstep(.42,.58,p.y))*max(0.,stride*side)*.43;
        p.yz=vec2(.48,.02)+turn(p.yz-vec2(.48,.02),-knee);
        n.yz=turn(n.yz,-knee);
        float swing=side*stride*.32;
        p.yz=vec2(.89,0.)+turn(p.yz-vec2(.89,0.),swing);
        n.yz=turn(n.yz,swing);
    }
    float bow=lean*smoothstep(.85,1.82,p.y);
    p.z+=bow*.145;
    p.y-=bow*.057;
    float twist=(.048*stride+.089*offer)*smoothstep(.76,1.56,p.y);
    p.xz=turn(p.xz,twist); n.xz=turn(n.xz,twist);
    p.y+=.019*sin(t*1.43)*smoothstep(1.04,1.67,p.y);
    p.x+=.019*stride*smoothstep(0.,.93,p.y);
    p.xz=turn(p.xz,yaw);
    n.xz=turn(n.xz,yaw);
    local=pos;
    world=anchor+stature*p;
    normal=n;
    vec3 q=world*vec3(1.,mirror,1.);
    gl_Position=vp*vec4(q,1.);
    depth=max(.05,dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw));
    float facing=dot(normalize(n),normalize(eye-world));
    edgeLight=(1.-smoothstep(.16,.83,abs(facing)))*smoothstep(-.28,.08,facing);
    // Shape the point clusters around the eyes, shoulders and offered palms.
    float face=part==1 ? exp(-22.*abs(pos.y-1.70)) : 0.;
    float shoulder=part==2 || part==3 ? exp(-18.*abs(pos.y-1.49)) : 0.;
    float palm=part==2 || part==3 ? exp(-27.*abs(pos.y-.99)) : 0.;
    float anatomy=max(face,max(.72*shoulder,.93*palm));
    edgeLight=(edgeLight+.32*anatomy)*smoothstep(-.3,.16,facing);
    speck=grain.x;
    gl_PointSize=clamp(px/max(depth,1.)*(.008+.019*pow(grain.x,7.)+.010*anatomy),1.25,16.);
    #ifdef JEWELS
    gl_Position.z-=.000035*gl_Position.w;
    #endif
}
"""

FRAGMENT = """#version 330
in vec3 normal, local, world;
in float finish,depth;
uniform vec3 eye, thread, undercoat;
uniform float t,level;
out vec4 pixel;
void main(){
    vec3 n=normal*inversesqrt(max(dot(normal,normal),1.e-8));
    vec3 v=normalize(eye-world);
    float key=.5+.5*dot(n,normalize(vec3(-.46,.76,.48)));
    float incidence=abs(dot(n,v));
    float rim=pow(1.-incidence,4.);
    float hem=1.-smoothstep(.065,.32,incidence);
    float wave=.5+.5*cos(8.8*local.y+3.*local.x-t*.92);
    vec3 pearl=mix(thread,vec3(1.22,1.12,1.30),.52);
    // Make gaps in the dark body under the points. The holes follow the pose
    // and disappear gracefully where they become too small for the camera.
    vec3 cell=floor(local*23.);
    float hole=fract(sin(dot(cell,vec3(11.1,49.7,17.3)))*415.37);
    float footprint=max(length(dFdx(local)),length(dFdy(local)))*23.;
    if(footprint<.58 && hem<.46 && hole<.31) discard;
    vec3 c=undercoat*(.030+.064*key)+thread*.034*rim;
    c+=pearl*(.31*hem+.10*rim)*(.76+.24*key);
    if(finish>.5 && finish<1.5) c=mix(c,thread*.041,.42);
    if(finish>1.5) c+=pearl*(.074+.13*key+.074*wave);
    // Microfacets are anchored to the cloth as the body turns.
    float fibre=.5+.5*cos(138.*local.y+sin(44.*local.z)*.69);
    c*=.95+.12*fibre;
    pixel=vec4(clamp(c*(.67+.22*level),0.,24.),depth);
}
"""


JEWELS = """#version 330
in float edgeLight, speck;
uniform float t, level;
uniform vec3 thread;
out vec4 pixel;
void main(){
    vec2 q=2.*gl_PointCoord-1.;
    float r=dot(q,q);
    float core=exp(-8.*r);
    float star=exp(-abs(q.x*q.y)*46.)*exp(-r*4.)*smoothstep(.94,1.,speck);
    float slow=.80+.20*cos(1.11*t+speck*51.);
    vec3 pearl=mix(thread,vec3(1.42,1.32,1.48),.34+.27*speck);
    pixel=vec4(pearl*(core+star)*slow*(.032+.97*edgeLight)*(.55+.32*level),0.);
}
"""


def traveller(cloak):
    pieces = []
    def shell(profile, part, offset=(0.,0.,0.), folds=0):
        # Successive elliptical cross sections hold a jaw, shoulder, waist or cuff.
        a=np.linspace(0,2*np.pi,41)
        h,rx,rz,dz=np.array(profile).T
        furrow=1.+folds*np.cos(8*a[None,:]+h[:,None]*2.3)
        xyz=np.stack(np.broadcast_arrays(rx[:,None]*np.cos(a)*furrow,
                     h[:,None]+a*0,rz[:,None]*np.sin(a)*furrow+dz[:,None]),axis=-1)
        uv=np.stack(np.broadcast_arrays(a[None,:]/(2*np.pi)+h[:,None]*0,
                                         h[:,None]+a[None,:]*0),axis=-1)
        return kit.move(kit._grid(xyz,uv,part*10,wrap=True),offset)

    def piping(points,width,part,material=1):
        pieces.append(kit.tube(np.array(points),width,8,10*part+material))

    coat=[(.70 if cloak else .91,.227,.14,-.026),(.98,.217,.135,0.),
          (1.14,.173,.116,-.012),(1.30,.221,.136,.009),(1.46,.272,.139,.019),
          (1.52,.238,.112,.009),(1.57,.104,.087,.01)]
    pieces.append(shell(coat,0,folds=.064))
    pieces.append(shell([(1.515,.084,.081,.018),(1.67,.079,.084,.015)],0))
    head=[(1.615,.055,.077,.030),(1.65,.098,.113,.032),
          (1.705,.132,.145,.023),(1.77,.141,.151,.007),
          (1.85,.137,.15,-.008),(1.923,.110,.127,-.024),(1.962,.073,.083,-.026),
          (1.974,.009,.010,-.023)]
    pieces.append(shell(head,1))
    # Raised bridge, cheek planes, a chin and a swept hairline survive a profile turn.
    nose=[(1.739,.023,.025,.148),(1.763,.034,.047,.151),(1.788,.024,.038,.144),
          (1.824,.018,.014,.138)]
    pieces.append(shell(nose,1))
    hair=[(1.80,.139,.143,-.020),(1.88,.137,.151,-.027),
          (1.944,.114,.129,-.038),(1.986,.053,.060,-.046),(1.992,.006,.010,-.044)]
    hairMesh=shell(hair,1)
    hverts=hairMesh[0]; front=np.clip((hverts[:,2]+.105)/.25,0.,1.)
    hverts[:,1]+=(1-front)*(-.19 if cloak else -.090)*np.clip((1.965-hverts[:,1])/.165,0,1)
    pieces.append(hairMesh)
    if cloak:
        pieces.append(shell([(1.72,.031,.045,-.015),(1.76,.076,.082,-.013),
                             (1.82,.081,.086,0),(1.875,.040,.052,.004)],1,(0.,0.,-.150)))
    for sign in (-1,1):
        z=1 if sign<0 else 0
        piping([(sign*.20,1.514,.066),(sign*.118,1.428,.119),(sign*.034,1.357,.13)],.006,0)
        piping([(sign*.115,1.796,.084),(sign*.088,1.812,.136),
                (sign*.050,1.812,.149)],.005,1)
        arm=2 if z else 3
        elbow=(sign*.316,1.173,.084)
        wrist=(sign*.260,1.012,.229)
        pieces.append(shell([(1.15,.046,.054,.086),(1.25,.059,.066,.071),
                             (1.405,.087,.085,.041),(1.505,.081,.078,.015)],arm,
                            (sign*.273,0,0)))
        piping([(sign*.245,1.475,.022),elbow,wrist],.055,arm,0)
        palm=np.array(wrist)+[0,-.047,.030]
        pieces.append(shell([(.940,.037,.047,0),(.975,.045,.048,.011),
                             (1.013,.034,.035,-.002)],arm,(palm[0],0,palm[2])))
        for f in range(4):
            x=(f-1.5)*.020
            length=.077+.022*np.sin((f+1)*.79)
            piping([palm+[x,-.011,.019],palm+[x*.98,-.046,.063],
                    palm+[x*.83,-.050,.03+length]],.009,arm,0)
        piping([palm+[sign*.030,0,.002],palm+[sign*.066,-.010,.046],
                palm+[sign*.073,-.024,.074]],.012,arm,0)
        leg=4 if z else 5
        pieces.append(shell([(.089,.060,.075,-.019),(.22,.068,.076,-.020),
                             (.43,.089,.096,.017),(.54,.086,.090,.025),
                             (.72,.105,.115,.001),(.95,.112,.123,-.006)],leg,
                            (sign*.129,0,0)))
        pieces.append(shell([(.015,.084,.147,.040),(.054,.086,.151,.042),
                             (.106,.063,.103,.020),(.15,.052,.066,-.001)],leg,(sign*.129,0,0)))
    return kit.join(pieces)


def seed_jewels(mesh, count, seed):
    vertices, triangles=mesh
    tri=vertices[triangles.reshape(-1,3)]
    area=np.linalg.norm(np.cross(tri[:,1,:3]-tri[:,0,:3], tri[:,2,:3]-tri[:,0,:3]),axis=1)
    rng=np.random.default_rng(seed)
    tri=tri[rng.choice(len(tri),count,p=area/area.sum())]
    a=np.sqrt(rng.random(count)); b=rng.random(count)
    bcc=np.column_stack((1.-a,a*(1.-b),a*b))
    samples=np.einsum("ij,ijk->ik",bcc,tri[:,:,:6])
    return np.ascontiguousarray(np.column_stack((samples,tri[:,0,8],rng.random((count,2)))),dtype="f4")


class Companions:
    def __init__(self, stage):
        self.program = stage.ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.ctx=stage.ctx
        self.jewels=self.ctx.program(vertex_shader=VERTEX.replace("#version 330","#version 330\n#define JEWELS"),fragment_shader=JEWELS)
        models=[traveller(True),traveller(False)]
        self.meshes=[stage.mesh(self.program,model) for model in models]
        self.points=[]
        for i,model in enumerate(models):
            buf=self.ctx.buffer(seed_jewels(model,32000,310+i).tobytes())
            self.points.append(self.ctx.vertex_array(self.jewels,[(buf,"3f 3f 1f 2f","pos","nrm","mat","grain")]))

    @staticmethod
    def cast(t):
        if not 105.0 < t < 152.0:
            return [], 0.
        move = kit.smooth
        meet = move(116.8, 125.5, t)
        beside = move(126.0, 142.0, t)
        on = move(105.0, 109.0, t) * (1.0 - move(146.0, 152.0, t))
        turn = move(113.4, 116.9, t) * (1.0 - move(125.0, 129.7, t))
        chin = move(112.0, 114.6, t) * (1.0 - move(126.2, 129.5, t))
        reach = move(117.0, 119.5, t) * (1.0 - move(125.4, 128.0, t))
        walk = 1.0 - move(112.3, 115.0, t) + move(126.0, 129.0, t)
        late = 1.0 - move(122.0, 125.6, t) + move(126.0, 129.0, t)
        guide_x = -2.6 + 3.4 * move(107.0, 114.7, t) + 3.9 * beside
        friend_x = -6.1 + 2.6 * move(108.0, 118.0, t) + 3.5 * meet + 4.17 * beside
        z = -12.75 - 5.0 * move(134.0, 148.0, t)
        # Climb the stair together after both have turned toward the sanctuary.
        y = 0.58 + 0.55 * move(134.0, 148.0, t)
        bearing = math.pi * 0.5 + 1.30 * move(132.0, 143.0, t)
        people = [
            (
                (guide_x, y, z),
                bearing - 2.66 * turn,
                -0.65 * (chin - turn),
                walk,
                reach,
                0.0,
                1.16,
                (1.38, .61, .39),
                (0.105, 0.035, 0.085),
            ),
            (
                (friend_x, y, z + 0.28),
                bearing - 0.10,
                0.22 * turn,
                late,
                0.34 * reach,
                0.91 * (1.0 - meet),
                1.05,
                (.78,.59,1.31),
                (.042,.028,.113),
            ),
        ]
        return people, on

    def draw(self, base, t, people, on, px):
        if not people:
            return
        values=[]
        self.ctx.enable(gl.BLEND)
        # Add light over the scenery while preserving each performer's depth.
        self.ctx.blend_func=(gl.ONE,gl.ONE,gl.ONE,gl.ZERO)
        for i, (anchor, yaw, glance, step, offer, lean, size, yarn, coat) in enumerate(
            people
        ):
            actor=dict(
                base,
                anchor=anchor,
                yaw=yaw,
                glance=glance,
                stride=math.sin(t * 3.7 + 0.82 * i) * step,
                offer=offer,
                lean=lean,
                stature=size * on,
                px=px,
                thread=yarn,
                undercoat=coat,
            )
            kit.put(self.program, **actor)
            self.meshes[i].render()
            values.append(actor)
        self.ctx.enable(gl.PROGRAM_POINT_SIZE)
        self.ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        target=self.ctx.fbo; target.depth_mask=False
        for points,actor in zip(self.points,values):
            kit.put(self.jewels,**actor)
            points.render(gl.POINTS)
        target.depth_mask=True
        self.ctx.disable(gl.BLEND)

"""World coordinates for the travelling lens and the printed paper held along its route."""
import math
import numpy as np
import kit


# The width is the printed area. The unprinted ends of each scroll extend beyond it.
DESKS = {
    'ink': ((-.17,.067,.42), .294, -8., 24.),
    'answer': ((.057,.113,.065), .39, 14., 17.),
    'apology': ((.22,.103,.18), .39, -16., 28.),
    'heart': ((.32,.105,.075), .36, 17., 35.),
    'window': ((.11,.39,.12), .79, -13., 18.),
}


def station(name, start):
    return {'Gratitude':'ink' if start<50 else 'answer', 'Apology':'apology',
            'Inclusiveness':'heart','Consideration':'window'}[name]


def paper_pose(key,t):
    centre,width,bearing,recline=DESKS[key]
    az,tilt=map(math.radians,(bearing,recline))
    across=np.array([math.cos(az),0.,-math.sin(az)])
    up=np.array([-math.sin(az)*math.sin(tilt),math.cos(tilt),-math.cos(az)*math.sin(tilt)])
    # The long upper scroll catches the wind from the casements, carrying the
    # reader physically up to the window and back towards the forming emblem.
    swell={'ink':(34.,43.,[.016,.007,-.006]),'answer':(74.,116.,[.12,.13,-.13]),
           'apology':(150.,188.,[-.32,.72,-.52]),'heart':(219.,243.,[-.19,.29,-.31]),
           'window':(284.,330.,[-.51,.52,-.78])}[key]
    u=np.clip((t-swell[0])/(swell[1]-swell[0]),0.,1.)
    arc=math.sin(math.pi*u)**2
    centre=np.array(centre)+arc*np.array(swell[2])
    return centre,width,across,up,np.cross(across,up)


def read_pose(key,direction,t):
    centre,width,across,up,normal=paper_pose(key,t)
    # A low arc across successive ink lines makes the curl, grain and ruled
    # reverse travel at different speeds. All marks sit at fixed room coordinates.
    h={'ink':.044,'answer':.055,'apology':.052,'heart':.045,'window':.155}[key]
    aim=centre+np.array([0.,h,0.])
    pos=centre+normal*(1.74*width)+up*(.04*width)+across*((.18+.09*direction)*width)
    return pos,aim+across*(direction*.012*width),34.,np.linalg.norm(centre-pos),.42,.85*direction


def build_rail():
    keys=[]
    def key(t,pos,look,fov,focus,blur=.65,roll=0):
        keys.append(dict(t=t,pos=list(pos),look=list(look),fov=fov,focus=float(focus),blur=blur,roll=roll))
    def hold(t0,t1,desk):
        for t in np.linspace(t0,t1,max(2,math.ceil((t1-t0)/2.7)+1)):
            direction=2.*(t-t0)/(t1-t0)-1.
            key(float(t),*read_pose(desk,direction,t))
    # The ink dot, the rising paper, the receiving fingers, then a wing in the light.
    key(0.,[-.47,.212,.84],[-.284,.170,.248],37,.617,.78)
    key(7.1,[-.403,.23,.82],[-.289,.17,.248],36,.584,.82)
    key(15.6,[-.37,.225,.804],[-.285,.171,.248],36,.564,.83,-2)
    key(21.5,[-.396,.128,.554],[-.320,.046,.316],36,.267,.62)
    key(25.,[-.292,.077,.423],[-.324,.044,.325],32,.113,.52,-2)
    key(28.4,[-.255,.079,.46],[-.182,.066,.32],46,.205,.96,4)
    hold(30.75,43.60,'ink')
    key(45.,[-.347,.080,.444],[-.277,.066,.29],48,.17,.88,-5)
    key(47.,[-.294,.116,.355],[-.218,.147,.178],51,.21,.78,-1.8)
    key(49.15,[-.256,.170,.445],[-.149,.145,.17],42,.30,.52,2.7)
    key(52.6,[-.213,.163,.55],[-.146,.144,.159],32,.41,.45,.6)
    key(56.2,[-.113,.165,.58],[-.13,.147,.159],31,.43,.44)
    key(58.5,[-.068,.18,.58],[-.096,.143,.151],32,.43,.52,-1.)
    hold(61.65,94.44,'answer')
    key(96.1,[-.23,.25,.77],[-.105,.166,.17],33,.62,.63,1)
    key(100.15,[-.08,.24,.76],[-.107,.165,.17],33,.60,.63,-1)
    hold(101.93,123.55,'answer')
    hold(124.,140.1,'apology')
    key(142.35,[-.014,.21,.66],[-.107,.174,.15],33,.52,.57,-1)
    key(145.67,[-.18,.22,.69],[-.11,.168,.16],32,.54,.55,.5)
    hold(148.,191.3,'apology')
    hold(191.92,208.2,'heart')
    key(210.6,[-.24,.20,.70],[-.094,.15,.17],34,.54,.58,.6)
    key(214.5,[-.045,.21,.73],[-.096,.15,.17],33,.57,.58,-.7)
    hold(216.97,244.1,'heart')
    key(246.2,[.62,.42,.32],[.47,.36,-.80],41,1.13,1.03,4)
    key(248.8,[.48,.389,-.16],[.46,.352,-.84],41,.69,.90,2)
    key(250.7,[.07,.88,-1.23],[.02,1.0,-4.3],51,3.2,.77,-1)
    key(252.2,[.13,.97,-.49],[.18,.80,-1.74],46,1.35,.63,-2)
    hold(254.8,271.02,'window')
    key(273.3,[.21,.30,.81],[-.07,.18,.15],35,.70,.54,-1.8)
    key(278.9,[-.16,.25,.77],[-.11,.17,.16],34,.62,.58,1.6)
    hold(281.85,333.65,'window')
    key(336.0,[.13,.80,1.85],[.0,1.0,-.72],45,2.60,.50,1.2)
    key(341.,[.09,1.0,1.52],[.0,1.02,-.72],41,2.24,.46,.35)
    key(348.,[.045,1.04,.96],[.0,1.07,-.88],39,1.9,.44)
    key(370.,[-.03,1.08,.69],[.0,1.10,-1.0],38,1.73,.42)
    return sorted(keys,key=lambda k:k['t'])


def lens_on(rail,t,aspect,jitter):
    return kit.Lens(rail('pos',t),rail('look',t),rail('fov',t),rail('focus',t),rail('blur',t),
                    aspect,roll=rail('roll',t),near=.014,far=500.,jitter=jitter)


def passage():
    """Curled slips, a bronze pen and pressed olive leaves in the real approach to the hands."""
    parts=[]
    # Curled fan of abandoned letters staggered beside the ink mark. Shafts of
    # lamplight appear and disappear between them as the lens moves down the aisle.
    for j in range(7):
        sign=1 if j%2 else -1
        root=np.array([-.355+sign*(.033+.008*(j%3)),.008,.326-.016*j])
        u,v=np.meshgrid(np.linspace(0,1,19),np.linspace(-1,1,9),indexing='ij')
        h=.05+.011*(j%4)
        p=root+np.stack([sign*(.025*u+.013*np.sin(u*np.pi))+.005*v,
                          h*np.sin(u*1.75)+.006*v*v*u,
                          -.045*u+(.027+.003*(j%3))*v],-1)
        parts.append(kit.sheet(p,3,uv=np.stack((u-.5,v*.5),-1)))
        parts.append(kit.tube(p[:,0],.00065,6,6))
        branch=kit.curve([root+[sign*.015,0,.022],root+[sign*.019,.027,.014],root+[sign*.036,.076,-.011]],22)
        parts.append(kit.tube(branch,.0008,5,19))
        for k in range(3):
            tip=branch[5+k*5]
            p=tip+np.stack([sign*(.017*u),.018*u+.004*np.sin(u*np.pi),.008*v*np.sin(u*np.pi)],-1)
            parts.append(kit.sheet(p,19))
    # A small laid sheet and brass nib at the actual point where the gold
    # thread begins. The sharp split in the nib survives a macro camera.
    u,v=np.meshgrid(np.linspace(-.5,.5,9),np.linspace(-.5,.5,12),indexing='ij')
    centre=np.array([-.324,.003,.324])
    page=centre+np.stack((u*.084,.002+.004*u*u,.077*v),axis=-1)
    parts.append(kit.sheet(page,3,uv=np.stack((u,v),-1),facing=[0,1,0]))
    nib=centre+[-.011,.011,-.004]
    for side in (-1,1):
        u,v=np.meshgrid(np.linspace(0.,1.,19),np.linspace(0.,1.,5),indexing='ij')
        shape=.009*np.sin(np.pi*u*.86)*v
        plate=nib+np.stack((-.044*u,.012*u+.004*np.sin(v*np.pi)*np.sin(u*np.pi),
                            -.024*u+side*(shape+.00037*u)),-1)
        parts.append(kit.sheet(plate,20))
    parts.append(kit.tube([nib+[-.040,.012,-.023],nib+[-.073,.021,-.043],
                           nib+[-.117,.038,-.069]],.0056,12,21))
    a=np.linspace(0,2*np.pi,40)
    for j in range(4):
        c=np.array([-.324+j*.005,.0071,.324-j*.002])
        p=c+np.stack([(.008-j*.001)*np.cos(a),.0003*np.sin(a*2),(.004-j*.0006)*np.sin(a)],-1)
        parts.append(kit.tube(p,.0012-j*.00016,6,27))
    return kit.join(parts)


class InkLight:
    """Gold leaf and loose sparks given off by writing, following one physical stroke to the lake."""
    def __init__(self,stage):
        import moderngl as gl
        self.primitive=gl.POINTS
        vert="""#version 330
        in vec3 pos;in vec4 sampleData;uniform mat4 vp;uniform float t,pixelSize;
        out float power;out float strand;out float crisp;
        void main(){
          float s=sampleData.x, seed=sampleData.y, layer=sampleData.z;
          float pulse=fract(t*.078-s*.83-seed*.003);
          float kick=exp(-pow((pulse-.52)*13.,2.));
          float warmth=1.-smoothstep(.23,.56,abs(pulse-.52));
          vec3 drift=vec3(sin(seed+s*38.+t*.77),cos(seed*1.7+s*28.+t*.61),sin(seed*2.+t*.49));
          vec3 p=pos+drift*(layer<.5?.0008:.0029)*(.25+s);
          gl_Position=vp*vec4(p,1.);
          float projected=pixelSize*sampleData.w/(max(.02,gl_Position.w));
          float close=1.-smoothstep(9.,25.,projected);
          gl_PointSize=clamp(projected*(1.+.35*kick),1.,pixelSize*.026);
          float start=mix(.82,.43,smoothstep(20.,35.,t));
          float lit=smoothstep(-.03,.08,t*.014-s);
          power=lit*close*(start+.97*kick)*(.83+.17*sin(seed*5.+t*.73))*(1.-smoothstep(333.,339.,t));
          strand=seed;crisp=layer;
        }"""
        frag="""#version 330
        in float power,strand,crisp;out vec4 o;
        void main(){
          vec2 q=(gl_PointCoord-.5)*2.;float r=dot(q,q);
          float v=exp(-r*4.4);
          float star=exp(-abs(q.x)*24.-abs(q.y)*3.8)+exp(-abs(q.y)*26.-abs(q.x)*5.);
          vec3 gold=mix(vec3(.83,.34,.085),vec3(1.15,.98,.68),fract(strand*.617));
          o=vec4(gold*power*(v+(crisp>.6?.25*star:0.)),0.);
        }"""
        self.program=stage.ctx.program(vertex_shader=vert,fragment_shader=frag)
        spine=kit.curve([[-.329,.023,.332],[-.31,.038,.319],[-.33,.092,.268],
                         [-.238,.137,.286],[-.161,.156,.191],[-.058,.182,.143],[.061,.32,-.13],
                         [-.18,.67,-.52],[.18,.91,-1.18],[.62,1.19,-2.45],
                         [-.31,1.58,-4.28],[-.88,1.20,-6.11]],900)
        rng=np.random.default_rng(184);parts=[]
        for j in range(14):
            s=np.linspace(0,1,680);p=spine[np.rint(s*(len(spine)-1)).astype(int)].copy()
            radius=(.002+.055*s**.7)*(.3+.12*j)
            az=s*(24.+1.4*j)+j*.64
            p+=np.column_stack((np.cos(az),.72*np.sin(az),.39*np.sin(az*.85)))*radius[:,None]
            data=np.stack([s,np.full_like(s,j),np.zeros_like(s),(.00055+.00067*s)*(1.+.20*np.sin(s*55.+j))],-1)
            parts.append(np.column_stack((p,data)))
            ids=rng.integers(0,len(s),200);u=s[ids]
            flecks=p[ids]+rng.normal(0,1,(len(u),3))*(.002+.06*u[:,None])
            data=np.stack([u,rng.uniform(0,125,len(u)),np.ones_like(u),(.0016+.0024*u)*rng.uniform(.55,1.6,len(u))],-1)
            parts.append(np.column_stack((flecks,data)))
        self.points=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(np.concatenate(parts).astype('f4').tobytes()),'3f 4f','pos','sampleData')])
    def draw(self,stage,lens,t):
        if t>=339: return
        kit.put(self.program,vp=lens.vp,t=t,pixelSize=stage.H/(2*lens.tan))
        self.points.render(self.primitive)

"""Moving prologue and early arrivals using the Procession galaxy and starlight city."""
from pathlib import Path
import os
import sys,ctypes as ct
import subprocess
import numpy as np
import moderngl as gl
from scipy.interpolate import PchipInterpolator
here=Path(__file__).resolve().parent
prod=here.parent
root=prod.parent
sys.path[:0]=[str(root/'engine'),str(prod/'FirstLight'),str(prod/'FirstLightCrescendo'),str(prod/'FirstLightJerusalem')]
from p3d import brand
from card import Cards
from skyline import metropolis
from primary import primary
from procession import OPENING,city_fan
from radiant_titles import story_assets,place
w=Path(os.environ.get('FIRST_LIGHT_WORK', '/private/tmp/firstlight-return'))
def unit(v):return v/np.linalg.norm(v)
def camera(eye,aim,fov,roll):
    fw=unit(aim-eye);rt=unit(np.cross(fw,[0,1,0]));up=np.cross(rt,fw)
    a=np.radians(roll);rt,up=rt*np.cos(a)+up*np.sin(a),up*np.cos(a)-rt*np.sin(a)
    view=np.eye(4);view[:3,:3]=[rt,up,-fw];view[:3,3]=-view[:3,:3]@eye
    lens=np.tan(np.radians(fov)/2);m=np.diag([9/(16*lens),1/lens,-1.0002,0.]);m[2,3]=-.10;m[3,2]=-1.
    return fw,rt,up,lens,m@view
def setu(p,**values):
    for k,v in values.items():
        if k not in p:continue
        if isinstance(v,np.ndarray) and v.ndim==2:p[k].write(np.ascontiguousarray(v.T,'f4').tobytes())
        else:p[k].value=tuple(v) if isinstance(v,np.ndarray) else v
def curve(rows):return PchipInterpolator([r[0] for r in rows],[r[1:] for r in rows])
paths={'opening':curve([(0,16,3.1,13,2,0,-.6,62,-10),(.23,11,8,17,0,0,0,61,-5),(.48,1,18,18,0,0,0,62,4),(.67,-9,13,15,-.5,0,0,59,9),(.85,-13,4.5,8,-6,0,2,60,5),(1,-10,1.4,1,-5,.3,-4,58,-3)]),
'arrival':curve([(0,1.22,.91,3.5,0,.19,-.45,57,-4),(.55,.58,.48,2.89,0,.20,-.50,55,-1),(1,.18,.22,2.45,0,.22,-.55,52,2)]),
'river':curve([(0,.11,.18,2.34,.02,.18,.58,57,2),(.55,.04,.15,1.66,-.03,.17,.18,55,0),(1,-.11,.22,1.11,.03,.32,-.55,57,-2)])}
def render():
    c=gl.create_standalone_context(require=330);quad=c.buffer(np.array([[-1,-1],[1,-1],[-1,1],[1,1]],'f4').tobytes())
    vs='#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}'
    def full(path):
        p=c.program(vertex_shader=vs,fragment_shader=path.read_text());return p,c.vertex_array(p,[(quad,'2f','p')])
    sky,sq=full(prod/'FirstLightOverture/aurora.frag');lens,lq=full(here/'lens.frag')
    pr=c.program(vertex_shader=(here/'light.vert').read_text(),fragment_shader=(prod/'FirstLightConstellations/star.frag').read_text())
    def cloud(data):return c.vertex_array(pr,[(c.buffer(np.ascontiguousarray(data,'f4').tobytes()),'3f 4f','pos','seed')])
    rng=np.random.default_rng(71010);deep=rng.normal(size=(7400,3));deep/=np.linalg.norm(deep,axis=1)[:,None]
    bg=cloud(np.c_[deep*rng.uniform(120,200,(len(deep),1)),rng.random((len(deep),4))]);gal=cloud(primary(dict(time=12.,radius=12.,angle=0.))[0])
    town=city_fan(metropolis());town[:,:3]*=.027;city=cloud(town)
    tex=c.texture((1920,1080),3,dtype='f2');tex.repeat_x=tex.repeat_y=False;tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    scene=c.framebuffer([tex]);out=c.framebuffer([c.texture((1920,1080),3)])
    cards=Cards(c,1920,1080,brand,root);story_assets(cards,root,OPENING,'history')
    w.mkdir(parents=True, exist_ok=True)
    library = w / 'encode.dylib'
    source = prod / 'FirstLightAwardFlight' / 'encode.m'
    if not library.exists() or library.stat().st_mtime < source.stat().st_mtime:
        frameworks = [arg for name in ('Foundation', 'AVFoundation', 'CoreMedia', 'CoreVideo', 'IOSurface', 'OpenGL')
                      for arg in ('-framework', name)]
        subprocess.run(['clang', '-dynamiclib', '-fobjc-arc', '-O3', '-Wno-deprecated-declarations',
                        str(source), *frameworks, '-o', str(library)], check=True)
    enc = ct.CDLL(str(library))
    enc.startFilm.argtypes = [ct.c_char_p, ct.c_int, ct.c_int]
    enc.submitFilmFrame.argtypes = [ct.c_uint]
    for kind,a,b in [('opening',717,1740),('arrival',9090,9494),('river',10150,10394)]:
        if (w/(kind+'.mp4')).exists():continue
        dst=w/(kind+'.partial.mp4');dst.unlink(missing_ok=True);assert enc.startFilm(bytes(dst),1920,1080)==0
        for n in range(a,b):
            u=(n-a)/(b-a-1);t=n/60;v=paths[kind](u);eye=v[:3];fw,rt,up,ln,vp=camera(eye,v[3:6],*v[6:])
            cityshot=kind!='opening'
            scene.use();c.disable(gl.BLEND|gl.DEPTH_TEST);setu(sky,fw=fw,rt=rt,up=up,lens=ln,seconds=t,power=.44,breath=.15,wind=.25,rise=.10,finale=0.);sq.render(gl.TRIANGLE_STRIP)
            c.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE);c.blend_func=(gl.ONE,gl.ONE)
            setu(pr,vp=vp,t=t,eye=eye,px=1.,level=1.15 if cityshot else .91,wake=-5.,cityLight=0.,energy=.6,waveAge=3.,coloring=1.,bandColor=(.13,.14,.64),rimColor=(.08,.80,1.03))
            for vao,group,op in [(bg,1,.68),(gal,0,.14 if cityshot else .80),(city,3,.96 if cityshot else 0.)]:
                if op:setu(pr,group=float(group),visible=op);vao.render(gl.POINTS)
            c.disable(gl.BLEND);tex.build_mipmaps();out.use();tex.use(0)
            clip=vp@np.array([0,.23 if cityshot else 0.,0.,1.]);pt=tuple(clip[:2]/max(.01,clip[3])*.5+.5)
            setu(lens,hdr=0,exposureControl=1.,visibility=0.,light=1.22 if cityshot else 1.,beacon=pt,distanceToBeacon=float(np.linalg.norm(eye)),atCity=float(cityshot),beaconPower=.68 if clip[3]>0 else 0.,glory=.12 if cityshot else 0.,t=t);lq.render(gl.TRIANGLE_STRIP)
            c.enable(gl.BLEND);c.blend_func=(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
            cards.show('logo',(-.855,1.-963/540),.185,min(1.,(n-716)/24))
            if not cityshot:
                for j,(start,end,_,__) in enumerate(OPENING):
                    alpha=np.clip(min((t-start)/.32,(end-t)/.32),0.,1.)
                    if alpha:place(cards,('history',j),55,823,float(alpha))
            assert enc.submitFilmFrame(out.glo)==0
        assert enc.endFilm()==0;dst.replace(w/(kind+'.mp4'));print(kind,flush=True)
if __name__=='__main__':render()

"""Song 1 v3: render independently addressable Cycles frames of the 30-second sample.

blender -b -t 4 --python-exit-code 1 -P engine/blender/s01_sample_v3.py -- --out work/s01-v3/frames
"""
import argparse
import bisect
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

ROOT = kit.ROOT
FPS = 60
SOURCE_START = 86.0
DURATION = 30
# Instrumental Music Sync taps for the source window. No vocal data.
SOURCE_BEATS = (
    85.7, 86.52, 87.34, 88.16, 88.58, 88.94, 89.52, 91.18, 92.2, 92.8, 93.8, 95.44,
    96.26, 97.06, 97.88, 98.7, 99.5, 100.32, 101.16, 101.94, 102.76, 103.58, 104.36, 105.16,
    105.96, 106.78, 107.58, 108.38, 110.02, 111.64, 113.12, 113.9, 114.9, 115.72,
)
COLORS = ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA",
          "#667AF6", "#9E6AF6", "#EE62A6", "#364E96", "#FFE2A1")
CREAM = "#FFF1D8"
CORE = np.array([-2.65, 0.05, -0.38])
TARGET = np.array([0.0, 0.0, 0.24])


def smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0, 1)
    return u*u*(3-2*u)


def envelope(a, b, t):
    return smooth(a, a+.78, t)*(1-smooth(b-.72,b,t))


def light(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "EMISSION")


def music():
    p = json.loads((ROOT/"project-docs/concert-bible/songs/s01-plan.json").read_text())
    down = [s-SOURCE_START for s in p["downbeats"]]
    crest = next(x["t"]-SOURCE_START for x in p["big_moments"] if x["t"] == 101.94)
    lift = next(x["start"]-SOURCE_START for x in p["sections"] if x["id"] == "climax")
    return down, np.asarray(p["loudness"])[:,1], lift, crest


def sky(scene):
    world = bpy.data.worlds.new("Swirling interstellar clouds")
    scene.world = world
    world.cycles.sampling_method = "NONE"
    world.use_nodes = True
    tree = world.node_tree
    n, l = tree.nodes, tree.links
    coord = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.15, 1.7)
    l.new(coord.outputs["Normal"], mapping.inputs["Vector"])
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 4.1
    cloud.inputs["Detail"].default_value = 2.1
    cloud.inputs["Distortion"].default_value = 1.35
    l.new(mapping.outputs[0], cloud.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    palette = ((.21,"#060A20"),(.38,"#131835"),(.49,"#312555"),(.57,"#6C3C82"),
               (.65,"#A95671"),(.72,"#D99879"),(.81,"#A5CDE7"))
    for i,(pos,c) in enumerate(palette):
        elem = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(pos)
        elem.position,elem.color=pos,kit.hex_rgb(c)
    l.new(cloud.outputs["Fac"], ramp.inputs[0])
    back=n["Background"]
    l.new(ramp.outputs[0],back.inputs["Color"])
    return mapping,back


def stars(name, count, material):
    """Mesh vertices become true Cycles point primitives, with per-point radius."""
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(0,0,0)]*count,[],[])
    rad=mesh.attributes.new("radius","FLOAT","POINT")
    obj=kit.link(bpy.data.objects.new(name,mesh))
    graph=bpy.data.node_groups.new(name,"GeometryNodeTree")
    graph.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    graph.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n,l=graph.nodes,graph.links
    inp=n.new("NodeGroupInput")
    out=n.new("NodeGroupOutput")
    point=n.new("GeometryNodeMeshToPoints")
    attr=n.new("GeometryNodeInputNamedAttribute")
    attr.data_type="FLOAT"
    attr.inputs["Name"].default_value="radius"
    mat=n.new("GeometryNodeSetMaterial")
    mat.inputs["Material"].default_value=material
    l.new(inp.outputs[0],point.inputs["Mesh"])
    l.new(attr.outputs["Attribute"],point.inputs["Radius"])
    l.new(point.outputs[0],mat.inputs["Geometry"])
    l.new(mat.outputs[0],out.inputs[0])
    mod=obj.modifiers.new("Stellar grains","NODES")
    mod.node_group=graph
    return mesh,rad


def update(batch, positions, radius):
    mesh,rad=batch
    mesh.vertices.foreach_set("co",np.asarray(positions,'f4').ravel())
    rad.data.foreach_set("value",np.asarray(radius,'f4'))
    mesh.update()


def heart(angle):
    return np.stack((16*np.sin(angle)**3/16,
        np.zeros_like(angle),
        (13*np.cos(angle)-5*np.cos(2*angle)-2*np.cos(3*angle)-np.cos(4*angle))/16),axis=-1)


def words(content, location, size, font, name, centered=True):
    mat=kit.emission(name, CREAM, 0)
    obj=kit.lit_text(content,location,size,mat,font=font,extrude=.009,bevel=0,name=name)
    obj.data.resolution_u=16
    obj.data.align_y="CENTER"
    if not centered:
        obj.data.align_x="LEFT"
    return obj,light(mat)


def traced_words(content, location, size, font, bubble=False):
    """Each letter kindles in order with a moving, physical grain of light."""
    guide,_=words(content,location,size,font,content+" layout")
    guide.hide_render=True
    bpy.context.view_layer.update()
    width=guide.dimensions.x
    prefix=guide.data.copy()
    probe=kit.link(bpy.data.objects.new("Kerning measurement",prefix))
    probe.hide_render=True
    chars=[]
    for i,c in enumerate(content):
        prefix.body=content[:i+1]
        bpy.context.view_layer.update()
        if c==" ":
            continue
        ob,em=words(c,location,size,font,content+" glyph",False)
        bpy.context.view_layer.update()
        x=probe.dimensions.x
        chars.append((ob,em,x-ob.dimensions.x-width/2,i))
    bpy.data.objects.remove(probe,do_unlink=True)
    bpy.data.objects.remove(guide,do_unlink=True)
    group=kit.link(bpy.data.objects.new(content,None))
    group.location=location
    for obj,em,x,i in chars:
        obj.parent=group
        obj.location=(x,0,0)
    if bubble:
        outline=kit.emission("Warm bubble "+content,"#F6AFB2",0)
        pts=[]
        for i in range(97):
            a=i*math.tau/96
            x=math.copysign(abs(math.cos(a))**.63,math.cos(a))*(width/2+.18)
            y=math.copysign(abs(math.sin(a))**.66,math.sin(a))*size*.74
            if 4.0<a<4.22:
                y-=size*.28*math.sin((a-4.0)/.22*math.pi)
            pts.append((x,y,0))
        ob=tube(content+" bubble",pts,.012,outline)
        ob.parent=group
        border=light(outline)
    else:
        border=None
    motemat=kit.emission(content+" writing spark","#FFC88D",0)
    mote=kit.uv_sphere(content+" writing spark",.038,(0,0,0),motemat,10,6)
    mote.parent=group
    return group,chars,width,border,mote,light(motemat)


def tube(name, coords, radius, mat):
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions="3D"
    data.bevel_depth=radius
    data.bevel_resolution=1
    s=data.splines.new("POLY")
    s.points.add(len(coords)-1)
    s.points.foreach_set("co",np.column_stack((coords,np.ones(len(coords)))).astype('f4').ravel())
    obj=kit.link(bpy.data.objects.new(name,data))
    data.materials.append(mat)
    return obj


def animate_words(bundle,t,start,end,orientation):
    group,chars,width,border,mote,em=bundle
    group.rotation_euler=orientation
    fade=envelope(start,end,t)
    write=smooth(start,start+1.13,t)
    for obj,sh,x,i in chars:
        amount=smooth(i/(len(group.name)+1)-.12,i/(len(group.name)+1)+.045,write)
        obj.hide_render=bool(fade*amount<.006)
        sh.inputs["Strength"].default_value=2.9*fade*amount
    if border:
        border.inputs["Strength"].default_value=1.12*fade
        for ob in group.children:
            if ob.type=="CURVE":
                ob.hide_render=bool(fade<.006)
    mote.location=(-width/2+width*write,-.21, .052)
    mote.hide_render=bool(fade<.01 or write>.998)
    em.inputs["Strength"].default_value=13*fade


def globe():
    obj=kit.uv_sphere("Turning globe of light",1.04,(0,0,.30),None,64,32)
    mesh=obj.data
    uv=mesh.uv_layers.new(name="Longitude and latitude")
    for p in mesh.polygons:
        coords=[]
        for i in p.loop_indices:
            v=mesh.vertices[mesh.loops[i].vertex_index].co.normalized()
            coords.append((i,.5+math.atan2(v.y,v.x)/math.tau,.5+math.asin(v.z)/math.pi))
        split=max(x[1] for x in coords)-min(x[1] for x in coords)>.5
        for i,u,v in coords:
            uv.data[i].uv=(u+(1 if split and u<.5 else 0),v)
    mat=kit.emission("Ocean, continents and atmospheric rim","#5BAAFE",1)
    mesh.materials.append(mat)
    n,l=mat.node_tree.nodes,mat.node_tree.links
    image=n.new("ShaderNodeTexImage")
    image.image=bpy.data.images.load(str(ROOT/"assets/p3d/brand/land_2048.png"))
    image.image.colorspace_settings.name="Non-Color"
    ramp=n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=kit.hex_rgb("#316AC1")
    ramp.color_ramp.elements[1].color=kit.hex_rgb("#F7BD76")
    l.new(image.outputs["Color"],ramp.inputs[0])
    lw=n.new("ShaderNodeLayerWeight")
    mix=n.new("ShaderNodeMixRGB")
    mix.blend_type="ADD"
    mix.inputs[2].default_value=kit.hex_rgb("#6395FF")
    l.new(lw.outputs["Facing"],mix.inputs[0])
    l.new(ramp.outputs[0],mix.inputs[1])
    e=light(mat)
    l.new(mix.outputs[0],e.inputs["Color"])
    return obj,e


class Film:
    def __init__(self,scene):
        rng=np.random.default_rng(41031)
        self.down,self.level,self.lift,self.crest=music()
        self.beats=[round((t-SOURCE_START)*FPS)/FPS for t in SOURCE_BEATS]
        self.mapping,self.background=sky(scene)
        self.camera=kit.camera((0,-11,1.2),(0,0,.2),lens=42)
        self.camera.data.dof.use_dof=False
        self.distant=[]
        self.swarm=[]
        self.halo=[]
        self.confetti=[]
        for i,c in enumerate(COLORS):
            mat=kit.emission("Campaign colour "+c,c,3.7)
            n=340
            p=rng.uniform([-24,2,-12],[24,39,13],(n,3))
            r=rng.uniform(.011,.048,n)
            self.distant.append((stars("Deep star field "+c,n,mat),p,r,rng.uniform(0,math.tau,n)))
            n=257
            p=rng.normal(0,1,(n,3))*[4.4,1.46,1.68]
            phase=rng.uniform(0,math.tau,n)
            rad=rng.uniform(.010,.033,n)
            jitter=rng.normal(0,1,(n,3))
            self.swarm.append((stars("Gathering heart "+c,n,mat),p,phase,rad,jitter))
            n=110
            phase=rng.uniform(0,math.tau,n)
            vel=rng.normal(0,1,(n,3))*[2.1,.93,1.18]
            mag=rng.uniform(.4,1.6,n)
            self.confetti.append((stars("Celebration confetti "+c,n,mat),phase,vel,mag,rng.uniform(.013,.04,n)))
        n=1150
        self.stream=(stars("Travelling starlight",n,kit.emission("Greeting journey","#FFD397",6.2)),
            rng.random(n),rng.normal(0,1,(n,3)),rng.uniform(.007,.018,n))
        self.globe,self.globe_em=globe()
        for j,c in enumerate(("#FFB768","#F17CA8")):
            mat=kit.emission("Heart ribbon "+c,c,0)
            h=heart(np.linspace(0,math.tau,530))*np.array([2.15+j*.18,1,1.97+j*.15])
            h[:,1]=.09+j*.28+.19*np.sin(np.linspace(0,math.tau,len(h))*2)
            h[:,2]+=.40
            ob=tube("Braided heart of light",h,.012,mat)
            self.halo.append((ob,light(mat)))
        star=kit.emission("The star that receives the greeting","#FFD098",3)
        self.star=kit.uv_sphere("Solitary star",.096,CORE,star,24,12)
        self.star_em=light(star)
        f="jost-latin-500-normal.ttf"
        serif="cormorant-garamond-latin-600-italic.ttf"
        self.words=[(traced_words("Greeting",(0,-.40,1.53),.78,f),2.1,8.48),
                    (traced_words("How are you?",(0,-.42,1.62),.67,serif),8.65,15.35),
                    (traced_words("The first phrase to peace",(0,-.78,-2.13),.46,serif),20.55,29.55)]
        self.bubbles=[]
        for phrase,loc,start in (("Hello",(-3.43,.25,1.46),16.45),
                                 ("Hola",(3.36,.43,.72),17.15),
                                 ("Bonjour",(-3.20,.53,-.96),18.15),
                                 ("Ciao",(3.10,.62,-1.10),19.25)):
            bundle=traced_words(phrase,loc,.31,f,True)
            self.bubbles.append((bundle,Vector(loc),start))

    def frame(self,t):
        k=bisect.bisect_right(self.down,t)-1
        beat=math.exp(-max(0,t-self.down[k])*5.1) if k>=0 else 0
        tap=bisect.bisect_right(self.beats,t)-1
        shimmer=math.exp(-max(0,t-self.beats[tap])*11.2) if tap>=0 else 0
        level=np.interp((t+SOURCE_START)*2,np.arange(len(self.level)),self.level)
        build=smooth(self.lift-3.4,self.crest,t)
        gather=smooth(self.lift-.35,self.crest+.05,t)
        response=smooth(8.65,10.1,t)
        opening=smooth(9.5,self.crest+3,t)
        camera=self.camera
        camera.location=(.95-.91*opening+.30*math.sin(t*.125),-9.45-2.45*opening-.49*smooth(21,30,t),
                         .59+.90*opening+.13*math.sin(t*.15))
        camera.rotation_euler=(Vector((-.28+.28*opening,0,.13))-camera.location).to_track_quat("-Z","Y").to_euler()
        self.mapping.inputs["Rotation"].default_value=(.12+t*.016,-.16+t*.009,.11*t/30)
        self.background.inputs["Strength"].default_value=.49+.28*build+.08*level+.035*beat
        self.star.scale=(.74+.47*response+.14*beat,)*3
        self.star_em.inputs["Strength"].default_value=2.0+9.0*response+beat*2.6
        for i,(batch,p,r,phase) in enumerate(self.distant):
            pos=p.copy()
            pos[:,0]+=.31*np.sin(phase+t*.13)+t*.022
            pos[:,2]+=.22*np.cos(phase+t*.18)
            radius=r*(.71+.26*np.sin(phase+t*(1.8+i*.13))**2+.12*beat+.075*shimmer)
            update(batch,pos,radius)
        for i,(batch,p,phase,r,jitter) in enumerate(self.swarm):
            angle=phase+t*(.067+i*.003)
            shape=heart(angle)*[2.17+(i%2)*.12,1,2.0+(i%2)*.12]
            shape[:,1]=.11+.16*np.sin(angle*2+i*.7)
            shape[:,2]+=.40
            orbit=p.copy()
            orbit[:,0]=p[:,0]*np.cos(t*.056)-p[:,1]*np.sin(t*.056)
            orbit[:,1]=p[:,0]*np.sin(t*.056)+p[:,1]*np.cos(t*.056)
            orbit[:,2]+=.30*np.sin(t*.31+phase)
            pos=orbit*(1-gather)+gather*(shape+jitter*(.062+.024*np.sin(t*.54+phase))[:,None])
            radius=r*(.46+.54*build)*(.66+.36*np.sin(phase+t*2.2)**2+.15*beat)
            # Leave the phrase's clear sky between the star flow and the top of frame.
            phrase = envelope(8.65, 15.35, t)
            clear = smooth(.91, 1.35, pos[:, 2]) * (1-smooth(2.11, 2.73, np.abs(pos[:, 0])))
            radius *= 1-.95*phrase*clear
            update(batch,pos,radius)
        batch,phase,jitter,rad=self.stream
        progress=smooth(4.0,9.61,t)
        spread=smooth(9.3,self.lift,t)
        u=(phase+t*(.086+.032*response))%1
        end=CORE*(1-spread)+TARGET*spread
        start=np.array([2.27,.73,-.58])
        pos=start[None,:]+(end-start)[None,:]*u[:,None]
        pos[:,1]+=.47*np.sin(u*math.tau+t*.30)
        pos[:,2]+=.66*np.sin(u*math.pi)+.17*np.sin(t*.91+phase*14)
        pos+=jitter*(.095+.075*np.sin(u*math.pi))[:,None]
        radii=rad*smooth(0,.32,progress)*(1-smooth(progress-.035,progress+.02,u))*(1-.94*gather)
        update(batch,pos,radii)
        dt=t-self.crest
        for i,(batch,phase,velocity,mag,rad) in enumerate(self.confetti):
            birth=phase*.36
            age=np.maximum(0,dt-birth)
            r=1.6+mag*(1-np.exp(-age*.48))*1.9
            a=phase+age*.27
            pos=np.column_stack((r*np.cos(a),.91*np.sin(a*2)+.79*age*.32,r*.66*np.sin(a)))+velocity*(.14+.18*np.minimum(age,5))[:,None]+TARGET
            radius=rad*smooth(0,.34,age)*(1-.62*smooth(3,12,age))*(.71+.35*np.sin(a*3+t*2)**2+.13*beat+.12*shimmer)
            update(batch,pos,radius)
        growth=smooth(self.crest-.80,self.crest,t)
        self.globe.hide_render=bool(growth<.008)
        self.globe.scale=(max(.001,growth),)*3
        self.globe.rotation_euler=(.15,.06,t*.115+.46)
        self.globe_em.inputs["Strength"].default_value=.72+1.02*growth+.42*beat
        for j,(ob,em) in enumerate(self.halo):
            amount=smooth(self.crest-.80+j*.14,self.crest+.12+j*.14,t)
            ob.hide_render=bool(amount<.006)
            ob.rotation_euler.z=.029*math.sin(t*.39+j)
            em.inputs["Strength"].default_value=amount*(3.6+1.4*beat)
        for bundle,a,b in self.words:
            animate_words(bundle,t,a,b,camera.rotation_euler)
        for bundle,loc,start in self.bubbles:
            bundle[0].location=loc+Vector((.19*math.sin(t*.41+start),.18*math.sin(t*.31),.07*(t-start)))
            animate_words(bundle,t,start,start+5.1,camera.rotation_euler)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--first",type=int,default=1)
    cli.add_argument("--last",type=int,default=FPS*DURATION)
    cli.add_argument("--proof",action="store_true")
    cli.add_argument("--samples",type=int,default=2)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    sc=kit.reset()
    size=(960,540) if args.proof else (1920,1080)
    kit.render_setup(sc,*size,args.samples,bounces=1)
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.denoising_use_gpu=False
    sc.cycles.denoising_quality="FAST"
    sc.cycles.use_light_tree=False
    sc.cycles.denoising_input_passes="RGB_ALBEDO"
    sc.render.use_persistent_data=True
    sc.render.image_settings.color_depth="8"
    sc.render.image_settings.file_format="JPEG"
    sc.render.image_settings.quality=96
    sc.render.fps=FPS
    film=Film(sc)
    frames=(1,301,601,901,1201,1501,1741) if args.proof else range(args.first,args.last+1)
    args.out.mkdir(parents=True,exist_ok=True)
    for f in frames:
        path=args.out/f"{f:04d}.jpg"
        if path.is_file():
            continue
        film.frame((f-1)/FPS)
        sc.render.filepath=str(path.resolve())
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()

"""Render the Song 2 30-second motion study in native Cycles frames.

blender -b -P engine/blender/s02_sample.py -- --start 0 --end 30 --out work/frames
Frame indices are zero-based and the end index is exclusive.
"""

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import s02_stills as garden

FPS = 60
DURATION = 30
START = 164.46
CHORUS = (175.68 - START)
NATIVE_FRAMES = FPS * DURATION
PALETTE = ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA",
           "#667AF6", "#9E6AF6", "#EE62A6", "#364E96", "#FFCD83")
ROSES = ("#E95575", "#F9A997", "#FFC768", "#FFF0DA", "#C875B9")


def smooth(a, b, t):
    x = min(1, max(0, (t-a)/(b-a)))
    return x*x*x*(x*(6*x-15)+10)


def lerp(a, b, u):
    return a + (b-a)*u


def heart(theta):
    """An upright heart in the X/Z plane."""
    return Vector((math.sin(theta)**3, 0,
                   (13*math.cos(theta)-5*math.cos(2*theta)-2*math.cos(3*theta)-math.cos(4*theta))/17))


def tube(name, positions, radius, material, closed=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(positions)-1)
    spline.use_cyclic_u = closed
    for point, p in zip(spline.points, positions):
        point.co = (*p, 1)
    data.materials.append(material)
    return kit.link(bpy.data.objects.new(name, data))


def petal_mesh(name, tint, rng, detailed=False):
    """A closed cup with three independently opening whorls."""
    n = 24 if detailed else 13
    nu, nv = (13, 15) if detailed else (7, 8)
    seed = rng.randrange(2**32)
    args = (n, nu, nv)
    bud, faces = garden.rose_head(random.Random(seed), *args, opened=0.015, scale=1, classic=True)
    opened, _ = garden.rose_head(random.Random(seed), *args, opened=0.84, scale=1, classic=True)
    for i, (x, y, z) in enumerate(opened):
        u, v = (i % nu)/(nu-1), ((i//nu) % nv)/(nv-1)
        wav = 0.028*v**5*math.sin(u*13+i//(nu*nv)*1.7)
        opened[i] = (x*(.82+wav), y*(.82+wav), z+.47*wav)
    obj = kit.mesh_obj(name, bud, faces, tint, smooth=True)
    basis = obj.shape_key_add(name="Closed bud")
    whorls = []
    for layer in range(3):
        key = obj.shape_key_add(name=f"Open whorl {layer+1}")
        for idx in range(len(opened)):
            petal = idx//(nu*nv)
            if min(2, (n-1-petal)*3//n) == layer:
                key.data[idx].co = opened[idx]
        whorls.append(key)
    if detailed:
        uv = obj.data.uv_layers.new(name="Petal silk")
        uv.uv.foreach_set("vector", [v for loop in obj.data.loops for v in (
            (loop.vertex_index % nu)/(nu-1), (loop.vertex_index//nu % nv)/(nv-1))])
    return obj, whorls


def plant(root, size, tilt, z_rotation, tint, leaf, stem, rng, hero=False):
    p, whorls = petal_mesh("Rose with independently opening petals", tint, rng, hero)
    p.location = root
    p.scale = (size,)*3
    p.rotation_euler = (tilt, .12*math.sin(z_rotation), z_rotation)
    pos = Vector(root)
    bottom = Vector((root[0]+size*.31, root[1]+size*.12, 0.02))
    elbow = bottom.lerp(pos, .55)+Vector((size*.26, 0, 0))
    tube("Rose cane", [bottom, elbow, pos], .040*size, stem)
    leaf_points, leaf_faces = [], []
    for side in (-1, 1):
        base = bottom.lerp(elbow, .78) if side == -1 else elbow.lerp(pos, .51)
        joint = base + Vector((side*size*.53, -size*.12, size*.11))
        tube("Compound leaf stalk", [base, joint], .018*size, stem)
        for j, (x,y,z) in enumerate(((.44,-.70,.37),(.88,-.11,.36),(.50,.74,.28))):
            length=size*(.60+.16*(j==1))
            if hero:
                garden.leaf(joint, (x*side, y, z), length, leaf, stem)
                continue
            axis=Vector((x*side,y,z)).to_track_quat("X","Z")
            start=len(leaf_points)
            for row in range(7):
                v=row/6
                bow=math.sin(math.pi*v)
                for u in (-1,0,1):
                    leaf_points.append(joint+axis@Vector((v*length, u*.29*bow*length*(1-.17*(row%2)),
                                                           (.19-.09*abs(u))*bow*length)))
            leaf_faces.extend(tuple(start+j for j in face) for face in garden.petal_grid(3,7))
    if leaf_points:
        kit.mesh_obj("Serrated compound rose leaves",leaf_points,leaf_faces,leaf,smooth=True)
    return p, whorls


def motion_scene(scene, performance=None):
    rng = random.Random(9432)
    camera = garden.look((-.3,-1.98,1.12),(0,.18,.88),47,3.8,2.1)
    garden.skyline(scene, camera, ("#17183F","#B47791","#454D80"), landscape=True)
    ground = garden.field()
    garden.garden_floor(rng)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .48
    moon = kit.sun((-.43,.47,-.75),"#9AB9FF",.90,13,"Moonlit outline")
    kit.area((1.9,-1.1,2.6),(0,0,.64),"#A6ADFF",75,2.0,"Cool garden fill")
    kit.area((-2.6,1.25,2.8),(0,.5,.71),"#B7A3FC",105,2.2,"Violet frost rim")
    warm = kit.area((-.54,-.65,2.0),(0,.12,.74),"#FFD09A",9,1.12,"Warmth finding the first rose")
    spill = kit.area((1.2,3.15,3.1),(0,2.25,.61),"#FFAA78",0,3.5,"Warmth across the garden")
    leaf = kit.principled("Emerald cuticle", "#395F41", .44, noise=.34, bump=.15, bump_scale=79)
    stem = kit.principled("Copper green stems", "#697454", .58)
    petals = [kit.principled("Satin garden petals", c, .51, sss=.08, noise=.20, noise_scale=48) for c in ROSES]
    hero_tint = garden.petal_material("Fine branching veins and velvet of the first rose","#EB7792",.43)
    hero, keys = plant((-.21, .20, .88), .273, .57, 1.22, hero_tint, leaf, stem, rng, True)
    p2, k2 = plant((.54,.57,.74),.212,.31,-.7,petals[3],leaf,stem,rng,True)
    blooms = [(keys, CHORUS), (k2, CHORUS+2.3)]
    plants = [hero, p2]
    for side in (-1, 1):
        for row in range(13):
            for j in range(2):
                y = .63+row*.55+rng.uniform(-.21,.21)
                x = side*(1.02+.57*j+.15*math.sin(y*.55)+rng.uniform(-.23,.23))
                size = rng.uniform(.113,.214)
                p, k = plant((x,y,rng.uniform(.46,.80)),size,rng.uniform(.15,.67),rng.uniform(-math.pi,math.pi),
                             rng.choice(petals),leaf,stem,rng)
                blooms.append((k, CHORUS+1.15+y*.68+rng.uniform(0,1.1)))
                plants.append(p)

    glass = kit.principled("Dew", "#EEF7FF",.10,transmission=.83)
    glass.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value=1.333
    bead = kit.uv_sphere("Dew mesh",1,(0,0,-6),glass,12,8)
    drops=[]
    for j in range(36):
        i=rng.randrange(len(hero.data.vertices))
        d=bead.copy()
        r=rng.uniform(.0024,.0091)
        d.scale=(r,r*.89,r*.74)
        kit.link(d)
        drops.append((d,i,r))

    glitter=[]
    motes=[]
    for i in range(340):
        color=PALETTE[i%len(PALETTE)]
        if i<len(PALETTE):
            template=kit.uv_sphere("Glitter prototype",1,(0,0,-7),kit.emission("Glitter",color,5.4),8,5)
            glitter.append(template)
        pos=Vector((rng.uniform(-3.3,3.3),rng.uniform(-1.55,7.2),rng.uniform(.19,3.05)))
        ob=glitter[i%len(PALETTE)].copy()
        kit.link(ob)
        motes.append((ob,pos,rng.uniform(.002,.0137),rng.random()*math.tau))

    spark_mesh=kit.petal_mesh("Lifted rose petal")
    spark_mesh.materials.append(kit.principled("Lit petal backs","#F7A195",.55,emit="#F57791",emit_strength=.36))
    petals_air=[]
    for i in range(48):
        ob=kit.link(bpy.data.objects.new("Petal lifting into the heart",spark_mesh))
        petals_air.append((ob,rng.uniform(.75,1.24),rng.uniform(0,math.tau)))

    words = garden.WORDS["encouragement"]
    wording=(words[0].title(),"\n".join(words[1]),"Give someone hope.")
    words_mat=[kit.glow_glass("Cream moonlight in dew","#FFF0D9",2.7,1.4) for _ in wording]
    opacity_inputs=[]
    texts=[]
    for i,body in enumerate(wording):
        obj=kit.lit_text(body,(0,0,-9),1,words_mat[i],
                         font="cormorant-garamond-latin-600-italic.ttf",
                         extrude=.013,bevel=0,spacing=1.04)
        shader=words_mat[i].node_tree
        output=next(node for node in shader.nodes if node.type=="OUTPUT_MATERIAL")
        emission=output.inputs["Surface"].links[0].from_socket
        transparent=shader.nodes.new("ShaderNodeBsdfTransparent")
        blend=shader.nodes.new("ShaderNodeMixShader")
        shader.links.new(transparent.outputs[0],blend.inputs[1])
        shader.links.new(emission,blend.inputs[2])
        shader.links.new(blend.outputs[0],output.inputs["Surface"])
        opacity_inputs.append(blend.inputs[0])
        obj.data.resolution_u=16
        if i==1:
            obj.data.space_line=1.05
        texts.append(obj)

    heart_nodes=[]
    for i in range(84):
        ob=bead.copy()
        ob.data=glitter[i%10].data
        kit.link(ob)
        heart_nodes.append(ob)
    halo = [tube("Heart echo in light",[heart(k*math.tau/120) for k in range(120)],.008,
                 kit.emission("Heart reflection", color,2.7),True)
            for color in ("#FFC089","#F78DB9")]
    globe=kit.uv_sphere("Small world within the heart",.34,(0,0,-8),kit.principled("Blue light on the globe",
                        "#69A5C9",.42,emit="#487BFF",emit_strength=.55),40,23)
    gb=globe.data.materials[0].node_tree
    noise=gb.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=4.5
    ramp=gb.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.49
    ramp.color_ramp.elements[0].color=kit.hex_rgb("#4169BB")
    ramp.color_ramp.elements[1].position=.56
    ramp.color_ramp.elements[1].color=kit.hex_rgb("#A7D3A4")
    gb.links.new(noise.outputs["Fac"],ramp.inputs[0])
    gb.links.new(ramp.outputs[0],gb.nodes["Principled BSDF"].inputs["Base Color"])

    bubbles=[]
    for word,col in (("Je crois en toi","#F4A8D7"),("You can do it!","#FFCE83"),("Ánimo","#93DEF4")):
        mat=kit.emission("Kind word in a bubble",col,2.5)
        coords=[]
        for j in range(64):
            a=math.tau*j/64
            cx=.78*math.cos(a)
            z=.29*math.sin(a)
            if 4.02<a<4.38:
                z-=.17*max(0,1-abs(a-4.20)/.18)
            coords.append((cx,0,z))
        rim=tube("Bubble of kind words",coords,.006,mat,True)
        obj=kit.lit_text(word,(0,0,0),.21,mat,font="cormorant-garamond-latin-600-normal.ttf",
                         extrude=.003,bevel=0)
        obj.rotation_euler=(math.pi/2,0,0)
        obj.location.y=-.012
        obj.parent=rim
        bubbles.append(rim)

    # Persistent screen-space glare reacts to moving light rendered inside the scene.
    tree=bpy.data.node_groups.new("Soft bloom", "CompositorNodeTree")
    scene.compositing_node_group=tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    render=tree.nodes.new("CompositorNodeRLayers")
    glow=tree.nodes.new("CompositorNodeGlare")
    glow.inputs["Type"].default_value="Fog Glow"
    glow.inputs["Quality"].default_value="High"
    glow.inputs["Threshold"].default_value=1.45
    output=tree.nodes.new("NodeGroupOutput")
    tree.links.new(render.outputs["Image"],glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"],output.inputs["Image"])

    beats=json.loads((kit.ROOT/"project-docs/concert-bible/songs/s02-plan.json").read_text())["downbeats"]

    if performance is not None:
        return performance(scene, camera, ground, moon, warm, spill, plants, blooms, drops, motes,
                           petals_air, halo, heart_nodes, globe, bubbles, texts, beats)

    def pose(frame_index):
        t=frame_index/FPS
        reveal=smooth(CHORUS,20.1,t)
        rise=smooth(5.1,19.4,t)
        prep=smooth(2,10.9,t)
        last=max((b-START for b in beats if b-START<=t),default=-3)
        beat=math.exp(-5.4*(t-last))
        camera.location=Vector((lerp(-.40,.91,rise)+.15*math.sin(t*.17),
                                lerp(-1.99,-6.65,reveal)-prep*.44,
                                lerp(1.03,3.08,rise)))
        target=Vector((lerp(-.18,.06,rise),lerp(.08,2.38,reveal),lerp(1.055,1.10,rise)))
        sight=target-camera.location
        camera.rotation_euler=sight.to_track_quat("-Z","Y").to_euler()
        camera.data.lens=lerp(47,38,reveal)
        camera.data.dof.focus_distance=sight.length
        camera.data.dof.aperture_fstop=lerp(3.0,5.1,reveal)
        warm.data.energy=8+49*prep+99*smooth(CHORUS,CHORUS+.45,t)+beat*(4+16*reveal)
        spill.data.energy=(105+35*beat)*smooth(CHORUS+.4,19.2,t)
        for whorls,start in blooms:
            for j,key in enumerate(whorls):
                key.value=smooth(start+.35*j,start+2.4+.56*j,t)
        bpy.context.view_layer.update()
        transform=hero.matrix_world
        for ob,index,r in drops:
            vertex=hero.data.shape_keys.key_blocks[0].data[index].co.copy()
            for key in keys:
                vertex+=(key.data[index].co-hero.data.shape_keys.key_blocks[0].data[index].co)*key.value
            ob.location=transform@vertex
            ob.location.y-=r*.48

        center=Vector((0,2.95,1.77))
        bloom=smooth(8.9,11.1,t)*(1-smooth(11.4,15.2,t))
        for i,(ob,p,r,a) in enumerate(motes):
            drift=Vector((.16*math.sin(t*.30+a),.12*math.cos(t*.24+a),.12*math.sin(t*.40+a)))
            radial=(p-Vector((-.24,.2,.86))).normalized()
            ob.location=p+drift+.31*bloom*radial
            twinkle=.47+.53*max(0,math.sin(t*2.48+a))**5
            q=r*(.48+.57*twinkle)*(1+.65*bloom+.40*beat*reveal)
            ob.scale=(q,)*3

        for i,(ob,k,a) in enumerate(petals_air):
            birth=CHORUS+i*.082
            q=smooth(birth,birth+.72,t)
            u=smooth(birth,20.7,t)
            start=Vector((-.27+.8*math.sin(a),.25+.54*math.cos(a),.93+.12*math.sin(a)))
            goal=center+.79*heart(math.tau*i/len(petals_air))
            ob.location=start.lerp(goal,u)+Vector((.35*math.sin(t+a),.24*math.cos(t*.6+a),.12*math.sin(t+a)))*(1-u)
            ob.rotation_euler=(a+t*.34, a*.4+t*.18, a-t*.29)
            ob.scale=(.070*q*k,)*3
            ob.hide_render=q<.005

        for i,ob in enumerate(heart_nodes):
            q=smooth(16.1+i*.038,19.4+i*.026,t)
            ob.location=center+.89*heart(i*math.tau/len(heart_nodes)+t*.024)
            ob.location.y+=.095*math.sin(i*.91+t*.9)
            size=.013*q*(.8+.45*beat+.25*math.sin(i+t))
            ob.scale=(size,)*3
            ob.hide_render=q<.005
        for i,ob in enumerate(halo):
            q=smooth(20.5+i*.42,24.2+i*.42,t)
            ob.location=center+Vector((.095*(i*2-1),.07*i,-.008))
            ob.scale=(.88+.13*i,)*3
            ob.data.bevel_depth=.0075*q
            ob.hide_render=q<.003
        q=smooth(22.5,27.2,t)
        globe.location=center+Vector((0,.075,.045))
        globe.rotation_euler=(.13,-.24,.34+t*.18)
        globe.scale=(q,)*3
        globe.hide_render=q<.005

        intervals=((.84,2.1,7.5,8.6),(8.69,10.0,15.8,17.3),(20.13,21.52,28.5,30))
        for i,(obj,(a,b,c,d)) in enumerate(zip(texts,intervals)):
            opacity=smooth(a,b,t)*(1-smooth(c,d,t))
            obj.hide_render=opacity<.004
            dist=2.8
            width=dist*camera.data.sensor_width/camera.data.lens
            obj.location=garden.frame(camera,0,(.357,.343,.389)[i]+(1-opacity)*.018,dist)
            obj.rotation_euler=camera.rotation_euler
            size=(.091,.068,.084)[i]*width
            obj.scale=(size*(.94+.06*opacity),)*3
            opacity_inputs[i].default_value=opacity
            # A line of dew gathers into and lifts away from the typography.
            if .003<opacity<.995:
                for j,(ob,_,r,phase) in enumerate(motes[:54]):
                    f=j/53
                    ob.location=garden.frame(camera, (f-.5)*.62,
                         .344+(.06*(1-opacity))*math.sin(phase+t),dist-.08+f*.18)
                    q=(.002+(1-opacity)*.004)*(1+beat*.2)
                    ob.scale=(q,)*3
        for i,rim in enumerate(bubbles):
            at=16.9+2.50*i
            appear=smooth(at,at+1.35,t)*(1-smooth(at+4.7,at+5.8,t))
            move=smooth(at,at+5.8,t)
            x=(-1 if i%2==0 else 1)*(.31+.06*move)
            rim.location=garden.frame(camera,x,-.07+.13*move,3.55+i*.3)
            rim.rotation_euler=camera.rotation_euler
            rim.rotation_euler.rotate_axis("X", -math.pi/2)
            rim.scale=(.30*appear,)*3
            rim.hide_render=appear<.005
            for child in rim.children:
                child.hide_render=rim.hide_render

    return pose


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=NATIVE_FRAMES)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--step", type=int, default=1)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 0 <= args.start < args.end <= NATIVE_FRAMES or args.step<1:
        parser.error("use an exclusive frame range inside the 30-second sample")
    scene=kit.reset()
    kit.render_setup(scene,int(1920*args.scale),int(1080*args.scale),args.samples,bounces=4)
    scene.cycles.diffuse_bounces=1
    scene.cycles.denoising_prefilter="FAST"
    scene.cycles.denoising_quality="BALANCED"
    scene.cycles.adaptive_threshold=.105
    scene.render.use_persistent_data=True
    scene.render.fps=FPS
    scene.render.image_settings.color_depth="8"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=10
    pose=motion_scene(scene)
    # Direct lights do the lighting. Tiny emissive decorations stay visible
    # without thousands of moving emitters in the direct-light sampling tree.
    for material in bpy.data.materials:
        if material.node_tree and any(node.type=="EMISSION" for node in material.node_tree.nodes):
            material.cycles.emission_sampling="NONE"
    args.out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    for i in range(args.start,args.end,args.step):
        scene.frame_set(i+1)
        pose(i)
        destination=(args.out/f"{i:04d}.png").resolve()
        temporary=destination.with_suffix(".partial.png")
        scene.render.filepath=str(temporary)
        bpy.ops.render.render(write_still=True)
        temporary.replace(destination)
    print(f"Rendered {len(range(args.start,args.end,args.step))} native Cycles frames in {time.monotonic()-start:.2f} seconds")


if __name__=="__main__":
    main()

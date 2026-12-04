"""Full Song 2 performance, rendered from the native rose-garden asset."""
import argparse
import math
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import s02_sample as sample
import s02_stills as garden
from s02_sample import FPS, heart, lerp, smooth, tube

FRAMES = 13638  # 212.288 s of approved score, followed by at least 15 s of picture hold
COLORS = ("#FF4B5A", "#FFAF4C", "#FFCD01", "#28BB4A", "#3DB4FF",
          "#637AFF", "#A768FF", "#FF56AA", "#304D9B")
WARMTH = ((0, .04), (21, .08), (32.28, .31), (46, .38), (54.78, .65),
          (66, .28), (70.6, .58), (92, .69), (108.22, .33), (126.94, .15),
          (151, .20), (164.46, .38), (175.68, .91), (188, 1), (196.4, .77),
          (207, .50), (228, .50))

# time, camera position, point of interest, focal length
VIEWS = (
    (0, (-3.8,-8.3,2.90), (0,3.9,2.45), 41),
    (7, (-2.7,-7.15,2.30), (0,3.0,1.76), 41),
    (14, (-1.45,-5.80,1.43), (-.12,1.7,1.14), 43),
    (23, (-.65,-2.74,.94), (-.24,.17,.90), 49),
    (34, (-.46,-1.11,1.04), (-.21,.20,.90), 62),
    (43, (-.99,-.97,1.11), (-.13,.28,.87), 49),
    (54.78, (-.63,-3.72,1.79), (.04,1.33,.91), 43),
    (63, (.88,-2.48,1.25), (.39,.76,.79), 48),
    (71, (1.15,-.76,1.10), (.53,.57,.74), 60),
    (81, (1.66,-1.1,1.35), (.85,1.65,.69), 48),
    (95, (1.48,-3.52,2.35), (.14,3.08,.91), 41),
    (109, (.20,-6.88,4.18), (0,5.66,1.19), 39),
    (121, (-2.50,-6.35,4.82), (-.45,7.2,1.88), 42),
    (135, (-3.86,-4.96,3.20), (-.72,5.27,1.41), 42),
    (150, (-2.63,-2.98,1.66), (-.45,2.10,.78), 47),
    (163, (-.64,-1.56,.93), (-.21,.20,.86), 60),
    (170, (-.39,-1.43,1.09), (-.14,.47,.88), 56),
    (175.68, (-.19,-2.12,1.31), (.02,1.17,.97), 49),
    (184, (.69,-5.47,2.79), (.02,2.82,1.15), 43),
    (194, (1.05,-6.05,2.68), (0,3.0,1.48), 45),
    (202, (.53,-5.90,2.73), (0,3.15,2.72), 47),
    (212, (.10,-5.75,3.12), (0,3.59,3.36), 45),
    (227.4, (-.25,-5.38,3.36), (.02,4.0,3.57), 45),
)


def profile(keys, t):
    for (a, low), (b, high) in zip(keys, keys[1:]):
        if t <= b:
            return lerp(low, high, smooth(a, b, t))
    return keys[-1][1]


def ride(rows, t, index):
    """Cubic Hermite interpolation with a shared tangent on both sides of each cue."""
    def val(i):
        raw = rows[i][index]
        return Vector(raw) if isinstance(raw, tuple) else raw

    def slope(i):
        a, b = max(i-1, 0), min(i+1, len(rows)-1)
        return .74 * (val(b)-val(a))/(rows[b][0]-rows[a][0])

    for i in range(len(rows)-1):
        a, b = rows[i][0], rows[i+1][0]
        if t <= b:
            u = max(0, (t-a)/(b-a))
            return ((2*u**3-3*u*u+1)*val(i)+(-2*u**3+3*u*u)*val(i+1)
                    +(u**3-2*u*u+u)*(b-a)*slope(i)+(u**3-u*u)*(b-a)*slope(i+1))
    return val(len(rows)-1)


def face(camera, obj, x, y, size, depth):
    width = depth*camera.data.sensor_width/camera.data.lens
    obj.location = garden.frame(camera, x, y, depth)
    obj.rotation_euler = camera.rotation_euler
    obj.scale = (width*size,)*3
    return width


def ink(name, color, strength=1):
    mat = kit.emission(name, color, strength)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    light = out.inputs["Surface"].links[0].from_socket
    blend = nodes.new("ShaderNodeMixShader")
    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0],blend.inputs[1])
    links.new(light,blend.inputs[2])
    links.new(blend.outputs[0],out.inputs["Surface"])
    return mat, blend.inputs[0]


def lettering(body, tint, size, x, y, window, font, intensity=1.5, tracking=1.0):
    material, opacity = ink(body, tint, intensity)
    obj = kit.lit_text(body, (0,0,-20), 1, material, font=font,
                       extrude=.006, bevel=.0015, spacing=tracking, name=body)
    obj.data.resolution_u = 12
    return obj, opacity, size, x, y, window


def mark_mesh(path):
    """Build the official shared mark as seven groups of colored Blender geometry."""
    data = np.load(path)
    groups = []
    for part in range(7):
        verts, faces, rgba = [], [], []
        for left, right, y, r, g, b, _ in data[data[:, 6] == part]:
            start = len(verts)
            z = .013*part + (.11*max(0,1-(left/.43)**2-((y-.16)/.4)**2) if part in (3,4) else 0)
            verts.extend(((left,y,z),(left,y-1/160,z),(right,y-1/160,z),(right,y,z)))
            faces.append((start,start+1,start+2,start+3))
            rgba.extend(kit.hex_rgb(f"{int(r):02x}{int(g):02x}{int(b):02x}"))
        material, opacity = ink(f"Print colors of the official emblem, part {part}", "#FFFFFF")
        shader = material.node_tree.nodes
        attr = shader.new("ShaderNodeVertexColor")
        attr.layer_name = "Campaign colors"
        em = next(n for n in shader if n.type == "EMISSION")
        material.node_tree.links.new(attr.outputs["Color"], em.inputs["Color"])
        obj = kit.mesh_obj(f"Official emblem geometry, part {part}", verts, faces, material)
        color = obj.data.color_attributes.new(name="Campaign colors", type="FLOAT_COLOR", domain="FACE")
        color.data.foreach_set("color", rgba)
        groups.append((obj,opacity))
    return groups


def add_cards():
    serif = "cormorant-garamond-latin-600-normal.ttf"
    italic = "cormorant-garamond-latin-600-italic.ttf"
    sans = "outfit-latin-700-normal.ttf"
    gold, cream, coral = "#FFCB83", "#FFF4DE", "#EE5266"
    title=(.35,1.2,6.2,7.6)
    song=(7.1,8.4,13.2,15.0)
    end=(205.0,207.4,229.,230.)
    return [
        lettering("HEALING CONCERT",gold,.020,0,.149,title,sans,2.0,1.43),
        lettering("The Words of Mother’s Love",cream,.058,0,.040,title,serif),
        lettering("That Bring Peace",cream,.044,0,-.091,title,italic),
        lettering("LAS VEGAS",gold,.015,0,-.231,title,sans,1.6,1.52),
        lettering("The Rose",cream,.086,0,.037,song,serif,1.95),
        lettering("The Rose",cream,.032,-.337,-.329,(16,17,23,24),serif),
        lettering("The Words of Mother’s Love That Bring Peace",cream,.014,-.228,-.373,
                  (16,17,23,24),italic),
        lettering("HEALING CONCERT",coral,.020,0,.189,end,sans,.9,1.52),
        lettering("The Words of","#253551",.040,0,.079,end,sans,.9),
        lettering("Mother’s Love",coral,.108,0,-.056,end,sans,.95),
        lettering("That Bring Peace","#21519D",.072,0,-.202,end,sans,.95),
    ]


def show_alpha(window,t):
    a,b,c,d = window
    return smooth(a,b,t)*(1-smooth(c,d,t))


def build_performance(mark_path):
    def setup(scene, camera, ground, moon, warm, spill, plants, blooms, drops, motes,
              petals, halo, heart_nodes, globe, bubbles, sample_text, beats):
        rng = random.Random(131)
        words = garden.WORDS
        ivory = "#FFF2DA"
        serif = "cormorant-garamond-latin-600-normal.ttf"
        italic = "cormorant-garamond-latin-600-italic.ttf"
        expression_cards = []
        for key, phrase, meaning, color, start in (
            ("respect", "I’d love to hear more about your thoughts.", "Make room to listen.", COLORS[5], 31.),
            ("inclusiveness", "It’s okay. I understand.", "Help someone feel accepted.", COLORS[3], 67.),
            ("encouragement", "I’ll pray (or root) for you.\nEverything will go well.", "Give someone hope.", COLORS[6], 162.),
        ):
            body = (words[key][0].title(),phrase,meaning)
            offsets = (0, 7.4, 15.5)
            for i,(line, offset) in enumerate(zip(body,offsets)):
                at = start+offset
                expression_cards.append(lettering(line, color if i==0 else ivory,
                    (.075,.050 if key=="respect" else .065,.066)[i],0,.323,
                    (at,at+1.14,at+6.38,at+7.35), italic if i else serif, 3.9 if i==0 else 2.4))
        for obj in sample_text:
            obj.hide_render = True
        cards = add_cards()
        title_logo = mark_mesh(mark_path)
        final_logo = mark_mesh(mark_path)
        rules = []
        for y, window, half in ((-.172,(.35,1.2,6.2,7.6),.047),(-.153,(7.1,8.4,13.2,15.),.058)):
            mat,alpha=ink("Fine gold foil", "#FFCB83",1.95)
            ob=tube("Thin Gold Rule",[(-half,0,0),(half,0,0)],.0015,mat)
            rules.append((ob,alpha,y,window))

        pastel = ("#4D9EE0","#FFB999","#FFEABF","#D7B7EF","#6BAEEB")
        world_nodes=scene.world.node_tree.nodes
        ramp=next(n.color_ramp for n in world_nodes if n.type=="VALTORGB")
        height_map=next(n for n in world_nodes if n.type=="MAP_RANGE")
        evening=[Vector(e.color) for e in ramp.elements]
        morning=[Vector(kit.hex_rgb(c)) for c in pastel]
        horizon_lights=[]
        for obj in scene.objects:
            if obj.name.startswith("Rounded and weathered ridge"):
                bsdf=obj.data.materials[0].node_tree.nodes["Principled BSDF"]
                horizon_lights.append((bsdf.inputs["Emission Color"],bsdf.inputs["Emission Strength"]))
        hills_day=("#AD8ABC","#C4A1BF","#F6B2C1")
        background = scene.world.node_tree.nodes["Background"].inputs["Strength"]
        frosts = [n for n in ground.data.materials[0].node_tree.nodes if n.type=="VALTORGB"]
        frost_colors=[(e, Vector(e.color)) for n in frosts for e in n.color_ramp.elements]
        soil_shader=ground.data.materials[0].node_tree.nodes["Principled BSDF"]
        soil_shader.inputs["Emission Color"].default_value=kit.hex_rgb("#CAA4C7")
        day_key=kit.area((.65,1.4,6.3),(0,4.5,0),"#FFDBBC",0,8.0,"Soft sunrise over the ground")
        heart_border=[heart(math.tau*i/84) for i in range(84)]
        heart_mesh=kit.mesh_obj("Heart sculpted from the lifted petals",
            [(p.x,p.z,0) for p in heart_border], [tuple(range(84))]).data
        next(ob for ob in scene.objects if ob.data==heart_mesh).hide_render=True
        hearts=[]
        for i in range(36):
            ob=kit.link(bpy.data.objects.new("Small hearts carried in the rising air",heart_mesh.copy()))
            ob.data.materials.append(kit.emission("Luminous petal in a campaign color",COLORS[i%9],1.1))
            hearts.append(ob)
        for obj,_,_,_,_,_ in expression_cards:
            obj.data.space_line=1.04
        dew_cloud=[]
        spark_meshes=[]
        for col in COLORS:
            prototype = kit.uv_sphere("Colored dew seed",1,(0,0,-10),kit.emission("Campaign color in dew",col,3.2),6,4)
            spark_meshes.append(prototype.data)
        for i,(ob,p,r,a) in enumerate(motes):
            ob.data=spark_meshes[i%9]
            heading=Vector((rng.uniform(-.08,.08),rng.uniform(-.07,.07),rng.uniform(-.031,.045)))
            dew_cloud.append((ob,p,r,a,heading))
        stars=[]
        for i in range(128):
            ob=kit.link(bpy.data.objects.new("Dew glints over the winter horizon", spark_meshes[i%9]))
            speed = rng.uniform(.13,.32)
            x,y,z=rng.uniform(-12,12),rng.uniform(4,21),rng.uniform(1.35,5.5)
            stars.append((ob,Vector((x,y,z)),rng.uniform(.009,.038),speed,rng.random()*math.tau))
        air_poses=[]
        for i,(ob,k,phase) in enumerate(petals):
            x=rng.uniform(-2,2)
            y=rng.uniform(.3,6.8)
            air_poses.append(Vector((x,y,rng.uniform(.55,.92))))
        leaves=[]
        for side in (-1,1):
            for i in range(5):
                mat=kit.principled("Leaf spray catching the light","#6EA269",.45,
                                   emit="#FFE7AF",emit_strength=.48)
                before=set(scene.objects)
                garden.leaf(Vector((0,0,-12)),(.55*side,0,.5),.15-i*.010,mat,mat)
                new=[ob for ob in scene.objects if ob not in before]
                for ob in new:
                    ob.hide_render=True
                leaf=next(ob for ob in new if ob.name.startswith("Serrated leaflet"))
                leaves.append((leaf,side,i))
        ring = tube("Dew orbit tracing the globe",[(.43*math.cos(a*math.tau/76),0,
                     .43*math.sin(a*math.tau/76)) for a in range(76)],.007,
                     kit.emission("Pearl light in orbit", "#FFF1C9",2.4),True)
        base_rotations=[p.rotation_euler.copy() for p in plants]
        morph_colors=(.099,.113,.082,.075,.060,.095,.098)

        def pose(frame):
            t=frame/FPS
            daylight=smooth(196.4,208.2,t)
            sky_day=smooth(190.8,210.0,t)
            crest=profile(WARMTH,t)
            last=max((b for b in beats if b<=t),default=0)
            beat=math.exp(-3.8*(t-last))
            camera.location=ride(VIEWS,t,1)
            aim=ride(VIEWS,t,2)-camera.location
            camera.rotation_euler=aim.to_track_quat("-Z","Y").to_euler()
            camera.data.lens=ride(VIEWS,t,3)
            camera.data.dof.focus_distance=aim.length
            camera.data.dof.aperture_fstop=lerp(6.4,3.4,max(
                smooth(23,31,t)*(1-smooth(39,49,t)),smooth(62,67,t)*(1-smooth(73,79,t)),
                smooth(152,160,t)*(1-smooth(174,183,t))))
            text_hold=max(show_alpha(row[-1],t) for row in expression_cards)
            camera.data.dof.aperture_fstop=lerp(camera.data.dof.aperture_fstop,10.5,text_hold)
            moon.data.energy=.92+1.42*daylight
            moon.data.color=Vector(kit.hex_rgb("#9AB9FF")[:3]).lerp(Vector(kit.hex_rgb("#FFE4C7")[:3]),daylight)
            warm.data.energy=7+171*crest+24*beat*crest
            spill.data.energy=8+248*crest+37*beat*crest
            background.default_value=.60+.65*daylight
            soil_shader.inputs["Emission Strength"].default_value=.41*daylight
            day_key.data.energy=176*daylight
            gradient=lerp(.60,.21,sky_day)
            height_map.inputs["From Min"].default_value=-gradient
            height_map.inputs["From Max"].default_value=gradient
            for el,a,b in zip(ramp.elements,evening,morning):
                el.color=a.lerp(b,sky_day)
            for i,(col,strength) in enumerate(horizon_lights):
                col.default_value=Vector(kit.hex_rgb(("#273140","#4B536E","#666D88")[i])).lerp(
                    Vector(kit.hex_rgb(hills_day[i])), daylight)
                strength.default_value=.16+.17*i+.51*daylight
            for el,col in frost_colors:
                el.color=col.lerp(Vector(kit.hex_rgb("#BFAE9A")),daylight*.29)
            for i,(plant,(whorls,_),r) in enumerate(zip(plants,blooms,base_rotations)):
                y=plant.location.y
                if i==0:
                    open_now=.57*smooth(31.9,37.5,t)+.43*smooth(175.68,178.5,t)
                elif i==1:
                    open_now=smooth(70.6,75,t)
                else:
                    a=(39+y*6) if i%3 else (175.68+y*.65)
                    open_now=smooth(a,a+4.4,t)
                for j,key in enumerate(whorls):
                    key.value=open_now**(1+j*.62)
                plant.rotation_euler=(r.x+.045*math.sin(t*.51+i*1.7),r.y+.035*math.sin(t*.38+i),r.z)
            bpy.context.view_layer.update()
            hero=plants[0]
            base=hero.data.shape_keys.key_blocks[0]
            for ob,index,r in drops:
                v=base.data[index].co.copy()
                for key in blooms[0][0]:
                    v+=(key.data[index].co-base.data[index].co)*key.value
                ob.location=hero.matrix_world@v
                ob.location.y-=r*.48

            signature=max(show_alpha((a,a+1.2,a+6.1,a+7.4),t) for a in (16,48,93,113,141,182))
            for i,(ob,alpha,size,x,y,window) in enumerate(cards):
                opacity=signature if i in (5,6) else show_alpha(window,t)
                if i==5:
                    x=-.345
                if i==6:
                    x=-.239
                ob.hide_render=opacity < .004
                alpha.default_value=opacity
                face(camera,ob,x,y+.022*(1-opacity),size,7.4 if i>=7 else 4.2)
            for ob,alpha,y,window in rules:
                k=show_alpha(window,t)
                ob.hide_render=k<.004
                alpha.default_value=k
                face(camera,ob,0,y,max(.08,k),4.12)

            for i,(ob,p,r,a,heading) in enumerate(dew_cloud):
                drift=.048*t*heading+Vector((.15*math.sin(t*.26+a),.12*math.cos(t*.21+a),
                                            .16*math.sin(t*.23+a)))
                ob.location=p+drift
                k=r*(.53+.47*math.sin(t*.79+a)**6)*(1+.44*crest+.28*beat*crest)
                ob.scale=(k,)*3
            for ob,alpha,size,x,y,window in expression_cards:
                k=show_alpha(window,t)
                ob.hide_render=k < .004
                alpha.default_value=k
                depth=min(3.85,max(.65,aim.length*.70))
                face(camera,ob,x,y+.07+.023*(1-k),size*(.96+.04*k),depth)
                if .005<k<.99:
                    for j,(grain,_,_,phase,_) in enumerate(dew_cloud[:64]):
                        u=j/63
                        wander=math.sin(phase+t*.42)
                        grain.location=garden.frame(camera,.64*(u-.5),
                            y+.07+.019*wander+.071*(1-k)*wander,depth*.985)
                        radius=depth*(.0012+.0023*(1-k))*k
                        grain.scale=(radius,)*3
            for j,obj in enumerate(hearts):
                p=(j*.73)%1
                side=1 if j%2 else -1
                x=side*(.31+.16*p)+.018*math.sin(j+t*.15)
                y=(j*.873+t*.014)%1-.5
                q=smooth(200+j*.059,206+j*.04,t)
                face(camera,obj,x,y,(.010+.014*p)*q,7.4+3*p)
                obj.rotation_euler.rotate_axis("Y",.7*math.sin(j+t*.31))
                obj.hide_render=q<.006
            for i,(ob,p,r,s,a) in enumerate(stars):
                ob.location=p+Vector((math.sin(a)*s*t*.12,.21*math.sin(t*.19+a),
                                      s*t*.013+.22*math.cos(t*.28+a)))
                k=r*(.64+.36*math.sin(t*.94+a)**4)*(1-.38*daylight)
                ob.scale=(k,)*3

            center = Vector((.05,3.15,1.76))
            glory=smooth(173.9,181.9,t)
            arrive=smooth(192,199.4,t)
            card_rise=smooth(201.9,207.1,t)
            depth=8.86
            card_center=garden.frame(camera,0,lerp(.003,.329,card_rise),depth)
            lock=smooth(198.8,204.7,t)
            display_center=center.lerp(card_center,lock)
            shrink=lerp(1.,.49,card_rise)
            for i,((ob,k,a),seed) in enumerate(zip(petals,air_poses)):
                fly=smooth(173.3+i*.125,178.7+i*.13,t)
                circle=heart(math.tau*i/len(petals)+a*.05)
                aim_pet=center+.82*circle
                goal=display_center+.84*shrink*circle
                # Warm air rises at different rates before the individual arcs converge.
                flight=Vector((.44*math.sin(t*.57+a),.26*math.cos(t*.37+a),
                               .58+.28*math.sin(t*.43+a)))
                ob.location=(seed+flight*fly).lerp(aim_pet,smooth(181+i*.06,189+i*.05,t)).lerp(goal,arrive)
                ob.rotation_euler=(a+t*.19,a*.5+t*.14,a-t*.14)
                q=.083*k*fly*(1-smooth(198.2+i*.022,202.8+i*.022,t))
                ob.scale=(q,)*3
                ob.hide_render=q<.001
            for i,ob in enumerate(heart_nodes):
                show=smooth(180+i*.034,187+i*.046,t)*(1-smooth(200.1,204.2,t))
                pos=heart(math.tau*i/len(heart_nodes)+t*.009)
                side = -1 if i%2 else 1
                span=Vector((.20*side,.02*i/len(heart_nodes),0))*arrive
                ob.location=display_center+shrink*(.91*pos+span)
                q=show*(.015+.007*math.sin(i+t)**4)
                ob.scale=(q,)*3
                ob.hide_render=q<.001
            for i,ob in enumerate(halo):
                draw=smooth(187.8+i,192.4+i,t)*(1-smooth(198.9+i,202.5+i,t))
                ob.location=display_center+Vector((.23*(i*2-1)*arrive,.07*i,0))
                ob.scale=(shrink*(.80+.11*i),)*3
                ob.data.bevel_depth=.012*draw
                ob.hide_render=draw < .005
            for ob,side,i in leaves:
                k=smooth(192.3+.19*i,195.2+.19*i,t)*(1-smooth(199.0,202.4,t))
                a=t*.34+i*.29
                seed=Vector((side*(1.18+.13*i),2.8,.7+.12*i))
                goal=display_center+Vector((side*(.30+.035*i),-.28,.05+.087*i))
                ob.location=seed.lerp(goal,smooth(192.5,199.2,t))+Vector((.14*math.sin(a),0,.12*math.cos(a)))*(1-arrive)
                ob.rotation_euler=(0,-.73+side*.21,0 if side>0 else math.pi)
                ob.scale=(k,)*3
                ob.hide_render=k < .004
            planet=smooth(187,194.,t)*(1-smooth(199.2,203.,t))
            globe.location=display_center+Vector((-.014,-.12,.16))
            globe.rotation_euler=(.19*(1-arrive),.45*(1-arrive),t*.065*(1-arrive))
            globe.scale=(planet*(1+.07*glory),)*3
            globe.hide_render=planet<.003
            ring.location=globe.location
            ring.rotation_euler=(.45*(1-arrive),.11,0)
            q=smooth(193,198.5,t)*(1-smooth(201.1,203.7,t))
            ring.scale=(q,)*3
            ring.hide_render=q<.003

            for i,(ob,alpha) in enumerate(title_logo):
                overture=show_alpha((.2,1.1,6.15,7.4),t)
                show=max(overture,signature)
                ob.hide_render=show < .004
                alpha.default_value=show
                if overture>signature:
                    face(camera,ob,0,.307,.067,4.24)
                else:
                    face(camera,ob,-.417,-.363,.058,4.24)
            for i,(ob,alpha) in enumerate(final_logo):
                a=(196.1,195.9,197.9,197.45,198.4,198.2,198.5)[i]
                q=smooth(a,a+4.3,t)
                ob.hide_render=q<.004
                alpha.default_value=q
                ob.location=display_center
                ob.rotation_euler=camera.rotation_euler
                width=depth*camera.data.sensor_width/camera.data.lens
                scale=lerp(morph_colors[i]*width,.084*width,card_rise)*(.94+.06*q)
                ob.scale=(scale,)*3
            for i,rim in enumerate(bubbles):
                a=180.0+i*4
                k=show_alpha((a,a+1.15,a+6.1,a+7.2),t)
                wing=(-1 if i%2==0 else 1)
                rim.location=garden.frame(camera,wing*(.315+.036*smooth(a,a+7.2,t)),
                                         -.104+.072*smooth(a,a+7.2,t),4.4)
                rim.rotation_euler=camera.rotation_euler
                rim.rotation_euler.rotate_axis("X",-math.pi/2)
                rim.scale=(.49*k,)*3
                rim.hide_render=k<.003
                for child in rim.children:
                    child.hide_render=rim.hide_render
        return pose
    return setup


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mark",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--start",type=int,default=0)
    ap.add_argument("--end",type=int,default=FRAMES)
    ap.add_argument("--frames",type=int,nargs="+")
    ap.add_argument("--samples",type=int,default=3)
    ap.add_argument("--percent",type=int,default=100)
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    frames=args.frames if args.frames is not None else range(args.start,args.end)
    if not frames or min(frames)<0 or max(frames)>=FRAMES:
        ap.error("frame numbers are zero based and must be inside the performance")
    sc=kit.reset()
    kit.render_setup(sc,1920,1080,args.samples,bounces=3)
    sc.render.resolution_percentage=args.percent
    sc.render.fps=FPS
    sc.render.use_persistent_data=True
    sc.cycles.diffuse_bounces=1
    sc.cycles.denoising_prefilter="FAST"
    sc.cycles.denoising_quality="FAST"
    sc.cycles.adaptive_threshold=.15
    sc.render.image_settings.color_depth="8"
    sc.render.image_settings.file_format="JPEG"
    sc.render.image_settings.quality=96
    pose=sample.motion_scene(sc,build_performance(args.mark))
    for material in bpy.data.materials:
        if material.node_tree and any(node.type=="EMISSION" for node in material.node_tree.nodes):
            material.cycles.emission_sampling="NONE"
    args.out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    for i in frames:
        sc.frame_set(i+1)
        pose(i)
        dest=(args.out/f"{i:05d}.jpg").resolve()
        partial=dest.with_suffix(".partial.jpg")
        sc.render.filepath=str(partial)
        bpy.ops.render.render(write_still=True)
        partial.replace(dest)
    print(f"Rendered {len(frames)} native 3D frames in {time.monotonic()-start:.2f} seconds",flush=True)


if __name__=="__main__":
    main()

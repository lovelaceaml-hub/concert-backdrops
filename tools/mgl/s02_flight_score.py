"""Camera excursions in score seconds, local scale in metres and bank direction."""
ROUTES = [
    (16, 32, 0.75, -1),
    (58, 69, 0.85, 1),
    (116.4, 129, 0.9, -1),
    (160, 170, 1.1, 1),
    (186, 200, 1.35, -1),
]
PALETTE = ((1.54, 0.86, 0.3), (1.15, 0.16, 0.3))
HOLDS = [(36.2, 47.3), (48.3, 55.7), (71.0, 83.5), (84.5, 99.0), (131.2, 144.8), (145.8, 158.9), (171.3, 185.4)]


def close_leaf_material(fragment):
    """The final sweep grazes the near leaf at 190.2 s, well inside its focus distance."""
    return fragment.replace("uniform float age,veil,mirror;",
                            "uniform float age,veil,mirror,time;").replace(
        "if(a<.009)discard;", """
    if(kind==1 && time>189.55 && time<190.85){
        // A vane inside the near defocus disc loses contrast before it hits the near plane.
        float pass=smoothstep(189.55,189.88,time)*(1.-smoothstep(190.50,190.85,time));
        float cameraZ=1./gl_FragCoord.w;
        a*=mix(1.,smoothstep(.36,.94,cameraZ),pass);
    }
    if(a<.009)discard;""")

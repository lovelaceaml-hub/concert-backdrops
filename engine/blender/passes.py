"""Cycles passes for scene-linear film finishing."""

def setup(scene, *, glow=False, depth=False):
    """Write a multilayer EXR with half-float colour and Cycles' native Z."""
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):          # Blender 5: multilayer EXR is a media type, not a file format
        settings.media_type = "MULTI_LAYER_IMAGE"
        settings.file_format = "OPEN_EXR_MULTILAYER"
    else:
        settings.file_format = "OPEN_EXR_MULTILAYER"
    scene.render.image_settings.color_depth = "16"
    scene.render.image_settings.exr_codec = "ZIP"
    layer = scene.view_layers[0]
    layer.use_pass_z = depth
    if glow:
        for name in ("Glint", "HeroGlint"):
            aov = layer.aovs.add()
            aov.name = name
            aov.type = "COLOR"


def emitter(material, *, hero=False):
    """Mark a material's visible emission. Use a unique material for a hero light."""
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type in {"EMISSION", "BSDF_PRINCIPLED"})
    if shader.type == "EMISSION":
        color, strength = shader.inputs["Color"], shader.inputs["Strength"]
    else:
        color, strength = shader.inputs["Emission Color"], shader.inputs["Emission Strength"]
    power = tree.nodes.new("ShaderNodeCombineXYZ")
    multiply = tree.nodes.new("ShaderNodeVectorMath")
    multiply.operation = "MULTIPLY"
    output = tree.nodes.new("ShaderNodeOutputAOV")
    output.name = "HeroGlint" if hero else "Glint"
    output.aov_name = output.name
    if strength.is_linked:
        value = strength.links[0].from_socket
    else:
        value = tree.nodes.new("ShaderNodeValue").outputs[0]
        value.default_value = strength.default_value
        tree.links.new(value, strength)
    for target in power.inputs:
        tree.links.new(value, target)
    if color.is_linked:
        tree.links.new(color.links[0].from_socket, multiply.inputs[0])
    else:
        multiply.inputs[0].default_value = color.default_value[:3]
    tree.links.new(power.outputs[0], multiply.inputs[1])
    tree.links.new(multiply.outputs["Vector"], output.inputs["Color"])
    return value


def render_range(options, fps, fade_end, build):
    """Render absolute frames. Shutter renders start from a fresh dependency graph."""
    import math
    from pathlib import Path
    from time import perf_counter

    import bpy
    import numpy as np

    out = Path(options.outdir)
    out.mkdir(parents=True, exist_ok=True)
    if options.times:
        jobs = [(f"t{t:07.2f}", t) for t in map(float, options.times.split(","))]
    else:
        jobs = [(f"{f:06d}", f / fps) for f in range(options.start, options.end)]
    exr = options.glow or options.depth
    bundle = None if options.motion_blur else build(options)
    black = None
    for name, t in jobs:
        path = out / (name + (".exr" if exr else ".png"))
        if t >= fade_end:
            if exr:
                continue
            if black is None:
                width, height = int(1920 * options.scale), int(1080 * options.scale)
                black = bpy.data.images.new("black", width, height)
                black.pixels.foreach_set(np.tile([0, 0, 0, 1], width * height).astype(np.float32))
            black.filepath_raw = str(path.resolve())
            black.file_format = "PNG"
            black.save()
            continue

        start = perf_counter()
        # Rebuilding avoids history-dependent Cycles motion meshes on a part boundary.
        scene, film, motion, particles = bundle or build(options)
        if bundle is None:
            black = None
        if motion:
            motion.pose(t, film.frame)
        else:
            frame = math.floor(t * fps + 1e-6)
            scene.frame_set(frame, subframe=max(0.0, t * fps - frame))
            film.frame(t)
        if particles:
            film.update_particles(t, particles)
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        print("FRAME", name, round(perf_counter() - start, 2), flush=True)

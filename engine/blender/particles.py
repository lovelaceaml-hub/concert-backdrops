"""Frame-driven Geometry Nodes instances in the campaign's expression colours."""

import math

import bpy
import numpy as np

import kit
from p3d.words import NINE


def _prototype(kind):
    if kind == "glitter":
        return [(0, 0, 0.7), (-1, 0, 0), (0, -0.6, 0), (1, 0, 0), (0, 0.6, 0), (0, 0, -0.4)], [
            (pole, i, 1 + i % 4) for pole in (0, 5) for i in range(1, 5)]
    if kind == "petal":
        return [(0, -1, 0), (-0.65, -0.2, 0.13), (-0.55, 0.54, 0.28), (0, 1, 0.35),
                (0.55, 0.54, 0.28), (0.65, -0.2, 0.13), (0, 0.15, 0.0)], [
            (6, i, (i + 1) % 6) for i in range(6)]
    if kind == "heart":
        angles = np.arange(24) * math.tau / 24
        outline = [(math.sin(a)**3, (13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))/17, 0)
                   for a in angles]
        return outline + [(0, 0, 0.24)], [(24, (i + 1) % 24, i) for i in range(24)]
    raise ValueError(f"Unknown particle shape {kind}")


class Field:
    def __init__(self, name, *, count, bounds, sizes, speed, kinds, seed, emission=1.0):
        rng = np.random.default_rng(seed)
        lo, hi = np.asarray(bounds, dtype=float)
        points = rng.uniform(lo, hi, (count, 3))
        obj = kit.mesh_obj(name, points.tolist(), [], None)
        prototypes = bpy.data.collections.new(name + " prototypes")
        bpy.context.scene.collection.children.link(prototypes)
        for kind in kinds:
            verts, faces = _prototype(kind)
            for i, color in enumerate(NINE):
                mat = kit.principled(f"{name} {kind} {i}", color, rough=0.38, emit=color, emit_strength=emission)
                proto = kit.mesh_obj(f"{name} {kind} {i}", verts, faces, mat)
                for collection in tuple(proto.users_collection):
                    collection.objects.unlink(proto)
                prototypes.objects.link(proto)
                proto.location.z = -1000

        tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
        tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        modifier = obj.modifiers.new(name, "NODES")
        modifier.node_group = tree
        # the amount lives on a Value node inside the tree: Blender 5 no longer takes modifier[identifier] = value
        amount_node = tree.nodes.new("ShaderNodeValue")
        amount_node.name = amount_node.label = "Amount"
        amount_node.outputs[0].default_value = 1.0
        self.modifier, self.amount = modifier, amount_node.outputs[0]
        self.object = obj

        def plug(socket, value):
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, socket)
            else:
                socket.default_value = value

        def math_node(operation, *values):
            node = tree.nodes.new("ShaderNodeMath")
            node.operation = operation
            for socket, value in zip(node.inputs, values):
                plug(socket, value)
            return node.outputs[0]

        def attribute(name, values, type_name):
            data = obj.data.attributes.new(name, type_name, "POINT")
            data.data.foreach_set("value", values)
            node = tree.nodes.new("GeometryNodeInputNamedAttribute")
            node.data_type = type_name
            node.inputs["Name"].default_value = name
            return node.outputs["Attribute"]

        inputs = tree.nodes.new("NodeGroupInput").outputs
        outputs = tree.nodes.new("NodeGroupOutput").inputs
        time = tree.nodes.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        delta = hi - lo
        # Natural, smooth drift (Anthony, 2026-12-03: what he asked of the drifting things was smoothness, not one
        # direction). Each particle keeps its own gentle heading, mostly level, wrapping softly through the box, with
        # a slow sway; nothing jitters back and forth and nothing marches one way across the picture.
        azimuth = rng.uniform(0, math.tau, count)
        climb = rng.uniform(-0.25, 0.35, count)
        heading = np.column_stack((np.cos(azimuth), np.sin(azimuth), climb))
        heading /= np.linalg.norm(heading, axis=1, keepdims=True)
        speeds = rng.uniform(*speed, count)
        sway_rate = rng.uniform(0.25, 0.6, count)           # radians a second: a slow, breathing sway
        seed_phase = rng.uniform(0, math.tau, (count, 3))
        sway_amp = np.minimum(0.06, 0.04 * delta.min())
        px = attribute("phase", (points[:, 0] - lo[0]) / delta[0], "FLOAT")
        sway_t = math_node("MULTIPLY", time, attribute("sway", sway_rate, "FLOAT"))
        next_position = tree.nodes.new("ShaderNodeCombineXYZ")
        edges = []
        for k, axis in enumerate("XYZ"):
            start_k = attribute("p0" + axis.lower(), (points[:, k] - lo[k]) / delta[k], "FLOAT")
            rate_k = attribute("v" + axis.lower(), heading[:, k] * speeds / delta[k], "FLOAT")
            phase_k = math_node("FRACT", math_node("MULTIPLY_ADD", time, rate_k, start_k))
            edges.append(math_node("MINIMUM", phase_k, math_node("SUBTRACT", 1.0, phase_k)))
            sway = math_node("SINE", math_node("ADD", sway_t, attribute("s" + axis.lower(), seed_phase[:, k], "FLOAT")))
            plug(next_position.inputs[axis], math_node("ADD", math_node("MULTIPLY_ADD", phase_k, delta[k], lo[k]),
                                                       math_node("MULTIPLY", sway, float(sway_amp))))
        phase = math_node("FRACT", math_node("MULTIPLY_ADD", time, 0.05, px))
        bend = math_node("SINE", math_node("ADD", sway_t, math_node("MULTIPLY", px, 19.0)))
        moving = tree.nodes.new("GeometryNodeSetPosition")
        plug(moving.inputs["Geometry"], inputs["Geometry"])
        plug(moving.inputs["Position"], next_position.outputs[0])

        edge = math_node("MINIMUM", edges[0], math_node("MINIMUM", edges[1], edges[2]))
        fade = math_node("MINIMUM", 1.0, math_node("MULTIPLY", edge, 14.0))
        size = attribute("size", rng.uniform(*sizes, count), "FLOAT")
        scale = math_node("MULTIPLY", math_node("MULTIPLY", size, fade), self.amount)
        spin = tree.nodes.new("ShaderNodeCombineXYZ")
        plug(spin.inputs["X"], math_node("MULTIPLY_ADD", time, 0.55, px))
        plug(spin.inputs["Y"], math_node("MULTIPLY", bend, 0.6))
        plug(spin.inputs["Z"], math_node("MULTIPLY_ADD", time, -0.4, phase))
        collection = tree.nodes.new("GeometryNodeCollectionInfo")
        collection.inputs["Collection"].default_value = prototypes
        collection.inputs["Separate Children"].default_value = True
        collection.inputs["Reset Children"].default_value = True

        instances = tree.nodes.new("GeometryNodeInstanceOnPoints")
        plug(instances.inputs["Points"], moving.outputs["Geometry"])
        plug(instances.inputs["Instance"], collection.outputs["Instances"])
        instances.inputs["Pick Instance"].default_value = True
        variants = rng.permutation(np.arange(count) % (len(kinds) * len(NINE))).astype(np.int32)
        plug(instances.inputs["Instance Index"], attribute("variant", variants, "INT"))
        plug(instances.inputs["Rotation"], spin.outputs[0])
        plug(instances.inputs["Scale"], scale)
        plug(outputs["Geometry"], instances.outputs[0])

    def set_amount(self, amount):
        self.amount.default_value = float(amount)
        self.object.hide_render = amount < 0.001
        self.object.update_tag()

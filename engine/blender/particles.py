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
        px = attribute("phase", (points[:, 0] - lo[0]) / delta[0], "FLOAT")
        rate = attribute("speed", rng.uniform(*speed, count) / delta[0], "FLOAT")
        phase = math_node("FRACT", math_node("ADD", px, math_node("MULTIPLY", time, rate)))
        position = tree.nodes.new("GeometryNodeInputPosition").outputs[0]
        xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
        plug(xyz.inputs[0], position)
        bend = math_node("SINE", math_node("ADD", math_node("MULTIPLY", time, 2.3),
                                           math_node("MULTIPLY", px, 19.0)))
        next_position = tree.nodes.new("ShaderNodeCombineXYZ")
        plug(next_position.inputs["X"], math_node("MULTIPLY_ADD", phase, delta[0], lo[0]))
        plug(next_position.inputs["Y"], xyz.outputs["Y"])
        plug(next_position.inputs["Z"], math_node("ADD", xyz.outputs["Z"], math_node("MULTIPLY", bend, 0.035)))
        moving = tree.nodes.new("GeometryNodeSetPosition")
        plug(moving.inputs["Geometry"], inputs["Geometry"])
        plug(moving.inputs["Position"], next_position.outputs[0])

        edge = math_node("MINIMUM", phase, math_node("SUBTRACT", 1.0, phase))
        fade = math_node("MINIMUM", 1.0, math_node("MULTIPLY", edge, 30.0))
        size = attribute("size", rng.uniform(*sizes, count), "FLOAT")
        scale = math_node("MULTIPLY", math_node("MULTIPLY", size, fade), self.amount)
        spin = tree.nodes.new("ShaderNodeCombineXYZ")
        plug(spin.inputs["X"], math_node("MULTIPLY_ADD", time, 1.8, px))
        plug(spin.inputs["Y"], math_node("MULTIPLY", bend, 0.85))
        plug(spin.inputs["Z"], math_node("MULTIPLY_ADD", time, -1.13, phase))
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

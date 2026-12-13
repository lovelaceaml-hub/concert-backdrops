"""Check that both film scripts evaluate the same shutter poses in separate parts."""

import importlib
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/blender"))


def snapshot(scene, film, shutter, field, frame):
    seconds = frame / film.sc.render.fps
    shutter.pose(seconds, film.frame)
    film.update_particles(seconds, field)
    result = {}
    for offset in (-0.25, 0.0, 0.25):
        moment = frame + offset
        scene.frame_set(int(moment), subframe=moment % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        poses = []
        for obj in shutter.objects:
            if obj.hide_render:
                continue
            evaluated = obj.evaluated_get(graph)
            poses.extend(np.asarray(evaluated.matrix_world).flat)
            if obj in shutter.deform:
                poses.extend(value for vertex in evaluated.data.vertices for value in vertex.co)
        instances = []
        for instance in graph.object_instances:
            if instance.is_instance and instance.parent.original == field.object:
                matrix = tuple(np.asarray(instance.matrix_world).flat)
                instances.append((tuple(instance.persistent_id), matrix))
        matrices = np.asarray([matrix for _, matrix in sorted(instances)])
        result[offset] = (np.asarray(poses), matrices)
    return result


def main():
    song, raw_frame = sys.argv[sys.argv.index("--") + 1:]
    frame = int(raw_frame)
    movie = importlib.import_module(f"s{song}_film")
    settings = SimpleNamespace(depth=True, glow=True, motion_blur=True, instances=True, scale=0.2, samples=2)
    first = snapshot(*movie.build(settings), frame)
    snapshot(*movie.build(settings), frame - 1)
    second = snapshot(*movie.build(settings), frame)
    for offset in first:
        for a, b in zip(first[offset], second[offset]):
            assert np.array_equal(a, b), f"Song {song} frame {frame}, shutter offset {offset} differs"
    poses, matrices = first[0.0]
    assert len(matrices) >= 2000
    assert not np.array_equal(first[-0.25][0], first[0.25][0])
    assert not np.array_equal(first[-0.25][1], first[0.25][1])
    print(f"Song {song} frame {frame}: {len(matrices)} instances and {len(poses)} pose values match at three shutter samples")


if __name__ == "__main__":
    main()

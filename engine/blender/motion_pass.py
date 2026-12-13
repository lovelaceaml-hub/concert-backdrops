"""Feed procedural transforms and mesh deformation into the Cycles shutter."""

from array import array
import math


class Shutter:
    def __init__(self, scene, fps, objects, deform=()):
        self.scene, self.fps = scene, fps
        self.objects = tuple(dict.fromkeys(objects))
        self.deform = {}
        for obj in self.objects:
            if obj.animation_data is not None:
                raise ValueError(f"{obj.name} already has animation")
        for obj in deform:
            if obj.data.shape_keys is not None:
                raise ValueError(f"{obj.name} already has shape keys")
            self.deform[obj] = [obj.shape_key_add(name=name) for name in ("Basis", "Shutter open", "Shutter close")]
            obj.cycles.use_deform_motion = True
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.5
        if hasattr(scene.render, "motion_blur_position"):
            scene.render.motion_blur_position = "CENTER"
        else:
            scene.cycles.motion_blur_position = "CENTER"

    def pose(self, seconds, evaluate):
        """Bake one centred shutter without depending on a previous rendered frame."""
        scene = self.scene
        frame = seconds * self.fps
        centre = math.floor(frame + 1e-6)
        subframe = max(0.0, frame - centre)
        frame = centre + subframe
        for obj in self.objects:
            obj.animation_data_clear()
        for obj in self.deform:
            obj.data.shape_keys.animation_data_clear()
        scene.frame_set(centre, subframe=subframe)

        def capture(time):
            evaluate(time)
            transforms, vertices = {}, {}
            for obj in self.objects:
                if obj.hide_render:
                    continue
                transforms[obj] = (obj.location.copy(), obj.rotation_euler.copy(), obj.scale.copy())
                if obj in self.deform:
                    points = array("f", [0]) * (3 * len(obj.data.vertices))
                    obj.data.vertices.foreach_get("co", points)
                    vertices[obj] = points
            return transforms, vertices

        early, early_mesh = capture(seconds - 0.25 / self.fps)
        late, late_mesh = capture(seconds + 0.25 / self.fps)
        current, current_mesh = capture(seconds)
        for obj, mid in current.items():
            for t, snapshot in ((frame - 0.25, early), (frame, current), (frame + 0.25, late)):
                sample = snapshot.get(obj, mid)
                # A wrapped particle has reset offscreen, so skip its discontinuous jump.
                if (sample[0] - mid[0]).length > 0.75:
                    sample = mid
                for prop, value in zip(("location", "rotation_euler", "scale"), sample):
                    setattr(obj, prop, value)
                    obj.keyframe_insert(data_path=prop, frame=t)
        for obj, mid in current_mesh.items():
            basis, left, right = self.deform[obj]
            basis.data.foreach_set("co", mid)
            left.data.foreach_set("co", early_mesh.get(obj, mid))
            right.data.foreach_set("co", late_mesh.get(obj, mid))
            for t, weights in ((frame - 0.25, (1, 0)), (frame, (0, 0)), (frame + 0.25, (0, 1))):
                for shape, weight in zip((left, right), weights):
                    shape.value = weight
                    shape.keyframe_insert(data_path="value", frame=t)
        scene.frame_set(centre, subframe=subframe)

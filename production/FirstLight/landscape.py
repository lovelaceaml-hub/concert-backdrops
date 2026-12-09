import numpy as np
from scipy.ndimage import map_coordinates
from scipy.interpolate import RegularGridInterpolator


def valley(z):
    return 4.3 * np.sin(z * 0.043) + 2.8 * np.sin(z * 0.092 + 0.6)


class Alpine:
    def __init__(self):
        rng = np.random.default_rng(4108)
        self.x = x = np.linspace(-225, 225, 521)
        self.z = z = np.linspace(-300, 150, 501)
        X, Z = np.meshgrid(x, z)
        noise = rng.random((256, 256))

        def n(px, pz):
            return map_coordinates(noise, [pz, px], order=3, mode="grid-wrap", prefilter=True)

        off = n(X * 0.023 + 53, Z * 0.019 + 84)
        river = valley(Z)
        bank = np.abs(X - river)
        ridge = np.zeros_like(X)
        for k, w in [
            (0.021, 1.0),
            (0.049, 0.42),
            (0.108, 0.19),
            (0.239, 0.08),
            (0.51, 0.039),
            (1.2, 0.015),
        ]:
            ridge += (
                w * (1.0 - abs(2 * n(X * k + off * 0.78 + 3.4, Z * k + off * 0.59 + 94) - 1.0)) ** 2
            )
        base = (1 - np.exp(-((bank / 32) ** 2))) * (
            (5.2 + 12 * ridge) + 8 * n(X * 0.038, Z * 0.033)
        )
        for cx, cz, h, wx, wz in [
            (-38, -54, 41, 25, 31),
            (44, -59, 52, 30, 37),
            (-59, -120, 57, 34, 43),
            (30, -126, 49, 26, 34),
            (-22, -168, 61, 25, 40),
            (65, -176, 51, 34, 42),
            (-60, 17, 28, 27, 26),
            (49, 18, 27, 24, 30),
            (-39, 73, 38, 29, 38),
            (54, 68, 34, 25, 35),
            (-5, -238, 67, 59, 50),
        ]:
            dx = (X - cx) / wx
            dz = (Z - cz) / wz
            dist = np.sqrt(dx * dx + dz * dz)
            base += h * np.maximum(0, 1.0 - dist / 1.53) ** 1.53 * (0.76 + 0.36 * ridge)
        bed = base - 3.5 - 0.7 * n(X * 0.10, Z * 0.07)
        self.get = RegularGridInterpolator((z, x), bed, bounds_error=False, fill_value=0)
        dyz, dyx = np.gradient(bed, z, x)
        normal = np.stack([-dyx, np.ones_like(X), -dyz], axis=-1)
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        pos = np.stack([X, bed, Z], axis=2)
        self.vertices = np.concatenate([pos, normal], axis=2).astype("f4")
        idx = np.arange(X.size, dtype="i4").reshape(X.shape)
        self.indices = np.stack(
            (idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]),
            axis=-1,
        ).astype("i4")
        self.trees = self.forest(rng)

    def ground(self, x, z):
        return float(self.get((z, x)))

    def forest(self, rng):
        # Layered conifer boughs build an uneven silhouette at the ridgelines and near shore.
        points = []
        for _ in range(1950):
            z = rng.uniform(-160, 100)
            x = valley(z) + rng.choice([-1, 1]) * rng.uniform(9, 65)
            y = self.ground(x, z)
            if not 0.04 < y < 15.5:
                continue
            ht = rng.uniform(1.2, 4.4)
            rad = ht * rng.uniform(0.13, 0.22)
            # Separate radial sprays leave daylight between the needles and ragged lower boughs.
            for j in range(8):
                f = (j + 0.45) / 8.9
                N = 8 if j < 5 else 6
                theta = np.arange(N) * 2 * np.pi / N + rng.uniform(0, 6.283)
                rr = rad * (1.0 - f) ** 0.80 * rng.uniform(0.78, 1.13, N)
                dx = np.cos(theta)
                dz = np.sin(theta)
                cy = y + ht * f
                outer = np.c_[x + rr * dx, cy + ht * rng.uniform(-0.13, -0.045, N), z + rr * dz]
                left = np.c_[
                    x + rr * (0.58 * dx - 0.24 * dz),
                    cy + ht * 0.027 + 0 * rr,
                    z + rr * (0.58 * dz + 0.24 * dx),
                ]
                right = np.c_[
                    x + rr * (0.58 * dx + 0.24 * dz),
                    cy + ht * 0.017 + 0 * rr,
                    z + rr * (0.58 * dz - 0.24 * dx),
                ]
                root = np.tile([x, cy + ht * 0.145, z], (N, 1))
                for q in (
                    np.stack([root, left, outer], axis=1),
                    np.stack([root, outer, right], axis=1),
                ):
                    norm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
                    norm /= np.maximum(1e-6, np.linalg.norm(norm, axis=1)[:, None])
                    points.append(
                        np.concatenate([q, np.repeat(norm[:, None], 3, axis=1)], axis=2).reshape(
                            -1, 6
                        )
                    )

        return np.vstack(points).astype("f4")

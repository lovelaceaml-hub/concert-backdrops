import unittest

import numpy as np

from engine.paper import _shift


class PaperShiftTests(unittest.TestCase):
    def test_partial_shifts_do_not_wrap(self):
        image = np.arange(1, 13).reshape(3, 4)
        for dx, dy in ((0, 0), (1, 1), (-1, -1), (3, -2), (-3, 2)):
            with self.subTest(dx=dx, dy=dy):
                expected = np.zeros_like(image)
                for y in range(image.shape[0]):
                    for x in range(image.shape[1]):
                        if 0 <= y + dy < image.shape[0] and 0 <= x + dx < image.shape[1]:
                            expected[y + dy, x + dx] = image[y, x]
                np.testing.assert_array_equal(_shift(image, dx, dy), expected)

    def test_shift_at_or_beyond_edge_is_empty(self):
        image = np.ones((3, 4), dtype=np.float32)
        for dx, dy in ((4, 0), (5, 0), (-4, 0), (-5, 0),
                       (0, 3), (0, 4), (0, -3), (0, -4), (5, -4)):
            with self.subTest(dx=dx, dy=dy):
                np.testing.assert_array_equal(_shift(image, dx, dy), np.zeros_like(image))


if __name__ == "__main__":
    unittest.main()

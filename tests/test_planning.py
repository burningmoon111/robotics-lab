import unittest
from lab.planners import (
    arena,
    grid,
    rrt,
    clear,
    start,
    goal,
    length,
    simplify,
    maps,
    check_route,
)


class TestPlanning(unittest.TestCase):
    def test_corner(self):
        self.assertFalse(clear((0, 0), (1, 1), {(0, 0), (1, 1)}))
        self.assertFalse(clear((1, 1), (0, 0), {(0, 0), (1, 1), (0, 1)}))

    def test_unreachable(self):
        for a in [True, False]:
            self.assertFalse(grid({start, goal}, a)[0])
        self.assertFalse(rrt({start, goal}, [start, goal], 0, 10)[0])

    def test_grid_costs(self):
        for name in maps:
            f, _ = arena(name)
            a, b = [grid(f, k)[0] for k in [True, False]]
            check_route(a, f)
            check_route(b, f)
            self.assertAlmostEqual(length(a), length(b))

    def test_shortcut(self):
        for name in maps:
            f, p = arena(name)
            for seed in range(30):
                path = rrt(f, p, seed)[0]
                self.assertTrue(path)
                result = simplify(path, f)
                check_route(result, f)
                self.assertLessEqual(length(result), length(path) + 1e-8)
                self.assertEqual([x for x in path if x in result], result)

    def test_budget(self):
        f, p = arena("Slalom")
        self.assertFalse(rrt(f, p, 0, 400, 0.6)[0])
        self.assertTrue(rrt(f, p, 0, 1200, 0.6)[0])

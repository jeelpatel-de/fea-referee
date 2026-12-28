"""The three parts: their shape, and what a hand calculation expects.

Units: mm, N, MPa. Every shape is flat (2D) with a thickness.
The mesh of each part is made by connecting two curves: the "feature" side
(the hole or the rounded corner, where the stress is high) and the opposite side.
"""
import numpy as np
from skfem import MeshQuad

STEEL = 210_000.0    # stiffness (Young's modulus)
POISSON = 0.3        # how much steel gets thinner when it is pulled


def line(a, b):
    return lambda s: np.outer(1 - s, a) + np.outer(s, b)


def arc(center, radius, start, end):
    """Part of a circle. Angles in degrees."""
    def curve(s):
        angle = np.radians(start + (end - start) * s)
        return np.column_stack([center[0] + radius * np.cos(angle), center[1] + radius * np.sin(angle)])
    return curve


def sweep(segments, pieces):
    """Mesh between two curves. Each segment = (feature curve, opposite curve, share of the pieces)."""
    feature, opposite = [], []
    for i, (a, b, share) in enumerate(segments):
        s = np.linspace(0, 1, max(1, round(share * pieces)) + 1)[0 if i == 0 else 1:]
        feature.append(a(s))
        opposite.append(b(s))
    feature, opposite = np.vstack(feature), np.vstack(opposite)
    across = np.linspace(0, 1, pieces + 1) ** 1.6      # smaller pieces near the feature
    points = (1 - across)[:, None, None] * feature + across[:, None, None] * opposite
    n = len(feature)
    corner = (np.arange(pieces)[:, None] * n + np.arange(n - 1)).ravel()
    return MeshQuad(np.ascontiguousarray(points.reshape(-1, 2).T),
                    np.array([corner, corner + 1, corner + n + 1, corner + n]))


class PlateWithHole:
    """200 x 100 mm plate, pulled at both ends. We simulate one quarter."""
    title, feature = "Plate with a hole", "hole diameter"
    sizes, loads = (15, 45), (40, 150)
    pull_direction, end, support_at = (1, 0), (0, 100.0), (0, 0.0)   # (axis, position)
    symmetric = True
    stress_area = staticmethod(lambda x, y: x >= 0)                  # look for the highest stress everywhere
    end_height = 50.0

    @staticmethod
    def mesh(size, pieces):
        r = size / 2
        return sweep([(arc((0, 0), r, 0, 45), line((100, 0), (100, 50)), .5),
                      (arc((0, 0), r, 45, 90), line((100, 50), (0, 50)), .5)], pieces)

    @staticmethod
    def expected(size, load, thickness):
        x = size / 100
        hole_share = np.pi * size ** 2 / 4 / (200 * 100)
        return {
            "movement": load / STEEL * 100 * (1 + 3 * hole_share),
            # The hole makes the end thin less. The factor 4.5 is fitted to correct simulations.
            "thinning": POISSON * load / STEEL * 50 * (1 - 4.5 * hole_share),
            "area": 100 * 50 - np.pi * size ** 2 / 16,
            # stress concentration factor for a plate with a hole (Heywood / Peterson)
            "max_stress": load / (1 - x) * (3 - 3.14 * x + 3.667 * x ** 2 - 1.527 * x ** 3),
        }


class SteppedBar:
    """Flat bar, 100 mm high, that steps down to 60 mm. The step has round corners. We simulate the top half."""
    title, feature = "Stepped bar", "corner radius"
    sizes, loads = (5, 18), (40, 150)
    pull_direction, end, support_at = (1, 0), (0, 200.0), (0, 0.0)
    symmetric = True
    stress_area = staticmethod(lambda x, y: x >= 0)
    end_height = 30.0

    @staticmethod
    def mesh(size, pieces):
        r = size
        return sweep([(line((200, 30), (100 + r, 30)), line((200, 0), (105 + r, 0)), 1),
                      (arc((100 + r, 30 + r), r, 270, 180), line((105 + r, 0), (95, 0)), 1),
                      (line((100, 30 + r), (100, 50)), line((95, 0), (80, 0)), .5),
                      (line((100, 50), (0, 50)), line((80, 0), (0, 0)), 1)], pieces)

    @staticmethod
    def wrong_mesh(size, pieces):
        """Rounds the outer corner of the step. The inner corner stays sharp."""
        r = size
        return sweep([(line((200, 30), (100, 30)), line((200, 0), (95, 0)), 1),
                      (line((100, 30), (100, 50 - r)), line((95, 0), (80, 0)), 1),
                      (arc((100 - r, 50 - r), r, 0, 90), line((80, 0), (60, 0)), .5),
                      (line((100 - r, 50), (0, 50)), line((60, 0), (0, 0)), 1)], pieces)

    @staticmethod
    def expected(size, load, thickness):
        # stress concentration factor for a stepped flat bar (Peterson, chart 3.1)
        a, step = np.sqrt(20 / size), 20 / size
        x = 40 / 100
        if step <= 2:
            c = (1.006 + 1.008 * a - .044 * step, -.115 - .584 * a + .315 * step,
                 .245 - 1.006 * a - .257 * step, -.135 + .582 * a - .017 * step)
        else:
            c = (1.020 + 1.009 * a - .048 * step, -.065 - .165 * a - .007 * step,
                 -3.459 + 1.266 * a - .016 * step, 3.505 - 2.109 * a + .069 * step)
        return {
            "movement": load / STEEL * (100 + 100 * 60 / 100),
            "thinning": POISSON * load / STEEL * 30,
            "area": 100 * 50 + 100 * 30 + (1 - np.pi / 4) * size ** 2,
            "max_stress": float(load * (c[0] + c[1] * x + c[2] * x ** 2 + c[3] * x ** 3)),
        }


class LBracket:
    """L-shaped bracket. The top is bolted to a wall frame, the end of the arm is pushed down.

    There is no simple textbook formula for the stress in its corner, like for most real parts.
    """
    title, feature = "L-bracket", "corner radius"
    sizes, loads = (5, 20), (4, 12)
    pull_direction, end, support_at = (0, -1), (0, 130.0), (1, 130.0)
    symmetric = False
    # Leave out the bolted edge: the stress there is not real (it grows with every finer mesh).
    stress_area = staticmethod(lambda x, y: y < 100)
    end_height = 30.0

    @staticmethod
    def mesh(size, pieces):
        c = 30 + size
        return sweep([(line((130, 30), (c, 30)), line((130, 0), (c, 0)), 1),
                      (arc((c, c), size, 270, 225), line((c, 0), (0, 0)), .5),
                      (arc((c, c), size, 225, 180), line((0, 0), (0, c)), .5),
                      (line((30, c), (30, 130)), line((0, c), (0, 130)), 1)], pieces)

    @staticmethod
    def wrong_mesh(size, pieces):
        """Rounds the outer corner of the L. The inner corner stays sharp."""
        r = size
        return sweep([(line((130, 30), (45, 30)), line((130, 0), (r, 0)), 1),
                      (line((45, 30), (30, 30)), arc((r, r), r, 270, 225), .5),
                      (line((30, 30), (30, 45)), arc((r, r), r, 225, 180), .5),
                      (line((30, 45), (30, 130)), line((0, r), (0, 130)), 1)], pieces)

    @staticmethod
    def expected(size, load, thickness):
        # Beam theory along the middle line: the arm bends, the leg bends and turns the arm.
        force, arm, leg = load * 30 * thickness, 115, 115
        inertia, area = thickness * 30 ** 3 / 12, 30 * thickness
        shear_stiffness = STEEL / (2 * (1 + POISSON))
        return {
            "movement": force * arm ** 3 / (3 * STEEL * inertia) + force * arm ** 2 * leg / (STEEL * inertia)
                        + 1.2 * force * arm / (shear_stiffness * area) + force * leg / (STEEL * area),
            "turning": force * arm,
            "area": 2 * 130 * 30 - 900 + (1 - np.pi / 4) * size ** 2,
        }


PARTS = {p.title: p for p in (PlateWithHole, SteppedBar, LBracket)}

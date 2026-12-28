"""Draw the stress in a part."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

BLUES = LinearSegmentedColormap.from_list("stress", ["#eef4fd", "#9ec5f4", "#3987e5", "#184f95", "#0d366b"])
MIRRORS = {"Plate with a hole": [(1, 1), (-1, 1), (1, -1), (-1, -1)], "Stepped bar": [(1, 1), (1, -1)],
           "L-bracket": [(1, 1)]}


def draw_part(ax, part, mesh, stress, top):
    """Mirror the simulated piece, so we see the whole part."""
    triangles = np.vstack([mesh.t[[0, 1, 2]].T, mesh.t[[0, 2, 3]].T])
    for x, y in MIRRORS[part]:
        picture = ax.tripcolor(x * mesh.p[0], y * mesh.p[1], triangles, stress,
                               shading="gouraud", cmap=BLUES, vmin=0, vmax=top)
    ax.set_aspect("equal")
    ax.axis("off")
    return picture

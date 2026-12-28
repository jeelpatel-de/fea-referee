"""Write the correct simulation as an input file for Abaqus or CalculiX.

    python export_inp.py "Plate with a hole" 30 100 5        (part, size, load, thickness)

In Abaqus/CAE: File > Import > Model, choose the .inp file, then create and submit a job.
The mesh is below the 1,000 node limit of the free Abaqus Learning Edition.
"""
import sys

import numpy as np

from parts import PARTS, POISSON, STEEL
from simulate import Setup


def write_inp(s: Setup, path):
    if s != Setup(s.part, s.size, s.load, s.thickness, pieces=s.pieces):
        raise ValueError("Only the correct simulation can be exported, without a planted mistake.")
    part = PARTS[s.part]
    mesh = part.mesh(s.size, s.pieces)
    corners = mesh.p.shape[1]
    middles = mesh.p[:, mesh.facets].mean(axis=1)                    # one node in the middle of each edge
    points = np.hstack([mesh.p, middles])
    edge_number = {tuple(sorted(e)): corners + i for i, e in enumerate(mesh.facets.T)}
    # Both programs want the corners counter-clockwise.
    (ax, ay), (bx, by) = (mesh.p[:, mesh.t[i]] - mesh.p[:, mesh.t[0]] for i in (1, 2))
    quads = [q if turn > 0 else q[::-1] for q, turn in zip(mesh.t.T, ax * by - ay * bx)]
    elements = [list(q) + [edge_number[tuple(sorted((q[i], q[(i + 1) % 4])))] for i in range(4)] for q in quads]

    def nodes_on(axis, position):
        return np.where(np.isclose(points[axis], position))[0]

    lines = ["*HEADING", f"{s.part}, size {s.size}, load {s.load}, thickness {s.thickness} (mm, N, MPa)",
             "*NODE, NSET=ALL"]
    lines += [f"{i + 1}, {x:.8f}, {y:.8f}, 0" for i, (x, y) in enumerate(points.T)]
    lines += ["*ELEMENT, TYPE=CPS8, ELSET=PART"]
    lines += [f"{i + 1}, " + ", ".join(str(n + 1) for n in e) for i, e in enumerate(elements)]
    lines += ["*MATERIAL, NAME=STEEL", "*ELASTIC", f"{STEEL}, {POISSON}",
              "*SOLID SECTION, ELSET=PART, MATERIAL=STEEL", f"{s.thickness}"]

    supports = [(n, 1) for n in nodes_on(*part.support_at)]
    supports += [(n, 2) for n in (nodes_on(1, 0.0) if part.symmetric else nodes_on(*part.support_at))]
    lines += ["*BOUNDARY"] + [f"{n + 1}, {d}, {d}" for n, d in supports]

    # The load on each edge goes to its three nodes as 1/6, 4/6 and 1/6.
    axis, position = part.end
    force = np.zeros(points.shape[1])
    for (a, b), edge in edge_number.items():
        if np.allclose(points[axis, [a, b]], position):
            total = s.load * s.thickness * np.linalg.norm(points[:, a] - points[:, b])
            force[[a, b, edge]] += total * np.array([1, 1, 4]) / 6
    lines += ["*STEP", "*STATIC", "*CLOAD"]
    lines += [f"{n + 1}, {d + 1}, {force[n] * way:.8f}" for n in np.nonzero(force)[0]
              for d, way in enumerate(part.pull_direction) if way]
    lines += ["*NODE PRINT, NSET=ALL", "U", "*EL PRINT, ELSET=PART", "S", "*END STEP"]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return points


if __name__ == "__main__":
    part, size, load, thickness = sys.argv[1], *map(float, sys.argv[2:5])
    name = part.lower().replace(" ", "-") + ".inp"
    # Take the finest mesh that the Learning Edition accepts.
    for pieces in range(12, 3, -1):
        points = write_inp(Setup(part, size, load, thickness, pieces=pieces), name)
        if points.shape[1] <= 1000:
            break
    print(f"Wrote {name} with {points.shape[1]} nodes")

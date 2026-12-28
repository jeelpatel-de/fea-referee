"""Run one simulation (2D finite elements) and return the numbers an engineer would read off."""
from dataclasses import dataclass

import numpy as np
from skfem import (Basis, BilinearForm, ElementQuad1, ElementQuad2, ElementVector,
                   FacetBasis, LinearForm, condense, solve)
from skfem.helpers import ddot, sym_grad, trace

from parts import PARTS, POISSON, STEEL


@dataclass
class Setup:
    """Everything a person (or an AI) has to type in."""
    part: str
    size: float                  # hole diameter or corner radius
    load: float                  # stress on the loaded end
    thickness: float
    stiffness: float = STEEL
    poisson: float = POISSON
    support: str = "correct"     # "glued" and "missing" are mistakes
    load_at: str = "end"         # "arm" (spread over the whole arm) is a mistake
    wrong_corner: bool = False   # True = the outer corner is rounded, not the inner one
    pieces: int = 12             # mesh: number of pieces across the part
    quadratic: bool = True       # stress may change inside a piece. False = simple, less accurate pieces
    thick_part: bool = False     # True = formula for very thick parts (plane strain)


def simulate(s: Setup, details=False):
    if s.support not in ("correct", "glued", "missing") or s.load_at not in ("end", "arm"):
        raise ValueError(f"Unknown setting: support={s.support}, load_at={s.load_at}")
    part = PARTS[s.part]
    mesh = (part.wrong_mesh if s.wrong_corner else part.mesh)(s.size, s.pieces)
    element = ElementVector(ElementQuad2() if s.quadratic else ElementQuad1())
    basis = Basis(mesh, element, intorder=4)

    # Material law (Hooke): how much stress comes from how much stretching.
    mu = s.stiffness / (2 * (1 + s.poisson))
    lam = s.stiffness * s.poisson / ((1 + s.poisson) * (1 - 2 * s.poisson) if s.thick_part
                                     else 1 - s.poisson ** 2)

    @BilinearForm
    def stiffness_form(u, v, _):
        a, b = sym_grad(u), sym_grad(v)
        return s.thickness * (lam * trace(a) * trace(b) + 2 * mu * ddot(a, b))

    def on(axis, position):
        return lambda x: np.isclose(x[axis], position)

    # Load: the total force is the same for "end" and "arm", only the place is different.
    dx, dy = part.pull_direction
    if s.load_at == "end":
        loaded, stress = mesh.facets_satisfying(on(*part.end), True), s.load
    else:
        top_of_arm = lambda x: np.isclose(x[1], 30) & (x[0] > 30)
        loaded = mesh.facets_satisfying(top_of_arm, True)
        length = np.ptp(mesh.p[0, np.unique(mesh.facets[:, loaded])])
        stress = s.load * part.end_height / length

    @LinearForm
    def load_form(v, _):
        return s.thickness * stress * (dx * v[0] + dy * v[1])

    K = stiffness_form.assemble(basis)
    f = load_form.assemble(FacetBasis(mesh, element, facets=loaded, intorder=4))

    # Supports. A symmetric part is cut in half: a cut edge may slide along itself,
    # but not move across the cut. The bracket is bolted, so it cannot move at all.
    edge = basis.get_dofs(on(*part.support_at))
    middle = basis.get_dofs(on(1, 0.0))
    if not part.symmetric:
        held = edge.all()
    elif s.support == "correct":
        held = np.concatenate([edge.all(["u^1"]), middle.all(["u^2"])])
    elif s.support == "glued":
        held = np.concatenate([edge.all(), middle.all(["u^2"])])
    else:   # The middle line is forgotten. One point is held, or the part would fly away.
        sideways = edge.all(["u^2"])
        held = np.append(edge.all(["u^1"]), sideways[np.argmin(basis.doflocs[1, sideways])])
    u = solve(*condense(K, f, D=np.unique(held)))

    # Stress in every piece, as one number: the von Mises stress.
    strain = np.array(sym_grad(basis.interpolate(u)))
    both = lam * (strain[0, 0] + strain[1, 1])
    sx, sy, sxy = both + 2 * mu * strain[0, 0], both + 2 * mu * strain[1, 1], 2 * mu * strain[0, 1]
    sz = s.poisson * (sx + sy) if s.thick_part else 0
    mises = np.sqrt(((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) / 2 + 3 * sxy ** 2)
    where = part.stress_area(*np.array(basis.global_coordinates()))

    # Forces of the supports, and how the loaded end moves.
    reaction = f - K @ u
    rx, ry = edge.all(["u^1"]), edge.all(["u^2"])
    end = basis.get_dofs(on(*part.end))
    ux, uy = u[end.all(["u^1"])], u[end.all(["u^2"])]
    numbers = {
        "support_force": float(dx * reaction[rx].sum() + dy * reaction[ry].sum()),
        "movement": float(np.mean(dx * ux + dy * uy)),
        "area": float(np.sum(basis.dx)),
        "thickness": s.thickness,
        "max_stress": float(mises[where].max()),
    }
    if part.symmetric:
        across = ry[basis.doflocs[1, ry] > 1e-6]          # without the corner on the middle line
        numbers["sideways_force"] = float(np.abs(reaction[across]).sum())
        numbers["thinning"] = float(-uy[np.argmax(basis.doflocs[1, end.all(["u^2"])])])
    else:
        arm = 15 - basis.doflocs[0, ry]          # distance from the middle of the leg
        numbers["turning"] = float(np.sum(arm * reaction[ry]))
    if details:
        corners = Basis(mesh, ElementQuad1(), intorder=4)
        return numbers, mesh, corners.project(mises)[corners.nodal_dofs[0]]
    return numbers

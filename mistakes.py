"""Mistakes that people and AI make. Each one takes a correct setup and breaks one thing."""
from dataclasses import replace

MISTAKES = {
    "Load too small":          lambda s, rng: replace(s, load=s.load * rng.uniform(0.5, 0.95)),
    "Load in wrong direction": lambda s, rng: replace(s, load=-s.load),
    "Load at wrong place":     lambda s, rng: replace(s, load_at="arm"),
    "Wrong thickness":         lambda s, rng: replace(s, thickness=s.thickness * rng.uniform(1.1, 2)),
    "Wrong stiffness":         lambda s, rng: replace(s, stiffness=s.stiffness / rng.choice([3, 1000])),
    "Wrong Poisson's ratio":   lambda s, rng: replace(s, poisson=rng.uniform(0.4, 0.48)),
    "Thick-part formula":      lambda s, rng: replace(s, thick_part=True),
    "Glued support":           lambda s, rng: replace(s, support="glued"),
    "Missing support":         lambda s, rng: replace(s, support="missing"),
    "Pieces too big":          lambda s, rng: replace(s, pieces=int(rng.integers(2, 6)), quadratic=False),
    "Wrong corner rounded":    lambda s, rng: replace(s, wrong_corner=True),   # seen in real AI answers
    "Size cut in half":        lambda s, rng: replace(s, size=s.size / 2),   # radius typed as diameter
}

# The referee was NOT designed or trained for these two. They show its blind spots.
SURPRISES = {
    "Size 10% too big":        lambda s, rng: replace(s, size=s.size * 1.1),
    "Simple pieces":           lambda s, rng: replace(s, quadratic=False),
}


def mistakes_for(part):
    """The bracket is bolted, so the two support mistakes do not exist there. Only it has an arm,
    and the plate has no round corner."""
    skip = {"Plate with a hole": ["Load at wrong place", "Wrong corner rounded"],
            "Stepped bar": ["Load at wrong place"],
            "L-bracket": ["Glued support", "Missing support"]}[part]
    return {name: change for name, change in MISTAKES.items() if name not in skip}

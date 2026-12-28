"""The referee: simple physics questions about the numbers that a simulation reports.

It never looks inside the simulation. The numbers can come from this project,
from Abaqus or from an AI.
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from parts import PARTS
from simulate import simulate

QUESTIONS = {
    "Force balance":    "Do the supports push back as hard as the load?",
    "Turning force":    "Do the supports hold against the turning of the load?",
    "Sideways force":   "Is the sideways force on the cut edge zero?",
    "Movement":         "Does the loaded end move by a normal amount?",
    "Thinning":         "Does the pulled end get thinner by a normal amount?",
    "Weight":           "Is the model as heavy as the drawing says?",
    "Hand calculation": "Does the textbook formula give the same stress?",
    "Smaller pieces":   "Does the stress stay the same with smaller pieces?",
}

SETTINGS = Path(__file__).parent / "results" / "settings.json"    # written by evaluate.py


def load_settings():
    return json.loads(SETTINGS.read_text())


def compare(task, numbers):
    """Compare reported numbers with the task. 0 = perfect, 0.1 = 10% off.

    Only checks that are possible are in the answer: a missing number or a part
    without a textbook formula means that this check is skipped.
    """
    part = PARTS[task.part]
    if not (part.sizes[0] <= task.size <= part.sizes[1] and 0 < task.load < np.inf and 0 < task.thickness < np.inf):
        raise ValueError(f"The formulas need a {part.feature} from {part.sizes[0]} to {part.sizes[1]} mm, "
                         "and a load and thickness above 0.")
    want = part.expected(task.size, task.load, task.thickness)
    force = task.load * part.end_height * task.thickness
    want["weight"] = want.pop("area") * task.thickness
    have = {name: number for name, number in numbers.items() if number is not None}
    if "area" in have and "thickness" in have:
        have["weight"] = have["area"] * have["thickness"]

    result = {}
    if "support_force" in have:
        result["Force balance"] = have["support_force"] / force - 1
    if "sideways_force" in have:
        result["Sideways force"] = have["sideways_force"] / force
    for check, number in [("Turning force", "turning"), ("Movement", "movement"), ("Thinning", "thinning"),
                          ("Weight", "weight"), ("Hand calculation", "max_stress")]:
        if number in want and number in have:
            result[check] = have[number] / want[number] - 1
    if "finer_max_stress" in have and have.get("max_stress"):
        result["Smaller pieces"] = have["finer_max_stress"] / have["max_stress"] - 1
    return result


def measure(task, setup):
    """Run the simulation twice (normal and smaller pieces) and compare it with the task.

    task  = what the engineer asked for
    setup = what was really typed in (may contain a mistake)
    """
    numbers = simulate(setup)
    numbers["finer_max_stress"] = simulate(replace(setup, pieces=2 * setup.pieces))["max_stress"]
    return compare(task, numbers)


def judge(differences, limits):
    """Names of the checks that failed. Written with "not", so that NaN (not a number) fails too."""
    return [check for check, value in differences.items() if not abs(value) <= limits[check]]


def verdict(differences, limits):
    """A missing check is never a pass."""
    if judge(differences, limits):
        return "stop"
    return "no problem found" if set(differences) == set(limits) else "not enough numbers"


def fingerprint(differences, limits):
    """How far each check is over its limit, cut at 10 times so no check dominates."""
    return np.array([np.clip(differences[check] / limits[check], -10, 10) for check in limits])


def name_mistake(differences, settings):
    """Find the planted mistake whose fingerprint looks most alike (nearest neighbour).

    Returns None if a number is missing or if nothing we know looks alike.
    """
    limits = settings["limits"]
    if set(differences) != set(limits):
        return None
    known = np.array([row for _, row in settings["examples"]])
    distance = np.linalg.norm(known - fingerprint(differences, limits), axis=1)
    best = int(np.argmin(distance))
    return settings["examples"][best][0] if distance[best] <= settings["known_distance"] else None

"""Set up the referee and test it.

1. Limits:   40 correct designs per part.
2. Examples: 40 designs per planted mistake, to learn how each mistake looks.
3. Test:     60 NEW designs per row, never used in step 1 or 2.
"""
import json
from collections import Counter
from multiprocessing import Pool

import numpy as np

from mistakes import SURPRISES, mistakes_for
from parts import PARTS
from referee import SETTINGS, fingerprint, judge, measure, name_mistake
from simulate import Setup


def random_design(part, rng):
    p = PARTS[part]
    return Setup(part, size=rng.uniform(*p.sizes), load=rng.uniform(*p.loads), thickness=rng.uniform(2, 10))


def one_case(job):
    part, name, seed = job
    rng = np.random.default_rng(seed)
    task = random_design(part, rng)
    change = {**mistakes_for(part), **SURPRISES}.get(name, lambda s, _: s)
    return name, measure(task, change(task, rng))


def run_cases(pool, part, names, designs, first_seed):
    return pool.map(one_case, [(part, n, first_seed + i) for n in names for i in range(designs)], chunksize=4)


def prepare(pool, part):
    """Learn limits and examples for one part."""
    correct = [d for _, d in run_cases(pool, part, ["Correct"], 40, first_seed=0)]
    # Limit = twice the biggest difference in correct designs, and never less than 1%.
    # The weight is simple geometry, so 0.3% is enough for it.
    limits = {c: round(max(0.003 if c == "Weight" else 0.01, 2 * max(abs(d[c]) for d in correct)), 3)
              for c in correct[0]}
    examples = [(n, fingerprint(d, limits).round(2).tolist())
                for n, d in run_cases(pool, part, mistakes_for(part), 40, first_seed=20_000)]
    # "Known" = not further away than examples of the same mistake are from each other.
    gaps = []
    for name in mistakes_for(part):
        rows = np.array([row for n, row in examples if n == name])
        apart = np.linalg.norm(rows[:, None] - rows[None], axis=2) + 1e9 * np.eye(len(rows))
        gaps.append(apart.min(axis=1).max())
    return {"limits": limits, "examples": examples, "known_distance": round(float(max(gaps)), 2)}


def test(pool, part, settings):
    names = ["Correct", *mistakes_for(part), *SURPRISES]
    cases = run_cases(pool, part, names, 60, first_seed=50_000)
    table = {}
    for name in names:
        mine = [d for n, d in cases if n == name]
        failed = [judge(d, settings["limits"]) for d in mine]
        said = Counter(name_mistake(d, settings) or "unknown" for d, f in zip(mine, failed) if f)
        table[name] = {"checks": {c: float(np.mean([c in f for f in failed])) for c in settings["limits"]},
                       "caught": float(np.mean([len(f) > 0 for f in failed])),
                       "named": dict(said.most_common())}
    return table


if __name__ == "__main__":
    with Pool() as pool:
        settings = {part: prepare(pool, part) for part in PARTS}
        scores = {part: test(pool, part, settings[part]) for part in PARTS}
    SETTINGS.write_text(json.dumps(settings))
    (SETTINGS.parent / "scores.json").write_text(json.dumps(scores, indent=1))
    for part, table in scores.items():
        print("\n" + part, settings[part]["limits"])
        for name, row in table.items():
            print(f"  {name:25}{row['caught']:5.0%}  named: {row['named']}")

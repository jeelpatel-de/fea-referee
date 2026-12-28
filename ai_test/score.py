"""Run all AI answers through the referee and write ai_test/scores.json.

    python ai_test/score.py
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from referee import compare, judge, load_settings, name_mistake, verdict  # noqa: E402
from simulate import Setup, simulate  # noqa: E402

RIGHT = 0.05  # highest stress within 5% of our own simulation counts as right

if __name__ == "__main__":
    settings, true_stress, rows = load_settings(), {}, []
    for file in sorted((HERE / "answers").glob("*.json")):
        answer = json.loads(file.read_text())
        task, numbers = Setup(**answer["task"]), answer["numbers"]
        # The task did not say which sign a support force has, so both signs are fine.
        if numbers["support_force"] is not None:
            numbers["support_force"] = abs(numbers["support_force"])
        if task.part not in true_stress:
            true_stress[task.part] = simulate(Setup(**answer["task"], pieces=48))["max_stress"]
        differences = compare(task, numbers)
        failed = judge(differences, settings[task.part]["limits"])
        stress = numbers["max_stress"]
        off = None if stress is None else stress / true_stress[task.part] - 1
        rows.append({
            "answer": file.stem,
            "checks_done": len(differences),
            "verdict": verdict(differences, settings[task.part]["limits"]),
            "failed": failed,
            "looks_like": name_mistake(differences, settings[task.part]) if failed else None,
            "max_stress": stress,
            "true_stress": round(true_stress[task.part], 1),
            "off": None if off is None else round(off, 3),
            "really_right": None if off is None else abs(off) <= RIGHT,
        })
        off_text = "no number" if off is None else f"{off:+.0%}"
        print(f"{file.stem:20} stress {off_text:>9}  {rows[-1]['verdict']}: {', '.join(failed)} {rows[-1]['looks_like'] or ''}")
    (HERE / "scores.json").write_text(json.dumps(rows, indent=1))

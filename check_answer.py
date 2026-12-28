"""Check one reported simulation, for example the answer of an AI.

    python check_answer.py ai_test/example.json

Exit code: 0 = no problem found, 1 = stop, 2 = not enough numbers or a broken file.
"""
import json
import sys
from pathlib import Path

from referee import QUESTIONS, compare, judge, load_settings, name_mistake, verdict
from simulate import Setup

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        answer = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        task = Setup(**answer["task"])
        settings = load_settings()[task.part]
        differences = compare(task, answer["numbers"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        print(f"I cannot read this answer: {type(problem).__name__}: {problem}")
        sys.exit(2)
    failed = judge(differences, settings["limits"])
    for check in settings["limits"]:
        if check in differences:
            print(f"{'FAIL' if check in failed else 'ok':5}{check:18}{differences[check]:+9.1%}   {QUESTIONS[check]}")
        else:
            print(f"{'--':5}{check:18}{'no number':>9}   {QUESTIONS[check]}")
    result = verdict(differences, settings["limits"])
    if result == "stop":
        print("\nSTOP. Do not sign this. Looks like:", name_mistake(differences, settings) or "no mistake I know")
    elif result == "no problem found":
        print(f"\nNo problem found in {len(differences)} checks. This is not a proof that it is right.")
    else:
        print(f"\nNot enough numbers to decide. {len(differences)} of {len(settings['limits'])} checks passed, the rest is missing.")
    sys.exit({"no problem found": 0, "stop": 1}.get(result, 2))

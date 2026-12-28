import subprocess
import sys
from dataclasses import replace

import numpy as np
import pytest

from export_inp import write_inp
from mistakes import mistakes_for
from parts import PARTS
from referee import compare, judge, load_settings, measure, name_mistake, verdict
from simulate import Setup, simulate

TASKS = {"Plate with a hole": Setup("Plate with a hole", 30, 100, 5),
         "Stepped bar": Setup("Stepped bar", 10, 100, 5),
         "L-bracket": Setup("L-bracket", 12, 8, 5)}
SETTINGS = load_settings()

# No textbook formula exists for the bracket, so these two slip through. We know it and say it.
BLIND_SPOTS = {("L-bracket", "Wrong Poisson's ratio"), ("L-bracket", "Thick-part formula")}


@pytest.mark.parametrize("part", ["Plate with a hole", "Stepped bar"])
def test_stress_matches_textbook(part):
    t = TASKS[part]
    assert simulate(t)["max_stress"] == pytest.approx(PARTS[part].expected(t.size, t.load, t.thickness)["max_stress"], rel=0.02)


@pytest.mark.parametrize("part", PARTS)
def test_correct_simulation_passes(part):
    assert judge(measure(TASKS[part], TASKS[part]), SETTINGS[part]["limits"]) == []


@pytest.mark.parametrize("part,mistake", [(p, m) for p in PARTS for m in mistakes_for(p)])
def test_planted_mistake(part, mistake):
    wrong = mistakes_for(part)[mistake](TASKS[part], np.random.default_rng(0))
    differences = measure(TASKS[part], wrong)
    if (part, mistake) in BLIND_SPOTS:
        assert judge(differences, SETTINGS[part]["limits"]) == []
    else:
        assert judge(differences, SETTINGS[part]["limits"]) != []
        assert name_mistake(differences, SETTINGS[part]) == mistake


def test_missing_numbers_are_skipped():
    differences = compare(TASKS["L-bracket"], {"support_force": 8 * 30 * 5})
    assert differences == {"Force balance": pytest.approx(0)}


def test_example_answer_is_stopped():
    out = subprocess.run([sys.executable, "check_answer.py", "ai_test/example.json"], capture_output=True, text=True)
    assert "STOP" in out.stdout and "Glued support" in out.stdout


@pytest.mark.parametrize("part", PARTS)
def test_abaqus_file_has_the_full_load(part, tmp_path):
    t = TASKS[part]
    write_inp(t, tmp_path / "x.inp")
    loads = (tmp_path / "x.inp").read_text().split("*CLOAD\n")[1].split("*NODE PRINT")[0].splitlines()
    total = sum(abs(float(row.split(",")[2])) for row in loads)
    assert total == pytest.approx(t.load * PARTS[part].end_height * t.thickness)


def test_empty_numbers_are_skipped():
    task = Setup("Plate with a hole", 30, 100, 5)
    answer = {"support_force": 25000.0, "movement": None, "area": 4823.3, "thickness": 5, "max_stress": None}
    differences = compare(task, answer)
    assert set(differences) == {"Force balance", "Weight"}
    assert judge(differences, load_settings()[task.part]["limits"]) == []


def test_nan_and_missing_numbers_never_pass():
    task = TASKS["Plate with a hole"]
    limits = SETTINGS[task.part]["limits"]
    assert verdict(compare(task, {"support_force": float("nan")}), limits) == "stop"
    assert verdict(compare(task, {"support_force": 25000.0}), limits) == "not enough numbers"
    assert verdict(compare(task, {}), limits) == "not enough numbers"
    assert verdict(measure(task, task), limits) == "no problem found"


@pytest.mark.parametrize("change", [{"size": 300}, {"load": 0}, {"load": float("inf")}, {"thickness": -5}, {"size": float("nan")}])
def test_impossible_task_is_refused(change):
    with pytest.raises(ValueError):
        compare(replace(TASKS["Plate with a hole"], **change), {})


def test_export_refuses_a_planted_mistake(tmp_path):
    with pytest.raises(ValueError):
        write_inp(replace(TASKS["Plate with a hole"], support="glued"), tmp_path / "x.inp")


def test_double_load_gives_double_stress():
    one, two = (simulate(replace(TASKS["L-bracket"], load=load)) for load in (4, 8))
    assert two["max_stress"] == pytest.approx(2 * one["max_stress"])
    assert two["movement"] == pytest.approx(2 * one["movement"])


@pytest.mark.parametrize("text, code", [('{"task": {}}', 2), ("no json", 2), ("[]", 2)])
def test_broken_file_gets_a_clear_message(tmp_path, text, code):
    (tmp_path / "x.json").write_text(text)
    run = subprocess.run([sys.executable, "check_answer.py", str(tmp_path / "x.json")], capture_output=True, text=True)
    assert run.returncode == code and "Traceback" not in run.stderr

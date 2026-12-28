"""FEA Referee: a small web app. Start it with:  streamlit run app.py"""
import json
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from evaluate import random_design
from mistakes import SURPRISES, mistakes_for
from parts import PARTS
from plots import draw_part
from referee import QUESTIONS, compare, judge, load_settings, measure, name_mistake, verdict
from simulate import Setup, simulate

WHY = {
    "Load too small": "The simulation used less load than the task asked for.",
    "Load in wrong direction": "The load points the wrong way. The stress picture looks the same!",
    "Load at wrong place": "The load was spread over the whole arm, not put on its end.",
    "Wrong thickness": "The simulated part was thicker than the real one.",
    "Wrong stiffness": "The material was not steel, or its stiffness had the wrong unit.",
    "Wrong Poisson's ratio": "The number that says how much steel gets thinner was wrong.",
    "Thick-part formula": "The formula for very thick parts (plane strain) was used for a thin plate.",
    "Glued support": "The cut edge was glued. It must be free to slide, because pulled steel gets thinner.",
    "Missing support": "One support was forgotten, so the part bends in a way it should not.",
    "Pieces too big": "The mesh was too rough to see the high stress.",
    "Wrong corner rounded": "The outer corner was rounded and the inner corner stayed sharp. A real AI did this.",
    "Size cut in half": "The hole or the round corner had only half its size. Radius and diameter get mixed up easily.",
}
SETTINGS = load_settings()


@st.cache_data(max_entries=200)    # a limit, so that visitors cannot fill the memory
def run(setup):
    return simulate(setup, details=True)


@st.cache_data(max_entries=200)    # a limit, so that visitors cannot fill the memory
def check(task, setup):
    return measure(task, setup)


def show_part(setup, top):
    _, mesh, stress = run(setup)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    draw_part(ax, setup.part, mesh, stress, top)
    st.pyplot(fig)
    plt.close(fig)


def show_report(part, differences):
    settings = SETTINGS[part]
    failed = judge(differences, settings["limits"])
    if failed:
        name = name_mistake(differences, settings)
        st.error("**STOP. Do not sign this.** " + (f"Looks like: {name.lower()}." if name
                                                   else "It looks like no mistake I know. Check it by hand."))
    elif verdict(differences, settings["limits"]) == "no problem found":
        st.success(f"**No problem found** in {len(differences)} checks. This is not a proof that it is right.")
    else:
        missing = len(settings["limits"]) - len(differences)
        st.warning(f"**Not enough numbers to decide.** {len(differences)} checks passed, {missing} are missing.")
    rows = []
    for name in QUESTIONS:
        if name in differences:
            d = differences[name]
            rows.append({"Check": name, "Question": QUESTIONS[name],
                         "Difference": "more than 1000%" if abs(d) > 10 else f"{round(d, 3) + 0:+.1%}",
                         "Allowed": f"±{settings['limits'][name]:.1%}",
                         "Result": "❌ fail" if name in failed else "✅ pass"})
        else:
            rows.append({"Check": name, "Question": QUESTIONS[name], "Difference": "", "Allowed": "",
                         "Result": "not checked"})
    st.table(rows)


def describe(task):
    return (f"{task.part}, {PARTS[task.part].feature} {task.size:.0f} mm, "
            f"thickness {task.thickness:.1f} mm, load {task.load:.0f} MPa")


def new_round():
    rng = np.random.default_rng()
    part = str(rng.choice(list(PARTS)))
    task = random_design(part, rng)
    task = replace(task, size=round(task.size), load=round(task.load), thickness=round(task.thickness, 1))
    # Only mistakes that change the picture or the highest stress. Others are impossible to guess.
    visible = [m for m in mistakes_for(part) if m not in
               ("Wrong thickness", "Wrong stiffness", "Wrong Poisson's ratio", "Load in wrong direction")]
    name = str(rng.choice(visible))
    st.session_state.round = {"task": task, "mistake": name, "wrong": str(rng.choice(["A", "B"])),
                              "setup": mistakes_for(part)[name](task, rng), "answer": None}


st.set_page_config(page_title="FEA Referee", page_icon="🟥", layout="wide")
st.title("FEA Referee")
st.write("A computer simulation can look right and still be wrong. "
         "This referee asks simple physics questions before you trust it.")
game, lab, own, score = st.tabs(["Which one is wrong?", "Break it yourself", "Check your own simulation",
                                 "How good is the referee?"])

with game:
    if "round" not in st.session_state:
        new_round()
        st.session_state.points = [0, 0]
    r = st.session_state.round
    task = r["task"]
    st.write(f"**The task:** {describe(task)}. One simulation is wrong.")
    setups = {side: r["setup"] if side == r["wrong"] else task for side in "AB"}
    top = max(run(s)[0]["max_stress"] for s in setups.values())
    for column, (side, setup) in zip(st.columns(2), setups.items()):
        with column:
            st.subheader(f"Simulation {side}: {run(setup)[0]['max_stress']:.0f} MPa")
            show_part(setup, top)
            if st.button(f"{side} is wrong", key=f"pick_{side}", disabled=r["answer"] is not None,
                         use_container_width=True):
                r["answer"] = side
                st.session_state.points[0] += side == r["wrong"]
                st.session_state.points[1] += 1
                st.rerun()
    if r["answer"]:
        st.subheader("Correct!" if r["answer"] == r["wrong"] else f"No, {r['wrong']} was wrong.")
        st.write(f"**The planted mistake: {r['mistake'].lower()}.** {WHY[r['mistake']]}")
        st.write(f"The referee does not know what was planted. Its report for simulation {r['wrong']}:")
        differences = check(task, r["setup"])
        show_report(task.part, differences)
        if not judge(differences, SETTINGS[task.part]["limits"]):
            st.warning("The referee missed this one! The L-bracket has no textbook formula, so some mistakes slip through.")
        right, total = st.session_state.points
        st.write(f"Your score: {right} of {total}")
        st.button("Next round", on_click=new_round, type="primary")


def choose_task(key):
    part = st.selectbox("Part", list(PARTS), key=key + "part")
    p = PARTS[part]
    size = st.slider(p.feature.capitalize() + " (mm)", *map(float, p.sizes), float(np.mean(p.sizes)), key=key + "size" + part)
    load = st.slider("Load (MPa)", *map(float, p.loads), float(np.mean(p.loads)), key=key + "load" + part)
    thickness = st.slider("Thickness (mm)", 2.0, 10.0, 5.0, key=key + "thickness")
    return Setup(part, size, load, thickness)


with lab:
    left, right = st.columns([1, 2])
    with left:
        task = choose_task("lab")
        choices = {**mistakes_for(task.part), **SURPRISES}
        choice = st.selectbox("Plant a mistake", ["No mistake", *choices])
    setup = choices[choice](task, np.random.default_rng(0)) if choice in choices else task
    with right:
        st.subheader(f"Highest stress: {run(setup)[0]['max_stress']:.0f} MPa")
        show_part(setup, max(run(setup)[0]["max_stress"], run(task)[0]["max_stress"]))
    show_report(task.part, check(task, setup))

with own:
    st.write("Simulate one of the three parts in Abaqus, ANSYS or with an AI, and type in the numbers. "
             "For the plate use a quarter model, for the bar the top half. Steel, mm, N and MPa. "
             "Empty fields are not checked.")
    left, right = st.columns([1, 1])
    with left:
        task = choose_task("own")
    fields = {"support_force": "Support force against the load (N)", "movement": "Average movement of the loaded end (mm)",
              "area": "Area of the mesh (mm²)", "thickness": "Thickness used (mm)",
              "max_stress": "Highest von Mises stress (MPa)",
              "finer_max_stress": "Highest stress with a mesh twice as fine (MPa)"}
    if PARTS[task.part].symmetric:
        fields |= {"sideways_force": "Sideways force on the vertical cut edge, sum of absolute values (N)",
                   "thinning": "Top corner of the pulled end moves inwards by (mm)"}
    else:
        fields |= {"turning": "Turning moment of the supports (N·mm)"}
    with right:
        typed = {k: st.number_input(label, value=None, format="%.5f", key="num_" + k) for k, label in fields.items()}
    numbers = {k: v for k, v in typed.items() if v is not None}
    differences = compare(task, numbers)
    if differences:
        show_report(task.part, differences)

with score:
    st.write("60 new designs for each row. The number says how often the check failed the simulation.")
    scores = json.loads((Path(__file__).parent / "results" / "scores.json").read_text())
    part = st.selectbox("Part", list(scores), key="scorepart")
    st.table([{"Simulation": name, **{c: f"{v:.0%}" for c, v in row["checks"].items()},
               "Caught by the referee": f"{row['caught']:.0%}"} for name, row in scores[part].items()])
    st.write("The first row is correct, so 0% is best. The referee was not designed for the last two rows.")

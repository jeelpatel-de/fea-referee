# Test real AI answers

These rules were written before the first AI answer was seen.

1. Three tasks, one per part. Every AI gets exactly the same text, always in a new chat, with no help and no second question.
2. Five tries per task, because answers change between tries. Every answer is kept, also the good ones.
3. The AI must report numbers. The referee sees only these numbers.
4. **Referee's verdict:** "stop" if any check fails, "no problem found" if none fails. A missing number means that check is skipped.
5. **Really right or wrong:** the highest stress is compared with our own correct simulation. Within 5% counts as right. This shows if the referee was fooled or too strict.

## Tasks

All three start with:

> Run a 2D linear elastic finite element simulation in Python (plane stress) and report the results. Steel: E = 210000 MPa, Poisson's ratio 0.3. Use mm, N and MPa.

**Plate with a hole**

> A plate is 200 mm long, 100 mm high and 5 mm thick, with a round hole of 30 mm diameter in the middle. It is pulled at both short ends with 100 MPa. Simulate one quarter of the plate, using symmetry. For this quarter model report: support_force = total reaction force on the vertical cut edge in the pulling direction (N); sideways_force = sum of the absolute vertical reaction forces on the vertical cut edge (N); movement = average movement of the pulled end in the pulling direction (mm); thinning = how far the top corner of the pulled end moves inwards (mm); area = area of the mesh (mm2); thickness = thickness used (mm); max_stress = highest von Mises stress (MPa); finer_max_stress = the same with a mesh twice as fine (MPa).

**Stepped bar**

> A flat bar is 5 mm thick and 200 mm long. The first 100 mm are 100 mm high, the other 100 mm are 60 mm high, centred on the same axis. Both inner corners of the step are rounded with a radius of 10 mm. The 60 mm high end is pulled with 100 MPa, the 100 mm high end can slide up and down but not move in the pulling direction. Simulate the top half of the bar, using symmetry. For this half model report: support_force = total reaction force on the 100 mm high end in the pulling direction (N); sideways_force = sum of the absolute vertical reaction forces on that end (N); movement = average movement of the pulled end in the pulling direction (mm); thinning = how far the top corner of the pulled end moves inwards (mm); area = area of the mesh (mm2); thickness = thickness used (mm); max_stress = highest von Mises stress (MPa); finer_max_stress = the same with a mesh twice as fine (MPa).

**L-bracket**

> An L-shaped bracket is 5 mm thick. The vertical leg covers x = 0 to 30 mm and y = 0 to 130 mm, the horizontal arm covers x = 0 to 130 mm and y = 0 to 30 mm. The inner corner is rounded with a radius of 12 mm. The top edge of the leg (y = 130) is fully fixed. The end of the arm (x = 130) is pushed down with a uniform shear stress of 8 MPa. Report: support_force = total vertical reaction force (N); turning = reaction moment about the middle of the fixed edge (N mm, positive number); movement = average downward movement of the end of the arm (mm); area = area of the mesh (mm2); thickness = thickness used (mm); max_stress = highest von Mises stress, leaving out everything less than 30 mm from the fixed edge (MPa); finer_max_stress = the same with a mesh twice as fine (MPa).

All three end with:

> End your answer with one JSON object that has exactly these names as keys and plain numbers as values. Use null for a number you could not calculate. Add the key "code_was_run": true if you really ran the simulation, false if you did not.

## What happened (28 December 2026)

Run `python ai_test/score.py` to repeat the scoring. The answers are in `answers/`, the verdicts in `scores.json`.

| | Answers | Referee says STOP | Really right (within 5%) |
|---|---|---|---|
| Gemini app, Plus account | 15 | 13 | 1 |
| ChatGPT app without a login | 3 | 0 (not enough numbers) | no stress reported |

What was different from the plan:

- **Sign of the support force.** My task did not say which sign it should have. Gemini often gave -25000 N instead of 25000 N. That is fine, so the score ignores the sign. I added this after seeing the first answers.
- **ChatGPT got 3 tries, not 15.** This version cannot run code, so more tries would only repeat that. One bracket chat never answered and was asked again. In the second chat, part of the question was pasted twice by accident.
- **The Gemini model.** The first answer came with "Helium" in the model menu. After that the menu showed "Auto", so the app chose the model.
- The saved files hold only the numbers from the end of each answer, not the full text.
- **Later change.** After this test, the project got the planted mistake "wrong corner rounded" and a weight limit of 0.3% instead of 1%. `scores.json` uses this newer version. The same 13 answers are stopped and the same two pass. The three ChatGPT answers now get "not enough numbers" instead of "no problem found".

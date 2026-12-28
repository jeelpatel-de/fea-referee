# FEA Referee

**A simulation can look right and still be wrong. This tool asks up to eight physics questions before you trust it.**

![Two stress pictures of the same plate. A says safe, B says not safe. One is wrong.](results/puzzle.png)

Same steel plate, same load. One of these simulations is wrong. Would you sign A or B?

**[Play the game in your browser](https://jeel-fea-referee.streamlit.app)**

<details>
<summary>Show the answer</summary>

**A is wrong.** Only a quarter of the plate is simulated, so the cut edge must be free to slide: pulled steel gets a little thinner. In A the edge was glued. The supports still push back with exactly the right force, so the force balance check passes. But a plate that will yield gets the answer "safe".

The 270 MPa in A also changes when the mesh gets finer. That is a second warning sign.
</details>

## Why I built this

AI can now set up engineering simulations. In a [December 2026 study](https://joinhandshake.com/research/ai/atlas-mechanical-engineering/), engineers judged only 12% of the AI results they reviewed good enough to send to a colleague. About 60% of all mistakes were wrong engineering decisions, such as a wrong load or support.

These mistakes often do not crash. They give a nice picture and a wrong number. So I asked: **which simple checks really catch them?**

## How it works

![The three parts with their stress](results/parts.png)

The referee looks only at the numbers that a simulation reports. They can come from this project, from Abaqus or from an AI.

| Check | Question |
|---|---|
| Force balance | Do the supports push back as hard as the load? |
| Turning force | Do the supports hold against the turning of the load? |
| Sideways force | Is the sideways force on the cut edge zero? |
| Movement | Does the loaded end move by a normal amount? |
| Thinning | Does the pulled end get thinner by a normal amount? |
| Weight | Is the model as heavy as the drawing says? |
| Hand calculation | Does the textbook formula give the same stress? |
| Smaller pieces | Does the stress stay the same with a finer mesh? |

Then it names the most likely mistake. For this it uses the simplest kind of machine learning, nearest neighbour: which planted mistake looks most like this one? If nothing looks alike, it says so.

To test the referee, I plant mistakes in correct simulations on purpose and count what it catches. Software engineers call this mutation testing.

## Results

![Table: how often the referee stops each mistake](results/scorecard.png)

The limits come from 40 correct designs per part. The results come from 60 **new** designs per box.

- **28 of 31 mistakes were caught every time**, with no false alarm on 180 correct simulations. (31 = the planted mistakes that are possible, counted for each part.)
- **No single check is enough.** Force balance alone always catches only 9 of the 31. The best single check, the textbook formula, always catches 12.
- **The three that can slip through are all in the L-bracket.** Two are never caught, one is caught in 52% of designs. This part has no simple textbook formula, like most real parts. Without a hand calculation, the referee is weaker.
- When a planted mistake was caught, the name was right in 1,690 of 1,711 cases. The other 21 were called "no mistake I know".

I also compared the correct simulations with a second program, CalculiX. The movement agrees within 0.2% and the highest stress within 2%. The plate and the stepped bar agree with their textbook formulas within 3%.

## Test with a real AI

![Stress error of 15 Gemini answers](results/ai_answers.png)

On 28 December 2026 I asked the Gemini app the same three questions, five times each, always in a new chat. It said it ran real code every time. The rules were written before the first answer.

- **Same question, five answers.** For the stepped bar it reported 254, 147, 326, 177 and 185 MPa. The correct value is 202 MPa.
- **The referee stopped 13 of 15 answers.** All 13 were more than 5% off in the highest stress. Of the two it let through, one was right and one was 5.03% off, just outside my limit.
- **Force balance found only 4 of the 14 wrong answers.** The mesh check found 12.
- **A mistake I had not planted:** in 6 of the 10 answers with a rounded inner corner, the AI took steel away instead of filling the corner. The area shows it. In the stepped bar it had rounded the outer corner instead. The corner stays sharp, so the stress keeps growing with a finer mesh.
- **Naming was weak.** At first the referee named none of these mistakes correctly. Then I planted the new mistake "wrong corner rounded" and made the weight check stricter (0.3% instead of 1%). It still names only one of the stepped bar answers. I made this change after seeing the answers, so they are no longer a fair test for it. The 13 stops did not change.

To be fair to the AI: I count its first mesh. With its finer mesh, 6 of 15 are within 5%. This is one app on one day, not a ranking.

ChatGPT without a login could not run code. In all three tries it said so and left the stress empty, which is the honest answer. [All answers and rules](ai_test/README.md)

## What it cannot do

- It knows three flat steel parts with small, elastic movement. No contact, no plastic yielding, no 3D.
- Small typing mistakes can pass. A hole or corner that is 10% too big was caught in 0% to 92% of designs.
- I planted the mistakes myself, and the referee learned its examples from the same kinds of mistakes. Real mistakes are messier, as the AI test shows.
- "No problem found" is not a proof. The referee sees only the reported numbers, never the model itself.
- The AI test is small: 15 answers from one app.

## Try it

```
pip install -r requirements.txt
streamlit run app.py
```

Compare with Abaqus (also the free Learning Edition) or CalculiX:

```
python export_inp.py "Plate with a hole" 30 100 5
```

| File | What it does |
|---|---|
| `parts.py` | The three parts and their hand calculations |
| `simulate.py` | The simulation (finite elements with [scikit-fem](https://github.com/kinnala/scikit-fem)) |
| `mistakes.py` | The planted mistakes |
| `referee.py` | The checks, the verdict and the name of the mistake |
| `evaluate.py` | Sets the limits and tests the referee (about 5 minutes) |
| `check_answer.py` | Checks one reported simulation from a file |
| `ai_test/score.py` | Scores the saved AI answers |
| `export_inp.py` | Writes a file for Abaqus or CalculiX |
| `app.py` | The web app |

Tests: `pip install -r requirements-dev.txt`, then `pytest`.

I used AI help to write the code, and I had it reviewed by two other AI chatbots. [What they found and what was wrong in their reviews](REVIEW.md). The physics checks, the textbook formulas, the second program and the tests show whether it is right.

License: MIT

# Code review with two other AI chatbots

On 28 December 2026 I gave the code to Gemini and to ChatGPT (without a login) and asked for bugs, wrong physics, security problems and unfair claims. Every point was checked in the code before anything changed.

## What we changed

| Problem | Found by | Fix |
|---|---|---|
| NaN ("not a number") passed every check | own check, before the review | NaN now fails |
| With one or no number, the tool still said "no problem found" | own check | New verdict "not enough numbers" |
| Visitors could fill the memory of the web app, because the cache had no limit | Gemini, ChatGPT | At most 200 saved results |
| "Missing support" broke two things, not one | ChatGPT (Gemini saw a part of it) | Only the middle line support is missing now |
| The Abaqus export ignored planted mistakes without a word | ChatGPT | It now refuses them |
| `curved_pieces` was a wrong name: the edges are straight | ChatGPT | Now called `quadratic` |
| Impossible sizes, loads and setting names were accepted | ChatGPT | Clear error message |
| `check_answer.py` crashed on a broken file and always ended with exit code 0 | Gemini | Clear message, exit codes 0, 1 and 2 |

The real AI test gave one more idea: the planted mistake "wrong corner rounded" and a stricter weight limit (0.3% instead of 1%).

## Where the chatbots were wrong

- Gemini said that the L-bracket is held at the wrong edge, that the expected force of the plate is wrong and that the export may mix up nodes. After an answer with numbers it took back all three.
- Gemini proposed to compare the length of the outline, to find a corner that was rounded in the wrong place. That cannot work: a radius r makes the outline shorter by 2r - πr/2 at both corners. ChatGPT agreed. The area can show it.
- ChatGPT said that there was no independent check. It had not seen the tests against textbook formulas and the comparison with CalculiX.

## Results before and after

| | Before | After |
|---|---|---|
| Planted mistakes that are always caught | 26 of 29 | 28 of 31 |
| False alarms | 0 of 180 | 0 of 180 |

The results after the review come from new designs that were not used before.

No way to run foreign code or to read files through the web app was found. This was a review by AI, not a professional security test.

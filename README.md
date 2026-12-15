# Velundra Card Factory

A batch run of 200 personalised holiday card illustrations on Spot GPUs: interrupted on purpose, resumed without redrawing anything, finished, judged picture by picture against each order, and sent back for fixes when the judge said no.

![Cards that passed review: each child's gifts as a still life in Velundra, a gothic cathedral town at twilight](sheet-passed.jpg)

Every card shares one world recipe: Velundra, a gothic cathedral town in permanent twilight, with black stone, teal lantern light and a violet and orange sky. Each order changes only the gifts.

## How the run works

1. **Orders.** 200 rows (id, name, age, wishlist). [`velundra_cards.py`](velundra_cards.py) turns each into a wish, a greeting and a Sana prompt: a close-up still life of every gift on the list, with no people. Rows are checked against the worker's own schema before any GPU starts.
2. **Limits, chosen before launch.** A budget of $2.15, a deadline of 120 minutes, a 5% floor on the first-try pass rate (it catches a broken run), and at most 3 fix rounds.
3. **Groups of 25 on Spot H100s, 4 at a time.** Each Serverless Job loads Sana once, draws its pictures into Object Storage, and stops.
4. **The interruption.** Group 1 is cancelled once 5 pictures are in the bucket; it had saved 15 by the time it stopped. Its complete PNGs are fingerprinted (SHA-256), and a replacement Job gets only the 10 orders without a picture.
5. **Proof.** The replacement worker's own timing file lists the orders it drew. Any order on both lists would be a redraw. The original fingerprints are compared again after recovery.
6. **Finishing.** Sana paints a small artist's signature into a bottom corner of most pictures, whatever the prompt says. A finishing step trims that 8% border and writes a separate copy (`<group>-final`), so the worker's own files, and the fingerprint proof, are never touched.
7. **The judge.** [`checklist_judge.py`](checklist_judge.py) asks Gemma 3 27B (Nebius Token Factory) one yes/no question per brief item: is each gift visible; do people, faces, lettering, signatures, logos or brand names appear anywhere. Code then applies the rule: PASS only if every gift is visible and nothing forbidden appears.
8. **Fix rounds.** Every picture the judge sends back is redrawn with a prompt that carries the judge's fix ("show the jump rope larger, in the foreground"; "plain unmarked objects only"). Sana uses one fixed seed, so only a changed prompt gives a new picture.

## Results

| | |
| --- | --- |
| Elapsed, first submission to the end | 102.1 min |
| Peak Spot Jobs at once | 4 |
| Estimated cost (GPU at $0.85/H100-hour + judge tokens) | **$2.37** ($2.317 GPU, $0.051 judge, 559 reviews) |
| Pictures drawn | **200 of 200**, all 8 groups |
| Saved before the interruption | 15 (`k01`-`k15`) |
| Drawn by the replacement | 10 (`k16`-`k25`) |
| Redrawn | **0**, and the 15 originals kept the same fingerprints |
| Judge PASS, first try | 62 of 200 (31%) |
| Judge PASS, after fixes | **82 of 200 (41%)** |

Full numbers: [`summary.json`](summary.json) and [`run-details.json`](run-details.json) (every Job, every verdict with its reasons, and a timestamped event log). The notebook is [`card-factory.ipynb`](card-factory.ipynb).

## What the numbers say

**Single gifts work; lists of gifts don't.** Pass rate by the number of gifts on the wishlist:

| Gifts on the list | Passed |
| --- | --- |
| 1 | 57 of 70 (81%) |
| 2 | 14 of 42 (33%) |
| 3 | 9 of 52 (17%) |
| 4 | 2 of 36 (6%) |

Sana (1.6B, 512 px) draws one object beautifully, but with three or four it drops some of them. Of the 118 cards that still fail, 86 are missing a gift; 62 have lettering and 41 a logo printed on an object (cameras, headphones, consoles, basketballs); 10 show a person.

**Fix rounds pay once, then stop paying.** Round 1 rescued 17 pictures, round 2 rescued 3 and round 3 none, for about $1.44 of GPU time in all. A fixed seed plus a longer prompt mostly redraws the same layout. Next time, the loop should stop as soon as a round rescues fewer than ~5% of what it redrew, and a card with several gifts should be built from one picture per gift instead of one crowded picture.

![Cards the judge sent back: missing gifts, and logos printed on objects](sheet-failed.jpg)

## How I got here

The [first run](first-run/) drew each child playing with their gift. Its 50% pass-rate limit stopped it after wave 1: 5 of 100 pictures passed, because every age from 1 to 18 was drawn as "a child", Sana signed the pictures, and no child can hold four gifts at once. Before the full run above, four 10-order checks (about $0.31) tested the fixes one at a time: age-aware prompts (1 of 10), gifts only (0 of 10: Sana drew a wide street with people), a close-up still life (the gifts came out large and clear), and the checklist judge.

**The judge.** The course's `live_judge()` is rejected by Gemma on Token Factory with `Conversation roles must alternate`. Sent directly, the free-form review worked, but on the same picture it gave different reasons on each pass and added complaints that aren't in the brief ("background too detailed"). Splitting it into yes/no questions, with code applying the rule, made it repeatable and made every failure name a concrete fault.

**Budget.** The budget check runs before each set of up to 4 fix Jobs. The last set started at $1.97 and the run ended at $2.37, $0.22 over the $2.15 limit. The check should project the cost of the Jobs it is about to start, not only count what's already spent.

## Run it

Clone the [course repository](https://github.com/DataTalksClub/production-ai-agents-for-media-generation), put `card-factory.ipynb`, `velundra_cards.py` and `checklist_judge.py` in `03-batch-media-generation-at-scale/code/`, and follow the Module 3 setup (Nebius CLI profile on a project with H100s, an Object Storage bucket with an access key, and a Token Factory key in Module 2's `code/.env`).

Made during DataTalks.Club's Production AI Agents for Generative Media course (Module 3).

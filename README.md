# Velundra Card Factory

A batch run of personalised storybook illustrations for 200 orders on Spot GPUs: interrupted on purpose, resumed without redrawing anything, judged picture by picture, and stopped by its own quality limit.

![A sample of the illustrations: children in Velundra, a gothic cathedral town at twilight, each with the gift they wished for](contact-sheet.png)

Every picture shares one world recipe: Velundra, a gothic cathedral town in permanent twilight, with black stone streets, teal lanterns and a violet and orange sky. Each order changes only the child's age and the gift.

## How the run works

1. **Orders.** 200 rows (id, name, age, wish). Each row gets a wish, a greeting and an illustration prompt, and is checked against the worker's own schema before any GPU starts.
2. **Limits, chosen before launch.** A budget of $5, a deadline of 120 minutes, and a minimum judge pass rate of 50%. They are checked before every new wave of Jobs.
3. **Groups of 25 on Spot H100s, 4 at a time.** Each Serverless Job loads Sana once, draws its 25 pictures into Object Storage, and stops.
4. **The interruption.** Group 1 is cancelled once 5 pictures are in the bucket; it had saved 12 by the time it stopped. Its complete PNGs are fingerprinted (SHA-256), and a replacement Job gets only the orders without a picture.
5. **Proof.** The replacement worker's own timing file lists the orders it drew. Any order on both lists would be a redraw. The original fingerprints are compared again after recovery.
6. **The judge.** Gemma 3 27B on Nebius Token Factory reviews every saved picture against a brief built from its order: *must show a child using this gift; must not show lettering or logos.*

## Results

| | |
| --- | --- |
| Elapsed, first submission to the end | 30.0 min |
| Peak Spot Jobs at once | 4 |
| Estimated cost (GPU at $0.85/H100-hour + judge tokens) | **$0.50** ($0.495 GPU, $0.009 judge) |
| Pictures drawn | 100 of 200 |
| Saved before the interruption | 12 (`k01`-`k12`) |
| Drawn by the replacement | 13 (`k13`-`k25`) |
| Redrawn | **0**, and the 12 originals kept the same fingerprints |
| Judge PASS | 5 of 100 |
| Outcome | `pass_rate_below_minimum`: the quality limit stopped new groups after wave 1; groups 5-8 were never started |

Full numbers: [`summary.json`](summary.json) and [`run-details.json`](run-details.json) (every Job, every verdict and a timestamped event log).

## What the limit caught

The run stopped itself, and it was right to. 95 of 100 pictures failed review, for three reasons the judge named again and again:

- **A fake signature in the bottom-right corner.** Sana paints an artist's mark into most storybook-style images, and the brief says "no lettering or logos". The prompt's "no text, no logos" didn't stop it.
- **Orders with several gifts.** Some children wished for 3 or 4 things ("chess set, tech gadgets, books, piano"); one picture can't show all of them in use.
- **"Child" for teenagers.** The prompt calls every 15 to 18-year-old "a child", and the judge flags that they look too young.

Drawing the other 100 would have repeated the same failures, so the right next step is a better prompt (or an image editor to remove the mark), not more GPU time.

## A note on the judge

The course's `live_judge()` helper is rejected by Gemma on Token Factory with `Conversation roles must alternate`. The notebook's `GemmaJudge` sends the same review as one system message plus one user message, with the same model, instructions, temperature 0 and `Review` schema, and plugs into the course's `review_picture` unchanged.

## Run it

Clone the [course repository](https://github.com/DataTalksClub/production-ai-agents-for-media-generation), put `card-factory.ipynb` in `03-batch-media-generation-at-scale/code/`, and follow the Module 3 setup (Nebius CLI profile on a project with H100s, an Object Storage bucket with an access key, and a Token Factory key in Module 2's `code/.env`).

Made during DataTalks.Club's Production AI Agents for Generative Media course (Module 3).

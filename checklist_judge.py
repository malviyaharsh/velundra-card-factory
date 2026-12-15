"""A checklist judge: the vision model only answers yes/no per item; code applies the PASS rule.

The free-form Module 2 judge kept adding its own complaints ("background too detailed") that are not in the
brief, and gave different reasons on every pass over the same picture. Here the model answers one question per
brief item, and the verdict follows the lesson's rule exactly: PASS only if every Must show item is visible and
no Must not show item appears. It returns the lesson's `Review`, so `review_picture` works unchanged.
"""

from __future__ import annotations

import base64
import json
import os
import re
from types import SimpleNamespace

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError
from pydantic_ai import UnexpectedModelBehavior

from module2 import VISION_MODEL, Review, judge_model

ASK = (
    "You check one picture against a checklist. Answer only what is asked, from what you can see.\n"
    "For each gift: visible = true only if that object is clearly drawn and recognisable.\n"
    "For each forbidden thing: present = true if it appears anywhere, however small. A person seen from behind is a person; "
    "toys, dolls and figurines are objects, not people. "
    "Letters, words, numbers, a signature, or a logo or brand mark printed on an object all count. "
    "Say where it is in a few words."
)


class Seen(BaseModel):
    item: str
    visible: bool


class Found(BaseModel):
    item: str
    present: bool
    where: str


class Checklist(BaseModel):
    gifts: list[Seen]
    forbidden: list[Found]


def split_items(text: str) -> list[str]:
    parts = re.split(r",\s*|\s+and\s+|\s+or\s+", text.strip().rstrip("."))
    return [p.strip() for p in parts if p.strip()]


def parse_brief(brief: str) -> tuple[list[str], list[str]]:
    show = re.search(r"Must show:\s*(.+)", brief)
    hide = re.search(r"Must not show:\s*(.+)", brief)
    return split_items(show.group(1)) if show else [], split_items(hide.group(1)) if hide else []


class ChecklistJudge:
    def __init__(self):
        judge_model()  # loads NEBIUS_API_KEY from Module 2's .env
        self.client = AsyncOpenAI(base_url="https://api.tokenfactory.nebius.com/v1/", api_key=os.environ["NEBIUS_API_KEY"])

    async def run(self, parts, usage=None):
        brief, image = parts
        gifts, banned = parse_brief(brief)
        question = json.dumps({"gifts": gifts, "forbidden": banned})
        b64 = base64.b64encode(image.data).decode()
        res = await self.client.chat.completions.create(
            model=VISION_MODEL,
            temperature=0,
            max_tokens=500,
            messages=[
                {"role": "system", "content": ASK},
                {"role": "user", "content": [
                    {"type": "text", "text": f"Checklist: {question}"},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ]},
            ],
            response_format={"type": "json_schema", "json_schema": {"name": "checklist", "schema": Checklist.model_json_schema()}},
        )
        if usage is not None:
            usage.input_tokens += res.usage.prompt_tokens
            usage.output_tokens += res.usage.completion_tokens
        try:
            c = Checklist.model_validate_json(res.choices[0].message.content)
        except ValidationError as exc:
            raise UnexpectedModelBehavior(f"not a checklist: {exc}") from exc
        missing = [g.item for g in c.gifts if not g.visible]
        missing += [g for g in gifts if g.lower() not in {s.item.lower() for s in c.gifts}]  # skipped = not seen
        found = [f for f in c.forbidden if f.present]
        problems = [f"{m} is not clearly visible" for m in missing] + [f"shows {f.item} ({f.where})" for f in found]
        if not problems:
            return SimpleNamespace(output=Review(verdict="PASS", problems=[], fix=""))
        fix = []
        if missing:
            fix.append("Show " + ", ".join(missing) + " larger, in the foreground, each one whole and clearly recognisable.")
        if found:
            fix.append("Remove " + ", ".join(sorted({f.item for f in found})) + ": plain unmarked objects only, an empty scene.")
        return SimpleNamespace(output=Review(verdict="RETRY", problems=problems, fix=" ".join(fix)))

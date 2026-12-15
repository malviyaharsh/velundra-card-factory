"""Velundra Card Factory: order text, the judge's brief, and the finishing step.

Each card shows the gifts on the child's wishlist as a glowing still life in Velundra,
a gothic cathedral town in permanent twilight. No people are drawn.
"""

from __future__ import annotations

import io
import re

from PIL import Image

# Words that make Sana paint a logo or a brand mark: the picture shows the thing, not the name.
BRANDS = {r"\blego\b": "toy building brick", r"\bbarbie\b": "fashion doll", r"\bnerf\b": "foam dart",
          r"^dinosaurs$": "toy dinosaurs", r"^dolls$": "toy dolls"}


def gifts_of(wishlist: str) -> list[str]:
    items = [g.strip() for g in wishlist.split(",") if g.strip()]
    out = []
    for g in items:
        g = g[0].lower() + g[1:]
        for pat, plain in BRANDS.items():
            g = re.sub(pat, plain, g, flags=re.I)
        if re.search(r"dress|costume|outfit", g):
            g += " laid out flat"  # otherwise Sana draws someone wearing it
        out.append(g)
    return out


def gift_phrase(wishlist: str) -> str:
    gifts = gifts_of(wishlist)
    return gifts[0] if len(gifts) == 1 else ", ".join(gifts[:-1]) + " and " + gifts[-1]


def prompt_for(row: dict, fix: str | None = None) -> str:
    gifts = gift_phrase(row["wishlist"])
    n = len(gifts_of(row["wishlist"]))
    each = "large and clearly visible" if n == 1 else "each one whole, large, clearly visible and easy to recognise"
    text = (
        f"Close-up still life, cinematic anime illustration: plain unbranded {gifts}, {each}, "
        "resting together in fresh snow on a black stone ledge and filling the centre of the frame. "
        "Soft-focus background: a gothic cathedral town at twilight, teal lantern glow, a violet and orange sky. "
        "Gentle falling snow, soft painterly light. Only the objects, an empty scene: "
        "no people, no figures, no faces, no characters, no text, no letters, no signatures, no logos, blank unmarked surfaces."
    )
    if fix:
        text += " " + fix.strip()[:260]
    return text


def personalize(row: dict, fix: str | None = None) -> dict:
    name, gifts = row["name"], gift_phrase(row["wishlist"])
    return {
        "id": row["id"], "name": row["name"], "age": row["age"], "wishlist": row["wishlist"],
        "wish": f"{name} wishes for {gifts}.",
        "greeting": f"Happy holidays, {name}! We hope {gifts} make this winter in Velundra magical.",
        "prompt": prompt_for(row, fix),
    }


def brief_for(order: dict) -> str:
    # The checklist is the order itself: its gifts, and what must never appear. The style words in the
    # prompt (ledge colour, framing) are how we ask Sana for it, not what the customer ordered.
    return (
        f"Holiday card picture for {order['name']}, aged {order['age']}: their gifts in the snow.\n"
        f"Must show: {gift_phrase(order['wishlist']).replace(' laid out flat', '')}\n"
        "Must not show: people, human faces, lettering, signatures, logos or brand names."
    )


KEEP = 0.92  # Sana signs its pictures in a bottom corner: keep the top-centre 92% and scale back up.


def finish(png: bytes) -> bytes:
    """The finishing step: trim the border where Sana paints its signature, same size out."""
    with Image.open(io.BytesIO(png)) as im:
        im = im.convert("RGB")
        w, h = im.size
        box = (round(w * (1 - KEEP) / 2), 0, round(w * (1 + KEEP) / 2), round(h * KEEP))
        out = im.crop(box).resize((w, h), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    return buf.getvalue()

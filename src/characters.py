"""Discover independent character bundles from the project root."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

VARIANTS = {"normal": "正常版", "chibi": "Q 版", "rose": "白蔷薇"}
NORMAL_VARIANTS = ("normal", "rose")
CLASSIC_MODELS = ("GPTChan-Classic", "GPTChan-Rose")
ROOT = Path("characters")


@dataclass(frozen=True)
class Character:
    key: str
    name: str
    variant: str
    model_id: str

    @property
    def folder(self):
        return ROOT / self.key / self.variant

    @property
    def model(self):
        return self.folder / "model"

    @property
    def art(self):
        return self.folder / "art"

    @property
    def preview(self):
        return self.folder / "preview"


def catalog():
    items = {}
    for path in sorted(ROOT.glob("*/character.json")):
        key = path.parent.name
        info = json.loads(path.read_text(encoding="utf-8"))
        for variant, model_id in info["models"].items():
            if variant not in VARIANTS or not re.fullmatch(r"[A-Za-z0-9_-]+", model_id):
                raise ValueError(f"Invalid model in {path}")
            items[key, variant] = Character(key, info["name"], variant, model_id)
    return items


def choose(parser, key, variant):
    items = catalog()
    found = items.get((key, variant))
    if not found:
        options = ", ".join(f"{k}/{v}" for k, v in items)
        parser.error(f"{key}/{variant} unavailable. Available: {options}")
    return found


def model_id(folder):
    files = list(Path(folder).glob("*.model3.json"))
    if len(files) != 1:
        raise ValueError(f"Expected one .model3.json in {folder}, found {len(files)}")
    return files[0].name.removesuffix(".model3.json")

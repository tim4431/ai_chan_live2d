"""Package one character's editable Live2D project from the repository root."""

import argparse
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile, ZipInfo

from characters import ROOT, VARIANTS

PREVIEW = {".png", ".jpg", ".jpeg", ".gif", ".srt", ".md", ".json"}
MEDIA = {".mp4", ".webm"}


def checked(path):
    """Reject missing files, hidden paths, traversal and symlinked parents."""
    if (
        path.is_absolute()
        or any(p.startswith(".") for p in path.parts)
        or "\\" in str(path)
    ):
        raise ValueError(f"Unsafe project path: {path}")
    if path.resolve() != path.absolute() or not path.is_file():
        raise ValueError(f"Expected a regular project file: {path}")
    return path


def runtime(folder, model):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", model):
        raise ValueError(f"Invalid model ID: {model}")
    entry = checked(folder / f"{model}.model3.json")
    refs = json.loads(entry.read_text(encoding="utf-8"))["FileReferences"]
    names = [refs["Moc"], refs["Physics"], *refs["Textures"]]
    names.extend(e["File"] for e in refs["Expressions"])
    for group in refs["Motions"].values():
        names.extend(m["File"] for m in group)
    yield entry
    for name in names:
        extensions = (".moc3", ".png", ".physics3.json", ".exp3.json", ".motion3.json")
        if Path(name).name != name or not name.endswith(extensions):
            raise ValueError(f"Unexpected reference in {entry}: {name}")
        yield folder / name


def project(root, models, media):
    yield from Path(".").glob("requirements*.txt")
    for ext in ("py", "mjs", "js", "html"):
        yield from Path("src").glob(f"[!.]*.{ext}")
    if len(models) > 1:
        yield Path("src/collection-preview.sh")
        if root.name == "gpt":
            yield Path("src/classic-previews.sh")
        for name in ("compare.jpg", "compare.gif", "eyes.jpg", "expressions.jpg", "README.md", "prompts.md"):
            if (root / name).exists():
                yield root / name
        for item in (root / "audit").glob("[!.]*"):
            if item.suffix.lower() in PREVIEW:
                yield item
    for name in (
        "story.wav",
        "story.txt",
        "story.json",
        "presets.json",
        "stage-cues.json",
    ):
        yield Path("art") / name
    yield from Path("art/scenes").glob("[!.]*.png")
    for variant, model in models.items():
        folder = root / variant
        for name in ("base.png", "layers.svg", "layers.psd"):
            yield folder / "art" / name
        for name in ("rig.json", "concept.png"):
            item = folder / "art" / name
            if item.exists():
                yield item
        yield from runtime(folder / "model", model)
        for preview in (folder / "preview", folder / "preview/audit"):
            for item in preview.glob("[!.]*"):
                if item.suffix.lower() in PREVIEW or (
                    media and item.suffix.lower() in MEDIA
                ):
                    yield item


def quick_start(character, info):
    variant = next(iter(info["models"]))
    entries = "\n".join(
        f"- {VARIANTS[key]} `characters/{character}/{key}/model/{model}.model3.json`"
        for key, model in info["models"].items()
    )
    return f"""# {info["name"]} · Live2D 离线渲染

{entries}

各版本目录下的 `art` 包含底图和 SVG、PSD 分层稿，`preview` 包含预览。
解压后在包含本文件的目录运行以下命令。Linux 需要 uv、OpenGL、EGL、
Noto Sans CJK SC 和 DejaVu Sans Mono。首次使用需下载 SenseVoice 语音识别权重。

```bash
uv venv --python 3.12 .venv
uv pip install -r requirements.txt
mkdir -p .work output
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2 -o .work/sense-voice.tar.bz2
tar -xjf .work/sense-voice.tar.bz2 -C .work
.venv/bin/python src/studio.py --character {character} --variant {variant} --lesson --out output/demo.mp4
```

示例课件的字幕和示意图与自带旁白同步。换用自己的录音时，可直接渲染透明角色。
正常比例模型支持胸部惯性参数 `--bust`，默认 1，设 0 关闭，最大 2。Q 版保留整体呼吸。
各版均支持风效，默认无风。`--wind` 从 −1（向左）到 1（向右），绝对值控制风力。
`--wind-speed` 是阵风节奏的倍数，范围 0 至 3。单独使用时向右吹，设为 0 关闭。
试用 `--wind 0.8 --wind-speed 0.55` 与 `--wind 0.8 --wind-speed 2` 对比慢风和快风。

```bash
.venv/bin/python src/studio.py --character {character} --variant {variant} --audio "旁白.wav" --out output/角色.webm
```
"""


def pack(character, variant, media, out):
    root = ROOT / character
    manifest = checked(root / "character.json")
    info = json.loads(manifest.read_text(encoding="utf-8"))
    selected = (variant,) if variant else tuple(info["models"])
    if not selected or set(selected) - VARIANTS.keys():
        raise ValueError(f"Invalid variants in {manifest}: {selected}")
    missing = set(selected) - info["models"].keys()
    if missing:
        raise ValueError(f"Missing variants in {manifest}: {sorted(missing)}")
    info["models"] = {key: info["models"][key] for key in selected}
    generated = {
        Path("README.md"): quick_start(character, info),
        manifest: json.dumps(info, ensure_ascii=False, indent=2) + "\n",
    }
    files = {checked(p) for p in project(root, info["models"], media)}
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        archive = Path(temp) / "project.zip"
        with ZipFile(archive, "w") as z:
            # Fixed timestamps and member order give identical builds on the same inputs.
            for path in sorted(files | generated.keys()):
                entry = ZipInfo(path.as_posix())
                entry.compress_type = (
                    ZIP_STORED if path.suffix.lower() in MEDIA else ZIP_DEFLATED
                )
                if path in generated:
                    z.writestr(entry, generated[path].encode())
                else:
                    entry.file_size = path.stat().st_size
                    with path.open("rb") as src, z.open(entry, "w") as dest:
                        shutil.copyfileobj(src, dest)
        with ZipFile(archive) as z:
            bad = z.testzip()
            if bad is not None:
                raise ValueError(f"CRC check failed for {bad}")
        archive.replace(out)
    print(
        f"{out} · {len(files) + len(generated)} files · {out.stat().st_size / 2**20:.1f} MiB · CRC OK"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--character", required=True, help="Character ID, e.g. gpt or claude"
    )
    parser.add_argument(
        "--variant", choices=VARIANTS, help="Omit to package all versions of the character"
    )
    parser.add_argument(
        "--media", action="store_true", help="Include preview MP4 and WebM files"
    )
    parser.add_argument("--out", type=Path, help="Custom ZIP path")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.character):
        parser.error("Invalid character ID")
    stem = args.character + (f"-{args.variant}" if args.variant else "")
    target = args.out or Path("output") / f"{stem}-live2d.zip"
    if target.suffix.lower() != ".zip":
        parser.error("Output must be a ZIP file")
    try:
        pack(args.character, args.variant, args.media, target)
    except (BadZipFile, KeyError, TypeError, ValueError, OSError) as error:
        parser.error(f"Cannot package {stem}: {error}")

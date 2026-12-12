"""Mandarin TTS for UTF-8 scripts. One subtitle per line, with natural pauses."""

import json
from pathlib import Path
import numpy as np
import soundfile as sf


def speak(lines, target, speaker=9, speed=1.06):
    import sherpa_onnx as so

    base = Path(".work/kokoro-multi-lang-v1_1")
    files = [
        str(base / f)
        for f in (
            "model.onnx",
            "voices.bin",
            "tokens.txt",
            "lexicon-zh.txt",
            "espeak-ng-data",
        )
    ]
    if not all(Path(f).exists() for f in files):
        raise FileNotFoundError("Missing Kokoro. See README.md for local TTS setup.")
    config = so.OfflineTtsConfig(
        model=so.OfflineTtsModelConfig(
            kokoro=so.OfflineTtsKokoroModelConfig(*files), num_threads=4
        )
    )
    tts = so.OfflineTts(config)
    rate = tts.sample_rate
    chunks = [np.zeros(int(0.42 * rate))]
    cues = []
    cursor = len(chunks[0])
    for line in lines:
        line = line.strip()
        if not line:
            continue
        v = np.array(tts.generate(line, sid=speaker, speed=speed).samples)
        on = np.flatnonzero(abs(v) > 0.009)
        if not len(on):
            raise ValueError("No speech generated for " + line)
        v = v[max(0, on[0] - 1800) : on[-1] + 2400]
        pause = np.zeros(int(0.33 * rate))
        chunks.extend((v, pause))
        cues.append([round(cursor / rate, 3), round((cursor + len(v)) / rate, 3), line])
        cursor += len(v) + len(pause)
    if not cues:
        raise ValueError("Empty script")
    track = np.concatenate(chunks + [np.zeros(int(0.62 * rate))])
    sf.write(target, 0.92 * track / np.abs(track).max(), rate)
    target.with_suffix(".json").write_text(
        json.dumps(cues, ensure_ascii=False, indent=2)
    )
    return cues


if __name__ == "__main__":
    speak(Path("art/story.txt").read_text().splitlines(), Path("art/story.wav"))

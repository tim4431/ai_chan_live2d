"""Check the native Cubism model, its performance curves and sampled poses."""

import argparse
from pathlib import Path
import numpy as np
from characters import VARIANTS, choose, model_id
from lesson import Lesson
from perform import DEFAULT_MODEL, FPS, Stage, performance, envelope


def check_star_pupils(stage, classic=False):
    # Track the warm white core separately from the cool white catchlight.
    pose = performance(0, idle=True)
    pose.update(AngleX=0, AngleY=0, AngleZ=0, EyeBallY=0)

    def measure(direction, sparkle):
        img = np.asarray(stage.draw({**pose, "EyeBallX": direction, "Sparkle": sparkle}))
        result = []
        for center in ((480, 604) if classic else (460, 636)):
            eye_y = 392 if classic else 544
            r, g, b = img[eye_y - 19:eye_y + 19, center - 28 : center + 28, :3].transpose(2, 0, 1)
            _, x = np.nonzero((r > 246) & (g > 237) & (b < 242))
            assert len(x) > (45 if classic else 150), "Missing star pupil"
            result.append((x.mean(), len(x)))
        return np.array(result)

    neutral, bright = measure(0, 0), measure(0, 1)
    assert np.all(bright[:, 1] > neutral[:, 1] * 1.12)
    assert np.all(np.abs(bright[:, 0] - neutral[:, 0]) < 1)
    assert np.all(measure(0.65, 0)[:, 0] - measure(-0.65, 0)[:, 0] > (9 if classic else 12))


def check_narration(limits):
    """Lip sync and cue acting without the recogniser: known syllables, a pause, every mood."""
    import lipsync
    from narrate import MOODS, Performance

    assert lipsync.split("本") == [("b", "en")] and lipsync.split(" g") == [("j", "i")]
    assert lipsync.split("我") == [("", "uo")] and lipsync.split("，") == []
    syl = [
        dict(start=0.5, end=0.7, initial="b", final="en", text="本"),
        dict(start=0.7, end=0.95, initial="l", final="ong", text="龙"),
        dict(start=1.6, end=1.85, initial="", final="a", text="啊"),
        dict(start=1.85, end=2.1, initial="", final="u", text="乌"),
    ]
    loud = np.zeros(300)
    loud[50:95] = loud[160:210] = 1.0
    n = 90
    mouth = lipsync.mouth(syl, loud, n, FPS)
    assert mouth["open"][14] <= 0.03, "b must shut the lips"
    assert mouth["open"][34:44].max() < 0.05, "a pause must close the mouth"
    assert mouth["open"][51] > 0.6 and mouth["round"][59] > 0.6, "a opens, u rounds"
    lines = [
        dict(start=0.4 + k * 0.3, end=0.6 + k * 0.3, text="好！吗？……", mood=mood, wink=k == 0)
        for k, mood in enumerate(MOODS)
    ]
    cues = dict(lines=lines, looks=[0.2, dict(t=1.5, dur=0.6)])
    perf = Performance(n / FPS, mouth, syl, loud, cues)
    for i in range(n):
        pose = perf.values(i)
        assert pose.keys() == limits.keys()
        for key, value in pose.items():
            lo, hi = limits[key]
            assert lo - 0.0001 <= value <= hi + 0.0001, (i, key, value)


def check_stage(stage, limits, eye_rows):
    import json
    from itertools import product
    from studio import PRESETS, RANGES, settings, Take, recording

    assert limits.keys() == RANGES.keys()
    for k in limits:
        assert np.allclose(limits[k], RANGES[k]), k
    cues = json.loads(Path("art/stage-cues.json").read_text())
    perf = recording("art/story.wav", cues)
    assert not np.any((perf.wink > 0) & (perf.blink > 0))
    reference = Take(perf, cues, settings()).track
    for look, motion in product(PRESETS, repeat=2):
        take = Take(perf, cues, settings(look, {"motion": motion}))
        for k in ("MouthOpenY", "Round"):
            assert np.array_equal(reference[k], take.track[k])
        for k, v in take.track.items():
            lo, hi = limits[k]
            assert np.min(v) >= lo - 1e-5 and np.max(v) <= hi + 1e-5, k
        for k in ("DropSwing", "HairFront", "HairSide", "CatchX", "CatchY"):
            assert np.ptp(take.track[k]) > 0.025, k
        # Moving all iris layers must leave closed eyelids unaffected.
        pose = take.values(0)
        pose.update(EyeLOpen=0, EyeROpen=0, Sparkle=1)
        def sample(direction):
            img = stage.draw({**pose, "CatchX": direction, "EyeBallX": direction})
            return np.asarray(img)[eye_rows, 260:840, :3].astype(float)
        assert np.abs(sample(-1) - sample(1)).mean() < 0.15
    print("Verified all nine appearance and motion pairs, including independent glints.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Cubism model folder")
    parser.add_argument("--character")
    parser.add_argument("--variant", choices=VARIANTS)
    args = parser.parse_args()
    if args.character or args.variant:
        if args.model:
            parser.error("Use --model or --character/--variant")
        args.model = choose(parser, args.character or "gpt", args.variant or "normal").model
    args.model = args.model or DEFAULT_MODEL
    Path(".work").mkdir(exist_ok=True)
    stage = Stage(args.model)
    scene = Lesson()
    try:
        m = stage.m
        meshes = set(m.GetDrawableIds())
        classic = (Path(args.model) / "GPTChan-Classic.model3.json").is_file()
        eye_rows = slice(334, 448) if classic else slice(440, 612)
        studio = classic or (Path(args.model) / "GPTChan-Stage.model3.json").is_file()
        speech = studio or (Path(args.model) / "GPTChan-Speech.model3.json").is_file()
        assert len(stage.ids) == (27 if studio else 22)
        assert len(meshes) == (30 if studio else 23 if speech else 19)
        if speech:
            for part in ("Open", "Tongue", "Teeth", "Fangs", "Rim", "Line"):
                assert "MeshMouth" + part in meshes
        assert "MeshMascot" not in meshes
        for side in "LR":
            for part in ["Iris", "Lash", "Brow", "Sclera"]:
                assert "Mesh" + part + side in meshes
        assert set(m.GetExpressions()) == {"Joy", "Smile", "Starry", "Think"}
        amp, form = envelope("art/story.wav")
        assert amp.min() == 0 and amp.max() > 0.6
        assert performance(7.1, 0, 0, True)["MouthOpenY"] == 0
        limits = {
            k[5:]: (m.GetParamMinById(k), m.GetParamMaxById(k)) for k in stage.ids
        }
        if studio:
            from studio import EXTRA
            check_stage(stage, limits, eye_rows)
            limits = {k: v for k, v in limits.items() if k not in EXTRA}
        for i, (amplitude, vowel) in enumerate(zip(amp, form)):
            pose = performance(i / FPS, amplitude, vowel, True)
            assert pose.keys() == limits.keys()
            for key, value in pose.items():
                lo, hi = limits[key]
                assert lo - 0.0001 <= value <= hi + 0.0001, (i, key, value)
        for t in [0, 2.6, 5, 7.1, 11.2, 13.7, 16, 21, 26.32]:
            i = round(FPS * t)
            frame = stage.draw(performance(t, amp[i], form[i], True))
            assert frame.getbbox()[1] > 0 and frame.getbbox()[3] == 1080
            scene.compose(frame, t).resize((960, 540)).save(f".work/shot{t}.png")
        # Moving an iris behind fully shut lids must not alter the picture.
        pose = performance(0, idle=True)
        pose.update(EyeLOpen=0, EyeROpen=0)

        def gaze(direction):
            img = stage.draw({**pose, "EyeBallX": direction})
            return np.asarray(img)[eye_rows, 312:800, :3].astype(float)

        assert np.abs(gaze(1) - gaze(-1)).mean() < 0.15
        pose.update(EyeLOpen=1, EyeROpen=1)
        assert np.abs(gaze(1) - gaze(-1)).mean() > 2
        check_narration(limits)
        print("Verified lip sync shapes, pauses and narration parameter ranges.")
        if model_id(args.model) == "GPTChan-Dragon" or speech:
            check_star_pupils(stage, classic)
            print("Verified persistent star pupils, dilation and gaze tracking.")
        print("Verified native mesh count, parameters, expressions, and iris clipping.")
    finally:
        stage.close()


if __name__ == "__main__":
    main()

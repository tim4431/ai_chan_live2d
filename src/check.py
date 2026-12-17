"""Check the native Cubism model, its performance curves and sampled poses."""

import argparse
from pathlib import Path

import numpy as np

from characters import CLASSIC_MODELS, VARIANTS, choose, model_id
from inertia import bust_tracks, wind_tracks
from lesson import Lesson
from perform import DEFAULT_MODEL, FPS, Stage, envelope, performance
from pose_audit import FaceRegions, determinants

BODICE_PARAMS = {"BustX", "BustY"}


def check_rose(stage):
    """Check wing travel at both turn limits and the two visible canine tips."""
    model = stage.m
    rest = {k[5:]: model.GetParamDefaultById(k) for k in stage.ids}
    wings = [model.GetDrawableIds().index("MeshWing" + side) for side in "RL"]
    for turn in (-10, 10):
        for wing in wings:
            lifts = []
            for breath in (0, 1):
                stage.paint(dict(rest, BodyAngleX=turn, Breath=breath))
                xy = np.asarray(model.GetDrawableVertices(wing)).reshape(-1, 2)
                assert np.max(np.abs(xy)) < 1, "Wing leaves the canvas"
                lifts.append(xy[:, 1])
            assert np.ptp(lifts[1] - lifts[0]) > .03, "Wing tip should lift more than the root"

    part = model.GetPartIds().index("PartMouthFangs")
    for opening, rounding in ((0, 0), (1, 1), (1, 0)):
        pose = dict(rest, MouthOpenY=opening, Round=rounding)
        visible = np.asarray(stage.draw(pose), dtype=int)
        model.SetPartOpacity(part, 0)
        delta = np.abs(visible - np.asarray(stage.draw(pose))).max(axis=2)
        model.SetPartOpacity(part, 1)
        _, x = np.where(delta > 10)
        if not opening or rounding:
            assert not x.size, "Canines visible through closed or pursed lips"
        else:
            assert (x < stage.n / 2).any() and (x > stage.n / 2).any(), "Missing canine"
    stage.paint(rest)
    print("Verified both wing meshes and canine visibility.")


def check_bodice(stage):
    """Measure motion in screen pixels while the rest of the pose stays fixed."""
    model = stage.m
    names = list(model.GetDrawableIds())
    cloth, body = names.index("MeshBodice"), names.index("MeshHeadBody")
    # An exterior edge occurs in one triangle, independent of vertex ordering.
    faces = np.asarray(model.GetDrawableIndices(cloth)).reshape(-1, 3)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    rim = np.unique(edges[count == 1])
    assert rim.size and np.all(count <= 2), "Invalid bodice topology"
    rest = {k[5:]: model.GetParamDefaultById(k) for k in stage.ids}
    rest.update(BustX=0, BustY=0)

    def vertices(index):
        return np.asarray(model.GetDrawableVertices(index)).reshape(-1, 2) * (stage.n / 2)

    stage.paint(rest)
    neutral, base = vertices(cloth), vertices(body)
    interior = np.setdiff1d(np.arange(len(neutral)), rim)
    assert interior.size, "Bodice has no interior vertices"
    areas = determinants(neutral, faces)
    for x in (-1, 1):
        for y in (-1, 1):
            stage.paint({**rest, "BustX": x, "BustY": y})
            assert np.all(determinants(vertices(cloth), faces) * areas > 0), "Inverted fabric"
    for control in sorted(BODICE_PARAMS):
        poses = []
        for endpoint in (-1, 1):
            stage.paint({**rest, control: endpoint})
            delta = vertices(cloth) - neutral
            assert np.isfinite(delta).all(), control
            assert np.max(np.abs(delta[rim])) < 0.01, f"{control} moved the garment seam"
            assert np.max(np.abs(vertices(body) - base)) < 0.01, f"{control} moved HeadBody"
            poses.append(delta[interior])
        travel = np.abs(poses[1] - poses[0])
        peak = travel[:, 1].max() if control == "BustY" else travel.max()
        assert peak > 0.1, f"No visible mesh response to {control}"
        print(f"{control} peak travel {peak:.2f} px at {stage.n}px, seam fixed.")
    stage.paint(rest)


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


def check_oval_pupils(stage, regions):
    """Check projected pupil travel and visible movement independently in each eye."""
    pose = performance(0, idle=True)
    pose.update(AngleX=0, AngleY=0, AngleZ=0, EyeBallY=0, EyeLOpen=1, EyeROpen=1)
    ids = list(stage.m.GetDrawableIds())
    pupils = [ids.index("MeshGlimmer" + side) for side in "RL"]
    centres, images = [], []
    for direction in (-1, 1):
        image = stage.draw({**pose, "EyeBallX": direction})
        images.append(np.asarray(image, dtype=np.float32))
        centres.append(
            [np.asarray(stage.m.GetDrawableVertices(i)).reshape(-1, 2)[:, 0].mean() for i in pupils]
        )
    assert np.all(np.subtract(centres[1], centres[0]) > 0), "Pupil should follow horizontal gaze"
    delta = np.abs(images[0][:, :, :3] - images[1][:, :, :3])
    w, h = np.rint(regions.eye_scale * [70, 40]).astype(int)
    for x, y in np.rint(regions.eyes).astype(int):
        assert delta[y-h:y+h, x-w:x+w].mean() > 2, "Missing visible iris motion"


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


def check_stage(stage, limits, eye_rows, amber=False):
    import json
    from itertools import product

    from studio import PRESETS, RANGES, Take, recording, settings

    unused = {"ScaleMark", "IrisTint"} if amber else set()
    assert limits.keys() == RANGES.keys() - unused
    for k in limits:
        assert np.allclose(limits[k], RANGES[k]), k
    cues = json.loads(Path("art/stage-cues.json").read_text())
    perf = recording("art/story.wav", cues)
    assert not np.any((perf.wink > 0) & (perf.blink > 0))
    character = "claude" if amber else "gpt"
    reference = Take(perf, cues, settings(), character=character).track
    if amber:
        # A closed mouth in a neutral pause shouldn't retain the previous
        # vowel shape. A wink and explicit emotion cues may lift the corners.
        pause = (reference["MouthOpenY"] == 0) & (perf.wink == 0)
        pause &= (perf.f["happy"] <= .24) & (perf.f["sad"] == 0)
        assert pause.any() and np.allclose(reference["MouthForm"][pause], 0)
    assert not wind_tracks(reference, 0)
    assert not wind_tracks(reference, 1, speed=0)
    left = wind_tracks(reference, -1)
    right = wind_tracks(reference, 1)
    assert left.keys() == right.keys() == {"HairFront", "HairSide", "DropSwing"}
    for key in left:
        assert np.all((-1 <= left[key]) & (left[key] <= right[key]) & (right[key] <= 1))
        assert np.mean(right[key] - left[key]) > .1
    # Measure gust tempo in isolation, without adding speech or pose motion.
    held = {key: np.zeros(FPS * 24) for key in left}
    for speed in (.55, 1, 2, 3):
        fast = wind_tracks(held, 1, speed=speed)
        reverse = wind_tracks(held, -1, speed=speed)
        for key, v in fast.items():
            assert np.allclose(reverse[key], -v) and np.max(np.abs(v)) <= 1
            spectrum = abs(np.fft.rfft(v - v.mean()))
            peak = np.fft.rfftfreq(len(v), 1 / FPS)[spectrum.argmax()]
            assert abs(peak - speed * 2.14 / (2 * np.pi)) <= FPS / len(v)
    if "ParamBustY" in stage.ids:
        off, light, strong = [bust_tracks(reference, gain) for gain in (0, 1, 2)]
        for key in BODICE_PARAMS:
            assert not off[key].any()
            assert .1 < np.ptp(light[key]) < np.ptp(strong[key]) <= 2
            assert np.all(np.abs(light[key]) <= np.abs(strong[key]))
    for look, motion in product(PRESETS, repeat=2):
        take = Take(perf, cues, settings(look, {"motion": motion}), character=character)
        for k in ("MouthOpenY", "Round"):
            assert np.array_equal(reference[k], take.track[k])
        for k, (lo, hi) in limits.items():
            v = take.track[k]
            assert np.min(v) >= lo - 1e-5 and np.max(v) <= hi + 1e-5, k
        for k in ("DropSwing", "HairFront", "HairSide", "CatchX", "CatchY"):
            assert np.ptp(take.track[k]) > 0.025, k
        # Moving all iris layers must leave closed eyelids unaffected.
        pose = take.values(0)
        pose.update(EyeLOpen=0, EyeROpen=0, Sparkle=1)
        def sample(direction, pose=pose):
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
    regions = FaceRegions.load(args.model)
    amber = regions is not None
    scene = Lesson("Claude 娘" if amber else "GPT 娘")
    stage = Stage(args.model)
    try:
        m = stage.m
        meshes = set(m.GetDrawableIds())
        name = model_id(args.model)
        classic = name in CLASSIC_MODELS
        eye_rows = slice(334, 448) if classic else slice(440, 612)
        if regions:
            eye_rows = regions.eye_rows
        studio = amber or classic or name == "GPTChan-Stage"
        speech = studio or name == "GPTChan-Speech"
        normal = classic or name == "ClaudeChan-Normal"
        bodice = "MeshBodice" in meshes
        assert bodice == normal, "Only normal variants should have bodice controls"
        controls = {k[5:] for k in stage.ids} & BODICE_PARAMS
        assert controls == (BODICE_PARAMS if bodice else set()), "Incomplete bodice rig"
        assert len(stage.ids) == (25 if amber else 27 if studio else 22) + len(controls)
        base_meshes = 24 if amber else 30 if studio else 23 if speech else 19
        if name == "GPTChan-Rose":
            base_meshes += 2
            check_rose(stage)
        assert len(meshes) == base_meshes + int(bodice)
        if speech:
            for part in ("Open", "Tongue", "Teeth", "Rim", "Line"):
                assert "MeshMouth" + part in meshes
            assert ("MeshMouthFangs" in meshes) == (not amber)
        if amber:
            assert not any(name.startswith(("MeshScales", "MeshIce", "MeshPetal")) for name in meshes)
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
            if bodice:
                # These two channels are driven separately from Take's facial tracks.
                for key in BODICE_PARAMS:
                    bounds = limits.pop(key)
                    assert np.allclose(bounds, (-1, 1)), key
                check_bodice(stage)
            check_stage(stage, limits, eye_rows, amber)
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
        if not regions:
            pose.update(EyeLOpen=1, EyeROpen=1)
            assert np.abs(gaze(1) - gaze(-1)).mean() > 2
        check_narration(limits)
        print("Verified lip sync shapes, pauses and narration parameter ranges.")
        if regions:
            check_oval_pupils(stage, regions)
            print("Verified both oval pupils and visible gaze tracking.")
        elif name == "GPTChan-Dragon" or speech:
            check_star_pupils(stage, classic)
            print("Verified persistent star pupils, dilation and gaze tracking.")
        print("Verified native mesh count, parameters, expressions, and iris clipping.")
    finally:
        stage.close()


if __name__ == "__main__":
    main()

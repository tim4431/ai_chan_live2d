"""Check the native Cubism model, its performance curves and sampled poses."""

import argparse
from pathlib import Path
import numpy as np
from lesson import Lesson
from perform import FPS, Stage, performance, envelope


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="GPTChan", help="Cubism model folder")
    args = parser.parse_args()
    Path(".work").mkdir(exist_ok=True)
    stage = Stage(args.model)
    scene = Lesson()
    try:
        m = stage.m
        meshes = set(m.GetDrawableIds())
        assert len(stage.ids) == 22 and len(meshes) == 19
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
            return np.asarray(img)[440:612, 312:800, :3].astype(float)

        assert np.abs(gaze(1) - gaze(-1)).mean() < 0.15
        pose.update(EyeLOpen=1, EyeROpen=1)
        assert np.abs(gaze(1) - gaze(-1)).mean() > 2
        print("Verified native mesh count, parameters, expressions, and iris clipping.")
    finally:
        stage.close()


if __name__ == "__main__":
    main()

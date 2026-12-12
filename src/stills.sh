#!/usr/bin/env bash
# Run after encoding the MP4s. Files written here are the GitHub previews.
set -eu
ffmpeg_bin=$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
mkdir -p output/stills
portrait=output/GPTChan-Portrait.mp4
for pair in '0.12 face' '16.0 speaking' '26.34 wink' '13.7 blink' '7.1 joy'; do
  set -- $pair
  "$ffmpeg_bin" -loglevel error -y -ss "$1" -i "$portrait" -frames:v 1 -q:v 2 "output/stills/$2.jpg"
done
"$ffmpeg_bin" -loglevel error -y -ss 16 -i output/GPTChan-Starlight.mp4 -frames:v 1 -q:v 2 output/stills/lesson.jpg
"$ffmpeg_bin" -loglevel error -y -i "$portrait" -vf "select='eq(n,4)+eq(n,96)+eq(n,150)+eq(n,213)+eq(n,480)+eq(n,790)',crop=940:940:70:10,scale=500:500:flags=lanczos,tile=3x2:padding=3:color=0x8493ab" -frames:v 1 -q:v 2 output/stills/expressions.jpg
"$ffmpeg_bin" -loglevel error -y -ss 23.8 -t 3.82 -i "$portrait" -filter_complex "fps=14,scale=400:400:flags=lanczos,split[pre][pal];[pal]palettegen=stats_mode=diff[p];[pre][p]paletteuse=dither=bayer:bayer_scale=3" -loop 0 output/stills/preview.gif
if test -f output/GPTChan-Oval.mp4; then
  "$ffmpeg_bin" -loglevel error -y -ss 3.12 -i output/GPTChan-Oval.mp4 -ss 3.12 -i "$portrait" -filter_complex \
    '[0:v]crop=484:300:308:390[left];[1:v]crop=484:300:308:390[right];[left][right]hstack' \
    -frames:v 1 -q:v 1 output/stills/pupils.jpg
fi
"$ffmpeg_bin" -loglevel error -y -ss 3.12 -i "$portrait" -frames:v 1 -q:v 1 output/stills/dragon.jpg
# Render a straight-on close-up at the texture's native resolution.
PYTHONPATH=src python - <<'PY'
from perform import Stage, performance
stage = Stage(n=2000)
try:
    pose = performance(0, idle=True)
    pose.update(AngleX=0, AngleY=0, AngleZ=0, EyeBallX=0, EyeBallY=0, Tere=0.46)
    stage.draw(pose).crop((548, 620, 1484, 1292)).convert("RGB").save(
        "output/stills/stars.jpg", quality=97, subsampling=0
    )
finally:
    stage.close()
PY

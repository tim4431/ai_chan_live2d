#!/usr/bin/env bash
# Run after encoding both MP4s. Files written here are the GitHub previews.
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

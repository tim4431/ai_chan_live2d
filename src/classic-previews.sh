#!/usr/bin/env bash
# Compare both Cubism renderings and the static three-quarter concept on the same set.
set -euo pipefail
ffmpeg_bin=$(.venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
out=characters/gpt/normal/preview
font=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
a=characters/gpt/chibi/preview/A.mp4
e=$out/E.mp4
"$ffmpeg_bin" -loglevel error -y -ss 0.1 -i "$a" -i art/scenes/A.png -i "$out/D.png" \
    -ss 0.1 -i "$e" -ss 4.3 -i "$a" -ss 4.3 -i "$e" -filter_complex "
    [0:v]scale=520:520:flags=lanczos[a];
    [2:v]scale=1190:1190:flags=lanczos[actor];
    [1:v][actor]overlay=32:64:format=rgb,split[portrait][detail];
    [portrait]scale=520:520:flags=lanczos[d];
    [3:v]scale=520:520:flags=lanczos[e];
    [4:v]crop=520:280:286:416[ac];
    [detail]crop=416:224:418:330,scale=520:280:flags=lanczos[dc];
    [5:v]crop=372:200:354:310,scale=520:280:flags=lanczos[ec];
    [a][d][e][ac][dc][ec]xstack=inputs=6:layout=0_0|530_0|1060_0|0_526|530_526|1060_526:fill=0x12172a,
    pad=1608:900:14:80:0x12172a,
    drawtext=fontfile=$font:text='A    星图讲师 · 现版':fontsize=30:fontcolor=0xd0e6ff:x=23:y=24,
    drawtext=fontfile=$font:text='D    原画姿态 · 静态':fontsize=30:fontcolor=0xebd2fc:x=553:y=24,
    drawtext=fontfile=$font:text='E    正面讲解 · 新版':fontsize=30:fontcolor=0x95ead9:x=1083:y=24
    " -frames:v 1 -q:v 1 "$out/compare.jpg"
"$ffmpeg_bin" -loglevel error -y -i "$e" -filter_complex \
    "[0:v]select='between(n,117,187)+between(n,751,823)',setpts=N/(30*TB),fps=15,scale=540:540:flags=lanczos,split[pre][pal];[pal]palettegen=stats_mode=diff[p];[pre][p]paletteuse=dither=bayer:bayer_scale=3" \
    -loop 0 "$out/E.gif"
"$ffmpeg_bin" -loglevel error -y -ss 16.5 -i "$out/E-Lesson.mp4" -frames:v 1 -q:v 1 "$out/lesson.jpg"

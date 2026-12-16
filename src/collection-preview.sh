#!/usr/bin/env bash
# From the project root: bash src/collection-preview.sh [characters/claude]
# Eye midpoint and crop width in 1080px video coordinates, e.g.
# NORMAL_X=540 NORMAL_Y=330 NORMAL_WIDTH=468 CHIBI_Y=622 bash src/collection-preview.sh
set -euo pipefail
out=${1:-characters/claude}
normal=$out/normal/preview/talk.mp4
chibi=$out/chibi/preview/talk.mp4
if [[ ${out%/} == characters/gpt ]]; then
    : "${NORMAL_Y:=392}" "${CHIBI_Y:=544}"
    [[ -f $normal ]] || normal=$out/normal/preview/E.mp4
    [[ -f $chibi ]] || chibi=$out/chibi/preview/A.mp4
fi
normal=${NORMAL_VIDEO:-$normal}
chibi=${CHIBI_VIDEO:-$chibi}
font=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
ffmpeg_bin=$(.venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
for file in "$normal" "$chibi" "$font"; do
    [[ -r "$file" ]] || { echo "Missing $file" >&2; exit 1; }
done
mkdir -p "$out"

# Leave most of the close-up below eye level to keep the chin in frame.
face_crop() {
    local x=$1 y=$2 width=$3
    [[ $x:$y:$width =~ ^[0-9]+:[0-9]+:[0-9]+$ ]] || return 1
    echo "crop=$width:trunc($width/3)*2:$x-ow/2:$y-oh*0.40,scale=720:480:flags=lanczos"
}
left=$(face_crop "${NORMAL_X:-540}" "${NORMAL_Y:-330}" "${NORMAL_WIDTH:-468}")
right=$(face_crop "${CHIBI_X:-540}" "${CHIBI_Y:-622}" "${CHIBI_WIDTH:-746}")
ink=0x161a28
"$ffmpeg_bin" -hide_banner -loglevel error -y \
    -ss 4.3 -i "$normal" -ss 4.3 -i "$chibi" -ss 26.8 -i "$normal" -ss 26.8 -i "$chibi" \
    -filter_complex "
    [0:v]scale=720:720:flags=lanczos[n];
    [1:v]scale=720:720:flags=lanczos[q];
    [2:v]${left}[nc];
    [3:v]${right}[qc];
    [n][q][nc][qc]xstack=inputs=4:layout=0_0|732_0|0_732|732_732:fill=$ink,
    pad=1488:1326:18:96:$ink,format=yuv444p,
    drawbox=x=18:y=47:w=240:h=2:color=0x906f62:t=fill,
    drawbox=x=498:y=47:w=240:h=2:color=0x906f62:t=fill,
    drawbox=x=750:y=47:w=240:h=2:color=0x647984:t=fill,
    drawbox=x=1230:y=47:w=240:h=2:color=0x647984:t=fill,
    drawtext=fontfile=$font:text='正常版':fontsize=46:fontcolor=0xffd4b1:x=378-text_w/2:y=48-text_h/2,
    drawtext=fontfile=$font:text='Q 版':fontsize=46:fontcolor=0xc4e9f2:x=1110-text_w/2:y=48-text_h/2
    " -frames:v 1 -q:v 1 "$out/compare.jpg"

# Synchronize before selecting the spoken example and closing wink.
"$ffmpeg_bin" -hide_banner -loglevel error -y -i "$normal" -i "$chibi" -filter_complex "
    [0:v][1:v]hstack=shortest=1,select='between(n,123,182)+between(n,759,818)',
    setpts=N/(30*TB),fps=15,scale=656:328:flags=lanczos,split[a][b];
    [a]palettegen=stats_mode=full[p];
    [b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle
    " -loop 0 "$out/compare.gif"

if [[ ${out%/} == characters/claude ]]; then
    # Show the closed seam, a spoken vowel and the wink at identical times.
    "$ffmpeg_bin" -hide_banner -loglevel error -y -i "$normal" -i "$chibi" -filter_complex "
        [0:v]select='eq(n,3)+eq(n,129)+eq(n,804)',crop=410:254:335:217,scale=600:372:flags=lanczos,
        tile=1x3:padding=10:color=$ink[a];
        [1:v]select='eq(n,3)+eq(n,129)+eq(n,804)',crop=820:508:130:380,scale=600:372:flags=lanczos,
        tile=1x3:padding=10:color=$ink[b];
        [a][b]xstack=inputs=2:layout=0_0|610_0:fill=$ink,
        pad=1238:1228:14:78:$ink,format=yuv444p,
        drawtext=fontfile=$font:text='正常版':fontsize=36:fontcolor=0xffd4b1:x=314-text_w/2:y=38-text_h/2,
        drawtext=fontfile=$font:text='Q 版':fontsize=36:fontcolor=0xc4e9f2:x=924-text_w/2:y=38-text_h/2
        " -frames:v 1 -q:v 1 "$out/expressions.jpg"

    for variant in normal chibi; do
        dir=$out/$variant/preview
        if [[ -f "$dir/lesson.mp4" ]]; then
            "$ffmpeg_bin" -loglevel error -y -ss 16.5 -i "$dir/lesson.mp4" \
                -frames:v 1 -q:v 1 "$dir/lesson.jpg"
        fi
    done
    if [[ -f "$out/normal/preview/wind.mp4" ]]; then
        "$ffmpeg_bin" -hide_banner -loglevel error -y -ss 2.86 -t 3.5 -i "$normal" \
            -ss 2.86 -t 3.5 -i "$out/normal/preview/wind.mp4" -filter_complex "
            [0:v][1:v]hstack=shortest=1,scale=744:372:flags=lanczos,fps=15,pad=744:418:0:46:$ink,
            drawtext=fontfile=$font:text='无风':fontsize=22:fontcolor=0xcbd3e6:x=186-text_w/2:y=22-text_h/2,
            drawtext=fontfile=$font:text='向右吹':fontsize=22:fontcolor=0xffdaae:x=558-text_w/2:y=22-text_h/2,
            split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle
            " -loop 0 "$out/normal/preview/wind.gif"
    fi
fi

#!/usr/bin/env bash
# Compose a video from recorded clips, one narration track and a title card, with FFmpeg only.
#
#   bash scripts/video/compose.sh <out.mp4> <voice.wav> "<title>" "<subtitle>" <clip.mp4>:<seconds> [<clip.mp4>:<seconds> ...]
#
# The title card is drawn in the site's type (web/fonts/public-sans.woff2) for 2.5 s; each clip is cut to its first
# <seconds>, unchanged otherwise (no speed-up, no edits to what the page shows). The narration starts at 0.5 s; the
# video is as long as the card plus the clips. Output: H.264 High, 1920x1080, 30 fps, yuv420p, AAC 48 kHz, faststart.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$1"; VOICE="$2"; TITLE="$3"; SUB="$4"; shift 4
FONT="$ROOT/web/fonts/public-sans.woff2"
CARD=2.5
inputs=(-f lavfi -t "$CARD" -i "color=c=0xf7f6f2:s=1920x1080:r=30")
filters="[0:v]drawtext=fontfile=$FONT:text='${TITLE//\'/\\\'}':fontcolor=0x1b1b1b:fontsize=96:x=(w-text_w)/2:y=(h/2)-90,"
filters+="drawtext=fontfile=$FONT:text='${SUB//\'/\\\'}':fontcolor=0x4a4a4a:fontsize=44:x=(w-text_w)/2:y=(h/2)+40,format=yuv420p,setsar=1[v0];"
total=$CARD; n=1; chain="[v0]"
for spec in "$@"; do
  clip="${spec%:*}"; secs="${spec##*:}"
  inputs+=(-i "$clip")
  filters+="[$n:v]trim=duration=$secs,setpts=PTS-STARTPTS,fps=30,scale=1920:1080,format=yuv420p,setsar=1[v$n];"
  chain+="[v$n]"; total=$(python3 -c "print($total + $secs)"); n=$((n + 1))
done
inputs+=(-i "$VOICE")
filters+="${chain}concat=n=$n:v=1:a=0[v];"
filters+="[$n:a]adelay=500|500,apad,atrim=duration=$total,aresample=48000[a]"
mkdir -p "$(dirname "$OUT")"
ffmpeg -v error -y "${inputs[@]}" -filter_complex "$filters" -map "[v]" -map "[a]" \
  -c:v libx264 -profile:v high -preset medium -crf 18 -r 30 -pix_fmt yuv420p -c:a aac -b:a 160k -ar 48000 \
  -movflags +faststart -t "$total" "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,sample_rate -of compact=p=0 "$OUT"

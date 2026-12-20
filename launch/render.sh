#!/bin/bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python launch/score.py "$work/score.wav"
node launch/trailer.cjs | ffmpeg -nostdin -v error -f rawvideo -pixel_format rgba -video_size 1080x1350 -framerate 24 -i pipe:0 -i "$work/score.wav" -c:v libx264 -threads 5 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest -n "$1"

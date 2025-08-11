#!/usr/bin/env bash
# Normalize audio to -16 LUFS and convert to AAC (.m4a)
INPUT="$1"
OUTPUT="$2"

if [[ -z "$INPUT" || -z "$OUTPUT" ]]; then
  echo "Usage: $0 <input wav> <output m4a>"
  exit 1
fi

ffmpeg -i "$INPUT" -filter:a loudnorm=I=-16:TP=-2:LRA=11 -c:a aac -b:a 128k -ar 44100 "$OUTPUT"

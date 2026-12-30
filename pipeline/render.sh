#!/usr/bin/env bash
# Render a draft: pipeline/render.sh <drafts/ID/content.json> <out.mp4>
# Uses PYTHON (default python) with edge-tts, numpy, imageio-ffmpeg installed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python}"
cp "$1" "$ROOT/video/src/content.json"
"$PY" "$ROOT/pipeline/company_photos.py" fetch "$ROOT/video/src/content.json" || true  # no photos: market photos
COMP=Daily SIZE=2160:3840; grep -q '"format": "long"' "$1" && COMP=Long SIZE=3840:2160  # 16:9 long video
"$PY" "$ROOT/pipeline/make_audio.py"
RAW="$ROOT/video/out/raw.mp4"
(cd "$ROOT/video" && npx remotion render $COMP "$RAW" --codec=h264 --crf=16 --x264-preset=veryfast --concurrency=$(nproc) --log=error)  # all cores; raw is re-encoded below, so encode it fast
FF="$("$PY" -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')"
# enlarge to 4K (drawing in 4K takes 10x longer); same colour handling as the approved videos: bt709, tv range
"$FF" -y -loglevel error -i "$RAW" -vf "scale=$SIZE:flags=lanczos:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a copy -movflags +faststart "$2"
# YouTube cover next to the video: <name>.jpg. The video still goes out if this fails.
COVER=ShortCover; [ "$COMP" = Long ] && COVER=Cover
JPG="$(cd "$(dirname "$2")" && pwd)/$(basename "${2%.mp4}").jpg"
(cd "$ROOT/video" && npx remotion still $COVER "$JPG" --image-format=jpeg --jpeg-quality=90 --log=error) || echo "no cover for $2" >&2
echo "rendered $2"

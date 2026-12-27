#!/usr/bin/env sh
# Installs everything the video commands need.
set -e
cd "$(dirname "$0")"
if ! command -v ffmpeg >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO=sudo
    $SUDO apt-get update && $SUDO apt-get install -y ffmpeg fonts-dejavu-core
  elif command -v brew >/dev/null 2>&1; then
    brew install ffmpeg
  else
    echo "Please install FFmpeg first: https://ffmpeg.org/download.html"; exit 1
  fi
fi
python3 -m pip install -r requirements.txt 2>/dev/null ||
  python3 -m pip install --break-system-packages -r requirements.txt

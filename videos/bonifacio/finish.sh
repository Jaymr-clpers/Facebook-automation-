#!/bin/bash
# finish.sh "Title": linear gain to -14 LUFS + -1 dBFS limiter, encode H.264 CRF17 + AAC, QA.
set -e
TITLE="$1"; mkdir -p out
I=$(ffmpeg -hide_banner -nostats -i mix.wav -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}')
G=$(python3 -c "print(round(-14-($I),2))")
echo "integrated $I LUFS -> gain $G dB"
ffmpeg -v error -y -i mix.wav -af "volume=${G}dB,alimiter=limit=0.891:attack=5:release=50:level=false" -ar 48000 out/master.wav
N=$(ls frames | wc -l)
ffmpeg -v error -y -framerate 30 -i frames/f%04d.jpg -i out/master.wav -map 0:v -map 1:a -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -metadata title="$TITLE" -shortest out/final.mp4
echo "--- QA"
ffprobe -v error -show_entries format=duration -show_entries stream=codec_name,width,height,r_frame_rate -of compact out/final.mp4
ffmpeg -hide_banner -nostats -i out/final.mp4 -vf "freezedetect=n=0.001:d=0.4,blackdetect=d=0.1:pix_th=0.05" -af ebur128 -f null - 2>&1 | grep -E "freeze_|black_start|^\s+(I|LRA|Peak):" || true
ffmpeg -v error -y -i out/final.mp4 -vf "fps=1/2.75,scale=216:384,tile=8x3" -frames:v 1 out/qa_sheet.jpg
echo done

"""mkaudio.py song44.wav out.wav total_frames
Conform the song to the 30 fps frame grid: play it 2.0% faster so one hi-hat (8th note) = exactly 7 frames.
Measured in the original: hi-hats every 237.999 ms, the first drop hat at 30.5759 s. Layout in the edit:
first drop hat at frame 449 (+5 ms so the cut leads the hit by a hair); trumpet hits 28 frames apart from frame 1."""
import sys, subprocess, json
P, HAT0 = 0.237999, 30.5759
R = P / (7 / 30)                       # speed factor 1.019996
DROP_FRAME, LEAD = 449, 0.005
s0 = HAT0 - (DROP_FRAME / 30 + LEAD) * R
src, out, nfr = sys.argv[1], sys.argv[2], int(sys.argv[3])
dur = nfr / 30
tail = 1.0
af = f"asetrate={44100 * R:.4f},aresample=48000:resampler=soxr:precision=28,afade=t=in:d=0.02,afade=t=out:st={dur - tail:.4f}:d={tail}"
r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.6f}", "-t", f"{dur * R + 0.05:.6f}", "-i", src, "-af", af, "-t", f"{dur:.5f}", "-c:a", "pcm_s24le", out], capture_output=True, text=True)
if r.returncode:
    af = af.replace(":resampler=soxr:precision=28", "")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.6f}", "-t", f"{dur * R + 0.05:.6f}", "-i", src, "-af", af, "-t", f"{dur:.5f}", "-c:a", "pcm_s24le", out], check=True)
    print("soxr unavailable, used swr")
print(json.dumps({"speed": R, "song_start": s0, "bpm": 60 / (2 * 7 / 30), "pitch_cents": 1200 * __import__("math").log2(R)}))

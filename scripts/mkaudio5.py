"""mkaudio5.py song44.wav out.wav -> the song at its ORIGINAL speed and pitch, cut to the edit (starts at edl5lib.SONG_START)."""
import sys, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl5lib import SONG_START, TOTAL
src, out = sys.argv[1], sys.argv[2]
dur, tail = TOTAL / 30, 1.0
af = f"aresample=48000,afade=t=in:d=0.02,afade=t=out:st={dur - tail:.4f}:d={tail}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{SONG_START:.6f}", "-t", f"{dur + 0.05:.6f}", "-i", src, "-af", af, "-t", f"{dur:.5f}", "-c:a", "pcm_s24le", out], check=True)
print("song start", SONG_START, "duration", dur)

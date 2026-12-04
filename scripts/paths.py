"""Where things live, so the same code runs on any computer.

The repo is meant to sit INSIDE the JRCATS folder (JRCATS/cats), next to the footage:
    JRCATS/
      footage/nikon/CON_xxxx.MOV      Nikon Z6 clips
      footage/dji/DJI_..._NNNN_D_CON.MP4
      music/                          the song (not in the repo)
      mattes/                         hand-made mattes (optional, v6 only)
      cats/                           this repo
If your folders are somewhere else, set environment variables instead:
    JRCATS_DIR       the JRCATS folder (footage/, music/, mattes/ inside it)
    JRCATS_FOOTAGE   the footage folder, if it is not JRCATS_DIR/footage
    JRCATS_DCIM      the camera card's DCIM folder (only the very first thumbnail scripts use it)
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JRCATS = os.environ.get("JRCATS_DIR") or os.path.dirname(REPO)
FOOTAGE = os.environ.get("JRCATS_FOOTAGE") or os.path.join(JRCATS, "footage")
MUSIC = os.path.join(JRCATS, "music")
MATTES = os.path.join(JRCATS, "mattes")
DCIM = os.environ.get("JRCATS_DCIM") or r"G:\DCIM"
SONG_MP3 = os.path.join(MUSIC, "Molly Santana - 2 Rich (Official Music Video).mp3")


def resolve(p):
    """A path from an edit list: relative paths are relative to the repo; an old absolute path from the first computer
    (the session scratch folder, or the JRCATS folder) is mapped to the same place here."""
    if not p:
        return p
    q = p.replace("\\", "/")
    if not os.path.isabs(p):
        return os.path.join(REPO, p)
    if os.path.exists(p):
        return p
    for marker, base in (("/scratchpad/", REPO), ("/JRCATS/", JRCATS)):
        if marker in q:
            return os.path.join(base, q.split(marker, 1)[1])
    return p

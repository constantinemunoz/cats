# JRCATS hype edit — code

Everything that builds the Junior Cats hype edit (vertical 1080x1920, 30 fps, 31.5 s, cut to "2 Rich"): footage analysis,
edit lists, the renderers with the colour grade and speed ramps, the sound design, and the After Effects (Saber) shot.

**Not in this repo** (it is public): the footage, the song, any rendered video or frame of the players. Those stay in your
JRCATS folder.

## Setup on another computer

1. Put the repo inside the JRCATS folder, next to the footage:
   ```
   JRCATS/
     footage/nikon/CON_7070.MOV ...                 (Nikon Z6 clips, exact original names)
     footage/dji/DJI_..._0139_D_CON.MP4 ...         (DJI clips, including DJI_20261203132300_0143_D_CON.MP4)
     music/                                         (the song, see "Audio" below)
     cats/                                          <- this repo
   ```
   ```powershell
   cd JRCATS
   git clone https://github.com/constantinemunoz/cats.git
   ```
   If the folders live elsewhere, set `JRCATS_DIR` (the folder holding `footage/`, `music/`) or `JRCATS_FOOTAGE`
   (see `scripts/paths.py`).
2. Python 3.14 (64-bit) and ffmpeg/ffprobe on the PATH (built with ffmpeg 8.1). Then:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run every script from the repo folder with `python -I scripts/<name>.py ...` (the scripts find each other and the
   data folders on their own).
4. Optional: After Effects 2027 for the Saber shot; FabFilter / Valhalla / iZotope VST3s for the sound (pedalboard
   loads them from `C:\Program Files\Common Files\VST3`).

## Where things are

| folder | what |
| --- | --- |
| `scripts/` | all code. `paths.py` = where footage / music / mattes are |
| `edit/edl_v*.json` | the edit lists of every version (v7 is the one in progress); `pans*.json`, `hats*.json` measurements |
| `edit/audio6/custom`, `edit/audio6r/oneshots` | the sound-effect one-shots (CC0 recordings, processed); credits in `edit/SFX_CREDITS.txt` |
| `ov/` | Openverse searches and the downloaded CC0 recordings the one-shots are cut from |
| `metrics/` | per-clip sharpness / motion measurements (used to pick shots) |
| `analysis/` | the footage review notes per clip |
| `ae/` | After Effects script for the Saber shot (`saber_shot.jsx` + `saber_shot.cfg.json`) |
| `archive/` | an older version of a script that differed from the current one |
| `docs/NOTES.md` | the standing rules for the edit and the lessons about effects |

## Rebuilding the edit (v7, current)

```powershell
# 1. edit list (intro: 7 double-length shots with speed ramps + the untouched huddle; hype: v6 cut with full-frame effects)
python -I scripts/make_edl_v7.py edit/edl_v7.json edit/audio6r/mix.wav

# 2. audio: the clean song cut to the edit, plus the sound effects placed from the edit list
python -I scripts/mkaudio5.py <clean song wav> edit/music_cut.wav
python -I scripts/sfx6.py edit/edl_v7.json edit/music_cut.wav edit/audio6r edit/audio6/custom

# 3. picture (preview = fast encode; add two frame numbers to render only a range)
python -I scripts/render7.py edit/edl_v7.json out_v7_preview.mp4 preview
python -I scripts/render7.py edit/edl_v7.json JRCATS_hype_edit.mp4
python -I scripts/render7.py still edit/edl_v7.json check/f 458 636 901     # full-size PNG frames to inspect
```
The clean song used for v6 was `jrcats.wav` (the "2 Rich" excerpt, clean version); put it in `JRCATS/music/`.
`edit/audio6r/mix.wav` is not in the repo (it contains the song): step 2 rebuilds it. Note: `sfx6.py` still maps the
**v6** effect types to sounds; mapping the v7 effects (flash, dim, bw, strobe, ramps) is still to do.

Older versions: `make_edl_v6.py build edit/edl_v6.json` + `render6.py`, `make_edl_v5.py` + `render5.py`, and so on.
v6 used hand-made mattes from `JRCATS/mattes/done` when present (`render6.py mattes edit/edl_v6.json` exports what to mask).

### The Saber shot (After Effects)

Frames 601-629 of v7 (#86 in slow motion over the first bass gap) are built in After Effects:
```powershell
python -I scripts/render7.py export edit/edl_v7.json 601 ae/saber_src 0     # graded frames of the shot
python -I scripts/saber_path.py ae/saber_src ae/saber_prep                  # his outline per frame -> path.json + check.jpg
& "C:\Program Files\Adobe\Adobe After Effects 2027\Support Files\AfterFX.com" -noui -r "$PWD\ae\saber_shot.jsx"
```
It renders `ae/saber_out/saber_####.tif` and saves `ae/JRCATS_saber_shot.aep`; `ae/saber_shot.log` says whether the
real Saber plug-in was used. Saber (Video Copilot) is only installed for After Effects 2026 on the first computer; copy
the `VideoCopilot` plug-in folder into AE 2027's `Support Files\Plug-ins` (needs administrator) and re-run, otherwise
the script builds a stand-in from native strokes and glows with the same path and timing. To use the rendered clip in
the edit, give that shot `"clip": "ae/saber_out"` in the edit list (render7 then plays the clip instead of the footage).

## Status (where the work stopped)

- v6 is the delivered version (`JRCATS/JRCATS_hype_edit.mp4`). Its picture effects were rejected; v7 replaces them.
- v7: edit list done; renderer done and tested on single frames; a full preview had not finished; the Saber shot
  rendered once with the stand-in outline (glow still being tuned) and is not yet placed in the edit; sound for v7 not
  rebuilt yet.

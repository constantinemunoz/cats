# JRCATS hype edit — code

Everything that builds the Junior Cats hype edit (vertical 1080x1920, 30 fps, 31.5 s, cut to "2 Rich"): footage analysis,
edit lists, the conform renderer (retime, reframe, per-shot colour, whip pans), the After Effects finishing project
(Saber hero shot, Saber title, flashes, look), the Premiere Pro scripts (Object Mask matte, master timeline, export) and
the sound design.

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
4. For v8: After Effects 2027 with Video Copilot Saber 1.0.40 (`Support Files\Plug-ins\VideoCopilot\Saber.aex`),
   Premiere Pro 2027 and Media Encoder 2027 (export presets), the fonts Bebas Neue and Bahnschrift.
   FabFilter / Valhalla / iZotope VST3s for the sound (pedalboard loads them from `C:\Program Files\Common Files\VST3`).

## Where things are

| folder | what |
| --- | --- |
| `scripts/` | all code. `paths.py` = where footage / music / mattes are |
| `edit/edl_v*.json` | the edit lists of every version (v8 is the current one); `v8_events.json` = every flash, dim, ramp, whip by frame; `pans*.json`, `hats*.json` measurements |
| `edit/audio8/` | v8 sound: one-shots (`custom/` cut from the recordings, `oneshots/` processed), every placed sound (`events.json`), plug-in chain (`chain.json`), measurements (`report.json`) |
| `edit/audio6/custom`, `edit/audio6r/oneshots` | the v6 sound-effect one-shots (CC0 recordings, processed); credits for all versions in `edit/SFX_CREDITS.txt` |
| `ov/` | Openverse searches and the downloaded CC0 recordings the one-shots are cut from |
| `metrics/` | per-clip sharpness / motion measurements (used to pick shots) |
| `analysis/` | the footage review notes per clip |
| `ae/` | After Effects: `finish.jsx` + `finish.cfg.json` build and render the whole v8 finishing project; `probe*.jsx`, `saber_var.jsx` = parameter probes and the Saber preset comparison; `saber_shot.*` = the older stand-alone shot |
| `ppro/` | Premiere Pro scripts (`mask_setup.jsx`, `mask_export.jsx`, `assemble.jsx`) and their settings `ppro.cfg.txt` |
| `archive/` | an older version of a script that differed from the current one |
| `docs/NOTES.md` | the standing rules for the edit and the lessons about effects |

## Rebuilding the edit (v8, current)

Three programs, each doing what it is good at: Python conforms the cut, After Effects finishes the picture, Premiere Pro
masks the hero player, assembles picture and sound and exports. The working folder of the first computer is
`JRCATS/edit_project/v8/` (same scripts, with the media beside them).

```powershell
# 1. edit list + events (v8 = the v7 cut with every light effect moved out of Python into After Effects)
python -I scripts/make_edl_v7.py edit/edl_v7.json edit/audio6r/mix.wav
python -I scripts/make_edl_v8.py edit/edl_v7.json edit/edl_v8.json edit/v8_events.json

# 2. conform: the whole cut as picture-only ProRes 422 HQ (retime, speed ramps, reframe, per-shot colour, whips, strobes)
python -I scripts/render7.py conform edit/edl_v8.json edit/v8/conform.mov

# 3. hero-player matte with Premiere Pro's Object Mask (frames 601-628, the Saber shot)
ffmpeg -ss 20.02 -i edit/v8/conform.mov -frames:v 28 -c:v prores_ks -profile:v 3 ../edit_project/v8/premiere/hero_plate.mov
#    close Premiere, then (full path to the script):
Start-Process "C:\Program Files\Adobe\Adobe Premiere Pro 2027\Adobe Premiere Pro.exe" -ArgumentList '/C','es.processFile','"<repo>\ppro\mask_setup.jsx"'
#    in Premiere: select the clip, Object Mask tool, click the player, track forward, "Assign to Opacity", save, close
Start-Process "C:\Program Files\Adobe\Adobe Premiere Pro 2027\Adobe Premiere Pro.exe" -ArgumentList '/C','es.processFile','"<repo>\ppro\mask_export.jsx"'
python -I scripts/matte_path.py ../edit_project/v8/premiere/hero_matte_4444.mov ../edit_project/v8/premiere/hero_plate.mov ae/matte_prep

# 4. After Effects: builds SABER_HERO, TITLE and MASTER and renders the picture (ProRes 422, about 4 minutes)
& "C:\Program Files\Adobe\Adobe After Effects 2027\Support Files\AfterFX.com" -noui -r "$PWD\ae\finish.jsx"

# 5. sound: one-shots cut from the CC0 recordings, then music stem + sound-effects stem + mastered mix placed from the events
python -I scripts/ov_prep8.py ov/dl edit/audio8/custom
python -I scripts/sfx8.py edit/edl_v8.json edit/v8_events.json <clean song wav> edit/audio8 edit/audio8/custom
python -I scripts/sfx8_report.py edit/audio8 <clean song wav> <an older mix to compare loudness with> ov/credits_all.json ov/credits_all.json -v

# 6. Premiere Pro: picture on V1, mastered mix on A1, music and SFX stems muted on A2/A3, H.264 export
python -I scripts/make_h264_preset.py ../edit_project/v8/premiere/JRCATS_h264_master.epr
Start-Process "C:\Program Files\Adobe\Adobe Premiere Pro 2027\Adobe Premiere Pro.exe" -ArgumentList '/C','es.processFile','"<repo>\ppro\assemble.jsx"'
```
Notes:
- `ae/finish.cfg.json` holds every look decision (flash strength, Saber presets and colours, title, grade); `"mode"` is
  `final` (render), `stills` (single frames to inspect), `range`, or `project` (save the .aep only). `ae/finish.log` ends
  with `OK` when it worked.
- Premiere only runs a script given on a **fresh** launch, started from PowerShell (Git Bash rewrites `/C`). Each script
  writes `<name>_out.txt` beside itself; `export: No Error` means the export went through.
- The Saber path comes from the Premiere matte (`matte_path.py`), never from home-made silhouette code.
- Premiere's H.264 has no colour tags and its AAC starts 1024 samples (21 ms) late. Both are fixed without
  re-encoding (the second input is the same file, shifted, and supplies the audio):
  `ffmpeg -i in.mp4 -itsoffset -0.0213333333 -i in.mp4 -map 0:v:0 -map 1:a:0 -c copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -movflags +faststart out.mp4`
- Fine-check frames: `python -I scripts/fsheet.py sheet.jpg 12 250 frames/f_0458.jpg ...` (labelled contact sheet).

Older versions: v7 `render7.py edit/edl_v7.json out.mp4` (effects in Python), `make_edl_v6.py build edit/edl_v6.json` +
`render6.py`, `make_edl_v5.py` + `render5.py`, and so on. The clean song is `jrcats.wav` (put it in `JRCATS/music/`);
nothing that contains the song is in the repo.

## Status

- v8 is the delivered version (`JRCATS/JRCATS_hype_edit.mp4`): conform in Python, finishing in After Effects 2027 (Saber
  1.0.40), hero matte, timeline and export in Premiere Pro 2027.
- v6 and v7 are kept for reference only; the v6 picture effects were rejected (see `docs/NOTES.md`).

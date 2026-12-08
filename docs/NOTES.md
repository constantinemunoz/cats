# Notes for the edit

## Standing rules

Junior Cats (red jerseys) hype edit, 31.5 s, 1080x1920 30 fps, cut to "Molly Santana - 2 Rich". Deliverable is always `JRCATS_hype_edit.mp4` in the project root; each version is archived under `edit_project\vN\`.

Rules the user gave over messages 1-7 (2026-12-03), still in force:
- Song at original speed. Drop cuts on the hi-hats. Intro in slow motion, one cut per trumpet hit; the huddle closes the intro over two trumpet hits.
- Whip pans only side to side. Big, non-corny transition into the drop. The one goal goes in the drop.
- No stabilization. Avoid clip DJI_0140. Zoom at most 2x (DJI 1.6x), slow motion at most 50 %.
- Every shot colour-graded individually; must look professional.
- DJI_..._0143 shows different players: never show faces from it.
- Hype part: heavy but non-cheap effects (3D parallax, speed ramps, impact frames, roto fade on the rink whites). The clone trail stays.

**Why:** each came from a round of feedback on a rendered version; breaking one means redoing a version.
**How to apply:** check any new cut against this list before rendering. v6 is self-contained in `edit_project\v6\` (`python -I render6.py edl_v6.json out.mp4`; audio rebuilt with `sfx6.py`, see `audio\CREDITS.txt`). Hand-made mattes go in `mattes\done` (names in `mattes\README.txt`); the renderer falls back to automatic mattes for anything missing. See  and .

## Effects: what failed in v6 and the rules since

On 2026-12-03 the user called the v6 picture effects "horrible", told me to remove all of them from the hype part, and gave a reference: youtube.com/watch?v=tWU8CXFLOgk (cinematic NBA edit; "not the crops at the end"). They praised one thing: the huddle shot with a speed ramp ("perfect; it looks professional"). They also want After Effects actually used (a Saber clip).

What was bad in v6 (my analysis, from the frames at full size):
- Impact frames: posterised black/white/red frames with radial speed lines. Reads as a cartoon filter, destroys faces and the grade.
- 3D parallax freeze, clone trail, roto fade: all built on automatic cut-out mattes. Ragged edges, ghosts of other players, washed inpainted ice. Looks fake.
- Action was frozen or jerked (freezes, 2-frame lurches) instead of flowing.
- A different gimmick on almost every bar: no visual language, the effects were the subject instead of the players.
- I chose effects for being "crazy" and judged them on small contact sheets, never against a real professional edit.

What the reference does instead: everything is full-frame and photographic. Long takes in the intro, speed ramps on real motion, one-frame exposure flashes that settle over a few frames, fades down to dark before a hit, one blackout with a tracked highlight on the ball, short strobe intercuts between two shots, black-and-white passages, one strong consistent grade. Hard cuts. No cut-outs anywhere.

**Why:** the user's bar is "looks professional"; anything that reads as a filter or a rough cut-out fails it.
**How to apply:**
- Find or ask for a reference before designing effects, and build from its vocabulary.
- Default to full-frame effects (ramps, flashes, dips, glow, B&W, intercuts). Use a cut-out effect only with a clean hand-made matte, never an automatic one.
- Never freeze the action; ramp it. Two or three motifs, repeated on the music's structure, beat a new trick per shot.
- Before rendering, look at every effect frame at full resolution and ask whether it could sit in the reference edit.
- When the user says a tool may be used (After Effects, Premiere), use it for what it is good at rather than rebuilding everything myself.
Related: .

## Sound effects

For sound design the user wants sourced, professional sound effects, "especially camera shutters", not sounds I synthesise. On 2026-12-03 they first asked for effects "using skills you have installed", then named the skills "Openverse, Real SFX, and earshot" and offered "any of my VSTs" for processing.

**Why:** my first pass was fully synthesised; they redirected to real sources straight away.
**How to apply:** start from recordings. Facts from that session (verify before relying on them):
- No skill or plugin named Openverse or Real SFX was installed in the Claude Code session; "earshot" exists only as a plugin that plays notification sounds for Claude Code events. Say so plainly rather than pretending to use them.
- Openverse's public search works anonymously: `https://api.openverse.org/v1/audio/?q=...&license=cc0,pdm` returns CC0 Freesound items with an mp3 preview `url`. Keep a credits list.
- Installed VSTs include FabFilter, Valhalla DSP, iZotope, Soundtoys, MeldaProduction, Antares, but there was no headless host (Python `pedalboard` not installed; Ableton/FL/Audition are GUI apps). Installing a host needs the user's go-ahead.
- I cannot listen: set levels by measurement, say so, and give the user an effects-only stem to rebalance.

## Changes after these notes (latest instructions)

- Intro: each shot now spans two trumpet hits (seven shots + the huddle), every shot with a speed ramp shaped like the
  huddle's. The huddle shot (DJI_0139 from 37.05 s, its ramp) is NOT to be replaced.
- Hype: all v6 effects removed (impact frames, parallax freezes, clone trail, roto fades, shakes). The clone trail is no
  longer kept. New effects follow the reference video (not its crops at the end): full-frame only.
- A shot made in After Effects with Saber.

## v8 (2026-12-07): rebuilt with the Adobe apps

Instructions of that day: Saber installed in After Effects 2027; "You must use my native Premiere Pro and After
Effects"; everything may be reset "except for my hard in place guidelines of the pacing and the music"; the bar is
"a professional quality sports hype video, Marvel if you will"; and "For the Saber, use Premiere Pro automatic masking".

What v8 is:
- Same cut, pacing and music as v7 (intro shots double length with ramps, the huddle untouched, drop on the hi-hats).
- Python only conforms. All light effects are native After Effects: exposure flashes with a white wash and bloom,
  dims before the hits, a black-and-white breath over the second bass gap, motion-blurred impact punch-ins, one grade
  (teal shadows, warm highlights), grain.
- The Saber shot (frames 601-628): the rink falls to night, an electric line traces the hero player, and when the bass
  returns it ignites into fire. The player's matte and outline come from Premiere Pro's Object Mask (tracked), so the
  fire sits behind him and wraps him with light.
- The title "CORAL SPRINGS / JR CATS": Saber writes the letters in fire over the last shot, crisp letters on top.
- Premiere Pro assembles picture, music and the SFX stem on separate tracks and exports the master.
- Any mask or outline of a player comes from Premiere's Object Mask, never from home-made silhouette code.

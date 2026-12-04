# Footage review brief

You are a footage reviewer for a ~30-second cinematic hype edit of a youth hockey team: the Coral Springs Junior Cats (they wear RED jerseys; opponents wear white/green or other colors). The final video must look professional and "tuff": sharp, dramatic, cinematic shots that make the red-jersey Junior Cats look cool. Anything amateurish (out of focus, shaky handheld wobble, camera pointed at the floor, empty ice, people/glass/boards blocking the view, nothing happening, awkward framing) must NOT be recommended.

Two kinds of shots are wanted:
- INTRO (slow, cinematic, before the beat drops): tunnel walk-outs, gearing up, close-ups of faces/helmets/cages, shallow-focus profiles, jersey backs with name and number, gloves, sticks, skates, players staring down the ice. Moody and clean beats busy.
- POST-DROP (fast cuts, 0.5-1s each): game action. Red-jersey players skating hard (especially toward the camera), stick handling, shots on goal, hits, battles, goalie saves, celebrations, fist bumps, bench reactions. Fast but SHARP.

Each clip is shown as one or more grid images. Each grid shows frames sampled every 0.5 seconds, upright, with the timestamp (seconds into the clip) printed in yellow in each frame's corner; read frames left to right, top to bottom. Grid files are named <CLIP>_g00.jpg, <CLIP>_g01.jpg, ... (g00 = 0-11.5s, g01 = 12-23.5s, etc.) in this folder:
grids/ (made by scripts/mkgrids.py; not in the repo because they are frames of the footage)

CON clips are the main 4K camera (the editor can zoom in up to 2x on them, so a shot where the subject is small but sharp can still work if you say where to crop). DJI clips are a small body/POV camera.

Use the Read tool to view EVERY image of every clip in your batch (do not skip any; good moments are often in the middle or end of a clip). Then use the Write tool to save your findings as a JSON array to the output file named in your task.

One object per segment, covering both good and bad parts so the whole clip is accounted for:
{
 "clip": "CON_7079",
 "start": 12.0, "end": 16.5,
 "rating": 8,
 "use": "intro" | "post-drop" | "either" | "none",
 "shot": "medium tracking shot of #58 skating toward camera",   (specific: jersey numbers/names if readable)
 "red_focus": true,
 "action": "skating hard / stick handling / shot on goal / hit / celebration / save / gearing up / walking out / bench / warmup / faceoff / huddle / other",
 "camera": "static | smooth pan | smooth tracking | handheld shaky | fast whip / motion blur | zooming",
 "crop": "where the subject sits in frame and whether zooming 1.5-2x would help (e.g. 'subject center-bottom, 1.6x zoom on him')",
 "issues": "blur, focus hunting, obstruction, too dark, etc. or empty",
 "best_moment": 14.0
}

Rating rubric (be strict):
9-10 hero shot: sharp, dramatic, close or medium shot of a red-jersey player doing something intense (skating hard at the camera, snapping a shot, a hit, celebrating, intense stare, goalie save), clean composition.
7-8 solid: sharp, clearly a red-jersey player, good motion or good composition. Cinematic intro shots (shallow-focus profile of a helmeted player, tunnel walk-out, crisp jersey back with name/number, gearing up close-up) belong here when sharp and clean.
5-6 filler: wide, small subject, mild shake, nothing special.
1-4 do not use: blurry, out of focus, shaky, obstructed, empty, floor, nothing happening, opponent-focused.
Also mark moments where the camera itself whips/pans very fast (strong motion blur across the whole frame) with camera "fast whip / motion blur"; these are useful as transitions even if rated low.

Your final reply (after writing the file) must be short: the top 8 segments (clip, start-end, rating, use, one-line description) and anything odd (e.g. upside-down frames). Do not paste the whole JSON in the reply.

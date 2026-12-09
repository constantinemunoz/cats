// @name    glitch__3
// @what    data chirp: six 1/64-note square blips stepping down C#7 G#6 C#6 G#5 C#5 G#4, crushed (179 ms = 5.4 frames)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.238571
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: note("[c#7 g#6 c#6 g#5 c#5 g#4]@6 ~@58").s("square")
  .lpf(10000).attack(0).decay(0.022).sustain(0).crush(5).gain(0.7).pan("[0.3 0.7 0.4 0.6 0.3 0.7]@6 ~@58")


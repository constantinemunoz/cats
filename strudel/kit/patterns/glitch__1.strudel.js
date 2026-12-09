// @name    glitch__1
// @what    stutter burst: three 1/32-note square blips on C#6, bit-crushed (179 ms = 5.4 frames)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.258571
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: s("square*32").mask("1@3 0@29")
  .note("c#6").lpf(9000).attack(0).decay(0.04).sustain(0).crush(4).gain(0.7).pan("[0.35 0.65]*16")


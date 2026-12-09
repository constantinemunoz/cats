// @name    glitch__2
// @what    stutter burst: four 1/64-note noise ticks, crushed and down-sampled (119 ms = 3.6 frames)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.179048
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: s("white*64").mask("1@4 0@60")
  .hpf(1200).attack(0).decay(0.018).sustain(0).crush(3).coarse(6).gain(1).pan("[0.25 0.75]*32")


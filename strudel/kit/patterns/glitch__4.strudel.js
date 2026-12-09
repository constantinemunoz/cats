// @name    glitch__4
// @what    broken stutter: 1/64 grid with gaps (x.xx.x), crushed noise ticks with a digital tone under them (179 ms = 5.4 frames)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.238571
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // crushed noise ticks on an uneven 1/64 pattern
  s("white*64").mask("[1 0 1 1 0 1]@6 0@58").hpf(900).attack(0).decay(0.02).sustain(0).crush(3).gain(1).pan("[0.3 0.7]*32"),
  // digital tone: square on G#5 held under the ticks, heavily down-sampled
  note("g#5").s("square").clip(0.09).attack(0).sustain(1).release(0.004).coarse(14).lpf(7000).gain(0.25)
)


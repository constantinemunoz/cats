// @name    glitch__5
// @what    data burst: five 1/64-note FM chirps sweeping up three octaves each, crushed (149 ms = 4.5 frames)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.20881
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: note("c#4*64").mask("1@5 0@59").s("sine")
  .penv(36).pattack(0.024).fm(6).fmh(1.5)
  .hpf(400).attack(0).decay(0.024).sustain(0).crush(6).gain(1.2).pan("[0.7 0.3]*32")


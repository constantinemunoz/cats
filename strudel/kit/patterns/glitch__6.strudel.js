// @name    glitch__6
// @what    tear: one 1/32-note burst (60 ms = 1.8 frames, 2 frames with its fade) - saw falling two octaves plus crushed noise, hard down-sampled
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.209524
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // saw falling 24 semitones in 55 ms, down-sampled and crushed
  note("c#4").s("sawtooth").clip(0.03125).penv(-24).pattack(0.055).attack(0).sustain(1).release(0.006).coarse(10).crush(4).lpf(9000).gain(0.6),
  // crushed noise for the same 1/32 note
  s("white").clip(0.03125).hpf(1500).attack(0).sustain(1).release(0.006).crush(3).coarse(5).gain(0.5)
)


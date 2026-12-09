// @name    airbed__2
// @what    soft air bed 2 (1 s), tonal: sines on C#5 + G#5 under breathy noise, swelling to 0.7 s
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.6
// @cycles  1
// @sync    0.7   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // tone: sines on C#5 + G#5 with a slow vibrato, swelling
  note("[c#5,g#5]").s("sine").vib(5).vibmod(0.15).attack(0.7).decay(0.3).sustain(0).gain(0.5),
  // breath: pink noise through a band-pass around 2 kHz, swelling
  s("pink").hpf(300).bpf(2000).bpq(0.8).attack(0.7).decay(0.3).sustain(0).gain(1.6),
  // air: white noise above 5 kHz, entering at 0.15 s and swelling with it
  s("white").hpf(5000).lpf(12000).attack(0.55).decay(0.3).sustain(0).gain(0.3).late(0.07875)
).room(0.6).roomsize(2).roomlp(8000).roomdim(2500)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

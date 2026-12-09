// @name    whoosh_short__2
// @what    short whoosh, darker 'fwip': resonant low-pass opens and closes
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.89
// @cycles  1
// @sync    0.13   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a resonant low-pass opening 323 Hz -> 6.8 kHz and closing again (left of centre, tuned lower)
  s("white").hpf(320).lpf(323).lpq(5).lpenv(4.4).lpattack(0.122).lpdecay(0.118).lpsustain(0).attack(0.13).decay(0.11).sustain(0).gain(1.1).pan(0.25),
  // sweep: white noise through a resonant low-pass opening 448 Hz -> 9.5 kHz and closing again (right of centre, tuned higher)
  s("white").hpf(320).lpf(448).lpq(5).lpenv(4.4).lpattack(0.138).lpdecay(0.102).lpsustain(0).attack(0.13).decay(0.11).sustain(0).gain(1.1).pan(0.75),
  // pass-by accent: a short bright burst centred on the peak (130 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.044625)
).room(0.22).roomsize(0.35).roomlp(9000)

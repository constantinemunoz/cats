// @name    whoosh_short_rl__2
// @what    short whoosh, darker 'fwip': resonant low-pass opens and closes - travelling RIGHT to LEFT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.89
// @cycles  1
// @sync    0.13   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a resonant low-pass opening 380 Hz -> 8 kHz and closing again (right copy: fades out as the sound crosses over, 272 ms from side to side)
  s("white").hpf(320).lpf(380).lpq(5).lpenv(4.4).lpattack(0.13).lpdecay(0.11).lpsustain(0).attack(0.13).decay(0.11).sustain(0).gain(1.98).pan(0.92).tremolosync(3.5).tremoloshape("tri").tremolophase(0.511125).tremolodepth(1),
  // sweep: white noise through a resonant low-pass opening 380 Hz -> 8 kHz and closing again (left copy: fades in)
  s("white").hpf(320).lpf(380).lpq(5).lpenv(4.4).lpattack(0.13).lpdecay(0.11).lpsustain(0).attack(0.13).decay(0.11).sustain(0).gain(1.98).pan(0.08).tremolosync(3.5).tremoloshape("tri").tremolophase(0.011125).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (130 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.044625)
).room(0.22).roomsize(0.35).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

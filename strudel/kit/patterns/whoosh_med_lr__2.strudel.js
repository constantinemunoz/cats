// @name    whoosh_med_lr__2
// @what    medium whoosh, resonant low-pass sweep with a slow phaser (jet-like movement) - travelling LEFT to RIGHT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.45
// @cycles  1
// @sync    0.3   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a resonant low-pass opening 300 Hz -> 8.4 kHz and closing again (left copy: fades out as the sound crosses over, 635 ms from side to side)
  s("white").hpf(320).lpf(300).lpq(6).lpenv(4.8).lpattack(0.3).lpdecay(0.3).lpsustain(0).attack(0.3).decay(0.3).sustain(0).phaser(3).phaserdepth(0.6).gain(1.98).pan(0.08).tremolosync(1.5).tremoloshape("tri").tremolophase(0.51375).tremolodepth(1),
  // sweep: white noise through a resonant low-pass opening 300 Hz -> 8.4 kHz and closing again (right copy: fades in)
  s("white").hpf(320).lpf(300).lpq(6).lpenv(4.8).lpattack(0.3).lpdecay(0.3).lpsustain(0).attack(0.3).decay(0.3).sustain(0).phaser(3).phaserdepth(0.6).gain(1.98).pan(0.92).tremolosync(1.5).tremoloshape("tri").tremolophase(0.01375).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 220 Hz -> 2.5 kHz and closing (the body of the whoosh) (left copy: fades out as the sound crosses over, 635 ms from side to side)
  s("pink").hpf(320).lpf(220).lpenv(3.5).lpattack(0.27).lpdecay(0.27).lpsustain(0).ftype("24db").attack(0.27).decay(0.3).sustain(0).gain(1.08).pan(0.08).tremolosync(1.5).tremoloshape("tri").tremolophase(0.51375).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 220 Hz -> 2.5 kHz and closing (the body of the whoosh) (right copy: fades in)
  s("pink").hpf(320).lpf(220).lpenv(3.5).lpattack(0.27).lpdecay(0.27).lpsustain(0).ftype("24db").attack(0.27).decay(0.3).sustain(0).gain(1.08).pan(0.92).tremolosync(1.5).tremoloshape("tri").tremolophase(0.01375).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (300 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.133875)
).room(0.25).roomsize(0.55).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

// @name    whoosh_short_rl__1
// @what    short whoosh, bell shaped: band-pass noise sweep up and back - travelling RIGHT to LEFT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.9
// @cycles  1
// @sync    0.11   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 600 Hz -> 7.3 kHz -> back, peak at 110 ms (right copy: fades out as the sound crosses over, 317 ms from side to side)
  s("white").hpf(320).bpf(600).bpq(2.5).bpenv(3.6).bpattack(0.11).bpdecay(0.14).bpsustain(0).lpf(12000).attack(0.11).decay(0.14).sustain(0).gain(2.52).pan(0.92).tremolosync(3).tremoloshape("tri").tremolophase(0.57675).tremolodepth(1),
  // sweep: white noise through a band-pass that runs 600 Hz -> 7.3 kHz -> back, peak at 110 ms (left copy: fades in)
  s("white").hpf(320).bpf(600).bpq(2.5).bpenv(3.6).bpattack(0.11).bpdecay(0.14).bpsustain(0).lpf(12000).attack(0.11).decay(0.14).sustain(0).gain(2.52).pan(0.08).tremolosync(3).tremoloshape("tri").tremolophase(0.07675).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 250 Hz -> 2.8 kHz and closing (the body of the whoosh) (right copy: fades out as the sound crosses over, 317 ms from side to side)
  s("pink").hpf(320).lpf(250).lpenv(3.5).lpattack(0.099).lpdecay(0.126).lpsustain(0).ftype("24db").attack(0.099).decay(0.14).sustain(0).gain(1.62).pan(0.92).tremolosync(3).tremoloshape("tri").tremolophase(0.57675).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 250 Hz -> 2.8 kHz and closing (the body of the whoosh) (left copy: fades in)
  s("pink").hpf(320).lpf(250).lpenv(3.5).lpattack(0.099).lpdecay(0.126).lpsustain(0).ftype("24db").attack(0.099).decay(0.14).sustain(0).gain(1.62).pan(0.08).tremolosync(3).tremoloshape("tri").tremolophase(0.07675).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (110 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.45).late(0.034125)
).room(0.25).roomsize(0.35).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

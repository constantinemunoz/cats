// @name    whoosh_med_rl__1
// @what    medium whoosh, bell shaped band-pass sweep - travelling RIGHT to LEFT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.4
// @cycles  1
// @sync    0.25   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 450 Hz -> 7.2 kHz -> back, peak at 250 ms (right copy: fades out as the sound crosses over, 635 ms from side to side)
  s("white").hpf(320).bpf(450).bpq(2.5).bpenv(4).bpattack(0.25).bpdecay(0.3).bpsustain(0).lpf(12000).attack(0.25).decay(0.3).sustain(0).gain(2.52).pan(0.92).tremolosync(1.5).tremoloshape("tri").tremolophase(0.553125).tremolodepth(1),
  // sweep: white noise through a band-pass that runs 450 Hz -> 7.2 kHz -> back, peak at 250 ms (left copy: fades in)
  s("white").hpf(320).bpf(450).bpq(2.5).bpenv(4).bpattack(0.25).bpdecay(0.3).bpsustain(0).lpf(12000).attack(0.25).decay(0.3).sustain(0).gain(2.52).pan(0.08).tremolosync(1.5).tremoloshape("tri").tremolophase(0.053125).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 200 Hz -> 3.2 kHz and closing (the body of the whoosh) (right copy: fades out as the sound crosses over, 635 ms from side to side)
  s("pink").hpf(320).lpf(200).lpenv(4).lpattack(0.225).lpdecay(0.27).lpsustain(0).ftype("24db").attack(0.225).decay(0.3).sustain(0).gain(1.62).pan(0.92).tremolosync(1.5).tremoloshape("tri").tremolophase(0.553125).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 200 Hz -> 3.2 kHz and closing (the body of the whoosh) (left copy: fades in)
  s("pink").hpf(320).lpf(200).lpenv(4).lpattack(0.225).lpdecay(0.27).lpsustain(0).ftype("24db").attack(0.225).decay(0.3).sustain(0).gain(1.62).pan(0.08).tremolosync(1.5).tremoloshape("tri").tremolophase(0.053125).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (250 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.45).late(0.107625)
).room(0.25).roomsize(0.55).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

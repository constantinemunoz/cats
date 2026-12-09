// @name    whoosh_short_lr__6
// @what    short whoosh with a tonal doppler layer (detuned saws dropping a fifth) - travelling LEFT to RIGHT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1
// @cycles  1
// @sync    0.125   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 700 Hz -> 6.4 kHz -> back, peak at 125 ms (left copy: fades out as the sound crosses over, 381 ms from side to side)
  s("white").hpf(320).bpf(700).bpq(2).bpenv(3.2).bpattack(0.125).bpdecay(0.175).bpsustain(0).lpf(12000).attack(0.125).decay(0.175).sustain(0).gain(2.34).pan(0.08).tremolosync(2.5).tremoloshape("tri").tremolophase(0.585938).tremolodepth(1),
  // sweep: white noise through a band-pass that runs 700 Hz -> 6.4 kHz -> back, peak at 125 ms (right copy: fades in)
  s("white").hpf(320).bpf(700).bpq(2).bpenv(3.2).bpattack(0.125).bpdecay(0.175).bpsustain(0).lpf(12000).attack(0.125).decay(0.175).sustain(0).gain(2.34).pan(0.92).tremolosync(2.5).tremoloshape("tri").tremolophase(0.085938).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 260 Hz -> 2.4 kHz and closing (the body of the whoosh) (left copy: fades out as the sound crosses over, 381 ms from side to side)
  s("pink").hpf(320).lpf(260).lpenv(3.2).lpattack(0.1125).lpdecay(0.1575).lpsustain(0).ftype("24db").attack(0.1125).decay(0.175).sustain(0).gain(1.26).pan(0.08).tremolosync(2.5).tremoloshape("tri").tremolophase(0.585938).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 260 Hz -> 2.4 kHz and closing (the body of the whoosh) (right copy: fades in)
  s("pink").hpf(320).lpf(260).lpenv(3.2).lpattack(0.1125).lpdecay(0.1575).lpsustain(0).ftype("24db").attack(0.1125).decay(0.175).sustain(0).gain(1.26).pan(0.92).tremolosync(2.5).tremoloshape("tri").tremolophase(0.085938).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (125 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.042),
  // tone: detuned saws falling 7 semitones through the pass-by (doppler), kept low in level (left copy: fades out as the sound crosses over, 381 ms from side to side)
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-7).pattack(0.3).hpf(320).lpf(1400).lpenv(2.5).lpattack(0.125).lpdecay(0.175).lpsustain(0).ftype("24db").attack(0.125).decay(0.175).sustain(0).gain(0.63).pan(0.08).tremolosync(2.5).tremoloshape("tri").tremolophase(0.585938).tremolodepth(1),
  // tone: detuned saws falling 7 semitones through the pass-by (doppler), kept low in level (right copy: fades in)
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-7).pattack(0.3).hpf(320).lpf(1400).lpenv(2.5).lpattack(0.125).lpdecay(0.175).lpsustain(0).ftype("24db").attack(0.125).decay(0.175).sustain(0).gain(0.63).pan(0.92).tremolosync(2.5).tremoloshape("tri").tremolophase(0.085938).tremolodepth(1)
).room(0.25).roomsize(0.4).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

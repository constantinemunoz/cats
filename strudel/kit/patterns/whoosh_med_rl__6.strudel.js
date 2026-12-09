// @name    whoosh_med_rl__6
// @what    medium heavy pass-by with tonal doppler (detuned saws dropping a sixth) - travelling RIGHT to LEFT
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.65
// @cycles  1
// @sync    0.3   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 500 Hz -> 5.3 kHz -> back, peak at 300 ms (right copy: fades out as the sound crosses over, 952 ms from side to side)
  s("white").hpf(320).bpf(500).bpq(2).bpenv(3.4).bpattack(0.3).bpdecay(0.4).bpsustain(0).lpf(12000).attack(0.3).decay(0.4).sustain(0).gain(2.16).pan(0.92).tremolosync(1).tremoloshape("tri").tremolophase(0.5925).tremolodepth(1),
  // sweep: white noise through a band-pass that runs 500 Hz -> 5.3 kHz -> back, peak at 300 ms (left copy: fades in)
  s("white").hpf(320).bpf(500).bpq(2).bpenv(3.4).bpattack(0.3).bpdecay(0.4).bpsustain(0).lpf(12000).attack(0.3).decay(0.4).sustain(0).gain(2.16).pan(0.08).tremolosync(1).tremoloshape("tri").tremolophase(0.0925).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 220 Hz -> 2.5 kHz and closing (the body of the whoosh) (right copy: fades out as the sound crosses over, 952 ms from side to side)
  s("pink").hpf(320).lpf(220).lpenv(3.5).lpattack(0.27).lpdecay(0.36).lpsustain(0).ftype("24db").attack(0.27).decay(0.4).sustain(0).gain(1.26).pan(0.92).tremolosync(1).tremoloshape("tri").tremolophase(0.5925).tremolodepth(1),
  // bed: pink noise, steep low-pass opening 220 Hz -> 2.5 kHz and closing (the body of the whoosh) (left copy: fades in)
  s("pink").hpf(320).lpf(220).lpenv(3.5).lpattack(0.27).lpdecay(0.36).lpsustain(0).ftype("24db").attack(0.27).decay(0.4).sustain(0).gain(1.26).pan(0.08).tremolosync(1).tremoloshape("tri").tremolophase(0.0925).tremolodepth(1),
  // pass-by accent: a short bright burst centred on the peak (300 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.133875),
  // tone: detuned saws falling 9 semitones through the pass-by (doppler), kept low in level (right copy: fades out as the sound crosses over, 952 ms from side to side)
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-9).pattack(0.7).hpf(320).lpf(1100).lpenv(2.5).lpattack(0.3).lpdecay(0.4).lpsustain(0).ftype("24db").attack(0.3).decay(0.4).sustain(0).gain(0.72).pan(0.92).tremolosync(1).tremoloshape("tri").tremolophase(0.5925).tremolodepth(1),
  // tone: detuned saws falling 9 semitones through the pass-by (doppler), kept low in level (left copy: fades in)
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-9).pattack(0.7).hpf(320).lpf(1100).lpenv(2.5).lpattack(0.3).lpdecay(0.4).lpsustain(0).ftype("24db").attack(0.3).decay(0.4).sustain(0).gain(0.72).pan(0.08).tremolosync(1).tremoloshape("tri").tremolophase(0.0925).tremolodepth(1)
).room(0.28).roomsize(0.65).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

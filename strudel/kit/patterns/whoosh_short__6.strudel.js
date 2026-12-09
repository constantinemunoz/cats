// @name    whoosh_short__6
// @what    short whoosh with a tonal doppler layer (detuned saws dropping a fifth)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1
// @cycles  1
// @sync    0.125   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 595 Hz -> 5.5 kHz -> back, peak at 125 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(595).bpq(2).bpenv(3.2).bpattack(0.117).bpdecay(0.183).bpsustain(0).lpf(12000).attack(0.125).decay(0.175).sustain(0).gain(1.3).pan(0.25),
  // sweep: white noise through a band-pass that runs 826 Hz -> 7.6 kHz -> back, peak at 125 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(826).bpq(2).bpenv(3.2).bpattack(0.133).bpdecay(0.167).bpsustain(0).lpf(12000).attack(0.125).decay(0.175).sustain(0).gain(1.3).pan(0.75),
  // bed: pink noise, steep low-pass opening 260 Hz -> 2.4 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(260).lpenv(3.2).lpattack(0.1125).lpdecay(0.1575).lpsustain(0).ftype("24db").attack(0.1125).decay(0.175).sustain(0).gain(0.7).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (125 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.042),
  // tone: detuned saws falling 7 semitones through the pass-by (doppler), kept low in level
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-7).pattack(0.3).hpf(320).lpf(1400).lpenv(2.5).lpattack(0.125).lpdecay(0.175).lpsustain(0).ftype("24db").attack(0.125).decay(0.175).sustain(0).gain(0.35)
).room(0.25).roomsize(0.4).roomlp(9000)

// @name    whoosh_med__6
// @what    medium heavy pass-by with tonal doppler (detuned saws dropping a sixth)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.65
// @cycles  1
// @sync    0.3   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 425 Hz -> 4.5 kHz -> back, peak at 300 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(425).bpq(2).bpenv(3.4).bpattack(0.292).bpdecay(0.408).bpsustain(0).lpf(12000).attack(0.3).decay(0.4).sustain(0).gain(1.2).pan(0.25),
  // sweep: white noise through a band-pass that runs 590 Hz -> 6.2 kHz -> back, peak at 300 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(590).bpq(2).bpenv(3.4).bpattack(0.308).bpdecay(0.392).bpsustain(0).lpf(12000).attack(0.3).decay(0.4).sustain(0).gain(1.2).pan(0.75),
  // bed: pink noise, steep low-pass opening 220 Hz -> 2.5 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(220).lpenv(3.5).lpattack(0.27).lpdecay(0.36).lpsustain(0).ftype("24db").attack(0.27).decay(0.4).sustain(0).gain(0.7).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (300 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.133875),
  // tone: detuned saws falling 9 semitones through the pass-by (doppler), kept low in level
  note("c#4").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(-9).pattack(0.7).hpf(320).lpf(1100).lpenv(2.5).lpattack(0.3).lpdecay(0.4).lpsustain(0).ftype("24db").attack(0.3).decay(0.4).sustain(0).gain(0.4)
).room(0.28).roomsize(0.65).roomlp(9000)

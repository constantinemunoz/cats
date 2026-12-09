// @name    whoosh_med__3
// @what    medium build-and-stop: slow rise, fast fall (for landing on a cut)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.25
// @cycles  1
// @sync    0.42   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 298 Hz -> 7.2 kHz -> back, peak at 420 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(298).bpq(3.5).bpenv(4.6).bpattack(0.412).bpdecay(0.138).bpsustain(0).lpf(12000).attack(0.42).decay(0.13).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass that runs 413 Hz -> 10 kHz -> back, peak at 420 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(413).bpq(3.5).bpenv(4.6).bpattack(0.428).bpdecay(0.122).bpsustain(0).lpf(12000).attack(0.42).decay(0.13).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 180 Hz -> 4.1 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(180).lpenv(4.5).lpattack(0.378).lpdecay(0.117).lpsustain(0).ftype("24db").attack(0.378).decay(0.13).sustain(0).gain(0.9).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (420 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.65).late(0.196875)
).room(0.2).roomsize(0.4).roomlp(9000)

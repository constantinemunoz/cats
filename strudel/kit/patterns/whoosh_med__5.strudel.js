// @name    whoosh_med__5
// @what    medium double whoosh: a second, lower sweep follows 60 ms behind the first (comb-like motion)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.45
// @cycles  1
// @sync    0.28   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 425 Hz -> 5.2 kHz -> back, peak at 280 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(425).bpq(4).bpenv(3.6).bpattack(0.272).bpdecay(0.328).bpsustain(0).lpf(12000).attack(0.28).decay(0.32).sustain(0).gain(1.3).pan(0.25),
  // sweep: white noise through a band-pass that runs 590 Hz -> 7.2 kHz -> back, peak at 280 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(590).bpq(4).bpenv(3.6).bpattack(0.288).bpdecay(0.312).bpsustain(0).lpf(12000).attack(0.28).decay(0.32).sustain(0).gain(1.3).pan(0.75),
  // second sweep: pink noise, band-pass 260 Hz -> 3.6 kHz -> back, starting 60 ms later, right of centre
  s("pink").hpf(300).bpf(260).bpq(4).bpenv(3.8).bpattack(0.26).bpdecay(0.28).bpsustain(0).attack(0.26).decay(0.28).sustain(0).gain(2.2).pan(0.65).late(0.0315),
  // bed: pink noise, steep low-pass opening 200 Hz -> 2.8 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(200).lpenv(3.8).lpattack(0.252).lpdecay(0.288).lpsustain(0).ftype("24db").attack(0.252).decay(0.32).sustain(0).gain(0.7).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (280 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.4).late(0.123375)
).room(0.25).roomsize(0.55).roomlp(9000)

// @name    whoosh_med__4
// @what    medium fly-away: fast attack, long tail with the band-pass falling away
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.6
// @cycles  1
// @sync    0.12   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass falling 6.8 kHz -> 323 Hz over the whole sound (left of centre, tuned lower)
  s("white").hpf(320).bpf(323).bpq(3).bpenv(-4.4).bpattack(0.642).lpf(12000).attack(0.12).decay(0.53).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass falling 9.5 kHz -> 448 Hz over the whole sound (right of centre, tuned higher)
  s("white").hpf(320).bpf(448).bpq(3).bpenv(-4.4).bpattack(0.658).lpf(12000).attack(0.12).decay(0.53).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 260 Hz -> 2.9 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(260).lpenv(3.5).lpattack(0.108).lpdecay(0.477).lpsustain(0).ftype("24db").attack(0.108).decay(0.53).sustain(0).gain(0.8).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (120 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.55).late(0.039375)
).room(0.28).roomsize(0.65).roomlp(9000)

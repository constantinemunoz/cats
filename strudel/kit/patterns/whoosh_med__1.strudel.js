// @name    whoosh_med__1
// @what    medium whoosh, bell shaped band-pass sweep
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.4
// @cycles  1
// @sync    0.25   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 382 Hz -> 6.1 kHz -> back, peak at 250 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(382).bpq(2.5).bpenv(4).bpattack(0.242).bpdecay(0.308).bpsustain(0).lpf(12000).attack(0.25).decay(0.3).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass that runs 531 Hz -> 8.5 kHz -> back, peak at 250 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(531).bpq(2.5).bpenv(4).bpattack(0.258).bpdecay(0.292).bpsustain(0).lpf(12000).attack(0.25).decay(0.3).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 200 Hz -> 3.2 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(200).lpenv(4).lpattack(0.225).lpdecay(0.27).lpsustain(0).ftype("24db").attack(0.225).decay(0.3).sustain(0).gain(0.9).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (250 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.45).late(0.107625)
).room(0.25).roomsize(0.55).roomlp(9000)

// @name    whoosh_short__3
// @what    short swish in: builds to a late peak and stops quickly (whip in)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.82
// @cycles  1
// @sync    0.165   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 382 Hz -> 7 kHz -> back, peak at 165 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(382).bpq(3).bpenv(4.2).bpattack(0.157).bpdecay(0.063).bpsustain(0).lpf(12000).attack(0.165).decay(0.055).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass that runs 531 Hz -> 9.8 kHz -> back, peak at 165 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(531).bpq(3).bpenv(4.2).bpattack(0.173).bpdecay(0.047).bpsustain(0).lpf(12000).attack(0.165).decay(0.055).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 220 Hz -> 3.5 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(220).lpenv(4).lpattack(0.1485).lpdecay(0.0495).lpsustain(0).ftype("24db").attack(0.1485).decay(0.055).sustain(0).gain(0.8).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (165 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.6).late(0.063)
).room(0.2).roomsize(0.3).roomlp(9000)

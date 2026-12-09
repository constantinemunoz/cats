// @name    whoosh_short__1
// @what    short whoosh, bell shaped: band-pass noise sweep up and back
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.9
// @cycles  1
// @sync    0.11   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass that runs 510 Hz -> 6.2 kHz -> back, peak at 110 ms (left of centre, tuned lower)
  s("white").hpf(320).bpf(510).bpq(2.5).bpenv(3.6).bpattack(0.102).bpdecay(0.148).bpsustain(0).lpf(12000).attack(0.11).decay(0.14).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass that runs 708 Hz -> 8.6 kHz -> back, peak at 110 ms (right of centre, tuned higher)
  s("white").hpf(320).bpf(708).bpq(2.5).bpenv(3.6).bpattack(0.118).bpdecay(0.132).bpsustain(0).lpf(12000).attack(0.11).decay(0.14).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 250 Hz -> 2.8 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(250).lpenv(3.5).lpattack(0.099).lpdecay(0.126).lpsustain(0).ftype("24db").attack(0.099).decay(0.14).sustain(0).gain(0.9).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (110 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.45).late(0.034125)
).room(0.25).roomsize(0.35).roomlp(9000)

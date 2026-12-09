// @name    whoosh_short__4
// @what    short swish out: early peak, band-pass falling away (whip out)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.98
// @cycles  1
// @sync    0.05   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise through a band-pass falling 6.8 kHz -> 425 Hz over the whole sound (left of centre, tuned lower)
  s("white").hpf(320).bpf(425).bpq(2.5).bpenv(-4).bpattack(0.272).lpf(12000).attack(0.05).decay(0.23).sustain(0).gain(1.4).pan(0.25),
  // sweep: white noise through a band-pass falling 9.4 kHz -> 590 Hz over the whole sound (right of centre, tuned higher)
  s("white").hpf(320).bpf(590).bpq(2.5).bpenv(-4).bpattack(0.288).lpf(12000).attack(0.05).decay(0.23).sustain(0).gain(1.4).pan(0.75),
  // bed: pink noise, steep low-pass opening 300 Hz -> 2.4 kHz and closing (the body of the whoosh)
  s("pink").hpf(320).lpf(300).lpenv(3).lpattack(0.045).lpdecay(0.207).lpsustain(0).ftype("24db").attack(0.045).decay(0.23).sustain(0).gain(0.7).pan(0.5),
  // pass-by accent: a short bright burst centred on the peak (50 ms)
  s("white").hpf(2500).lpf(12000).attack(0.025).decay(0.04).sustain(0).gain(0.5).late(0.013125)
).room(0.25).roomsize(0.4).roomlp(9000)

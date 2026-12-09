// @name    airbed__3
// @what    soft air bed 3 (1 s): darker wind - band-pass drifting down 2.4 kHz -> 600 Hz under a slow swell
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3
// @cycles  1
// @sync    0.6   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // wind: pink noise through a band-pass falling 2.4 kHz -> 600 Hz
  s("pink").hpf(300).bpf(600).bpq(1.5).bpenv(-2).bpattack(1.0).ftype("24db").attack(0.6).decay(0.4).sustain(0).gain(2.6).pan(0.5),
  // air: quiet white noise above 5 kHz, entering at 0.15 s
  s("white").hpf(5000).lpf(12000).attack(0.45).decay(0.4).sustain(0).gain(0.3).late(0.07875)
).room(0.5).roomsize(1.8).roomlp(7000).roomdim(2000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

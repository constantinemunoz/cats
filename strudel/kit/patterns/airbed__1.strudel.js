// @name    airbed__1
// @what    soft air bed 1 (1 s): reversed-reverb-like swell of filtered noise, peaks at 0.75 s and falls away
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.8
// @cycles  1
// @sync    0.75   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // swell: pink noise, steep low-pass opening 300 Hz -> 4.8 kHz, slow rise and quicker fall (left of centre)
  s("pink").hpf(300).lpf(300).lpenv(4).lpattack(0.75).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.75).decay(0.25).sustain(0).gain(1.4).pan(0.35),
  // air: white noise above 4 kHz, entering at 0.15 s and swelling with it (right of centre)
  s("white").hpf(4000).lpf(12000).attack(0.6).decay(0.25).sustain(0).gain(0.5).pan(0.65).late(0.07875)
).room(0.5).roomsize(1.6).roomlp(9000).roomdim(3000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

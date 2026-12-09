// @name    whoosh_long__1
// @what    long build whoosh (1.25 s): noise sweep climbing for a second, pass-by at 1.0 s, short fall
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.45
// @cycles  1
// @sync    1   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise, band-pass 255 Hz -> 5.8 kHz over one second, back down in a quarter (left of centre)
  s("white").hpf(320).bpf(255).bpq(3).bpenv(4.5).bpattack(0.992).bpdecay(0.25).bpsustain(0).lpf(12000).attack(1.0).decay(0.25).sustain(0).gain(1.3).pan(0.25),
  // the same sweep tuned a third of an octave higher (right of centre)
  s("white").hpf(320).bpf(354).bpq(3).bpenv(4.5).bpattack(1.008).bpdecay(0.25).bpsustain(0).lpf(12000).attack(1.0).decay(0.25).sustain(0).gain(1.3).pan(0.75),
  // bed: pink noise, steep low-pass opening 150 Hz -> 4.8 kHz
  s("pink").hpf(320).lpf(150).lpenv(5).lpattack(0.95).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.95).decay(0.3).sustain(0).gain(0.8),
  // second stage: brighter noise (above 2.5 kHz) entering at 0.5 s
  s("white").hpf(2500).lpf(12000).attack(0.5).decay(0.2).sustain(0).gain(0.8).late(0.2625),
  // third stage: air (above 6 kHz) entering at 0.75 s
  s("white").hpf(6000).lpf(13000).attack(0.25).decay(0.14).sustain(0).gain(0.9).late(0.39375),
  // pass-by accent at 1.0 s
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.08).sustain(0).gain(0.6).late(0.501375)
).room(0.25).roomsize(0.9).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

// @name    whoosh_long__2
// @what    long build whoosh (1.45 s) with a rising tone: detuned saws climb an octave into the pass-by at 1.2 s
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.75
// @cycles  1
// @sync    1.2   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: pink noise through a steep resonant low-pass opening 200 Hz -> 9 kHz
  s("pink").hpf(320).lpf(200).lpq(4).lpenv(5.5).lpattack(1.2).lpdecay(0.25).lpsustain(0).ftype("24db").attack(1.2).decay(0.25).sustain(0).gain(1.3),
  // tone: detuned saws rising one octave (C#4 -> C#5), low-pass opening with them
  note("c#4").s("supersaw").unison(7).detune(0.35).spread(0.9).penv(12).pattack(1.2).hpf(320).lpf(400).lpenv(3.8).lpattack(1.2).lpdecay(0.2).lpsustain(0).ftype("24db").attack(1.2).decay(0.22).sustain(0).gain(0.5),
  // second stage: noise above 2 kHz entering at 0.6 s (left of centre)
  s("white").hpf(2000).lpf(12000).attack(0.6).decay(0.2).sustain(0).gain(0.8).pan(0.3).late(0.315),
  // third stage: air above 5 kHz entering at 0.9 s (right of centre)
  s("white").hpf(5000).lpf(13000).attack(0.3).decay(0.16).sustain(0).gain(0.9).pan(0.7).late(0.4725),
  // pass-by accent at 1.2 s
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.09).sustain(0).gain(0.6).late(0.606375)
).room(0.25).roomsize(1.0).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

// @name    logoignite__3
// @what    logo ignite 3: two flickers (1/32 notes) then the zap and a heavier boom on C#1 at 133 ms, long airy tail
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.233333
// @cycles  1
// @sync    0.133333   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // flicker 1: 25 ms of bright noise at the start
  s("white").hpf(4000).lpf(13000).attack(0.001).decay(0.025).sustain(0).gain(0.8).pan(0.35),
  // flicker 2: the same a 1/32 note (60 ms) later
  s("white").hpf(4000).lpf(13000).attack(0.001).decay(0.025).sustain(0).gain(1.0).pan(0.65).late(0.03125),
  // zap: detuned saws rising 24 semitones in the last 70 ms before the hit
  note("c#4").s("supersaw").clip(0.03675).unison(5).detune(0.3).penv(24).pattack(0.07).hpf(600).lpf(11000).attack(0.065).sustain(1).release(0.006).gain(0.9).late(0.03325),
  // boom: bass drum on C#1 at 133 ms, long
  s("sbd").note("c#1").decay(1.2).pdecay(0.1).penv(34).gain(0.55).late(0.07),
  // boom: bass drum on C#2
  s("sbd").note("c#2").decay(0.8).pdecay(0.07).penv(26).gain(0.4).late(0.07),
  // ignition burst: pink noise, low-pass 9.6 kHz -> 300 Hz
  s("pink").hpf(150).lpf(300).lpenv(5).lpattack(0.001).lpdecay(0.35).lpsustain(0).attack(0.001).decay(0.55).sustain(0).gain(1.5).late(0.07).room(0.5).roomsize(3).roomlp(11000).roomdim(3000),
  // shimmer: high-passed white noise, 18 Hz flutter, fading over 1.7 s
  s("white").hpf(5000).lpf(14000).attack(0.005).decay(1.7).sustain(0).tremolo(18).tremolodepth(0.45).gain(0.5).late(0.07).room(0.5).roomsize(3).roomlp(11000).roomdim(3000),
  // glow: saws on C#5 + G#5 + D#6, fading
  note("[c#5,g#5,d#6]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(1200).lpf(11000).attack(0.01).decay(1.6).sustain(0).gain(0.4).late(0.07).room(0.5).roomsize(3).roomlp(11000).roomdim(3000)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

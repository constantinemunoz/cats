// @name    boom__2
// @what    boom with tail for A GOAL (about 2.2 s): C#1/C#2 sub, driven body, bright burst and an airy shimmer tail in a 3-second room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.6
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 1.4 s decay
  s("sbd").note("c#1").decay(1.4).pdecay(0.1).penv(32).gain(0.3),
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.9 s decay
  s("sbd").note("c#2").decay(0.9).pdecay(0.07).penv(24).gain(0.26),
  // body: sawtooth on C#2 through a low-pass snapping shut 2.4 kHz -> 150 Hz, driven
  note("c#2").s("sawtooth").lpf(150).lpenv(4).lpattack(0.001).lpdecay(0.35).lpsustain(0).attack(0.001).decay(0.9).sustain(0).distort("2.5:0.5").gain(1.7),
  // rumble: pink noise, low-pass closing 9.6 kHz -> 300 Hz
  s("pink").hpf(150).lpf(300).lpenv(5).lpattack(0.001).lpdecay(0.5).lpsustain(0).attack(0.001).decay(0.9).sustain(0).gain(3.5).room(0.45).roomsize(3).roomlp(9000).roomdim(2500),
  // crack: white noise band-passed around 1.6 kHz, 90 ms
  s("white").bpf(1600).bpq(0.6).attack(0).decay(0.09).sustain(0).gain(3).room(0.45).roomsize(3).roomlp(9000).roomdim(2500),
  // air: white noise above 5 kHz fading over 1.4 s (the shimmer of the tail)
  s("white").hpf(5000).lpf(13000).attack(0.004).decay(1.4).sustain(0).gain(0.45).room(0.45).roomsize(3).roomlp(9000).roomdim(2500),
  // glint: detuned saws on C#5 + G#5, high-passed, fading
  note("[c#5,g#5]").s("supersaw").unison(5).detune(0.3).spread(0.9).hpf(1500).attack(0.01).decay(1.2).sustain(0).gain(0.4).room(0.45).roomsize(3).roomlp(9000).roomdim(2500),
  // transient: 30 ms of white noise above 2.5 kHz
  s("white").hpf(2500).lpf(12000).attack(0).decay(0.03).sustain(0).gain(1.3)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

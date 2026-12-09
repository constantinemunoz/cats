// @name    impact__6
// @what    heaviest slam: long C#1 sub with a deep pitch drop, driven square body, big noise burst, 1.8 s room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.1
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 0.9 s decay
  s("sbd").note("c#1").decay(0.9).pdecay(0.09).penv(36).gain(0.34),
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.6 s decay
  s("sbd").note("c#2").decay(0.6).pdecay(0.06).penv(28).gain(0.26),
  // body: square on C#2 through a low-pass snapping shut 1.7 kHz -> 140 Hz, driven
  note("c#2").s("square").lpf(140).lpenv(3.6).lpattack(0.001).lpdecay(0.2).lpsustain(0).attack(0.001).decay(0.55).sustain(0).distort("3:0.45").gain(1.5),
  // rumble: pink noise, low-pass closing 7 kHz -> 220 Hz
  s("pink").hpf(130).lpf(220).lpenv(5).lpattack(0.001).lpdecay(0.3).lpsustain(0).attack(0.001).decay(0.6).sustain(0).gain(4).room(0.4).roomsize(1.8).roomlp(5500).roomdim(1200),
  // crack: white noise band-passed around 1.4 kHz, 100 ms
  s("white").bpf(1400).bpq(0.6).attack(0).decay(0.1).sustain(0).gain(3.5).shape(0.4).room(0.4).roomsize(1.8).roomlp(5500).roomdim(1200),
  // transient: 25 ms of white noise above 2.8 kHz
  s("white").hpf(2800).lpf(12000).attack(0).decay(0.025).sustain(0).gain(1.4)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

// @name    impact__3
// @what    medium hit: sub on C#2 over C#1, driven saw body, noise rumble, short dark room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.5
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.34 s decay
  s("sbd").note("c#2").decay(0.34).pdecay(0.05).penv(24).gain(0.3),
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 0.3 s decay
  s("sbd").note("c#1").decay(0.3).pdecay(0.05).penv(24).gain(0.18),
  // body: sawtooth on C#2 through a low-pass snapping shut 1.6 kHz -> 200 Hz, driven
  note("c#2").s("sawtooth").lpf(200).lpenv(3).lpattack(0.001).lpdecay(0.1).lpsustain(0).attack(0.001).decay(0.24).sustain(0).distort("2:0.5").gain(1.5),
  // rumble: pink noise, low-pass closing 2.3 kHz -> 400 Hz
  s("pink").hpf(120).lpf(400).lpenv(2.5).lpattack(0.001).lpdecay(0.12).lpsustain(0).attack(0.001).decay(0.2).sustain(0).gain(3).room(0.22).roomsize(0.7).roomlp(6000),
  // crack: white noise band-passed around 1.5 kHz, 60 ms
  s("white").bpf(1500).bpq(0.7).attack(0).decay(0.06).sustain(0).gain(3.5).room(0.22).roomsize(0.7).roomlp(6000),
  // transient: 14 ms of white noise above 4 kHz
  s("white").hpf(4000).lpf(12000).attack(0).decay(0.014).sustain(0).gain(0.9)
)

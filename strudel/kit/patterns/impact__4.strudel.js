// @name    impact__4
// @what    heavy hit: C#1 + C#2 sub, driven saw body, noise rumble and crack, one-second room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.1
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 0.55 s decay
  s("sbd").note("c#1").decay(0.55).pdecay(0.06).penv(30).gain(0.32),
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.42 s decay
  s("sbd").note("c#2").decay(0.42).pdecay(0.05).penv(24).gain(0.26),
  // body: sawtooth on C#2 through a low-pass snapping shut 1.4 kHz -> 180 Hz, driven
  note("c#2").s("sawtooth").lpf(180).lpenv(3).lpattack(0.001).lpdecay(0.14).lpsustain(0).attack(0.001).decay(0.36).sustain(0).distort("2.5:0.5").gain(1.7),
  // rumble: pink noise, low-pass closing 4.8 kHz -> 300 Hz
  s("pink").hpf(130).lpf(300).lpenv(4).lpattack(0.001).lpdecay(0.2).lpsustain(0).attack(0.001).decay(0.36).sustain(0).gain(3.5).room(0.28).roomsize(1.1).roomlp(7000).roomdim(1500),
  // crack: white noise band-passed around 1.2 kHz, 80 ms
  s("white").bpf(1200).bpq(0.7).attack(0).decay(0.08).sustain(0).gain(3.5).room(0.28).roomsize(1.1).roomlp(7000).roomdim(1500),
  // transient: 20 ms of white noise above 3 kHz
  s("white").hpf(3000).lpf(12000).attack(0).decay(0.02).sustain(0).gain(1.2).room(0.28).roomsize(1.1).roomlp(7000).roomdim(1500)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

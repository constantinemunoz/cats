// @name    impact__1
// @what    light punch: short sub thump on C#2, saw knock on C#3, 12 ms click
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.7
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.17 s decay
  s("sbd").note("c#2").decay(0.17).pdecay(0.035).penv(18).gain(0.45),
  // body: sawtooth on C#3 through a low-pass snapping shut 1.2 kHz -> 300 Hz, driven
  note("c#3").s("sawtooth").lpf(300).lpenv(2).lpattack(0.001).lpdecay(0.05).lpsustain(0).attack(0.001).decay(0.09).sustain(0).shape(0.4).gain(1.5),
  // knock: pink noise band-passed around 500 Hz, 50 ms
  s("pink").bpf(500).bpq(1).attack(0).decay(0.05).sustain(0).gain(3.5),
  // transient: 12 ms of white noise above 3.5 kHz
  s("white").hpf(3500).lpf(12000).attack(0).decay(0.012).sustain(0).gain(1.3)
)

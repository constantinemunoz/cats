// @name    impact__2
// @what    punch with snap: sub on C#2, saw knock on C#3, band-passed crack
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.8
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.23 s decay
  s("sbd").note("c#2").decay(0.23).pdecay(0.04).penv(24).gain(0.5),
  // body: sawtooth on C#3 through a low-pass snapping shut 1.5 kHz -> 240 Hz, driven
  note("c#3").s("sawtooth").lpf(240).lpenv(2.6).lpattack(0.001).lpdecay(0.06).lpsustain(0).attack(0.001).decay(0.13).sustain(0).shape(0.5).gain(1.7),
  // crack: white noise band-passed around 2.2 kHz, 35 ms
  s("white").bpf(2200).bpq(0.8).attack(0).decay(0.035).sustain(0).gain(4),
  // transient: 8 ms of white noise above 6 kHz
  s("white").hpf(6000).lpf(12000).attack(0).decay(0.008).sustain(0).gain(1.2)
)

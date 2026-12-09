// @name    impact__5
// @what    slam with metal: C#1 + C#2 sub, inharmonic FM clang, driven body, noise crack, room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.1
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 0.5 s decay
  s("sbd").note("c#1").decay(0.5).pdecay(0.05).penv(30).gain(0.32),
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 0.36 s decay
  s("sbd").note("c#2").decay(0.36).pdecay(0.045).penv(24).gain(0.26),
  // body: square on C#2 through a low-pass snapping shut 1.4 kHz -> 180 Hz, driven
  note("c#2").s("square").lpf(180).lpenv(3).lpattack(0.001).lpdecay(0.1).lpsustain(0).attack(0.001).decay(0.28).sustain(0).distort("2:0.5").gain(1.2),
  // clang: FM sine on C#3 with an inharmonic ratio (2.76), index falling fast - a short metallic crunch
  note("c#3").s("sine").fm(7).fmh(2.76).fmattack(0.001).fmdecay(0.09).fmsustain(0).hpf(180).attack(0.001).decay(0.22).sustain(0).gain(1.3).room(0.3).roomsize(1.2).roomlp(7000),
  // second partial on G#4, shorter, a little to the right
  note("g#4").s("sine").fm(5).fmh(1.41).fmattack(0.001).fmdecay(0.05).fmsustain(0).attack(0.001).decay(0.12).sustain(0).gain(0.6).pan(0.62).room(0.3).roomsize(1.2).roomlp(7000),
  // crack: white noise band-passed around 1.8 kHz, 60 ms
  s("white").bpf(1800).bpq(0.7).attack(0).decay(0.06).sustain(0).gain(3).shape(0.4).room(0.3).roomsize(1.2).roomlp(7000),
  // transient: 15 ms of white noise above 4.5 kHz
  s("white").hpf(4500).lpf(12000).attack(0).decay(0.015).sustain(0).gain(1)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

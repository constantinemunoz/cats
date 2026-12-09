// @name    boom__1
// @what    boom with tail for THE DROP (about 2.5 s): C#1/C#2 sub that rings, driven low body, rumble and debris in a dark 4-second room
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.9
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: synth bass drum tuned to C#1 (34.6 Hz), 2 s decay
  s("sbd").note("c#1").decay(2).pdecay(0.12).penv(34).gain(0.3),
  // sub: synth bass drum tuned to C#2 (69.3 Hz), 1.4 s decay
  s("sbd").note("c#2").decay(1.4).pdecay(0.08).penv(24).gain(0.26),
  // sub tail: plain sine on C#1 fading over 1.9 s
  note("c#1").s("sine").attack(0.04).decay(1.85).sustain(0).gain(0.9),
  // body: sawtooth on C#2 through a low-pass snapping shut 1.2 kHz -> 110 Hz, driven
  note("c#2").s("sawtooth").lpf(110).lpenv(3.4).lpattack(0.001).lpdecay(0.7).lpsustain(0).attack(0.001).decay(1.4).sustain(0).distort("2.5:0.5").gain(2.4),
  // low rumble: brown noise below 700 Hz closing to 90 Hz
  s("brown").hpf(40).lpf(90).lpenv(3).lpattack(0.002).lpdecay(0.9).lpsustain(0).attack(0.002).decay(1.6).sustain(0).gain(4),
  // rumble: pink noise, low-pass closing 4.5 kHz -> 200 Hz
  s("pink").hpf(150).lpf(200).lpenv(4.5).lpattack(0.001).lpdecay(1).lpsustain(0).attack(0.001).decay(1.5).sustain(0).gain(4).room(0.5).roomsize(4).roomlp(5000).roomdim(900),
  // crack: white noise band-passed around 1.1 kHz, 120 ms
  s("white").bpf(1100).bpq(0.6).attack(0).decay(0.12).sustain(0).gain(3.5).room(0.5).roomsize(4).roomlp(5000).roomdim(900),
  // transient: 50 ms of white noise above 1.8 kHz
  s("white").hpf(1800).lpf(12000).attack(0).decay(0.05).sustain(0).gain(1.5).room(0.5).roomsize(4).roomlp(5000).roomdim(900)
)
  .mask("<1 0 0>")   // let the tail ring out: fires on every 3rd cycle only

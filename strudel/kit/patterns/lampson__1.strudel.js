// @name    lampson__1
// @what    all lights on: big relay thunk on C#1/C#2 with clack, then a bright shimmer of high saws and air decaying over about 1.5 s
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // thunk: bass drum on C#2
  s("sbd").note("c#2").decay(0.4).pdecay(0.05).penv(26).gain(0.4),
  // thunk: bass drum on C#1
  s("sbd").note("c#1").decay(0.45).pdecay(0.05).penv(26).gain(0.25),
  // body: sawtooth on C#2 through a low-pass snapping shut 1.4 kHz -> 180 Hz, driven
  note("c#2").s("sawtooth").lpf(180).lpenv(3).lpattack(0.001).lpdecay(0.12).lpsustain(0).attack(0.001).decay(0.3).sustain(0).distort("2:0.5").gain(1.5),
  // breaker clack: band-passed noise 1.1 kHz + click
  s("pink").bpf(1100).bpq(1).attack(0).decay(0.06).sustain(0).shape(0.4).gain(5),
  // transient: 12 ms of white noise above 3 kHz
  s("white").hpf(3000).lpf(12000).attack(0).decay(0.012).sustain(0).gain(1.3),
  // shimmer: detuned saws on C#6 + G#6 + D#7, high-passed, fast tremolo, long fade into a 2.5 s room
  note("[c#6,g#6,d#7]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(2000).lpf(12000).attack(0.02).decay(1.5).sustain(0).tremolo(11).tremolodepth(0.45).gain(0.5).room(0.5).roomsize(2.5).roomlp(11000).roomdim(4000),
  // air: high-passed white noise fading over 1.3 s
  s("white").hpf(6000).lpf(14000).attack(0.01).decay(1.3).sustain(0).gain(0.45).room(0.5).roomsize(2.5).roomlp(11000).roomdim(4000),
  // hum settling: saw on C#3, band-limited, fading
  note("c#3").s("sawtooth").hpf(250).lpf(2200).attack(0.02).decay(0.9).sustain(0).tremolo(60).tremolodepth(0.4).gain(0.22)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

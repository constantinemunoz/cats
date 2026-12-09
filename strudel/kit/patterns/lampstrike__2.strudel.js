// @name    lampstrike__2
// @what    arena lamp strike 2: relay clunk on D#3, electrical ping on C#7, 90 ms of lamp buzz
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.9
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // contact click: 6 ms of noise
  s("white").hpf(2500).lpf(10000).attack(0).decay(0.006).sustain(0).gain(1.6),
  // relay body: short low thunk on D#3
  s("sbd").note("d#3").decay(0.075).pdecay(0.02).penv(14).gain(0.3),
  // clack: pink noise band-passed around 900 Hz, 40 ms - the mechanical knock
  s("pink").bpf(900).bpq(1).attack(0).decay(0.04).sustain(0).shape(0.3).gain(5),
  // second knock: white noise band-passed around 2.4 kHz, 20 ms
  s("white").bpf(2400).bpq(1.2).attack(0).decay(0.02).sustain(0).gain(2.5),
  // electrical ping: FM bell on C#7 (ratio 2.41), into a small room
  note("c#7").s("sine").fm(1.6).fmh(2.41).fmattack(0.001).fmdecay(0.05).fmsustain(0).attack(0.001).decay(0.13).sustain(0).gain(0.4).pan(0.55).room(0.2).roomsize(0.6).roomlp(8000),
  // lamp buzz: filtered saw on C#3 flickering at 60 Hz, 10 ms after the strike
  note("c#3").s("sawtooth").hpf(600).lpf(5000).attack(0.01).decay(0.09).sustain(0).tremolo(60).tremolodepth(0.8).gain(0.8).late(0.00525)
)

// @name    logoignite__2
// @what    logo ignite 2: electric arc - 4 frames of crushed FM falling into the hit, boom on C#2 at 133 ms, brighter neon tail
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.033333
// @cycles  1
// @sync    0.133333   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // arc: FM square falling 24 semitones in 4 frames, crushed
  note("c#4").s("square").clip(0.07).penv(-24).pattack(0.133333).fm(8).fmh(3.3).hpf(700).lpf(10000).attack(0.113333).sustain(1).release(0.006).crush(6).gain(0.45),
  // arc air: white noise, high-pass rising 1 kHz -> 8 kHz, 40 Hz flutter
  s("white").clip(0.07).hpf(1000).hpenv(3).hpattack(0.133333).lpf(13000).attack(0.12).sustain(1).release(0.006).tremolo(40).tremolodepth(0.7).gain(1.4),
  // boom: bass drum on C#2 at 133 ms
  s("sbd").note("c#2").decay(0.7).pdecay(0.06).penv(26).gain(0.5).late(0.07),
  // boom: bass drum on C#1
  s("sbd").note("c#1").decay(0.7).pdecay(0.07).penv(28).gain(0.35).late(0.07),
  // snap: band-passed noise 2 kHz on the hit
  s("white").bpf(2000).bpq(0.8).attack(0).decay(0.05).sustain(0).gain(1.5).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500),
  // neon tail: saws on G#5 + C#6 + G#6 with a 30 Hz flutter, fading over 1.5 s
  note("[g#5,c#6,g#6]").s("supersaw").unison(5).detune(0.25).spread(1).hpf(1500).lpf(12000).attack(0.005).decay(1.5).sustain(0).tremolo(30).tremolodepth(0.5).gain(0.5).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500),
  // air: high-passed white noise fading over 1.2 s
  s("white").hpf(6500).lpf(14000).attack(0.005).decay(1.2).sustain(0).gain(0.4).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

// @name    logoignite__1
// @what    logo ignite 1: 4-frame zap rising three octaves, low boom on C#1/C#2 at 133 ms, airy shimmer tail (about 1.5 s)
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.033333
// @cycles  1
// @sync    0.133333   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // zap: FM saw rising 36 semitones (C#3 -> C#6) in 4 frames, then cut
  note("c#3").s("sawtooth").clip(0.07).penv(36).pattack(0.133333).fm(3).fmh(2.01).hpf(500).lpf(11000).attack(0.12).sustain(1).release(0.008).gain(0.6),
  // zap air: white noise, band-pass rising 800 Hz -> 9 kHz in the same 4 frames
  s("white").clip(0.07).hpf(500).bpf(800).bpq(3).bpenv(3.5).bpattack(0.133333).attack(0.12).sustain(1).release(0.008).gain(2.0),
  // boom: bass drum on C#1 at 133 ms
  s("sbd").note("c#1").decay(0.9).pdecay(0.08).penv(30).gain(0.5).late(0.07),
  // boom: bass drum on C#2
  s("sbd").note("c#2").decay(0.6).pdecay(0.06).penv(24).gain(0.4).late(0.07),
  // ignition burst: pink noise, low-pass 6.4 kHz -> 200 Hz
  s("pink").hpf(150).lpf(200).lpenv(5).lpattack(0.001).lpdecay(0.25).lpsustain(0).attack(0.001).decay(0.4).sustain(0).gain(1.4).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500),
  // shimmer: high-passed white noise with a 24 Hz neon flutter, fading over 1.5 s
  s("white").hpf(5500).lpf(14000).attack(0.005).decay(1.5).sustain(0).tremolo(24).tremolodepth(0.5).gain(0.5).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500),
  // glow: detuned saws C#5 + G#5 + C#6, high-passed, phaser, fading
  note("[c#5,g#5,c#6]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(1200).lpf(11000).attack(0.01).decay(1.4).sustain(0).phaser(1.5).phaserdepth(0.6).gain(0.45).late(0.07).room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

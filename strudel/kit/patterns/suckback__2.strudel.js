// @name    suckback__2
// @what    suck-back / reverse swell (1.0 s), tonal: C# / G# saws and noise swelling like a reversed hit, stops dead
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.05
// @cycles  1
// @sync    1   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // reverse tone: detuned saws C#3 + G#3 + C#4, steep low-pass opening 150 Hz -> 6.8 kHz, level rising to the cut
  note("[c#3,g#3,c#4]").s("supersaw").clip(0.525).unison(5).detune(0.25).spread(0.9).hpf(200).lpf(150).lpenv(5.5).lpattack(1.0).ftype("24db").attack(1.0).sustain(1).release(0.002).gain(0.6),
  // second stage of the tone: the same chord an octave higher (C#4 + G#4 + C#5) entering at 0.5 s and swelling to the cut
  note("[c#4,g#4,c#5]").s("supersaw").clip(0.2625).unison(5).detune(0.25).spread(0.9).hpf(300).lpf(500).lpenv(4).lpattack(0.5).ftype("24db").attack(0.5).sustain(1).release(0.002).gain(0.9).late(0.2625),
  // air: white noise, steep low-pass opening 300 Hz -> 11 kHz
  s("white").clip(0.525).hpf(300).lpf(300).lpenv(5.2).lpattack(1.0).ftype("24db").attack(1.0).sustain(1).release(0.002).gain(0.8),
  // second stage: noise above 3 kHz entering at 0.5 s
  s("white").clip(0.2625).hpf(3000).lpf(13000).attack(0.5).sustain(1).release(0.002).gain(0.8).late(0.2625),
  // pull: resonant band falling 9.6 kHz -> 1.2 kHz in the last 0.4 s
  s("pink").clip(0.21).hpf(250).bpf(1200).bpq(5).bpenv(-3).bpattack(0.4).attack(0.4).sustain(1).release(0.002).gain(2.4).late(0.315)
)

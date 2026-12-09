// @name    flicker__6
// @what    energy flicker 6 (250 ms): the lightest, mostly above 8 kHz
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.9
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (8000 Hz up) with a 32 Hz flutter, 250 ms
  s("white").hpf(8000).lpf(14000).attack(0.004).decay(0.246).sustain(0).tremolo(32).tremolodepth(0.5).gain(1.0).pan(0.45),
  // glint: sines on C#8, very short
  note("[c#8]").s("sine").attack(0.002).decay(0.175).sustain(0).gain(0.1).pan(0.55)
).room(0.25).roomsize(0.45).roomlp(12000)

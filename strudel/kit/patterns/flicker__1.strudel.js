// @name    flicker__1
// @what    energy flicker 1 (160 ms): bright air with a 38 Hz flutter and a tiny glint
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.71
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (6000 Hz up) with a 38 Hz flutter, 160 ms
  s("white").hpf(6000).lpf(14000).attack(0.004).decay(0.156).sustain(0).tremolo(38).tremolodepth(0.7).gain(1.0).pan(0.5),
  // glint: sines on C#7 + G#7, very short
  note("[c#7,g#7]").s("sine").attack(0.002).decay(0.112).sustain(0).gain(0.18).pan(0.5)
).room(0.2).roomsize(0.35).roomlp(12000)

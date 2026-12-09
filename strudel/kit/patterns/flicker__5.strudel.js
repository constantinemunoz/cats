// @name    flicker__5
// @what    energy flicker 5 (360 ms): soft light leak, slow 21 Hz flutter, glint chord
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.16
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (5500 Hz up) with a 21 Hz flutter, 360 ms
  s("white").hpf(5500).lpf(14000).attack(0.03).decay(0.33).sustain(0).tremolo(21).tremolodepth(0.75).gain(1.0).pan(0.5),
  // glint: sines on C#7 + D#7 + G#7, very short
  note("[c#7,d#7,g#7]").s("sine").attack(0.002).decay(0.252).sustain(0).gain(0.16).pan(0.5)
).room(0.3).roomsize(0.6).roomlp(12000)

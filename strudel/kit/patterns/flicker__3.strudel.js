// @name    flicker__3
// @what    energy flicker 3 (300 ms): thin, very high, 45 Hz flutter
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (7000 Hz up) with a 45 Hz flutter, 300 ms
  s("white").hpf(7000).lpf(14000).attack(0.004).decay(0.296).sustain(0).tremolo(45).tremolodepth(0.6).gain(1.0).pan(0.5),
  // glint: sines on G#7 + D#8, very short
  note("[g#7,d#8]").s("sine").attack(0.002).decay(0.21).sustain(0).gain(0.14).pan(0.5)
).room(0.25).roomsize(0.5).roomlp(12000)

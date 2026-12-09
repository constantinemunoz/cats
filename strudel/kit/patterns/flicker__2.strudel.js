// @name    flicker__2
// @what    energy flicker 2 (220 ms): air burst with a slower 27 Hz flutter
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.82
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (4500 Hz up) with a 27 Hz flutter, 220 ms
  s("white").hpf(4500).lpf(14000).attack(0.004).decay(0.216).sustain(0).tremolo(27).tremolodepth(0.8).gain(1.0).pan(0.4)
).room(0.2).roomsize(0.4).roomlp(12000)

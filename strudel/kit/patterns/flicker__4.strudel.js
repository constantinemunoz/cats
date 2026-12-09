// @name    flicker__4
// @what    energy flicker 4 (180 ms): harder 55 Hz buzz-flutter, fuller
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.68
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: high-passed white noise (3500 Hz up) with a 55 Hz flutter, 180 ms
  s("white").hpf(3500).lpf(14000).attack(0.004).decay(0.176).sustain(0).tremolo(55).tremolodepth(0.9).gain(1.0).pan(0.6)
).room(0.18).roomsize(0.3).roomlp(12000)

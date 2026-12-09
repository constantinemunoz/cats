// @name    ticks_2bar__3
// @what    ticks C: sixteenths with a thirty-second-note roll in the last quarter of the bar - exactly 2 bars (3.810 s) at 126 BPM, second bar varied
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.809524
// @cycles  2
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: s("<[white*4 white*4 white*4 white*4] [white*4 white*4 white*8 white*8]>").hpf(7000).lpf(13000).attack(0.001).decay(0.012).sustain(0).gain("[0.5 1]*8").pan("[0.55 0.45]*8").crush(8)


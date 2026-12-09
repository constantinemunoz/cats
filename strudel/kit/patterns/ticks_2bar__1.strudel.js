// @name    ticks_2bar__1
// @what    ticks A: sixteenth-note noise ticks doubling the hi-hat grid, off-beat sixteenths accented - exactly 2 bars (3.810 s) at 126 BPM, second bar varied
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.809524
// @cycles  2
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: s("white*16").hpf(8500).lpf(14000).attack(0.001).decay("[0.014 0.02]*8").sustain(0).gain("<[0.35 0.9 0.5 1]*4 [0.35 0.9 0.5 1 0.35 1 0.5 0.9 0.35 0.9 0.5 1 0.6 1 0.8 1.1]>").pan("[0.42 0.58]*8")


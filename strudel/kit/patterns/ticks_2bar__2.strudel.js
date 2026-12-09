// @name    ticks_2bar__2
// @what    ticks B: syncopated clicks (11 of 16 sixteenths) - band-passed noise tick plus a tiny sine blip on C#7 - exactly 2 bars (3.810 s) at 126 BPM, second bar varied
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.809524
// @cycles  2
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  s("white").struct("<x(11,16) x(11,16,2)>").bpf(6000).bpq(2).attack(0.001).decay(0.012).sustain(0).gain(1.6).pan(0.45),
  note("<c#7 g#7>").s("sine").struct("<x(5,16,2) x(7,16,3)>").attack(0.001).decay(0.01).sustain(0).gain(0.25).pan(0.6)
)


// @name    whoosh_short__5
// @what    short airy flick: thin high-passed noise, light
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.8
// @cycles  1
// @sync    0.095   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise, high-pass rising 1.1 kHz -> 8.2 kHz and falling back (thin, airy) (left of centre, tuned lower)
  s("white").hpf(1105).hpq(1.5).hpenv(2.9).hpattack(0.087).hpdecay(0.113).hpsustain(0).lpf(12000).attack(0.095).decay(0.105).sustain(0).gain(1.2).pan(0.25),
  // sweep: white noise, high-pass rising 1.5 kHz -> 11.5 kHz and falling back (thin, airy) (right of centre, tuned higher)
  s("white").hpf(1534).hpq(1.5).hpenv(2.9).hpattack(0.103).hpdecay(0.097).hpsustain(0).lpf(12000).attack(0.095).decay(0.105).sustain(0).gain(1.2).pan(0.75),
  // pass-by accent: a short bright burst centred on the peak (95 ms)
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.072).sustain(0).gain(0.35).late(0.02625)
).room(0.22).roomsize(0.3).roomlp(9000)

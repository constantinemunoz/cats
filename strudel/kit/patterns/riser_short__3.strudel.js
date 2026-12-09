// @name    riser_short__3
// @what    short riser, 4 hats long (0.952 s): noise swell with sixteenth then thirty-second ticks, saws rising an octave; cut at the end
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.002381
// @cycles  1
// @sync    0.952381   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: white noise for half a bar, low-pass opening 450 Hz -> 12 kHz, level rising to the cut
  s("white").clip(0.5).hpf(350).lpf(450).lpenv(4.75).lpattack(0.96).attack(0.95).sustain(1).release(0.003).gain(1.0),
  // second stage: air above 6 kHz for the last two hats
  s("white").clip(0.25).hpf(6000).lpf(14000).attack(0.475).sustain(1).release(0.003).gain(0.9).late(0.25),
  // ticks: a quarter bar of sixteenths, then a quarter bar of thirty-seconds
  s("[white*4 white*8] ~")
    .hpf(saw.fast(2).range(900, 8000)).lpf(saw.fast(2).range(2500, 15000)).attack(0.002).decay(saw.fast(2).range(0.07, 0.024)).sustain(0)
    .gain(saw.fast(2).range(0.4, 1.8)).pan(sine.range(0.3, 0.7).fast(8)),
  // tone: detuned saws rising one octave C#4 -> C#5 in one glide, low-pass opening 700 Hz -> 9 kHz
  note("c#4").s("supersaw").clip(0.5).unison(5).detune(0.3).spread(0.8).penv(12).pattack(0.952).hpf(300).lpf(700).lpenv(3.7).lpattack(0.96).attack(0.93).sustain(1).release(0.003).gain(0.5)
)


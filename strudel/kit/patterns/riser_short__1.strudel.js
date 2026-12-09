// @name    riser_short__1
// @what    short riser, 2 hats long (0.476 s): noise opening up with a thirty-second-note tremolo, saws rising an octave; cut at the end
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.52619
// @cycles  1
// @sync    0.47619   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // air: white noise, low-pass opening 500 Hz -> 12 kHz, tremolo on 32nd notes
  s("white").clip(0.25).hpf(350).lpf(500).lpenv(4.6).lpattack(0.48).attack(0.47).sustain(1).release(0.003).tremolosync(32).tremolodepth(0.6).gain(1.3),
  // second stage: air above 6 kHz for the second hat
  s("white").clip(0.125).hpf(6000).lpf(14000).attack(0.235).sustain(1).release(0.003).gain(0.9).late(0.125),
  // tone: detuned saws rising one octave C#4 -> C#5, low-pass opening 700 Hz -> 9 kHz
  note("c#4").s("supersaw").clip(0.25).unison(5).detune(0.3).spread(0.8).penv(12).pattack(0.476).hpf(300).lpf(700).lpenv(3.7).lpattack(0.48).attack(0.46).sustain(1).release(0.003).gain(0.55)
)

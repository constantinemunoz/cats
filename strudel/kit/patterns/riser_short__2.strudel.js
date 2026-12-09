// @name    riser_short__2
// @what    short riser, 3 hats long (0.714 s): six sixteenth-note pulses climbing in pitch and brightness over a noise swell; cut at the end
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.764286
// @cycles  1
// @sync    0.714286   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // swell: white noise, low-pass opening 450 Hz -> 11.5 kHz over the 3 hats (0.375 cycle), level rising to the cut
  s("white").clip(0.375).hpf(350).lpf(450).lpenv(4.7).lpattack(0.72).attack(0.71).sustain(1).release(0.003).gain(1.1),
  // second stage: air above 6 kHz for the last hat and a half
  s("white").clip(0.1875).hpf(6000).lpf(14000).attack(0.355).sustain(1).release(0.003).gain(0.9).late(0.1875),
  // pulses: six sixteenths of band-passed noise, brighter and louder each time, each one held until the next
  s("pink*16").mask("1@6 0@10").clip(0.92)
    .hpf(350).bpf(saw.fast(8/3).range(900, 6000)).bpq(2.5).attack(0.003).decay(0.05).sustain(0.55).release(0.008)
    .gain(saw.fast(8/3).range(1.2, 4.5)),
  // tone: detuned saws on the same sixteenths, a whole tone higher each time (C#4 D#4 F4 G4 A4 B4), low-pass opening
  s("supersaw*16").mask("1@6 0@10").clip(0.92)
    .note(saw.fast(8/3).range(61, 73)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.fast(8/3).range(1200, 9000)).attack(0.003).decay(0.05).sustain(0.6).release(0.008)
    .gain(saw.fast(8/3).range(0.25, 0.8))
)


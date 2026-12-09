// @name    subdrop__1
// @what    sub drop (1.1 s): sine falling two octaves C#3 -> C#1 in 0.7 s, then resting on the tonic
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.6
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: sine falling 24 semitones into C#1 (34.65 Hz), linear in pitch
  note("c#1").s("sine").penv(-24).pattack(0.7).attack(0.012).decay(1.08).sustain(0).gain(1.6),
  // octave above (ends on C#2), triangle
  note("c#2").s("triangle").penv(-24).pattack(0.7).lpf(500).attack(0.012).decay(0.95).sustain(0).gain(0.8),
  // two octaves above (ends on C#3), low-passed saw: the part of the drop a phone speaker can play
  note("c#3").s("sawtooth").penv(-24).pattack(0.7).lpf(450).attack(0.012).decay(0.85).sustain(0).gain(0.35)
)

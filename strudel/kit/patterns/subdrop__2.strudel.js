// @name    subdrop__2
// @what    sub drop (1.5 s): slow fall of one octave C#2 -> C#1 over 1.2 s, shaped for harmonics
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: sine falling 12 semitones into C#1, lightly shaped
  note("c#1").s("sine").penv(-12).pattack(1.2).attack(0.02).decay(1.48).sustain(0).shape(0.35).gain(1.2),
  // octave above (ends on C#2)
  note("c#2").s("sine").penv(-12).pattack(1.2).attack(0.02).decay(1.35).sustain(0).gain(1.0),
  // two octaves above (ends on C#3), low-passed saw
  note("c#3").s("sawtooth").penv(-12).pattack(1.2).lpf(450).attack(0.02).decay(1.25).sustain(0).gain(0.5)
)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

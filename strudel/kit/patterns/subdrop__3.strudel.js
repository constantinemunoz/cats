// @name    subdrop__3
// @what    sub drop (1.2 s), 808 style: soft thump, a fast dive of 19 semitones (G#2 -> C#1) in 0.45 s, then the tonic rings out, driven
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.7
// @cycles  1
// @sync    0   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sub: sine diving 19 semitones into C#1 in 0.45 s, driven
  note("c#1").s("sine").penv(-19).pattack(0.45).attack(0.006).decay(1.18).sustain(0).shape(0.45).gain(1.3),
  // octave above, triangle
  note("c#2").s("triangle").penv(-19).pattack(0.45).lpf(600).attack(0.006).decay(1.1).sustain(0).gain(1.3),
  // two octaves above, low-passed saw
  note("c#3").s("sawtooth").penv(-19).pattack(0.45).lpf(500).attack(0.006).decay(1.0).sustain(0).gain(0.8),
  // soft thump at the start
  s("sbd").note("c#2").decay(0.14).pdecay(0.03).penv(12).gain(0.25)
)

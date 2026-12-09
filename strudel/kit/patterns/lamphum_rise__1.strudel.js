// @name    lamphum_rise__1
// @what    electrical hum / buzz bed rising for 2 s: saw hum on C#2 + C#3 opening up, rising whine, crackle; ends at its loudest
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.05
// @cycles  1
// @sync    2   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // hum: saw on C#2 (69.3 Hz), low-pass opening 120 Hz -> 2.7 kHz, level rising for 2 s (gate 1.05 cycles = 2 s)
  note("c#2").s("sawtooth").clip(1.05).lpf(120).lpenv(4.5).lpattack(2.0).attack(1.95).sustain(1).release(0.01).gain(1.0),
  // buzz: square an octave up, band-passed, with a 60 Hz flicker
  note("c#3").s("square").clip(1.05).hpf(300).lpf(300).lpenv(3.6).lpattack(2.0).attack(1.95).sustain(1).release(0.01).tremolo(60).tremolodepth(0.5).gain(0.45),
  // whine: thin saw rising a fifth G#6 -> D#7
  note("g#6").s("sawtooth").clip(1.05).penv(7).pattack(2.0).hpf(2500).lpf(9000).attack(1.95).sustain(1).release(0.01).gain(0.12).pan(0.6),
  // fizz: crackle noise getting denser
  s("crackle*8").density(saw.range(0.02, 0.25)).hpf(1500).attack(0.001).sustain(1).release(0.005).gain(saw.range(0.3, 1.2)).pan(0.4)
)
  .mask("<1 0>")   // fires on every 2nd cycle only


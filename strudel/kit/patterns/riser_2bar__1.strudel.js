// @name    riser_2bar__1
// @what    riser, exactly 2 bars (3.810 s): noise opening up + tone climbing two octaves from C#4, stutter that speeds up with the hats (8ths, 16ths, 32nds); layers enter in stages, peak on the last instant, then silence
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 3.859524
// @cycles  2
// @sync    3.809524   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

// two cycles = two bars; the riser ends exactly on the bar line (cut there)
$: stack(
  // air: white noise for two bars, low-pass opening 400 Hz -> 12.8 kHz, level rising all the way
  s("<white ~>").slow(2).hpf(350).lpf(400).lpenv(5).lpattack(3.83).attack(3.8).sustain(1).release(0.003).gain(0.7),
  // band: pink noise through a resonant band-pass climbing 500 Hz -> 8 kHz
  s("<pink ~>").slow(2).hpf(350).bpf(500).bpq(4).bpenv(4).bpattack(3.83).attack(3.7).sustain(1).release(0.003).gain(2.2),
  // second stage: bright noise (above 4 kHz) that only enters in bar 2 and swells to the end
  s("<~ white ~ ~>").hpf(4000).lpf(13000).attack(1.9).sustain(1).release(0.003).gain(0.8).pan(0.35),
  // third stage: air (above 7 kHz) for the last half bar
  s("<~ [~ white] ~ ~>").hpf(7000).lpf(14000).attack(0.95).sustain(1).release(0.003).gain(0.9).pan(0.65),
  // stutter: noise ticks on the hi-hat grid that double up: bar 1 eighths, then sixteenths, then thirty-seconds
  s("<[white*8 [white*8 white*16]] ~>").slow(2)
    .hpf(saw.range(700, 7500).slow(2)).lpf(saw.range(2200, 15000).slow(2))
    .attack(0.002).decay(saw.range(0.11, 0.024).slow(2)).sustain(0)
    .gain(saw.range(0.25, 1.8).slow(2)).pan(sine.range(0.3, 0.7).fast(2)),
  // tone: detuned saws on the same grid, pitch climbing two octaves C#4 -> C#6 (one step per tick), low-pass opening
  s("<[supersaw*8 [supersaw*8 supersaw*16]] ~>").slow(2)
    .note(saw.range(61, 85).slow(2)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.range(700, 9000).slow(2))
    .attack(0.003).decay(saw.range(0.13, 0.027).slow(2)).sustain(0)
    .gain(saw.range(0.2, 1.0).slow(2))
)


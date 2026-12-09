// @name    riser_1bar__1
// @what    riser, exactly 1 bar (1.905 s): noise opening up + tone climbing an octave and a fifth from C#4, stutter 8ths -> 16ths -> 32nds; peak on the last instant, then silence
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 1.954762
// @cycles  1
// @sync    1.904762   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

// one cycle = one bar; the riser ends exactly on the bar line (cut there)
$: stack(
  // air: white noise, low-pass opening 450 Hz -> 12.7 kHz, level rising all the way
  s("white").hpf(350).lpf(450).lpenv(4.8).lpattack(1.92).attack(1.9).sustain(1).release(0.003).gain(0.7),
  // band: pink noise through a resonant band-pass climbing 600 Hz -> 8 kHz
  s("pink").hpf(350).bpf(600).bpq(4).bpenv(3.75).bpattack(1.92).attack(1.85).sustain(1).release(0.003).gain(2.2),
  // second stage: bright noise (above 4 kHz) entering at half the bar
  s("[~ white]").hpf(4000).lpf(13000).attack(0.95).sustain(1).release(0.003).gain(0.8).pan(0.35),
  // third stage: air (above 7 kHz) for the last quarter
  s("[~ ~ ~ white]").hpf(7000).lpf(14000).attack(0.475).sustain(1).release(0.003).gain(0.9).pan(0.65),
  // stutter on the hi-hat grid: half a bar of eighths, a quarter of sixteenths, a quarter of thirty-seconds
  s("white*4 [white*4 white*8]")
    .hpf(saw.range(800, 7500)).lpf(saw.range(2500, 15000))
    .attack(0.002).decay(saw.range(0.1, 0.024)).sustain(0)
    .gain(saw.range(0.3, 1.8)).pan(sine.range(0.3, 0.7).fast(4)),
  // tone: detuned saws on the same grid, pitch climbing C#4 -> G#5, low-pass opening
  s("supersaw*4 [supersaw*4 supersaw*8]")
    .note(saw.range(61, 80)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.range(800, 9000))
    .attack(0.003).decay(saw.range(0.12, 0.027)).sustain(0)
    .gain(saw.range(0.25, 1.0))
)


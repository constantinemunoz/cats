// @name    suckback__1
// @what    suck-back / reverse swell (0.6 s): noise swelling while a resonant band is pulled downward, stops dead
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 0.65
// @cycles  1
// @sync    0.6   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // swell: white noise, low-pass opening 300 Hz -> 9.6 kHz, level rising to the cut
  s("white").clip(0.315).hpf(250).lpf(300).lpenv(5).lpattack(0.6).attack(0.6).sustain(1).release(0.002).gain(1.0),
  // pull: pink noise through a resonant band-pass falling 12 kHz -> 1.5 kHz (the 'sucked in' motion)
  s("pink").clip(0.315).hpf(250).bpf(1500).bpq(5).bpenv(-3).bpattack(0.6).attack(0.58).sustain(1).release(0.002).gain(2.6),
  // last stage: full-band noise rushing in over the final 150 ms
  s("white").clip(0.07875).hpf(600).lpf(13000).attack(0.15).sustain(1).release(0.002).gain(1.0).late(0.23625)
)

// @name    neonhum_loop__1
// @what    steady quiet neon hum, 2.000 s seamless loop: saw hum on 69.5 Hz (C#2) + 139 Hz buzz, soft filtered noise; every component repeats exactly every 2 s
// @cps     0.5   (1 cycle = 2 s)
// @seconds 6.5
// @cycles  4
// @sync    0   (seconds from the start of the cycle to the sync point)
// cps 0.5 here: 1 cycle = 2 s, so the tremolo (12 per cycle = 6 Hz) is periodic in the loop.
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.5)

// one long note; the loop is the stretch from 4 s to 6 s of it (cycle 2), when the reverb has settled.
// 69.5 Hz, 139 Hz, 6 Hz and Strudel's 2-second noise buffer all repeat exactly every 2 s, so the loop is seamless.
$: stack(
  // hum: saw on 69.5 Hz (C#2 +5 cents - the song's bass sits at 69.5 Hz), low-passed
  s("<sawtooth ~ ~ ~>").slow(4).freq(69.5).lpf(420).attack(0.3).sustain(1).release(0.2).gain(0.8),
  // buzz: square on 139 Hz, band-limited, with a slow 6 Hz shimmer in level
  s("<square ~ ~ ~>").slow(4).freq(139).hpf(500).lpf(3200).attack(0.3).sustain(1).release(0.2).tremolosync(12).tremolodepth(0.25).gain(0.2).pan(0.42),
  // tube noise: band-passed pink noise around 5 kHz
  s("<pink ~ ~ ~>").slow(4).bpf(5000).bpq(1.2).attack(0.3).sustain(1).release(0.2).gain(0.5).pan(0.6)
).room(0.15).roomsize(0.5)


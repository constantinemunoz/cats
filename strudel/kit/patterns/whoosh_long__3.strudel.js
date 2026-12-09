// @name    whoosh_long__3
// @what    long build whoosh (1.1 s) with phaser and a sixteenth-note flutter, pass-by at 0.85 s
// @cps     0.525   (1 cycle = 1 bar at 126 BPM, the tempo of the song)
// @seconds 2.2
// @cycles  1
// @sync    0.85   (seconds from the start of the cycle to the sync point)
// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.
setcps(0.525)

$: stack(
  // sweep: white noise, band-pass 340 Hz -> 5.4 kHz with a phaser moving through it (left of centre)
  s("white").hpf(320).bpf(340).bpq(2.5).bpenv(4).bpattack(0.842).bpdecay(0.25).bpsustain(0).lpf(12000).attack(0.85).decay(0.25).sustain(0).phaser(2).phaserdepth(0.7).gain(1.4).pan(0.25),
  // the same sweep tuned higher (right of centre)
  s("white").hpf(320).bpf(472).bpq(2.5).bpenv(4).bpattack(0.858).bpdecay(0.25).bpsustain(0).lpf(12000).attack(0.85).decay(0.25).sustain(0).phaser(2).phaserdepth(0.7).gain(1.4).pan(0.75),
  // flutter: pink noise bed with a tremolo on sixteenth notes of the song (8.4 Hz)
  s("pink").hpf(320).lpf(180).lpenv(4.6).lpattack(0.8).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.8).decay(0.28).sustain(0).tremolosync(16).tremoloshape("tri").tremolodepth(0.7).gain(1.0),
  // second stage: air above 4 kHz entering at 0.45 s
  s("white").hpf(4000).lpf(13000).attack(0.4).decay(0.16).sustain(0).gain(0.9).late(0.23625),
  // pass-by accent at 0.85 s
  s("white").hpf(2500).lpf(12000).attack(0.045).decay(0.08).sustain(0).gain(0.6).late(0.422625)
).room(0.25).roomsize(0.8).roomlp(9000)
  .mask("<1 0>")   // let the tail ring out: fires on every 2nd cycle only

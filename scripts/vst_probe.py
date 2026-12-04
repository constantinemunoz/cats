"""vst_probe.py plugin.vst3 [out.json] : load one plugin without a window, list its parameters, pass a test signal through it."""
import sys, json, time
import numpy as np
import pedalboard
t0 = time.time()
p = pedalboard.load_plugin(sys.argv[1])
info = dict(name=getattr(p, "name", "?"), load_s=round(time.time() - t0, 2), is_effect=getattr(p, "is_effect", None),
            latency=getattr(p, "reported_latency_samples", None), params={})
for k, v in p.parameters.items():
    try:
        info["params"][k] = dict(label=v.name, value=str(v.string_value), raw=float(v.raw_value), units=str(getattr(v, "units", "")),
                                 range=[str(x) for x in (v.range or ())][:3], n_valid=len(getattr(v, "valid_values", []) or []))
    except Exception as e:
        info["params"][k] = dict(error=str(e))
SR = 48000
rng = np.random.RandomState(1)
x = (rng.standard_normal((2, SR // 2)) * 0.1).astype(np.float32)
x[:, :2400] = 0
x[:, 2400] = 0.9
y = p.process(x, SR, reset=True)
info["out_rms_db"] = float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12))
info["in_rms_db"] = float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12))
info["click_at"] = int(np.argmax(np.abs(y[0, :6000])))
print(f"{info['name']}: loaded in {info['load_s']} s, {len(info['params'])} params, latency {info['latency']}, in {info['in_rms_db']:.1f} dB -> out {info['out_rms_db']:.1f} dB, click at sample {info['click_at']} (sent at 2400)")
if len(sys.argv) > 2:
    json.dump(info, open(sys.argv[2], "w"), indent=1)

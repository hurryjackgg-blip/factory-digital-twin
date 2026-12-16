import bpy, sys, os, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
dirp, pa_pref, pb_pref, tags_csv, out_json = argv[0], argv[1], argv[2], argv[3], argv[4]
tags = [t for t in tags_csv.split(",") if t]

def load(p):
    img = bpy.data.images.load(p)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[:, :, :3].copy()
    bpy.data.images.remove(img)
    return a

rows = {}
for tag in tags:
    fa = os.path.join(dirp, pa_pref + "_" + tag + ".png")
    fb = os.path.join(dirp, pb_pref + "_" + tag + ".png")
    if not (os.path.exists(fa) and os.path.exists(fb)):
        rows[tag] = {"missing": [os.path.exists(fa), os.path.exists(fb)]}
        continue
    A = load(fa) * 255.0
    B = load(fb) * 255.0
    if A.shape != B.shape:
        rows[tag] = {"shape": [list(A.shape), list(B.shape)]}
        continue
    d = np.abs(A - B)
    px = d.mean(axis=2)
    rows[tag] = {
        "mean_abs_255": round(float(d.mean()), 2),
        "frac_px_mean_gt8_pct": round(float((px > 8).mean()) * 100.0, 1),
        "frac_px_anych_gt8_pct": round(float((d.max(axis=2) > 8).mean()) * 100.0, 1),
    }
with open(out_json, "w", encoding="utf-8") as fh:
    json.dump({"dir": dirp, "a": pa_pref, "b": pb_pref, "rows": rows}, fh, ensure_ascii=False, indent=1)
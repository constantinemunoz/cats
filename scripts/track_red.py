"""track_red.py  where a red jersey is, frame by frame (for positioning a shot inside a split-screen strip; not a matte).
Mean-shift on the red pixels inside a window around the last position."""
import subprocess, numpy as np, cv2


def read(path, i0, n, w=1080, h=1920):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "select='between(n" + chr(92) + ",%d" % i0 + chr(92) + ",%d)'" % (i0 + n - 1),
                          "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def track(path, i0, n, seed, win=(230, 330), smooth=5):
    fr = read(path, i0, n)
    x, y = seed
    out = []
    for im in fr:
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        m = (((hsv[..., 0] < 8) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 110) & (hsv[..., 2] > 80)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        for _ in range(4):
            x0, x1, y0, y1 = int(max(0, x - win[0])), int(min(1080, x + win[0])), int(max(0, y - win[1])), int(min(1920, y + win[1]))
            ys, xs = np.nonzero(m[y0:y1, x0:x1])
            if len(xs) < 400:
                break
            x, y = x0 + xs.mean(), y0 + ys.mean()
        out.append([x, y])
    a = np.array(out)
    k = np.ones(smooth) / smooth
    pad = np.pad(a, ((smooth // 2, smooth // 2), (0, 0)), mode="edge")
    a = np.stack([np.convolve(pad[:, i], k, mode="valid") for i in (0, 1)], axis=1)
    return [[round(float(u), 1), round(float(v), 1)] for u, v in a]


if __name__ == "__main__":
    import sys, json
    print(json.dumps(track(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), (float(sys.argv[4]), float(sys.argv[5])))))

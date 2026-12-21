"""anime-whisper (litagin/anime-whisper, trained on anime voice acting) over work/audio/voices, CPU, ONE model.
Uses another project's Python environment and model files READ-ONLY (offline, loaded from the folder):
  "<Gunbuster PCE>/work/hf_env/Scripts/python" -X utf8 tools/asr_hf.py MODEL_FOLDER OUTDIR
Writes OUTDIR/<clip>.txt. Long clips are cut at quiet moments into pieces of at most 25 s."""
import glob
import os
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import pipeline  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
torch.set_num_threads(max(1, (os.cpu_count() or 4) // 2))
model, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
kw = dict(language="Japanese", do_sample=False, num_beams=5, no_repeat_ngram_size=5, max_new_tokens=128)
p = pipeline("automatic-speech-recognition", model=model, device="cpu", dtype=torch.float32)


def cut(y, most=16000 * 25, least=16000 * 12):
    """Pieces of at most 25 s, each cut at the quietest 0.2 s between 12 and 25 s."""
    out = []
    while len(y) > most:
        w = 3200
        e = [float(np.abs(y[i:i + w]).mean()) for i in range(least, most - w, 800)]
        at = least + 800 * int(np.argmin(e)) + w // 2
        out.append(y[:at])
        y = y[at:]
    return out + [y]


for f in sorted(glob.glob(os.path.join(ROOT, "work", "audio", "voices", "*.wav"))):
    dst = os.path.join(out, os.path.basename(f)[:-4] + ".txt")
    if os.path.exists(dst):
        continue
    y, _ = librosa.load(f, sr=16000, mono=True)
    parts = []
    for piece in cut(y):
        c = np.concatenate([np.zeros(8000, np.float32), piece, np.zeros(8000, np.float32)])
        parts.append(p(c, generate_kwargs=kw)["text"].strip())
    t = " / ".join(parts)
    open(dst, "w", encoding="utf-8").write(t + "\n")
    print(os.path.basename(f), t, flush=True)

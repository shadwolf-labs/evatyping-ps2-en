r"""Start times of each subtitle line inside a voice clip -> script/subtimes.tsv (read by tools/subs.py).

  python -X utf8 tools/subtimes.py        (numpy; no -I)

A clip's English (script/voices.tsv column 3) is split into lines at "|". Line 1 starts at 0.
Clips in script/subanchors.tsv name the Japanese words where each later line starts: that point is timed from
Whisper large-v3's word times (work/asr/large-v3/*.json; found in Whisper's text, else placed by its share of
the Japanese) and moved to the end of a pause within 0.6 s (nearest, longer pauses preferred).
Other clips: each later line starts at a pause in the recording (work/audio/voices/NNN_NAME.wav): the pauses are found from the loudness
(20 ms steps, quieter than 6% of the clip's loud level for at least 120 ms), and the pause chosen for each line
is the one nearest to where it would fall if the talking were spread by the English line lengths (in order,
best overall fit). The time used is just before the next speech starts (pause end - 60 ms).
Lines in script/subtimes_fix.tsv (clip <TAB> ms,ms,...) override the result.
"""
import glob
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
VOICES = os.path.join(REPO, "script", "voices.tsv")
OUT = os.path.join(REPO, "script", "subtimes.tsv")
FIX = os.path.join(REPO, "script", "subtimes_fix.tsv")
WAVS = os.path.join(REPO, "work", "audio", "voices")
STEP = 0.02


def pauses(path):
    w = wave.open(path)
    sr, n = w.getframerate(), w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
    hop = int(sr * STEP)
    k = len(a) // hop
    rms = np.sqrt((a[:k * hop].reshape(k, hop) ** 2).mean(axis=1) + 1e-9)
    loud = np.percentile(rms, 90)
    quiet = rms < loud * 0.06
    voiced = np.where(~quiet)[0]
    if len(voiced) == 0:
        return [], 0, 0
    first, last = voiced[0], voiced[-1]
    out, i = [], first
    while i <= last:
        if quiet[i]:
            j = i
            while j <= last and quiet[j]:
                j += 1
            if (j - i) * STEP >= 0.12:
                out.append((i * STEP, j * STEP))
            i = j
        else:
            i += 1
    return out, first * STEP, (last + 1) * STEP


def jp_lens(jp, k):
    """Japanese sentence lengths if the Japanese splits into exactly k sentences, else None."""
    import re
    jp = re.sub(r"\[[^]]*\]", "", jp)
    parts = [x for x in re.split(r"(?<=[。？！?!…])", jp) if x.strip()]
    if len(parts) != k:
        return None
    return [len(x) for x in parts]


def fit(lines, ps, t0, t1, jp=""):
    """Choose len(lines)-1 pauses in order, nearest to the length-based targets (longer pauses preferred)."""
    k = len(lines) - 1
    if k == 0:
        return [0]
    lens = jp_lens(jp, len(lines)) or [len(x) for x in lines]
    tot = float(sum(lens))
    targets, acc = [], 0
    for L in lens[:-1]:
        acc += L
        targets.append(t0 + (t1 - t0) * acc / tot)
    cand = [p[1] for p in ps]           # speech restarts at the pause end
    plen = [p[1] - p[0] for p in ps]
    if len(cand) < k:
        return [0] + [int(t * 1000) for t in targets]
    INF = 1e18
    m = len(cand)
    # dp[i][j]: best cost placing first i splits using candidates < j
    best = [[INF] * (m + 1) for _ in range(k + 1)]
    pick = [[None] * (m + 1) for _ in range(k + 1)]
    for j in range(m + 1):
        best[0][j] = 0.0
    for i in range(1, k + 1):
        for j in range(1, m + 1):
            best[i][j] = best[i][j - 1]
            pick[i][j] = pick[i][j - 1]
            c = best[i - 1][j - 1] + (cand[j - 1] - targets[i - 1]) ** 2 / min(plen[j - 1], 1.0)
            if c < best[i][j]:
                best[i][j] = c
                pick[i][j] = j - 1
    chosen, j = [], m
    for i in range(k, 0, -1):
        jj = pick[i][j]
        chosen.append(jj)
        j = jj
    chosen.reverse()
    return [0] + [max(0, int((cand[c] - 0.06) * 1000)) for c in chosen]


ANCHORS = os.path.join(REPO, "script", "subanchors.tsv")
ASR = os.path.join(REPO, "work", "asr", "large-v3")


def char_times(n, name):
    import json
    j = json.load(open(os.path.join(ASR, "%03d_%s.json" % (n, name)), encoding="utf-8"))
    text, times = "", []
    for sg in j["segments"]:
        for w in sg.get("words") or [{"word": sg["text"], "start": sg["start"], "end": sg["end"]}]:
            t = w["word"]
            for i, _ in enumerate(t):
                times.append(w["start"] + (w["end"] - w["start"]) * i / max(1, len(t)))
            text += t
    return text, times


def anchored(n, name, jp, anchors, ps):
    text, times = char_times(n, name)
    out = [0]
    for a in anchors:
        k = text.find(a)
        if k < 0:
            i = jp.find(a)
            if i < 0:
                raise SystemExit("anchor %r not in the Japanese of %s" % (a, name))
            k = int(len(text) * i / len(jp))
            print("  %s: %r not in Whisper text, placed by share" % (name, a))
        t = times[min(k, len(times) - 1)]
        near = [p for p in ps if abs(p[1] - t) <= 0.6 and p[1] * 1000 > out[-1] + 500]
        if near:            # nearest pause end, longer pauses preferred (1 s of pause = 1 s nearer)
            t = min(near, key=lambda p: abs(p[1] - t) - min(p[1] - p[0], 1.0))[1]
        ms = max(out[-1] + 500, int((t - 0.06) * 1000))
        out.append(ms)
    return out


def main():
    anchors = {}
    for l in open(ANCHORS, encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            a, b = l.rstrip("\n").split("\t")[:2]
            anchors[a] = b.split("|")
    rows = [l.rstrip("\n").split("\t") for l in open(VOICES, encoding="utf-8")][1:]
    fixes = {}
    if os.path.exists(FIX):
        for l in open(FIX, encoding="utf-8"):
            if l.strip() and not l.startswith("#"):
                a, b = l.rstrip("\n").split("\t")[:2]
                fixes[a] = b
    out = ["# clip\tstart ms of each subtitle line (tools/subtimes.py; overrides in subtimes_fix.tsv)"]
    for n, r in enumerate(rows):
        name, en = r[0], (r[2] if len(r) > 2 else "")
        if not en.strip():
            continue
        lines = [x.strip() for x in en.split("|")]
        if name in fixes:
            out.append("%s\t%s" % (name, fixes[name]))
            continue
        path = glob.glob(os.path.join(WAVS, "%03d_%s.wav" % (n, name)))
        if not path:
            raise SystemExit("no wav for %s" % name)
        ps, t0, t1 = pauses(path[0])
        if name in anchors:
            if len(anchors[name]) != len(lines) - 1:
                raise SystemExit("%s: %d lines but %d anchors" % (name, len(lines), len(anchors[name])))
            t = anchored(n, name, r[1], anchors[name], ps)
        else:
            t = fit(lines, ps, t0, t1, r[1])
        out.append("%s\t%s" % (name, ",".join(str(x) for x in t)))
        if len(lines) > 1:
            print("%s %5.1fs  %s" % (name, t1, " ".join("%.1f" % (x / 1000) for x in t)))
    open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())

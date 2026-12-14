"""Build the timed English master and study audio. KOKORO_DIR contains Kokoro v1 weights."""

from pathlib import Path
import os
import json
import numpy as np
import soundfile as sf
import subprocess
import imageio_ffmpeg
import hashlib
from kokoro_onnx import Kokoro

os.chdir(Path(__file__).resolve().parent)
Path("cache").mkdir(exist_ok=True)
model = Path(os.environ["KOKORO_DIR"])
k = Kokoro(str(model / "kokoro-v1.0.onnx"), str(model / "voices-v1.0.bin"))
voice = "af_heart"
assert voice in k.get_voices()
scenes = [
    [
        "The cell cycle",
        "A dividing body cell",
        [
            "How does one skin cell give rise to two cells, each with a complete set of chromosomes?",
            "The cell grows, copies its DNA, and then distributes the copies.",
            "Follow four chromosomes in this model. A typical human body cell has forty-six.",
        ],
    ],
    [
        "Growth in G1",
        "Interphase",
        [
            "Most of the cycle is spent in interphase. The cell is active throughout this time.",
            "During the first gap phase, called G1, the cell grows and makes proteins and organelles.",
            "Inside the nucleus, the DNA is loosely packed as chromatin.",
            "Signals help regulate whether the cell continues toward division. Some cells leave the cycle and enter a resting state called G0.",
        ],
    ],
    [
        "Copy and prepare",
        "Interphase • S and G2",
        [
            "During S phase, the cell copies its DNA. Each chromosome now consists of two sister chromatids.",
            "The amount of DNA doubles. Our model still has four chromosomes, now with eight chromatids in all.",
            "During G2, growth continues and the cell prepares for division.",
            "A checkpoint can delay entry into mitosis if copying is incomplete or the DNA is damaged.",
        ],
    ],
    [
        "Prophase",
        "Mitosis • condensation",
        [
            "As mitosis begins, the chromatin condenses into distinct chromosomes.",
            "Each duplicated chromosome has two sisters joined most closely at the centromere.",
            "The centrosomes move apart as the spindle forms. The nucleolus fades and the nuclear envelope breaks down.",
            "Spindle fibers attach to structures called kinetochores at the centromeres.",
        ],
    ],
    [
        "Metaphase",
        "Mitosis • alignment",
        [
            "The duplicated chromosomes line up midway between the two spindle poles.",
            "Look at one chromosome. Its sister chromatids are attached to fibers from opposite poles.",
            "The spindle checkpoint can delay separation if a kinetochore is unattached.",
            "With proper attachments, the cell can move into anaphase.",
        ],
    ],
    [
        "Anaphase",
        "Mitosis • separation",
        [
            "The links holding the sister chromatids together are released.",
            "As soon as the sisters separate, each one counts as an individual chromosome.",
            "Spindle fibers shorten as one complete set moves toward each pole. The cell elongates.",
            "Late in anaphase, the cell surface begins to pinch inward. Cytokinesis has started.",
        ],
    ],
    [
        "Telophase",
        "Mitosis • two nuclei",
        [
            "At opposite ends of the cell, two sets of four chromosomes have arrived.",
            "A nuclear envelope forms around each set. The spindle disassembles.",
            "Chromosomes loosen back into chromatin, and nucleoli reappear.",
            "Mitosis has divided the nuclear material. The two nuclei still share some cytoplasm.",
        ],
    ],
    [
        "Cytokinesis",
        "Cytoplasmic division",
        [
            "In this animal cell, a ring of actin and myosin tightens beneath the membrane.",
            "The indentation, called a cleavage furrow, deepens until only a narrow bridge remains.",
            "The bridge separates. Each daughter cell has one nucleus and a complete set of four chromosomes in our model.",
            "Remember the distinction. DNA was copied during interphase, the copies separated during mitosis, and cytokinesis divided the cytoplasm.",
        ],
    ],
]
experiments = [
    "A checkpoint can delay entry into mitosis while DNA copying is incomplete. Dividing too early could leave a daughter cell without some genetic information.",
    "If one kinetochore remains unattached, the spindle checkpoint can hold the cell in mitosis. This delay gives the spindle time to establish the missing connection.",
    "If the nuclei divide but the cytoplasm fails to separate, one cell can contain two nuclei. Mitosis and cytokinesis describe different events.",
]


def speak(s):
    for a, b in [
        ("DNA", "D N A"),
        ("RNA", "R N A"),
        ("G0", "G zero"),
        ("G1", "G one"),
        ("G2", "G two"),
        ("A, G, T, C", "ay, gee, tee, see"),
        ("T, C, A, G", "tee, see, ay, gee"),
    ]:
        s = s.replace(a, b)
    file = Path("cache/" + hashlib.sha256((voice + s).encode()).hexdigest()[:14] + ".wav")
    if not file.exists():
        x, sr = k.create(s, voice=voice, lang="en-us", speed=1.02)
        assert sr == 24000
        x = x / max(0.01, np.max(abs(x))) * 0.83
        sf.write(file, x, sr)
    return sf.read(file, dtype="float32")[0]


def stamp(t):
    ms = round(t * 1000)
    return f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


parts = []
cues = []
chapters = []
n = 0


def add(x):
    global n
    parts.append(x)
    n += len(x)


def delay(t):
    add(np.zeros(int(24000 * t), np.float32))


for i, (title, loc, lines) in enumerate(scenes):
    chapter = dict(title=title, loc=loc, start=n / 24000, lines=[])
    delay(0.65 if i else 1)
    for s in lines:
        start = n / 24000
        x = speak(s)
        add(x)
        end = n / 24000
        print(round(start, 2), round(end - start, 1), s, flush=True)
        chapter["lines"].append([start, end, s])
        import textwrap

        chunks = textwrap.wrap(s, 39, break_long_words=False)
        if len(chunks) > 2:
            j = min(range(1, len(s)), key=lambda j: abs(j - len(s) / 2) if s[j] == " " else 999)
            chunks = [s[:j], s[j + 1 :]]
        else:
            chunks = [s]
        t = start
        for ix, a in enumerate(chunks):
            stop = end + 0.14 if ix == len(chunks) - 1 else start + (end - start) * len(a) / len(s)
            if len(a) > 41:
                mid = min([j for j, c in enumerate(a) if c == " "], key=lambda j: abs(j - len(a) / 2))
                a = a[:mid] + "\n" + a[mid + 1 :]
            cues.append(f"{stamp(t)} --> {stamp(stop)}\n" + a)
            t = stop
        delay(0.38)
    delay(0.52)
    chapter["end"] = n / 24000
    chapters.append(chapter)
delay(4)
sf.write("cache/voice.wav", np.concatenate(parts), 24000)
Path("cache/scenes.json").write_text(json.dumps(chapters, indent=2))
Path("../app/data.js").write_text(
    "const chapters=" + json.dumps(chapters) + ";\nconst cases=" + json.dumps(experiments) + ";\n"
)
Path("../app/media/English.vtt").write_text("WEBVTT\n\n" + "\n\n".join(cues) + "\n", encoding="utf8")
for i, s in enumerate(experiments):
    x = np.concatenate([np.r_[speak(a + "."), np.zeros(9000)] for a in s[:-1].split(". ")])
    sf.write(f"cache/case{i}.wav", x, 24000)
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-i",
            f"cache/case{i}.wav",
            f"../app/media/case{i}.mp3",
        ],
        check=True,
    )

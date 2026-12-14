# Cell Cycle handoff

## Six-lesson navigation · December 14, 2026

[Production](https://dr-garcia-cell-cycle.netlify.app/) · [GitHub](https://github.com/victogarcia4/dr-garcia-cell-cycle) · [Release snapshot](https://6b2028ae901af71aede619b7--dr-garcia-cell-cycle.netlify.app/)

[Chapter 4 Metabolism](https://dr-garcia-chapter-4.netlify.app/) lists five lessons including [DNA Replication](https://dr-garcia-dna-replication.netlify.app/). [Cell Cycle](https://dr-garcia-cell-cycle.netlify.app/) belongs to Chapter 3. Each lesson header links to the other five lessons and the Chapter 4 home. The current page is marked.

The instructor portrait is 30% smaller in both dimensions in the footer (4.9 rem) and closing credits (161 pixels at 1080p). The current master and upload ZIP stay local. The repository contains the 720p web video and source.

| Current file | Bytes | SHA-256 |
| --- | ---: | --- |
| `Video/Cell Cycle.mp4` | 186,591,979 | `b569c3ab3380755bd2e94e071dd9f41d33210f6c5338abf8478c85e07f01cdc6` |
| `app/media/cell-cycle.mp4` | 47,590,493 | `1fb2dd8ea19be687e555c2fcb0f8b1158afeaa0e432777966b02f42c49ba4fc9` |

The `cell-cycle-netlify.zip` archive was rebuilt and checked against the app files. Chrome checks covered link targets, keyboard focus, a 320 to 1366 pixel viewport range, 200% text, extra letter spacing and high contrast. Human review of the science, speech, captions, screen reader behavior and physical mobile devices remains open.

## Lesson

Follow a model animal cell through interphase, mitosis and cytokinesis. Count chromosomes and chromatids as the cell divides. The instructor’s `Cell/Ch 03.docx.doc.md`, section 3.4, and `Cell/Shier_Holes_HumanA&P_15e_Chap003_PPT.pptx`, slides 36–42, guide the stage names and timing. See [The Events of M Phase](https://www.ncbi.nlm.nih.gov/sites/books/NBK9958/). See [plan.md](plan.md) for the scene sequence. Local teaching materials were used for alignment and remain outside the release.

The Desktop folder is `Cell Cycle`. Keep a separate backup of `Video/Cell Cycle.mp4`, the matching .en.vtt and the .txt transcript. The 1080p master runs 3:04 (4,412 frames at 24 fps) and includes eight chapters, credits, English subtitles and AAC audio. The browser uses external captions in `app/media/English.vtt` and chapter data in `app/data.js`. The 50 cues match the spoken script. The full video streams decoded at both resolutions. Local Chrome checks covered playback, caption display, chapter navigation, jump links in the transcript, still-frame listening mode, the guided activity, eight structures, three scenario recordings and a five-question quiz.

## Maintenance

Netlify serves `app` directly. This release was deployed with the CLI. For an update, push the source to main and deploy from this folder using the linked project. The ZIP is an alternate upload. Preview with `python production/preview.py` at http://127.0.0.1:4512/.

To regenerate the film on the production Windows machine, install the Python requirements, provide OpenGL 3.3, and set KOKORO_DIR to the directory containing kokoro-v1.0.onnx and voices-v1.0.bin. Kokoro supplies US English synthetic voice af_heart. The models are original teaching illustrations. Course slides, local caches and voice weights stay outside Git.

```powershell
python -m pip install -r production/requirements.txt
python -X utf8 production/voice.py
python -X utf8 production/movie.py
python -X utf8 production/movie.py render
python -X utf8 production/package.py
python -X utf8 production/archive.py
```

The first movie command renders previews. After changing narration, review the timing of the visuals, still frames, activity jumps, captions, two transcripts, displayed duration and checksums. Before publishing, confirm the project is `dr-garcia-cell-cycle`. Use `netlify deploy --site ca7ed632-a8b8-443b-8212-3503f1b3b91b --dir app --no-build --prod` and verify the production page, captions and video seeking.

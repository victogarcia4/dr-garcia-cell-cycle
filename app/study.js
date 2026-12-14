"use strict";
const $ = (id) => document.getElementById(id);
const video = $("film"),
  sound = $("listen"),
  experiment = $("explain");
let player = video,
  current = -1,
  shortcuts = true;
try {
  shortcuts = localStorage.getItem("cell-cycle-keys") !== "off";
} catch {}
// Browsers commonly block external caption requests under file://.
if (location.protocol === "file:" && typeof VTTCue === "function") {
  const track = video.querySelector("track");
  track.remove();
  const local = video.addTextTrack("captions", "English", "en");
  local.mode = "hidden";
  for (const ch of chapters)
    for (const [start, end, text] of ch.lines)
      local.addCue(new VTTCue(start, end + 0.14, text));
}
const slides = [
  "cover",
  "growth",
  "copy",
  "prophase",
  "metaphase",
  "anaphase",
  "telophase",
  "cytokinesis",
];
const descriptions = [
  "Four duplicated chromosomes line up between two spindle poles. The film rewinds to a growing cell.",
  "The cell grows around a violet nucleus filled with four loose strands of chromatin.",
  "The four threads double into four pairs. Two centrosomes appear beside the nucleus.",
  "Four X-shaped chromosomes condense. The nuclear envelope breaks down as the two poles move apart.",
  "Four duplicated chromosomes align at the middle. Spindle fibers connect the sisters to opposite poles.",
  "Each set of four moves to a different pole. The cell lengthens and begins to pinch in at its middle.",
  "Two envelopes surround the separated sets. The chromosomes loosen into threads and the furrow deepens.",
  "A contractile ring narrows the bridge until two daughter cells separate. Each nucleus contains four chromosomes.",
];
const stamp = (t) =>
  String(Math.floor(t / 60)).padStart(2, "0") +
  ":" +
  String(Math.floor(t % 60)).padStart(2, "0");
const press = (el, b) => el.setAttribute("aria-pressed", String(b));
$("chapters").innerHTML = chapters
  .map(
    (ch, i) =>
      "<button><b>0" +
      (i + 1) +
      "</b><span>" +
      ch.title +
      "</span><time>" +
      stamp(ch.start) +
      "</time></button>",
  )
  .join("");
const buttons = [...$("chapters").children];
buttons.forEach(
  (b, i) => (b.onclick = () => jump(chapters[i].start + 0.46, !player.paused)),
);
function update() {
  const t = player.currentTime;
  const n = Math.max(
    0,
    chapters.findLastIndex((ch) => ch.start <= t),
  );
  const ch = chapters[n];
  if (n !== current) {
    buttons.forEach((b, i) => b.setAttribute("aria-current", String(i === n)));
    $("where").textContent = "0" + (n + 1) + "  /  " + ch.loc;
    const still = $("still").querySelector("img");
    still.src = "media/" + slides[n] + ".jpg";
    still.alt = descriptions[n];
    current = n;
  }
  const phrase = ch.lines.findLast((l) => l[0] <= t);
  $("words").textContent =
    t >= ch.end
      ? "Created by Dr. Victor Garcia Martinez, MSN-FNP, RN · Lone Star College-North Harris"
      : phrase?.[2] || descriptions[n];
  $("watch").textContent = player.ended
    ? "Replay journey"
    : player.paused
      ? "Play journey"
      : "Pause journey";
}
function toggle() {
  if (player.paused)
    player.play().catch(() => {
      $("words").textContent = "Use the media controls to start playback.";
    });
  else player.pause();
}
function jump(t, resume = false, focus = false) {
  experiment.pause();
  player.pause();
  player.currentTime = t;
  update();
  if (resume) toggle();
  if (focus) {
    $("journey").focus();
    $("journey").scrollIntoView({ block: "start" });
  }
}
function mode(reduce) {
  const next = reduce ? sound : video;
  if (next === player) return;
  player.pause();
  const t = player.currentTime;
  next.preload = "metadata";
  next.volume = player.volume;
  next.muted = player.muted;
  next.playbackRate = player.playbackRate;
  next.currentTime = t;
  player = next;
  video.hidden = reduce;
  $("still").hidden = !reduce;
  press($("motion"), reduce);
  $("cc").hidden = reduce;
  update();
}
$("watch").onclick = toggle;
$("motion").onclick = () => mode(player === video);
document.addEventListener("lsc-accessibility-change", (e) =>
  mode(e.detail.reduceMotion),
);
mode(window.LSCAccessibility?.prefersReducedMotion() || false);
for (const el of [sound, video]) {
  for (const ev of ["play", "timeupdate", "pause", "ended", "seeked"])
    el.addEventListener(ev, () => {
      if (el === player) update();
    });
  el.onplay = () => experiment.pause();
  el.onratechange = () => {
    if (el === player) {
      $("rate").value = el.playbackRate + "×";
      experiment.playbackRate = el.playbackRate;
    }
  };
  el.onvolumechange = () => {
    experiment.volume = el.volume;
    experiment.muted = el.muted;
  };
}
experiment.onplay = () => player.pause();
$("rate").onchange = () =>
  (player.defaultPlaybackRate = player.playbackRate =
    parseFloat($("rate").value));
function captions() {
  const track = video.textTracks[0];
  track.mode = track.mode === "showing" ? "disabled" : "showing";
  press($("cc"), track.mode === "showing");
}
$("cc").onclick = captions;
video.textTracks.onchange = () =>
  press($("cc"), video.textTracks[0].mode === "showing");
update();
function showDialog(script) {
  player.pause();
  experiment.pause();
  $("dialogtitle").textContent = script ? "Transcript" : "Keyboard shortcuts";
  $("inside").innerHTML = script
    ? '<a href="transcript.txt">Descriptive transcript</a>' +
      chapters
        .map(
          (ch, i) =>
            "<h3>" +
            ch.title +
            '</h3><p class="muted">' +
            descriptions[i] +
            "</p>" +
            ch.lines
              .map(
                ([t, end, s]) =>
                  '<button data-sec="' +
                  t +
                  '"><time>' +
                  stamp(t) +
                  "</time>" +
                  s +
                  "</button>",
              )
              .join(""),
        )
        .join("")
    : "<p><b>K</b> plays or pauses the journey.</p><p><b>J</b> goes back 10 seconds. <b>L</b> skips ahead 10 seconds.</p><p><b>C</b> toggles video captions.</p><p><b>T</b> opens the transcript. Select a line to hear it.</p><p><b>Alt + A</b> opens accessibility preferences.</p><p><b>Escape</b> closes a dialog.</p><p>These shortcuts are active outside media controls, form fields and dialogs.</p>";
  if (!script) {
    const label = document.createElement("label"),
      checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = shortcuts;
    checkbox.onchange = () => {
      shortcuts = checkbox.checked;
      try {
        localStorage.setItem("cell-cycle-keys", shortcuts ? "on" : "off");
      } catch {}
    };
    label.append(checkbox, "Enable single-letter shortcuts");
    $("inside").prepend(label);
  }
  $("modal").showModal();
  $("modal").scrollTop = 0;
}
$("inside").onclick = (e) => {
  const b = e.target.closest("[data-sec]");
  if (b) {
    $("modal").close();
    jump(+b.dataset.sec, true, true);
  }
};
$("script").onclick = () => showDialog(true);
$("keys").onclick = () => showDialog(false);
$("close").onclick = () => $("modal").close();
document.addEventListener("keydown", (e) => {
  if (
    !shortcuts ||
    e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    document.querySelector("dialog[open]") ||
    e.target.closest("input,select,audio,video,textarea")
  )
    return;
  const key = e.key.toLowerCase();
  if (key === "k") toggle();
  if (key === "j" || key === "l")
    jump(
      Math.max(
        0,
        Math.min(
          player.duration || 183.85,
          player.currentTime + (key === "j" ? -10 : 10),
        ),
      ),
      !player.paused,
    );
  if (key === "c" && player === video) captions();
  if (key === "t") showDialog(true);
});
const features = [
  [
    "Chromatin",
    "growth",
    45,
    43,
    "DNA and associated proteins fill the nucleus. A chromosome exists even when it is difficult to see.",
    18,
  ],
  [
    "Centrosomes",
    "copy",
    36,
    44,
    "The duplicated centrosomes organize spindle microtubules as the cell enters mitosis.",
    42,
  ],
  [
    "Sister chromatids",
    "prophase",
    56,
    36,
    "Two joined copies form one duplicated chromosome.",
    68,
  ],
  [
    "Spindle pole",
    "metaphase",
    25,
    50,
    "Spindle fibers extend from each side toward the chromosomes.",
    91,
  ],
  [
    "Metaphase plate",
    "metaphase",
    50,
    48,
    "This imaginary plane lies halfway between the spindle poles.",
    91,
  ],
  [
    "Daughter chromosome",
    "anaphase",
    33,
    34,
    "Each separated chromatid is now an independent chromosome.",
    111,
  ],
  [
    "New nucleus",
    "telophase",
    32,
    50,
    "A nuclear envelope forms around each complete set as the chromosomes loosen.",
    132,
  ],
  [
    "Daughter cell",
    "cytokinesis",
    71,
    50,
    "After cytokinesis, each cell has one nucleus and its own cytoplasm.",
    152,
  ],
];
function selectFeature(i) {
  const [name, n, x, y, body] = features[i];
  $("anatomy").src = "media/" + n + ".jpg";
  $("anatomy").alt = "The ring marks " + name + ". " + body;
  $("pin").style.left = x + "%";
  $("pin").style.top = y + "%";
  $("structureText").innerHTML =
    "<h3>" + name + "</h3><p>" + body + "</p><button>Review the scene</button>";
  $("structureText").querySelector("button").onclick = () =>
    jump(features[i][5], true, true);
  [...$("structures").children].forEach((b, j) => press(b, i === j));
}
features.forEach(([name], i) => {
  const b = document.createElement("button");
  b.textContent = name;
  b.onclick = () => {
    player.pause();
    selectFeature(i);
  };
  $("structures").append(b);
});
selectFeature(0);
document.querySelectorAll("[data-view]").forEach(
  (b) =>
    (b.onclick = () => {
      player.pause();
      experiment.pause();
      document.querySelectorAll("[data-view]").forEach((a) => {
        press(a, a === b);
        $(a.dataset.view).hidden = a !== b;
      });
    }),
);
function condition() {
  player.pause();
  experiment.pause();
  const i = $("condition").selectedIndex;
  $("changed").textContent = $("condition").options[i].text;
  $("normal").textContent = [
    "The cell checks whether DNA replication is complete before entering mitosis.",
    "Spindle fibers normally connect sisters to opposite poles.",
    "A contractile ring normally divides the cytoplasm.",
  ][i];
  $("result").textContent = cases[i];
  experiment.defaultPlaybackRate = player.playbackRate;
  experiment.src = "media/case" + i + ".mp3";
  experiment.playbackRate = player.playbackRate;
  document.querySelector(".review").onclick = () =>
    jump([42, 91, 152][i], true, true);
}
$("condition").onchange = condition;
condition();
const quiz = [
  [
    "What doubles during S phase?",
    [
      "The number of cells",
      "The amount of nuclear DNA",
      "The number of nuclei",
    ],
    1,
    "The sister chromatids remain joined, so the chromosome count stays the same.",
    42,
  ],
  [
    "The nuclear envelope is breaking down and chromosomes have condensed. Which stage is shown in this four-stage model?",
    ["Anaphase", "G1", "Prophase"],
    2,
    "The model includes spindle attachment and nuclear envelope breakdown in late prophase.",
    67,
  ],
  [
    "What delays separation when a kinetochore is unattached?",
    ["The spindle checkpoint", "A cleavage furrow", "DNA replication"],
    0,
    "The spindle checkpoint gives the cell time to establish proper attachments.",
    91,
  ],
  [
    "In the model, how many chromosomes move toward each pole during anaphase?",
    ["Two", "Four", "Eight"],
    1,
    "Each of the four sister pairs contributes one chromosome to each pole.",
    110,
  ],
  [
    "What directly divides the cytoplasm of the animal cell?",
    ["S phase", "Chromatin condensation", "Cytokinesis"],
    2,
    "A contractile ring deepens the cleavage furrow as the cell divides.",
    152,
  ],
];
let index = 0,
  score = 0,
  marked = false;
function ask(focus) {
  marked = false;
  $("feedback").textContent = "";
  $("revisit").hidden = true;
  $("submit").hidden = false;
  $("submit").textContent = "Check answer";
  const [q, options] = quiz[index];
  $("practice").innerHTML =
    "<fieldset><legend>" +
    (index + 1) +
    " of 5 · " +
    q +
    "</legend>" +
    options
      .map(
        (s, i) =>
          '<label><input type="radio" name="option" value="' +
          i +
          '">' +
          s +
          "</label>",
      )
      .join("") +
    "</fieldset>";
  if (focus) $("practice").querySelector("input").focus();
}
$("reset").onclick = () => {
  index = score = 0;
  ask(true);
};
$("submit").onclick = () => {
  if (marked) {
    if (++index < quiz.length) return ask(true);
    $("submit").hidden = $("revisit").hidden = true;
    $("practice").textContent = "";
    $("feedback").textContent = "You answered " + score + " of 5 correctly.";
    $("reset").focus();
    return;
  }
  const answer = $("practice").querySelector("input:checked");
  if (!answer) {
    $("feedback").textContent = "Choose one answer first.";
    return;
  }
  const correct = +answer.value === quiz[index][2];
  if (correct) score++;
  $("feedback").textContent =
    (correct ? "Correct. " : "Review this idea. ") + quiz[index][3];
  $("practice").querySelector("fieldset").disabled = true;
  marked = true;
  $("revisit").hidden = false;
  $("revisit").onclick = () => jump(quiz[index][4], true, true);
  $("submit").textContent = index === 4 ? "See score" : "Next question";
};
ask(false);

const rounds = [
  [
    1,
    "The model starts in G1. How many chromosomes are in this nucleus?",
    ["2", "4", "8"],
    1,
    "Each of the four chromosomes contains one double-stranded DNA molecule.",
  ],
  [
    2,
    "S phase has ended. How many chromosomes are in the G2 nucleus?",
    ["4", "8", "16"],
    0,
    "The amount of DNA doubled, but sister chromatids remain joined. There are four duplicated chromosomes.",
  ],
  [
    4,
    "Count individual sister chromatids at metaphase. How many are there?",
    ["2", "4", "8"],
    2,
    "Each of the four X shapes consists of two chromatids.",
  ],
  [
    5,
    "The sisters have separated, but the cell is still connected. How many chromosomes are in the whole cell?",
    ["4", "8", "16"],
    1,
    "Each former sister now counts as one chromosome. Four move toward each pole, for eight in the cell.",
  ],
  [
    7,
    "After cytokinesis, how many chromosomes are in each daughter cell?",
    ["2", "4", "8"],
    1,
    "Each cell has one complete set of four, the same number as the starting cell.",
  ],
];
let stage = 0;
function setStage(focus = false) {
  const [scene, q, answers, answer, why] = rounds[stage];
  const view = $("scene");
  view.src = "media/" + slides[scene] + ".jpg";
  view.alt = descriptions[scene];
  $("step").textContent =
    "Step " +
    (stage + 1) +
    " of " +
    rounds.length +
    " · " +
    chapters[scene].title;
  $("prompt").textContent = q;
  $("choices").replaceChildren();
  $("hint").textContent = "";
  $("advance").hidden = true;
  answers.forEach((a, j) => {
    const b = document.createElement("button");
    b.textContent = a;
    b.onclick = () => {
      [...$("choices").children].forEach((el) => press(el, b === el));
      $("hint").textContent =
        (j === answer ? "Correct. " : "Look again. ") + why;
      $("advance").hidden = j !== answer;
      $("advance").textContent =
        stage === rounds.length - 1 ? "Start again" : "Next step";
    };
    $("choices").append(b);
  });
  $("replay").onclick = () => jump(chapters[scene].start + 0.46, true, true);
  if (focus) $("prompt").focus();
}
$("advance").onclick = () => {
  stage = (stage + 1) % rounds.length;
  setStage(true);
};
setStage();

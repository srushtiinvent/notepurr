// The window where you name her, dress her up and write notes.
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { SIZES } from "../../core/cat.ts";
import { EYES, FURS, type Look, OUTFITS, PATTERNS, surprise } from "../../core/looks.ts";
import {
  MOST_NOTES, NAME_LENGTH, nextPaper, type Note, NOTE_LENGTH, readSaved, tidy,
} from "../../core/saved.ts";
import blue from "./assets/note-blue.png";
import pink from "./assets/note-pink.png";
import yellow from "./assets/note-yellow.png";
import smallBlue from "./assets/small-blue.png";
import smallPink from "./assets/small-pink.png";
import smallYellow from "./assets/small-yellow.png";
import { dress, drawFace, play } from "./sprite";

const PAPER = { yellow, blue, pink };
const SMALL_PAPER = { yellow: smallYellow, blue: smallBlue, pink: smallPink };
const CROSS =
  '<svg viewBox="0 0 7 7" shape-rendering="crispEdges"><path d="M0 0h2v1h1v1h1V1h1V0h2v2H6v1H5v1h1v1h1v2H5V6H4V5H3v1H2v1H0V5h1V4h1V3H1V2H0z"/></svg>';

const find = <T extends HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const name = find("#name");
const nameInput = find<HTMLInputElement>("#new-name");
const wardrobe = find("#wardrobe");
const board = find("#board");
const settings = find("#settings");
const noteList = find("#notes");
const add = find<HTMLButtonElement>("#add");

let saved = readSaved(await invoke("load").catch(() => null));

/** Saves one after the other, so that the newest change always wins. */
let saving = Promise.resolve();
function save() {
  saving = saving
    .then(() => invoke("save", { data: { ...saved, notes: saved.notes.filter((note) => note.text) } }))
    .then(
      () => void (find("#problem").hidden = true),
      (error) => {
        console.error(error);
        find("#problem").hidden = false;
      },
    );
}

// Her name

function showName() {
  name.querySelector("span")!.textContent = saved.name || "Name your cat";
}

function finishName(keep: boolean) {
  if (nameInput.hidden) return;
  nameInput.hidden = true;
  name.hidden = false;
  if (!keep) return;
  saved.name = tidy(nameInput.value, NAME_LENGTH);
  showName();
  save();
}

nameInput.maxLength = NAME_LENGTH;
name.addEventListener("click", () => {
  nameInput.value = saved.name;
  name.hidden = true;
  nameInput.hidden = false;
  nameInput.select();
});
nameInput.addEventListener("blur", () => finishName(true));
nameInput.addEventListener("keydown", (event) => {
  if (event.isComposing) return;
  if (event.key !== "Enter" && event.key !== "Escape") return;
  event.stopPropagation();
  finishName(event.key === "Enter");
  name.focus();
});

// The wardrobe

const isDark = (colour: string) =>
  [1, 3, 5].reduce((sum, at) => sum + parseInt(colour.slice(at, at + 2), 16), 0) < 330;

function addColours(label: string, key: Exclude<keyof Look, "outfit" | "pattern">, options: [string, string][]) {
  const row = document.createElement("div");
  row.className = "colour";
  row.append(label);
  const squares = document.createElement("div");
  squares.setAttribute("role", "radiogroup");
  squares.setAttribute("aria-label", label);
  for (const [option, colour] of options) {
    const square = document.createElement("button");
    square.style.backgroundColor = colour;
    square.className = `square ${isDark(colour) ? "dark" : "light"}`;
    square.title = option;
    square.dataset.key = key;
    square.dataset.option = option;
    square.setAttribute("role", "radio");
    square.setAttribute("aria-label", option);
    square.addEventListener("click", () => wear({ ...saved.look, [key]: option }));
    squares.append(square);
  }
  row.append(squares);
  find("#colours").append(row);
}

async function showLook() {
  find("#outfit").textContent = saved.look.outfit;
  find("#pattern").textContent = saved.look.pattern;
  for (const square of document.querySelectorAll<HTMLElement>("[data-option]")) {
    const chosen = saved.look[square.dataset.key as keyof Look] === square.dataset.option;
    square.setAttribute("aria-checked", String(chosen));
  }
  await dress(saved.look);
  document.querySelectorAll<HTMLCanvasElement>("#preview, .face").forEach(drawFace);
}

function wear(look: Look) {
  saved.look = look;
  void showLook();
  save();
}

/** The arrows: the next or previous outfit or pattern, round and round. */
for (const arrow of document.querySelectorAll<HTMLElement>(".turn")) {
  const key = arrow.dataset.key as "outfit" | "pattern";
  const options: readonly string[] = key === "outfit" ? OUTFITS : PATTERNS;
  arrow.addEventListener("click", () => {
    const index = options.indexOf(saved.look[key]) + Number(arrow.dataset.by) + options.length;
    wear({ ...saved.look, [key]: options[index % options.length] });
  });
}

const furs = Object.entries(FURS).map(([fur, shades]): [string, string] => [fur, shades[0]]);
addColours("Main", "main", furs);
addColours("Second", "second", furs);
addColours("Left eye", "leftEye", Object.entries(EYES));
addColours("Right eye", "rightEye", Object.entries(EYES));
find("#surprise").addEventListener("click", () => wear(surprise()));

// The big board and the settings open in place of the wardrobe

function show(panel: HTMLElement) {
  for (const each of [wardrobe, board, settings]) each.hidden = each !== panel;
}

find("#cork").addEventListener("click", () => show(board.hidden ? board : wardrobe));
find("#open-settings").addEventListener("click", () => show(settings.hidden ? settings : wardrobe));
for (const close of document.querySelectorAll(".close")) {
  close.addEventListener("click", () => show(wardrobe));
}
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") show(wardrobe);
});

// Notes

function countNotes() {
  const pinned = saved.notes.filter((note) => note.text).slice(0, 2);
  find("#pinned").replaceChildren(
    ...pinned.map((note) => {
      const image = new Image();
      image.src = SMALL_PAPER[note.paper];
      image.alt = "";
      return image;
    }),
  );
  add.disabled = saved.notes.length >= MOST_NOTES;
  add.querySelector("span")!.textContent = add.disabled ? "Your board is full" : "Write a note";
}

function addNote(note: Note) {
  const paper = document.createElement("div");
  paper.className = "note";
  paper.style.backgroundImage = `url("${PAPER[note.paper]}")`;
  const text = document.createElement("textarea");
  text.value = note.text;
  text.maxLength = NOTE_LENGTH;
  text.setAttribute("aria-label", "Note");
  const remove = document.createElement("button");
  remove.innerHTML = CROSS;
  remove.title = "Remove";
  remove.setAttribute("aria-label", "Remove note");
  paper.append(text, remove);

  /** Uses smaller letters when the note does not fit. */
  function fit() {
    text.classList.remove("long");
    text.classList.toggle("long", text.scrollHeight > text.clientHeight);
  }
  function takeDown() {
    saved.notes = saved.notes.filter((other) => other !== note);
    paper.remove();
    countNotes();
    save();
  }

  text.addEventListener("input", () => {
    note.text = tidy(text.value, NOTE_LENGTH);
    fit();
    countNotes();
    save();
  });
  text.addEventListener("blur", () => {
    text.value = note.text;
    if (!note.text && paper.isConnected) takeDown();
  });
  text.addEventListener("keydown", (event) => {
    if (event.isComposing || (event.key !== "Enter" && event.key !== "Escape")) return;
    event.preventDefault();
    event.stopPropagation();
    text.blur();
  });
  remove.addEventListener("click", takeDown);
  return { paper, text, fit };
}

add.addEventListener("click", () => {
  const note: Note = { text: "", paper: nextPaper(saved.notes) };
  saved.notes.unshift(note);
  const { paper, text } = addNote(note);
  add.after(paper);
  countNotes();
  text.focus();
});

const notes = saved.notes.map(addNote);
noteList.append(...notes.map(({ paper }) => paper));
// Notes can only be measured while the board is open.
find("#cork").addEventListener("click", () => notes.forEach(({ fit }) => fit()));

// Her size on the desktop. She changes while you slide.

const size = find<HTMLInputElement>("#size");
function showSize() {
  size.setAttribute("aria-valuetext", `${saved.size * 100}%`);
}
size.max = String(SIZES.length - 1);
size.value = String(SIZES.indexOf(saved.size));
size.addEventListener("input", () => {
  saved.size = SIZES[Number(size.value)];
  showSize();
  save();
});

// Settings, and whether she is out. The menu can change these too.

interface Settings {
  out: boolean;
  login: boolean;
  stay: boolean;
  update: string;
  updating: boolean;
  problem: string | null;
  version: string;
}

async function showSettings() {
  const now = await invoke<Settings>("settings");
  find("#rug .label").textContent = now.out ? "Call her in" : "Let her out";
  find("#login").setAttribute("aria-checked", String(now.login));
  find("#stay").setAttribute("aria-checked", String(now.stay));
  const update = find<HTMLButtonElement>("#update");
  update.textContent = now.update;
  update.disabled = now.updating;
  find("#update-problem").textContent = now.problem ?? "";
  find("#version").textContent = `Notepurr ${now.version}`;
}

const isOn = (id: string) => find(id).getAttribute("aria-checked") === "true";
find("#rug").addEventListener("click", () => void invoke("toggle_cat"));
find("#login").addEventListener("click", () => void invoke("set_login", { on: !isOn("#login") }));
find("#stay").addEventListener("click", () => void invoke("set_stay", { on: !isOn("#stay") }));
find("#update").addEventListener("click", () => void invoke("update"));
void listen("settings-changed", showSettings);

showName();
showSize();
countNotes();
play("sit");
void showLook();
void showSettings();

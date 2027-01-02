import assert from "node:assert/strict";
import { test } from "node:test";
import { DEFAULT_LOOK } from "./looks.ts";
import { MOST_NOTES, NAME_LENGTH, nextPaper, readSaved } from "./saved.ts";

const EMPTY = { look: DEFAULT_LOOK, size: 1, name: "", notes: [] };

test("nothing saved yet gives a plain cat with no name and no notes", () => {
  for (const saved of [null, undefined, "", 3, [], { name: 5, notes: "none" }]) {
    assert.deepEqual(readSaved(saved), EMPTY);
  }
});

test("good parts are kept when others are broken", () => {
  const saved = readSaved({
    look: "broken",
    size: 1.5,
    name: "  Mochi ",
    notes: [{ text: "Call home at 7", paper: "blue" }, null, { text: "   " }, { text: "Water", paper: "red" }],
  });
  assert.deepEqual(saved, {
    look: DEFAULT_LOOK,
    size: 1.5,
    name: "Mochi",
    notes: [
      { text: "Call home at 7", paper: "blue" },
      { text: "Water", paper: "yellow" },
    ],
  });
});

test("long names and too many notes are cut, without breaking an emoji", () => {
  const notes = Array.from({ length: 80 }, () => ({ text: "hi", paper: "pink" }));
  const saved = readSaved({ name: "🐱".repeat(30), notes });
  assert.equal(saved.name, "🐱".repeat(NAME_LENGTH));
  assert.equal(saved.notes.length, MOST_NOTES);
});

test("each new note has a different colour from the one before", () => {
  assert.equal(nextPaper([]), "yellow");
  assert.equal(nextPaper([{ text: "a", paper: "yellow" }]), "blue");
  assert.equal(nextPaper([{ text: "a", paper: "pink" }]), "yellow");
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { CLOTH, DEFAULT_LOOK, EYES, FURS, type Look, paint, readLook, surprise } from "./looks.ts";

const FUR = 20; // the red of plain fur in cat.png
const LEFT_EYE = 180;
const RIGHT_EYE = 200;
const SOCKS = 16; // the green of pixels in the socks pattern
const TABBY = 64;

const look = (changes: Partial<Look>): Look => ({ ...DEFAULT_LOOK, ...changes });

test("the second colour only shows where the pattern is", () => {
  const cat = look({ pattern: "Socks", main: "Orange", second: "White" });
  assert.equal(paint(FUR, 0, 0, cat), FURS.Orange[0]);
  assert.equal(paint(FUR, SOCKS, 0, cat), FURS.White[0]);
  assert.equal(paint(FUR, TABBY, 0, cat), FURS.Orange[0]);
  assert.equal(paint(FUR, SOCKS, 0, { ...cat, pattern: "Plain" }), FURS.Orange[0]);
});

test("with one colour only a tabby still has marks", () => {
  const orange = { main: "Orange", second: "Orange" } as const;
  assert.equal(paint(FUR, SOCKS, 0, look({ ...orange, pattern: "Socks" })), FURS.Orange[0]);
  assert.notEqual(paint(FUR, TABBY, 0, look({ ...orange, pattern: "Tabby" })), FURS.Orange[0]);
});

test("each eye has its own colour", () => {
  const cat = look({ leftEye: "Blue", rightEye: "Amber" });
  assert.equal(paint(LEFT_EYE, 0, 0, cat), EYES.Blue);
  assert.equal(paint(RIGHT_EYE, 0, 0, cat), EYES.Amber);
});

test("fur colours never change her outline, nose or the light in her eyes", () => {
  const cat = look({ main: "Black", second: "Grey", pattern: "Points" });
  assert.equal(paint(80, 0, 0, cat), "#0a0a0a");
  assert.equal(paint(100, 0, 0, cat), "#fba4af");
  assert.equal(paint(220, 0, 0, cat), "#ffffff");
});

test("an outfit colours the cloth and leaves her fur alone", () => {
  const cat = look({ outfit: "Frog", main: "Orange" });
  assert.equal(paint(0, 0, 20, cat), CLOTH.Frog[0]);
  assert.equal(paint(0, 0, 200, cat), CLOTH.Frog[9]);
  assert.equal(paint(FUR, 0, 0, cat), FURS.Orange[0]);
});

test("a small colour change by the browser does no harm", () => {
  const cat = look({ pattern: "Tabby", main: "Grey", second: "White" });
  assert.equal(paint(FUR + 4, TABBY - 4, 0, cat), paint(FUR, TABBY, 0, cat));
});

test("a broken save file gives the default cat", () => {
  for (const saved of [null, undefined, "cat", 7, {}, { main: "Purple", pattern: 3 }]) {
    assert.deepEqual(readLook(saved), DEFAULT_LOOK);
  }
  const cat = look({ main: "Cream", leftEye: "Green" });
  assert.deepEqual(readLook(cat), cat);
});

test("every surprise is a real look, and a pattern always shows", () => {
  for (let i = 0; i < 500; i++) {
    const cat = surprise();
    assert.deepEqual(readLook(cat), cat);
    assert.equal(cat.main === cat.second, cat.pattern === "Plain");
  }
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { countTurns, fall, nextAction, SLEEP_AFTER, stepTowards, walkStep } from "./cat.ts";

const always = (value: number) => () => value;

test("while you are working she takes turns sitting and walking", () => {
  for (const r of [0, 0.5, 0.99]) {
    const sit = nextAction("walk", 0, always(r));
    assert.equal(sit.mood, "sit");
    assert.ok(sit.duration >= 8_000 && sit.duration <= 25_000);
    const walk = nextAction("sit", SLEEP_AFTER - 1, always(r));
    assert.equal(walk.mood, "walk");
    assert.ok(walk.duration >= 4_000 && walk.duration <= 11_000);
  }
});

test("she naps after five minutes away, until you come back", () => {
  assert.equal(SLEEP_AFTER, 300_000);
  assert.equal(nextAction("sit", SLEEP_AFTER).mood, "sleep");
  assert.equal(nextAction("walk", SLEEP_AFTER).mood, "sleep");
  assert.equal(nextAction("sleep", 100).mood, "sit");
});

test("she moves at walking speed in both directions", () => {
  assert.deepEqual(walkStep(100, 1, 20, 0, 500), { x: 101, direction: 1 });
  assert.deepEqual(walkStep(100, -1, 20, 0, 500), { x: 99, direction: -1 });
});

test("she turns around at the edges and never leaves the screen", () => {
  assert.deepEqual(walkStep(499.9, 1, 20, 0, 500), { x: 500, direction: -1 });
  assert.deepEqual(walkStep(0.1, -1, 20, 0, 500), { x: 0, direction: 1 });
  assert.deepEqual(walkStep(-900, 1, 20, 0, 500), { x: 0, direction: 1 });
});

test("a long pause does not make her jump", () => {
  assert.equal(walkStep(100, 1, 3_600_000, 0, 500).x, 105);
});

test("she hurries to a point and stops exactly on it", () => {
  let at = { x: 0, y: 700, arrived: false };
  const goal = { x: 300, y: 300 }; // 500 pixels away
  let steps = 0;
  while (!at.arrived && steps < 1000) {
    at = stepTowards(at, goal, 40);
    steps++;
  }
  assert.deepEqual(at, { x: 300, y: 300, arrived: true });
  assert.equal(steps, 100); // 5 pixels per step
  assert.equal(stepTowards(goal, goal, 40).arrived, true);
});

test("she lands exactly on the floor", () => {
  assert.equal(fall(100, 700, 0), 100);
  assert.equal(fall(100, 700, 1), 700);
  assert.equal(fall(100, 700, 5), 700);
});

test("a bigger cat takes bigger steps, so her paws do not slide", () => {
  assert.equal(walkStep(0, 1, 100, 0, 900, 1.5).x, 1.5 * walkStep(0, 1, 100, 0, 900).x);
});

test("only real strokes back and forth count as petting", () => {
  const turns = (...places: number[]) =>
    [
      countTurns(places.map((x, i) => ({ x, y: 50, time: i * 100 })), 176),
      countTurns(places.map((y, i) => ({ x: 50, y, time: i * 100 })), 176),
    ].join();
  assert.equal(turns(), "0,0");
  assert.equal(turns(0, 60, 120, 176), "0,0"); // passes by
  assert.equal(turns(80, 100, 75, 105, 80, 100, 70), "0,0"); // wobbles
  assert.equal(turns(20, 80, 140, 90), "1,1"); // comes in and turns back
  assert.equal(turns(30, 60, 90, 120, 90, 60, 30, 60, 90, 120, 60), "3,3");
});

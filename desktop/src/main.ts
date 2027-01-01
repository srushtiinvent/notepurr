import { invoke } from "@tauri-apps/api/core";
import { LogicalPosition } from "@tauri-apps/api/dpi";
import { listen } from "@tauri-apps/api/event";
import { currentMonitor, getCurrentWindow, primaryMonitor } from "@tauri-apps/api/window";
import { type Action, fall, HURRY, nextAction, SLEEP_AFTER, stepTowards, walkStep } from "../../core/cat.ts";
import { readSaved } from "../../core/saved.ts";
import { dress, play } from "./sprite";

const MOVE_EVERY = 33; // milliseconds between steps while she is moving
const FALL_TIME = 450;
const NAP_CHECK = 2_000; // how often she checks whether you are back
const STAY = 5_000; // how long she stays where you put her or called her

const cat = getCurrentWindow();
const canvas = document.querySelector<HTMLCanvasElement>("#cat")!;

let position = { x: 0, y: 0 };
let heldUntil = 0; // she stays where you put her until this time
let called: { x: number; y: number } | null = null; // where you clicked on the desktop
let hidden = false; // hidden from the menu, so she does nothing at all
let staying = false; // "Stay put" is on, so she never walks or drops
let sentToSleep = false; // asleep because you asked, so only you can wake her
let wake = () => {}; // ends the current rest early

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const held = () => performance.now() < heldUntil;
const interrupted = () => held() || called !== null || hidden;

/** Waits without checking the clock, so a resting cat costs almost nothing. */
const pause = (ms: number) =>
  new Promise<void>((resolve) => {
    const timer = setTimeout(resolve, ms);
    wake = () => {
      clearTimeout(timer);
      resolve();
    };
  });

/** Where she can walk on the screen she is on, above the Dock or taskbar. */
async function findFloor() {
  const monitor = (await currentMonitor()) ?? (await primaryMonitor());
  if (!monitor) return null;
  const area = monitor.workArea;
  const topLeft = area.position.toLogical(monitor.scaleFactor);
  const size = area.size.toLogical(monitor.scaleFactor);
  return {
    left: topLeft.x,
    top: topLeft.y,
    right: topLeft.x + size.width - window.innerWidth,
    y: topLeft.y + size.height - window.innerHeight,
  };
}

async function moveTo(x: number, y: number) {
  position = { x, y };
  await cat.setPosition(new LogicalPosition(x, y));
}

async function readPosition() {
  const physical = await cat.outerPosition();
  position = physical.toLogical(await cat.scaleFactor());
}

/** Drops her to the floor if you left her higher up. */
async function land() {
  if (staying) return;
  const floor = await findFloor();
  if (!floor) return;
  const from = position.y;
  const x = Math.min(floor.right, Math.max(floor.left, position.x));
  if (Math.abs(from - floor.y) < 1 && x === position.x) return;
  const start = performance.now();
  let progress = 0;
  while (progress < 1 && !interrupted()) {
    progress = Math.min(1, (performance.now() - start) / FALL_TIME);
    await moveTo(x, fall(from, floor.y, progress));
    await sleep(16);
  }
}

async function walk(action: Action) {
  const floor = await findFloor();
  if (!floor) return;
  let { direction } = action;
  let last = performance.now();
  const end = last + action.duration;
  play(direction === 1 ? "walk" : "walkLeft");

  while (performance.now() < end && !interrupted() && !staying && !sentToSleep) {
    await sleep(MOVE_EVERY);
    if (interrupted() || staying || sentToSleep) break;
    const now = performance.now();
    const next = walkStep(position.x, direction, now - last, floor.left, floor.right);
    last = now;
    if (next.direction !== direction) {
      direction = next.direction;
      play(direction === 1 ? "walk" : "walkLeft");
    }
    await moveTo(next.x, floor.y);
  }
}

/** Milliseconds since you last used the keyboard, mouse or trackpad. */
const timeAway = () => invoke<number>("time_away");

async function sit(action: Action) {
  play("sit");
  await pause(action.duration);
}

/** Naps until you touch the laptop, pick her up or call her. */
async function nap() {
  play("sleep");
  while (!interrupted() && (await timeAway()) >= SLEEP_AFTER) await pause(NAP_CHECK);
}

/** Sleeps, whatever you are doing, until you wake her from the menu or pick her up. */
async function sleepUntilWoken() {
  await land();
  play("sleep");
  while (sentToSleep && !interrupted()) await pause(60_000);
}

function setAsleep(asleep: boolean) {
  if (sentToSleep === asleep) return;
  sentToSleep = asleep;
  void invoke("set_asleep", { asleep });
}

/** Hurries to the place you clicked, so that her paws end up there. */
async function comeTo(point: { x: number; y: number }) {
  const floor = await findFloor();
  if (!floor) return;
  const goal = {
    x: Math.min(floor.right, Math.max(floor.left, point.x - window.innerWidth / 2)),
    y: Math.min(floor.y, Math.max(floor.top, point.y - window.innerHeight)),
  };
  play(goal.x >= position.x ? "walk" : "walkLeft", HURRY);
  let last = performance.now();
  let arrived = false;
  while (!arrived && !interrupted() && !sentToSleep) {
    await sleep(MOVE_EVERY);
    if (interrupted() || sentToSleep) return;
    const now = performance.now();
    const next = stepTowards(position, goal, now - last);
    last = now;
    arrived = next.arrived;
    await moveTo(next.x, next.y);
  }
  if (interrupted() || sentToSleep) return;
  play("sit");
  await pause(STAY);
}

/** Waits, without using the processor, until you bring her back from the menu. */
async function stayHidden() {
  play("sit");
  while (hidden) await pause(60_000);
}

/** Waits until you have let go of her and she has stayed a little while. */
async function stayPut() {
  play("sit");
  while (held() && !called && !hidden) {
    await pause(heldUntil - performance.now());
    if (await invoke<boolean>("mouse_is_down")) heldUntil = performance.now() + 1_000;
  }
  heldUntil = 0;
  stopWatching?.();
  stopWatching = null;
  await readPosition();
}

async function live() {
  const floor = await findFloor();
  if (floor) await moveTo((floor.left + floor.right) / 2, floor.y);
  let action: Action = { mood: "sit", direction: 1, duration: 3_000 };

  for (;;) {
    try {
      if (action.mood === "walk" && staying) action.mood = "sit";
      if (sentToSleep) {
        action.mood = "sleep";
        await sleepUntilWoken();
      } else if (action.mood === "walk") await walk(action);
      else if (action.mood === "sleep") await nap();
      else await sit(action);
      action = nextAction(action.mood, await timeAway());

      while (interrupted()) {
        if (hidden) await stayHidden();
        if (held()) await stayPut();
        if (called) {
          const point = called;
          called = null;
          await comeTo(point);
        }
        if (!interrupted()) await land();
        action = { mood: "sit", direction: 1, duration: 3_000 };
      }
    } catch (error) {
      console.error(error);
      await sleep(1_000);
    }
  }
}

let stopWatching: (() => void) | null = null;

/** Notices when you drag her. Only runs while you are holding her. */
async function watchDrag() {
  if (stopWatching) return;
  stopWatching = () => {};
  stopWatching = await cat.onMoved(() => {
    heldUntil = performance.now() + STAY;
  });
}

// Dragging the cat moves her whole window.
canvas.addEventListener("mousedown", (event) => {
  if (event.button !== 0) return;
  heldUntil = performance.now() + STAY;
  called = null;
  setAsleep(false);
  play("sit");
  wake();
  void watchDrag();
  void cat.startDragging();
});

// Right-click her for the same menu as the menu bar icon. She waits while you choose.
canvas.addEventListener("contextmenu", (event) => {
  event.preventDefault();
  if (!sentToSleep) {
    heldUntil = performance.now() + STAY;
    called = null;
    wake();
  }
  void invoke("show_menu");
});

// Click the empty desktop and she comes to you.
void listen<[number, number]>("desktop-click", ({ payload: [x, y] }) => {
  if (hidden || staying || sentToSleep) return;
  called = { x, y };
  wake();
});

// The menu bar icon.
void listen<boolean>("cat-hidden", ({ payload }) => {
  hidden = payload;
  called = null;
  wake();
});
void listen("toggle-sleep", () => {
  setAsleep(!sentToSleep);
  heldUntil = 0;
  called = null;
  wake();
});
void listen<boolean>("stay-put", ({ payload }) => {
  staying = payload;
  called = null;
  wake();
});

// She wears what you chose in the Notepurr window, as soon as you choose it.
const wear = (saved: unknown) => dress(readSaved(saved).look);
void listen("saved", ({ payload }) => wear(payload));
void invoke("load").catch(() => null).then(wear);

void live();

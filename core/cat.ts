// How the cat behaves. Nothing here may know about Tauri or the browser,
// so a browser extension could reuse it later.

export type Mood = "sit" | "walk" | "sleep";
export type Direction = 1 | -1; // 1 is right, -1 is left

export interface Action {
  mood: Mood;
  direction: Direction;
  duration: number; // milliseconds
}

// Matches her steps: one full stride covers about 44 pixels in 880 ms.
export const WALK_SPEED = 50; // pixels per second
export const HURRY = 2.5; // how much faster she goes when you call her

const between = (min: number, max: number, random: () => number) =>
  min + (max - min) * random();

/** She naps once you have been away from the keyboard and mouse this long. */
export const SLEEP_AFTER = 5 * 60_000; // milliseconds

/** Picks what she does after `previous`. She sits between walks, and naps while you are away. */
export function nextAction(
  previous: Mood,
  away: number, // milliseconds since you last touched the laptop
  random: () => number = Math.random,
): Action {
  const direction: Direction = random() < 0.5 ? -1 : 1;
  if (away >= SLEEP_AFTER) {
    return { mood: "sleep", direction, duration: Infinity }; // until you come back
  }
  if (previous !== "sit") {
    return { mood: "sit", direction, duration: between(8_000, 25_000, random) };
  }
  return { mood: "walk", direction, duration: between(4_000, 11_000, random) };
}

/** Moves her along the floor and turns her around at the edges. */
export function walkStep(
  x: number,
  direction: Direction,
  elapsed: number,
  left: number,
  right: number,
): { x: number; direction: Direction } {
  // After the laptop wakes up, elapsed can be huge. Never jump far.
  const next = x + (direction * WALK_SPEED * Math.min(elapsed, 100)) / 1000;
  if (next <= left) return { x: left, direction: 1 };
  if (next >= right) return { x: right, direction: -1 };
  return { x: next, direction };
}

/** Moves her straight towards a point, faster than a normal walk. */
export function stepTowards(
  from: { x: number; y: number },
  to: { x: number; y: number },
  elapsed: number,
): { x: number; y: number; arrived: boolean } {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const distance = Math.hypot(dx, dy);
  const reach = (WALK_SPEED * HURRY * Math.min(elapsed, 100)) / 1000;
  if (distance <= reach) return { ...to, arrived: true };
  return {
    x: from.x + (dx / distance) * reach,
    y: from.y + (dy / distance) * reach,
    arrived: false,
  };
}

/** Height while she drops to the floor, for progress from 0 to 1. */
export function fall(from: number, floor: number, progress: number): number {
  const p = Math.min(1, Math.max(0, progress));
  return from + (floor - from) * p * p;
}

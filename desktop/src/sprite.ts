import sheetUrl from "./assets/cat.png";

const FRAME_WIDTH = 88;
const FRAME_HEIGHT = 72;
const STRIDE = [0, 1, 2, 3, 4, 5, 6, 7].map((frame) => [frame, 110]);

// Each step is [frame, milliseconds]. `row` is the animation's row in cat.png.
const ANIMATIONS = {
  sit: {
    row: 0,
    steps: [[0, 900], [1, 450], [0, 450], [2, 450], [0, 1400], [3, 140]],
  },
  walk: { row: 1, steps: STRIDE },
  sleep: {
    row: 2,
    steps: [[0, 1100], [1, 700], [2, 900], [3, 700]],
  },
  walkLeft: { row: 3, steps: STRIDE },
};

export type AnimationName = keyof typeof ANIMATIONS;

const context = document.querySelector<HTMLCanvasElement>("#cat")!.getContext("2d")!;
const sheet = new Image();
const loaded = new Promise((resolve) => (sheet.onload = resolve));
sheet.src = sheetUrl;

let current = "";
let timer = 0;

/** Plays an animation in a loop. Does nothing if it is already playing. */
export function play(name: AnimationName, speed = 1) {
  const key = `${name} ${speed}`;
  if (key === current) return;
  current = key;
  window.clearTimeout(timer);
  const { row, steps } = ANIMATIONS[name];
  let index = 0;

  function step() {
    const [frame, duration] = steps[index];
    context.clearRect(0, 0, FRAME_WIDTH, FRAME_HEIGHT);
    context.drawImage(
      sheet,
      frame * FRAME_WIDTH, row * FRAME_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT,
      0, 0, FRAME_WIDTH, FRAME_HEIGHT,
    );
    index = (index + 1) % steps.length;
    timer = window.setTimeout(step, duration / speed);
  }
  void loaded.then(() => {
    if (current === key) step();
  });
}

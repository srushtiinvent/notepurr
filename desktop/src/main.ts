import { getCurrentWindow } from "@tauri-apps/api/window";
import sheetUrl from "./assets/cat.png";

const FRAME_WIDTH = 88;
const FRAME_HEIGHT = 72;

// Each step is [frame, milliseconds]. `row` is the animation's row in cat.png.
const ANIMATIONS = {
  sit: {
    row: 0,
    steps: [[0, 900], [1, 450], [0, 450], [2, 450], [0, 1400], [3, 140]],
  },
  walk: {
    row: 1,
    steps: [0, 1, 2, 3, 4, 5, 6, 7].map((frame) => [frame, 110]),
  },
  sleep: {
    row: 2,
    steps: [[0, 900], [1, 350], [2, 900], [1, 350]],
  },
};

const canvas = document.querySelector<HTMLCanvasElement>("#cat")!;
const context = canvas.getContext("2d")!;
const sheet = new Image();
let timer = 0;

function play(name: keyof typeof ANIMATIONS) {
  const { row, steps } = ANIMATIONS[name];
  let index = 0;
  window.clearTimeout(timer);

  function step() {
    const [frame, duration] = steps[index];
    context.clearRect(0, 0, FRAME_WIDTH, FRAME_HEIGHT);
    context.drawImage(
      sheet,
      frame * FRAME_WIDTH, row * FRAME_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT,
      0, 0, FRAME_WIDTH, FRAME_HEIGHT,
    );
    index = (index + 1) % steps.length;
    timer = window.setTimeout(step, duration);
  }
  step();
}

sheet.onload = () => play("sit");
sheet.src = sheetUrl;

// Dragging the cat moves her whole window.
canvas.addEventListener("mousedown", (event) => {
  if (event.button === 0) {
    void getCurrentWindow().startDragging();
  }
});

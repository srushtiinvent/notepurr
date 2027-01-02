import { type Look, type Outfit, paint } from "../../core/looks.ts";
import cat from "./assets/cat.png";
import bunny from "./assets/outfits/bunny.png";
import cow from "./assets/outfits/cow.png";
import fox from "./assets/outfits/fox.png";
import frog from "./assets/outfits/frog.png";
import leopard from "./assets/outfits/leopard.png";
import raincoat from "./assets/outfits/raincoat.png";
import shark from "./assets/outfits/shark.png";
import snowDay from "./assets/outfits/snow-day.png";

const SHEETS: Record<Outfit, string> = {
  "No outfit": cat,
  Bunny: bunny,
  Fox: fox,
  Shark: shark,
  Frog: frog,
  Raincoat: raincoat,
  "Snow day": snowDay,
  Cow: cow,
  Leopard: leopard,
};

const FRAME_WIDTH = 88;
const FRAME_HEIGHT = 90;
const FACE = { x: 8, y: 2 }; // where the preview starts
const TAIL = { x: 61, y: 48 }; // her tail is to the right of and below this
const STRIDE = [0, 1, 2, 3, 4, 5, 6, 7].map((frame) => [frame, 110]);

// Each step is [frame, milliseconds]. `row` is the animation's row in her pictures.
const ANIMATIONS = {
  sit: {
    row: 0,
    steps: [[0, 900], [1, 450], [0, 450], [2, 450], [0, 1400], [3, 140]],
  },
  purr: {
    row: 0,
    steps: [[4, 300], [5, 300], [4, 300], [6, 300]],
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

// Her pictures only say what each pixel is. She is painted onto this sheet in the chosen colours.
const sheet = document.createElement("canvas");
const sheetContext = sheet.getContext("2d")!;

let wanted = "";
let worn = "";
let putOn = () => {};
const dressed = new Promise<void>((resolve) => (putOn = resolve));

let current = "";
let timer = 0;
let shown = { row: 0, frame: 0 };

async function readParts(url: string) {
  const image = new Image();
  const loaded = new Promise((resolve, reject) => {
    image.onload = resolve;
    image.onerror = reject;
  });
  image.src = url;
  await loaded;
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const pixels = canvas.getContext("2d")!;
  pixels.drawImage(image, 0, 0);
  return pixels.getImageData(0, 0, image.width, image.height);
}

/** Gives her new colours. She keeps doing what she was doing. */
export async function dress(look: Look) {
  const key = JSON.stringify(look);
  wanted = key;
  if (key === worn) return;
  const { data, width, height } = await readParts(SHEETS[look.outfit]);
  if (key !== wanted) return; // you chose something else in the meantime
  worn = key;
  const colours = new Map<number, number[]>();
  const painted = new ImageData(width, height);
  for (let i = 0; i < data.length; i += 4) {
    if (!data[i + 3]) continue;
    const kind = (data[i] * 256 + data[i + 1]) * 256 + data[i + 2];
    let colour = colours.get(kind);
    if (!colour) {
      const hex = paint(data[i], data[i + 1], data[i + 2], look);
      colour = [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));
      colours.set(kind, colour);
    }
    painted.data.set(colour, i);
    painted.data[i + 3] = 255;
  }
  sheet.width = width;
  sheet.height = height;
  sheetContext.putImageData(painted, 0, 0);
  putOn();
  if (current) draw();
}

function draw() {
  context.clearRect(0, 0, FRAME_WIDTH, FRAME_HEIGHT);
  context.drawImage(
    sheet,
    shown.frame * FRAME_WIDTH, shown.row * FRAME_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT,
    0, 0, FRAME_WIDTH, FRAME_HEIGHT,
  );
}

/** Draws a still picture of her face, without the tail beside it. */
export function drawFace(canvas: HTMLCanvasElement) {
  const still = canvas.getContext("2d")!;
  still.clearRect(0, 0, canvas.width, canvas.height);
  still.drawImage(sheet, -FACE.x, -FACE.y);
  still.clearRect(TAIL.x - FACE.x, TAIL.y - FACE.y, canvas.width, canvas.height);
}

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
    shown = { row, frame };
    draw();
    index = (index + 1) % steps.length;
    timer = window.setTimeout(step, duration / speed);
  }
  void dressed.then(() => {
    if (current === key) step();
  });
}

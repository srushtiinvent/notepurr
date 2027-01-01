// Puts the visitor's own system first, then brings the cat to life.

const phone = matchMedia("(pointer: coarse) and (hover: none)").matches;
const system = /Win/.test(navigator.userAgent) ? "windows" : /Mac/.test(navigator.userAgent) ? "mac" : null;

if (phone) {
  document.querySelector("#note").textContent =
    "Free, with no account. She lives on computers, so open this page on your laptop to get her.";
  document.querySelector("#call").textContent = "Try calling her. Tap anywhere up here.";
} else if (system) {
  const button = document.querySelector(`#get-${system}`);
  button.classList.add("mine");
  button.parentElement.prepend(button);
  document.querySelector(`#steps-${system}`).classList.add("first");
}

// The cat behaves as she does in the app (see core/cat.ts).
const SPEED = 25; // of her own pixels per second, so her steps fit at any size
const HURRY = 2.5;
const STRIDE = [0, 1, 2, 3, 4, 5, 6, 7].map((frame) => [frame, 110]);
const SIT = [[0, 900], [1, 450], [0, 450], [2, 450], [0, 1400], [3, 140]];
const POSES = { sit: [0, SIT], walk: [1, STRIDE], walkLeft: [3, STRIDE] };

const room = document.querySelector("#room");
const canvas = document.querySelector("#cat");
const context = canvas.getContext("2d");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const between = (min, max) => min + Math.random() * (max - min);

const scale = () => canvas.offsetWidth / 88;
const floor = () => room.clientHeight - canvas.offsetHeight + 2 * scale(); // her paws end 2 pixels up
const rightEdge = () => room.clientWidth - canvas.offsetWidth;

let x = Math.max(0, rightEdge() * 0.62);
let y = floor();
let pose = "sit";
let frame = 0;
let frameTime = 0;
let plan = { kind: "sit", until: 2500 };

function setPose(name) {
  if (pose === name) return;
  pose = name;
  frame = frameTime = 0;
}

function draw() {
  const [row, steps] = POSES[pose];
  context.clearRect(0, 0, 88, 72);
  context.drawImage(sheet, steps[frame][0] * 88, row * 72, 88, 72, 0, 0, 88, 72);
  canvas.style.transform = `translate(${x}px, ${y}px)`;
}

function animate(elapsed, speed) {
  const steps = POSES[pose][1];
  frameTime += elapsed * speed;
  while (frameTime >= steps[frame][1]) {
    frameTime -= steps[frame][1];
    frame = (frame + 1) % steps.length;
  }
}

function move(now, elapsed) {
  const step = (SPEED * scale() * elapsed) / 1000;
  if (plan.kind === "come") {
    const dx = plan.x - x;
    const dy = plan.y - y;
    const distance = Math.hypot(dx, dy);
    setPose(dx >= 0 ? "walk" : "walkLeft");
    if (distance <= step * HURRY) {
      x = plan.x;
      y = plan.y;
      plan = { kind: "sit", until: now + 5000 };
    } else {
      x += (dx / distance) * step * HURRY;
      y += (dy / distance) * step * HURRY;
    }
  } else if (plan.kind === "fall") {
    const progress = Math.min(1, (now - plan.start) / 450);
    y = plan.from + (floor() - plan.from) * progress ** 2;
    if (progress === 1) plan = { kind: "sit", until: now + 3000 };
  } else if (plan.kind === "walk") {
    x += plan.direction * step;
    if (x <= 0) plan.direction = 1;
    if (x >= rightEdge()) plan.direction = -1;
    setPose(plan.direction === 1 ? "walk" : "walkLeft");
    if (now > plan.until) plan = { kind: "sit", until: now + between(4000, 9000) };
  } else {
    setPose("sit");
    if (now > plan.until) {
      plan = y < floor() - 1
        ? { kind: "fall", from: y, start: now }
        : { kind: "walk", direction: Math.random() < 0.5 ? -1 : 1, until: now + between(4000, 9000) };
    }
  }
}

let last = 0;
function live(now) {
  const elapsed = Math.min(now - last, 100);
  last = now;
  if (still.matches) {
    setPose("sit");
    frame = 0;
  } else {
    move(now, elapsed);
    animate(elapsed, plan.kind === "come" ? HURRY : 1);
  }
  draw();
  requestAnimationFrame(live);
}

room.addEventListener("click", (event) => {
  if (event.target.closest("a")) return;
  const box = room.getBoundingClientRect();
  const goal = {
    x: Math.min(rightEdge(), Math.max(0, event.clientX - box.left - canvas.offsetWidth / 2)),
    y: Math.min(floor(), Math.max(0, event.clientY - box.top - canvas.offsetHeight)),
  };
  if (still.matches) ({ x, y } = goal);
  else plan = { kind: "come", ...goal };
});

addEventListener("resize", () => {
  x = Math.min(x, rightEdge());
  if (plan.kind === "sit" || plan.kind === "walk") y = floor();
});

const sheet = new Image();
sheet.src = "cat.png";
sheet.decode().then(() => requestAnimationFrame((now) => {
  last = now;
  plan.until += now;
  y = floor();
  live(now);
}));

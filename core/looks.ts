// How she looks: her outfit, pattern, fur and eyes. Like cat.ts, this knows nothing about the browser.

type Shades = readonly [fur: string, shadow: string, deepShadow: string];

export const FURS = {
  White: ["#ffffff", "#dadde7", "#b7bccd"],
  Orange: ["#f6ad62", "#e28f42", "#bd6c2b"],
  Grey: ["#aeb2bd", "#9094a2", "#6d7180"],
  Cream: ["#fbe6c6", "#ecca9b", "#cda26c"],
  Black: ["#50515c", "#3f404a", "#2c2d35"],
} as const satisfies Record<string, Shades>;

// Used for the pattern when both furs are the same, so that a tabby still has stripes.
const DARKER: Record<Fur, Shades> = {
  White: ["#cfd3df", "#bcc1d0", "#a2a8ba"],
  Orange: ["#d67f2e", "#bf6d24", "#9a551a"],
  Grey: ["#7c8090", "#6b6f7e", "#555866"],
  Cream: ["#deb583", "#cb9f6c", "#ab8150"],
  Black: ["#30313a", "#292a32", "#1f2027"],
};

export const EYES = {
  Black: "#0a0a0a",
  Amber: "#e8a21c",
  Green: "#5fae5a",
  Blue: "#4f9fe0",
} as const;

// The cloth of each outfit, in the order of CLOTH in art/make_cat.py: cloth, its shadow and deep
// shadow, second cloth and its shadow, spots and their shadow, inner ear, light cloth, and
// the colour of the heart, horns or buttons.
export const CLOTH = {
  Bunny: ["#ffc9d3", "#f7a9b8", "#e388a0", "#fff1f3", "#ffdfe5", "#ffc9d3", "#f7a9b8", "#f58fa0", "#ffe4e9", "#f0718c"],
  Fox: ["#ee8b3e", "#d3702a", "#aa531b", "#fff3df", "#f0d9b8", "#ffe9c9", "#f3cfa0", "#fff3df", "#f6c59e", "#f0718c"],
  Shark: ["#8fc4ee", "#6ea8da", "#4c86bd", "#ffffff", "#dbe8f4", "#8fc4ee", "#6ea8da", "#8fc4ee", "#c7e2f6", "#f0718c"],
  Frog: ["#a3cc5c", "#84b040", "#62892c", "#fbefcf", "#ead9ac", "#8cba49", "#739d37", "#ffffff", "#d1e6ae", "#f0718c"],
  Raincoat: ["#7fa9e6", "#6089cc", "#4167a8", "#ffffff", "#dbe4f4", "#7fa9e6", "#6089cc", "#fba4af", "#bfd4f2", "#4167a8"],
  "Snow day": ["#f4f9ff", "#c5dcf0", "#93b7d8", "#f58fa0", "#dd6c84", "#f4f9ff", "#c5dcf0", "#fba4af", "#fafcff", "#f58fa0"],
  Cow: ["#fffaf2", "#e6ddd3", "#bdb1a6", "#fba4af", "#f0879a", "#45434b", "#323138", "#fba4af", "#fffcf8", "#f2b84b"],
  Leopard: ["#eec07c", "#d8a25a", "#b57f3c", "#fbe6c6", "#ecca9b", "#7d5230", "#65401f", "#65401f", "#f6e0be", "#f0718c"],
} as const;

export const OUTFITS = ["No outfit", ...(Object.keys(CLOTH) as (keyof typeof CLOTH)[])] as const;

// After Plain, the same order as PATTERNS in art/patterns.py.
export const PATTERNS = ["Plain", "Socks", "Patches", "Tabby", "Points"] as const;

export type Fur = keyof typeof FURS;
export type Eye = keyof typeof EYES;
export type Pattern = (typeof PATTERNS)[number];
export type Outfit = (typeof OUTFITS)[number];

export interface Look {
  outfit: Outfit;
  pattern: Pattern;
  main: Fur;
  second: Fur;
  leftEye: Eye; // left and right as you see them on the screen
  rightEye: Eye;
}

export const DEFAULT_LOOK: Look = {
  outfit: "No outfit",
  pattern: "Plain",
  main: "White",
  second: "White",
  leftEye: "Black",
  rightEye: "Black",
};

// The same order as PARTS in art/make_cat.py, after the three fur shades.
const FIXED = ["#0a0a0a", "#fba4af", "#f27b8f", "#ffdfe5", "#8ea2e0"];

/** The colour of one pixel. The numbers come from her pictures: see art/make_cat.py. */
export function paint(red: number, green: number, blue: number, look: Look): string {
  const part = Math.round(red / 20);
  if (part === 0 && look.outfit !== "No outfit") return CLOTH[look.outfit][Math.round(blue / 20) - 1];
  if (part >= 1 && part <= 3) {
    const marks = Math.round(green / 16);
    const bit = PATTERNS.indexOf(look.pattern) - 1;
    if (bit < 0 || !(marks & (1 << bit))) return FURS[look.main][part - 1];
    // Only stripes need to show on a cat of one colour.
    if (look.main !== look.second) return FURS[look.second][part - 1];
    return (look.pattern === "Tabby" ? DARKER : FURS)[look.main][part - 1];
  }
  if (part === 9) return EYES[look.leftEye];
  if (part === 10) return EYES[look.rightEye];
  return FIXED[part - 4] ?? "#ffffff"; // the last part is the light in her eyes
}

const pick = <T>(options: readonly T[], random: () => number): T =>
  options[Math.floor(random() * options.length)];

/** A random look. Some cats get two different eyes. */
export function surprise(random: () => number = Math.random): Look {
  const furs = Object.keys(FURS) as Fur[];
  const eyes = Object.keys(EYES) as Eye[];
  const pattern = pick(PATTERNS, random);
  const main = pick(furs, random);
  const others = furs.filter((fur) => fur !== main);
  const leftEye = pick(eyes, random);
  return {
    outfit: pick(OUTFITS, random),
    pattern,
    main,
    second: pattern === "Plain" ? main : pick(others, random),
    leftEye,
    rightEye: random() < 0.25 ? pick(eyes, random) : leftEye,
  };
}

/** Reads a saved look. Anything missing or unknown falls back to the default. */
export function readLook(saved: unknown): Look {
  const from = (saved ?? {}) as Record<string, unknown>;
  const known = <T extends string>(key: keyof Look, options: readonly string[]) =>
    (options.includes(from[key] as string) ? from[key] : DEFAULT_LOOK[key]) as T;
  return {
    outfit: known<Outfit>("outfit", OUTFITS),
    pattern: known<Pattern>("pattern", PATTERNS),
    main: known<Fur>("main", Object.keys(FURS)),
    second: known<Fur>("second", Object.keys(FURS)),
    leftEye: known<Eye>("leftEye", Object.keys(EYES)),
    rightEye: known<Eye>("rightEye", Object.keys(EYES)),
  };
}

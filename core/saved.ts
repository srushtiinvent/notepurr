// What Notepurr remembers between starts: her look, her size, her name and your notes.
import { SIZES } from "./cat.ts";
import { type Look, readLook } from "./looks.ts";

export const NAME_LENGTH = 14;
export const NOTE_LENGTH = 60;
export const MOST_NOTES = 50;
export const PAPERS = ["yellow", "blue", "pink"] as const;

export interface Note {
  text: string;
  paper: (typeof PAPERS)[number];
}

export interface Saved {
  look: Look;
  size: number; // one of SIZES
  name: string; // empty until you name her
  notes: Note[]; // newest first
}

/** Makes one line of text that is not too long. */
export const tidy = (text: unknown, length: number) =>
  typeof text === "string" ? [...text.replace(/\s+/g, " ").trim()].slice(0, length).join("") : "";

/** Reads what was saved. Anything missing or broken is left out, and the rest is kept. */
export function readSaved(saved: unknown): Saved {
  const from = (saved ?? {}) as Record<string, unknown>;
  const notes = Array.isArray(from.notes) ? from.notes : [];
  return {
    look: readLook(from.look),
    size: SIZES.find((size) => size === from.size) ?? 1,
    name: tidy(from.name, NAME_LENGTH),
    notes: notes
      .map((note) => ({
        text: tidy(note?.text, NOTE_LENGTH),
        paper: PAPERS.find((paper) => paper === note?.paper) ?? PAPERS[0],
      }))
      .filter((note) => note.text)
      .slice(0, MOST_NOTES),
  };
}

/** The next colour, so that two new notes never look the same. */
export const nextPaper = (notes: Note[]) =>
  PAPERS[notes.length ? (PAPERS.indexOf(notes[0].paper) + 1) % PAPERS.length : 0];

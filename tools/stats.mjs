// Shows how many times Notepurr was downloaded, and what changed since you last looked.
// Run:  node tools/stats.mjs
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const repo = process.argv[2] ?? "srushtiinvent/notepurr";
const saved = join(homedir(), ".cache", `${repo.replace("/", "-")}-stats.json`);

const answer = await fetch(`https://api.github.com/repos/${repo}/releases?per_page=100`);
if (!answer.ok) {
  console.error(`GitHub did not answer (${answer.status}). Try again in an hour.`);
  process.exit(1);
}
// GitHub counts each file of each version separately, so add the versions together.
const totals = {};
for (const release of await answer.json()) {
  for (const file of release.assets) {
    totals[file.name] = (totals[file.name] ?? 0) + file.download_count;
  }
}
if (Object.keys(totals).length === 0) {
  console.log("Nothing is published yet.");
  process.exit();
}

let before = null;
try {
  before = JSON.parse(readFileSync(saved, "utf8"));
} catch {
  // This is the first time.
}

const rows = [
  ["Mac downloads", "Notepurr-mac.dmg"],
  ["Windows downloads and updates", "Notepurr-windows.exe"],
  ["Mac updates", "Notepurr-mac.app.tar.gz"],
  ["Update checks", "latest.json"],
];
for (const [label, file] of rows) {
  const now = totals[file] ?? 0;
  const change = before ? `  (+${now - (before.totals[file] ?? 0)})` : "";
  console.log(`${label.padEnd(31)}${String(now).padStart(6)}${change}`);
}
if (before) {
  const hours = (Date.now() - before.time) / 3_600_000;
  const ago = hours < 48 ? `${hours.toFixed(1)} hours` : `${(hours / 24).toFixed(1)} days`;
  console.log(`\nThe numbers in brackets are since you last looked, ${ago} ago.`);
}
console.log("\nEach cat checks for updates when she starts and once a day while she runs.");

mkdirSync(join(homedir(), ".cache"), { recursive: true });
writeFileSync(saved, JSON.stringify({ time: Date.now(), totals }));

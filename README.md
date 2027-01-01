# Notepurr

A fluffy white cat who lives on your desktop.

![Notepurr sitting, walking and sleeping](art/preview.gif)

She walks along the top of your Dock, sits down for a rest, and keeps you company while you work. You can click everything around her, so she never gets in the way.

**[Download her for Mac or Windows](https://srushtiinvent.github.io/notepurr)**. She is free, early and in progress.

## What she does

- **Walks and sits** along the bottom of your screen, turning around at the edges
- **Comes when you call:** click an empty part of the desktop and she hurries over
- **Naps** when you have been away for 5 minutes, and wakes up when you come back
- **Can be picked up:** drag her anywhere, and she drops back down after a few seconds
- **Stays out of full-screen apps**

Right-click her, or use the cat in the menu bar, to hide her, put her to sleep, make her stay put, start her at login, or quit.

## Privacy

Notepurr needs no account and no special permissions. Once a day she asks GitHub whether there is a new version, and that is the only time she uses the internet. To know when to nap, she checks how long ago you last used the keyboard or mouse, never what you typed. To know when you call her, she checks where you clicked and whether a window is there.

## Run it yourself

You need a Mac with [Node.js](https://nodejs.org) 22.18 or newer, [pnpm](https://pnpm.io/installation) and [Rust](https://rustup.rs).

```sh
git clone https://github.com/srushtiinvent/notepurr.git
cd notepurr/desktop
pnpm install
pnpm tauri dev
```

To build the app, run `pnpm tauri build --bundles app`. To run the tests:

```sh
pnpm test                      # how she behaves
cd src-tauri && cargo test     # which clicks count as the desktop
```

## How it works

| Folder | What is inside |
| --- | --- |
| [`core`](core) | How she behaves, in plain TypeScript with no desktop code |
| [`desktop`](desktop) | The [Tauri](https://tauri.app) app: TypeScript for the cat, Rust for everything that talks to macOS and Windows |
| [`site`](site) | The download page |
| [`art`](art) | Python scripts that draw every frame, pixel by pixel |

- **The window moves with her.** It is see-through and only slightly bigger than she is, so clicks around her reach the apps below.
- **Calling her needs no permission.** The system reports each click, and the app looks through the list of open windows to see whether the click landed on the desktop.
- **She is drawn by code.** To change how she looks, edit `art/make_cat.py` and run it. It needs Python with Pillow.

## What comes next

- [ ] Visits: send your cat to a friend's screen with a little note. She will always ask before coming in
- [ ] Hats and different fur

Made by [Srushti Nerkar](https://github.com/srushtiinvent), inspired by a real cat.

# Notepurr

A fluffy white cat who lives on your desktop.

![Notepurr sitting, walking and sleeping](art/preview.gif)

She walks along the top of your Dock, sits down for a rest, and keeps you company while you work. You can click everything around her, so she never gets in the way.

**[Download her for Mac or Windows](https://srushtiinvent.github.io/notepurr)**. She is free, early and in progress.

## What she does

- **Walks and sits** along the bottom of your screen, turning around at the edges
- **Comes when you call:** click an empty part of the desktop and she hurries over
- **Purrs when you pet her:** stroke her back and forth with the mouse, without clicking, and hearts float up
- **Naps** when you have been away for 5 minutes, and wakes up when you come back
- **Can be picked up:** drag her anywhere, and she drops back down after a few seconds
- **Stays out of full-screen apps**

Right-click her, or use the cat in the menu bar, to call her in, put her to sleep, make her stay put, or quit.

## Her room

![Her room, with a cork board, her window and a wardrobe](art/room.png)

Click her icon to open it.

- **Name her:** click the ledge under her window
- **Dress her up:** the wardrobe has 8 plush outfits, 5 patterns, 5 fur colours, and a colour for each eye. She changes on your desktop right away
- **Make her smaller or bigger:** slide the paw in Settings
- **Leave yourself notes:** click the cork board
- **Let her out** on the desktop or call her in: click the rug

## Privacy

Notepurr needs no account and no special permissions. Her name, her look, her size and your notes are saved in a file on your computer and never leave it. Once a day she asks GitHub whether there is a new version, and that is the only time she uses the internet. To know when to nap, she checks how long ago you last used the keyboard or mouse, never what you typed. To know when you call her, she checks where you clicked and whether a window is there. To know when you pet her, she notices the mouse while it is over her.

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
pnpm test                      # how she behaves, petting, her colours and what she remembers
cd src-tauri && cargo test     # which clicks count as the desktop, and the saved file
```

## How it works

| Folder | What is inside |
| --- | --- |
| [`core`](core) | How she behaves, her colours and what is saved, in plain TypeScript with no desktop code |
| [`desktop`](desktop) | The [Tauri](https://tauri.app) app: TypeScript for the cat and her room, Rust for everything that talks to macOS and Windows |
| [`site`](site) | The download page |
| [`art`](art) | Python scripts that draw every frame, pixel by pixel |

- **The window moves with her.** It is see-through and only slightly bigger than she is, so clicks around her reach the apps below.
- **Calling her needs no permission.** The system reports each click, and the app looks through the list of open windows to see whether the click landed on the desktop.
- **She is drawn by code.** To change how she looks, edit `art/make_cat.py` and run it. `art/outfits.py` draws her outfits and `art/make_room.py` draws her room. They need Python with Pillow.
- **One picture makes every cat.** `cat.png` does not hold colours. It says what each pixel is, such as fur, a stripe or an eye, and the app paints her in the colours you chose.

## What comes next

- [x] Outfits, patterns, fur and eye colours
- [x] Petting, and five sizes
- [ ] Visits: send your cat to a friend's screen with a little note. She will always ask before coming in

Made by [Srushti Nerkar](https://github.com/srushtiinvent), inspired by a real cat.

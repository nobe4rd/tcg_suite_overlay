# TCG Stream Suite

A browser-based overlay system for Pokemon TCG live streams. One control page drives
the scoreboard, card viewer, caster cards and standings overlays in OBS, and card
search runs against a local, always-fresh index of Standard-legal cards.

## Quick start

```
python3 server.py
```

Then open <http://127.0.0.1:8000> (it redirects to `control.html`). Keep that tab open
while you stream. Python 3 is the only requirement; there is nothing to install.

On every launch the server refreshes a local card index in the background (needs
internet, about a minute the first time, then it is reused for 24 hours). The status
line on the Match tab shows the progress.

## The control page (`control.html`)

| Tab | What it does |
|---|---|
| **Match** | Round label, score / prizes / penalties for each side, swap sides, reset. Card search, preview and push-to-stream live on the same screen. |
| **Players** | Pick the two players on stream from the standings list (or type a custom name), choose which side each is on, set accent colors. Names and W-L-T records go straight to the scoreboard. |
| **Casters** | Caster names and handles; show, hide or swap the caster overlay. |
| **Standings** | Edit the standings table (win = 3 points, tie = 1) and sync it to the standings overlay and the Players list. |
| **Settings** | Card index status and refresh, copyable OBS URLs, and **Start a new event** (clears players, scores, standings and casters). |

### Name backdrops

The scoreboard can show a card's art or a Pokémon sprite behind each player's name, on top of
the subtle wash in their accent color.

1. On the **Match** tab, preview a card.
2. Under *Name backdrop*, pick the player and **Card art** or **Pokémon sprite**, then
   **Set as name backdrop**.
3. On the **Players** tab you can see each backdrop, remove it, and choose the strength
   (Subtle, Medium or Bold). A dark gradient always sits behind the names so they stay
   readable; Subtle is the most conservative.

Sprites are the official artwork from the public [PokeAPI sprites](https://github.com/PokeAPI/sprites)
repository and need internet in the OBS browser source, like the card art does. Trainer and
energy cards have no Pokémon, so only card art is available for them. A backdrop belongs to the
player: it moves with them when you swap sides, and **Start a new event** clears it.

## OBS browser sources

Add each as a Browser Source using the URLs on the Settings tab
(for example `http://127.0.0.1:8000/scoreboard.html`). Backgrounds are transparent.

| Overlay | File | Suggested size |
|---|---|---|
| Scoreboard | `scoreboard.html` | 1200 x 200 |
| Card viewer | `card-viewer.html` | 1920 x 1080 (full canvas) |
| Casters | `caster-overlay.html` | 1920 x 1080 (full canvas) |
| Standings | `standings-display.html` | content is about 900 px wide; position it on your canvas |

## Card search

- Search is instant and local. Legality comes from each card's own Standard flag in
  [TCGdex](https://tcgdex.dev), so there is no set list to maintain.
- By default only base rarities show: Common, Uncommon, Rare, Double rare (regular ex)
  and ACE SPEC Rare. Click the rarity chips above the results to include illustration
  rares, full arts, promos and so on. Your choice is remembered.
- When the same card has several identical reprints, the newest printing is shown.
- Click a card to preview it (low-res, instant). **Push to stream** sends the high-res
  art to the card viewer, with an optional auto-hide timer.
- `card_index.json` is generated and ignored by git. Use **Refresh card index** on the
  Settings tab after a new set releases or a rotation happens.

## Files

```
server.py               local server: serves the pages, saves stream_data.json, builds the card index
card_index.py           builds card_index.json from TCGdex
control.html            the single control page
scoreboard.html         \
card-viewer.html         |  overlays for OBS
caster-overlay.html      |
standings-display.html  /
overlay.css, overlay.js shared look and helpers for the overlays
stream_data.json        shared live state (the overlays poll it)
tools/audit_rarities.py lists the rarity values and Standard legality in TCGdex data
tests/                  unit tests
legacy_system/          the original separate control pages, kept as a backup
```

## Tests

```
python3 -m unittest discover -s tests
```

There are also optional browser-less UI tests for the control page and the four overlays
(`npm install jsdom`, then `node tests/control_ui_test.js` and `node tests/overlays_ui_test.js`).

## Legacy pages

The original `controller.html`, `settings.html`, `caster-settings.html` and
`standings-controller.html` are in `legacy_system/` and still work against the same
data. See `legacy_system/README.md`.

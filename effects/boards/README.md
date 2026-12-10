# Boards pack (experimental)

A "graphics that pop out" kit: full-screen paper boards with small animated pieces on them, in Helvetica Neue +
Instrument Serif Italic type on paper with one accent colour (`--accent` from `brand-kit/tokens.css`). **Separate
from the main effects**: it loads only when a reel uses a `board-*` effect and changes nothing else, so you can
try it without touching your brand look.

How a beat works: a `board-paper` covers the camera for the window, the piece sits on top, captions are hidden there,
one sound from your SFX folder (`assets/sfx/`) lands on the cut or the key moment. Keep back-to-back boards on **one** paper
(one window) so the face doesn't flash between them. Pieces that work over the face: `board-chapter`, `board-widget`
(with `focus`), `board-ring`.

`*word*` in any text = italic serif. All times are absolute cut-timeline seconds.

| type | What it is | Options |
|---|---|---|
| `board-paper` | Paper background covering the shot | `tone` "paper"\|"ink", `grid` |
| `board-roadmap` | Numbered diamonds joined by a line, labels, optional title | `items` [{label, at}], `title`, `kicker`, `active`, `y` |
| `board-chapter` | Pill on the face shot: diamond number + kicker + label, stays for the chapter | `n`, `kicker` "Principle", `label`, `y` 1240 |
| `board-ring` | Ring fills and counts to a percent, label under it | `value`, `label`, `countAt`, `countDur`, `size`, `y` |
| `board-widget` | Dark app card with a counting number and buttons; cursor taps the first | `kicker`, `value`, `from`, `prefix`, `unit`, `steps` [{value, at}], `buttons`, `tapAt`, `y` |
| `board-bigword` | Small setup line, one huge word, small italic aside, sparkle | `setup`, `word`, `aside`, `wordAt`, `size`, `y` |
| `board-check` | Title + rows that tick in on their words | `title`, `items` [{text, at}], `y` |
| `board-compare` | Two cards (photo or text), label + counting value; last card wins | `title`, `cards` [{src?/text?, label, value?, prefix?, at, position?}], `y` |
| `board-bubbles` | Centre circle (photo/text) with labelled bubbles popping around | `center` {src\|text}, `items` [{text, at}], `title`, `y` |
| `board-chart` | Curve or steps drawing up, tag at the peak, caption | `title`, `shape` "rise"\|"steps", `drawAt`, `drawDur`, `label`, `caption`, `y` |
| `board-phone` | Phone with rows whose toggles switch on, a notification, a button the cursor taps | `header`, `rows` [{text, sub, at}], `notify` {text, sub, at}, `button` {text, tapAt}, `y` |

Accent colour: `--bd-accent` in `boards.css` (follows `--accent` from `brand-kit/tokens.css` by default; set it to any colour to give boards their own).

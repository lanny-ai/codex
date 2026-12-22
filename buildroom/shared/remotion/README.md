# Remotion prototype: moving cards and captions in the member's brand

A prototype, not part of any skill yet. It shows that [Remotion](https://www.remotion.dev) can make the still parts of a Video Director cut move, in the member's own colors and fonts, while the member's real footage stays the center of the video. Remotion only adds layers; ffmpeg still joins the footage.

Nothing here is wired into a SKILL.md, the build scripts or the connector. The Studio brand file leaves this folder out (`omit` in `brand/studio.json`), because local renders are not text.

Why `shared/remotion/` and not `shared/media/remotion/`: `build-skills.sh` copies every entry of `shared/media/` into the media skills with a plain `cp`, which stops on a folder (and `tests/media` expects every entry there to be a file copied into the skills). If this moves into `shared/media/` later, those two loops need to skip folders first.

## What is in this folder

| File | What it does |
|---|---|
| `src/EndCard.jsx` | The animated end card: the ask as the headline (`*words*` take the accent color), the URL, the button label, an optional photo inset, the logo or the brand name. Everything is in by 1.3 s, then holds at least 2.5 s. Text stays inside the same safe zones `render_static.mjs` uses (`SAFE_CARD` in `src/shared.js`), and the headline shrinks to fit; if it still does not fit, the render fails with a message instead of clipping. |
| `src/LowerThird.jsx` | Name and title on a brand plate. Slides in, holds, slides out. Transparent background. Sits at the bottom of the video safe zone, raised so it never stacks on the captions. |
| `src/Captions.jsx` | Word-by-word captions from `transcribe.py`'s word timings: each cue pops in and the word being spoken sits on an accent highlight. Brand body font, brand colors, the same margins as the burned captions in `assemble_video.py`. Transparent background. |
| `src/shared.js` | Sizes, safe zones (`SAFE_CARD` from `render_static.mjs`, `SAFE_VIDEO` from `videolib.py`) and the contrast helpers. |
| `render.mjs` | One command renders all three, for a list of ratios, from one props JSON, with `@remotion/renderer`. |
| `demo.mjs` | The overlay demo: a stand-in test clip, the layers laid over it with ffmpeg, the end card appended, one 9:16 MP4 out. |
| `sample/` | A made-up brand (Harbor Lane Bookkeeping), a made-up transcript, and a placeholder inset picture. No real people, members or clients. |

## Run it

Needs Node 18 or newer (tested on Node 22) and ffmpeg on the PATH (or `FFMPEG` set) for the demo.

```bash
cd buildroom/shared/remotion
npm ci                                   # or npm install; about 260 MB in node_modules
node render.mjs sample/props.json --ratios 9x16,4x5,1x1 --stills    # writes out/
node demo.mjs                            # writes demo/demo_9x16.mp4 and three frames
npx remotion studio src/index.jsx        # optional: preview and scrub in the browser
```

`render.mjs` options: `--out <dir>` (default `out/`), `--only EndCard,LowerThird,Captions`, `--alpha prores|webm`, `--stills` (one PNG of each piece), `--concurrency N`.

Output per ratio:

- `<id>_endcard_<ratio>.mp4`: H.264, no audio (ffmpeg adds silence when it joins the card).
- `<id>_lowerthird_<ratio>.mov` and `<id>_captions_<ratio>.mov`: ProRes 4444 with alpha. Large (about 4 MB a second at 9:16) but every ffmpeg build reads its alpha. With `--alpha webm`: VP9 with alpha, far smaller, but ffmpeg must be told to decode it with `-c:v libvpx-vp9` before the `-i`, or the alpha is dropped.
- `<id>.remotion.json`: what was rendered, how long each took, and the caption cues.

Browser: `REMOTION_BROWSER`, else `/opt/pw-browsers/chromium` when it exists, else `CHROME_PATH` (the variable `render_static.mjs` reads), else Remotion downloads its own headless Chrome once (about 90 MB).

Fonts: local `font_files` from the brand are used first. Otherwise the fonts named in `display_font` and `body_font` are fetched from Google Fonts once, inlined, and cached in `.cache/fonts/`, so renders after the first need no network. A font that cannot be found falls back to a system font, with a warning.

## The props file

The `brand` object is the one `render_static.mjs` takes, so the Brand Kit's colors and fonts flow in unchanged (`kit.json` `colors.bg`, `colors.ink` as `fg`, `colors.accent`, `colors.muted`; `fonts.head.family` as `display_font` with its `files` as `font_files.display`, and the same for `body`). Paths are relative to the props file.

```json
{
 "id": "HL-demo", "fps": 30,
 "brand": {"name": "Harbor Lane Bookkeeping", "logo": "",
           "display_font": "Fraunces", "body_font": "Source Sans 3", "font_files": {},
           "bg": "#0e2a3b", "fg": "#f6f1e7", "accent": "#f0a93b", "muted": "#9fb6c3"},
 "end_card": {"hook": "Get your books *caught up* before tax season", "url": "harborlanebooks.example",
              "cta": "Book a free 20-minute call", "inset": {"src": "inset.svg", "caption": "Your photo here"}, "dur": 4.0},
 "lower_third": {"name": "Alex Sample", "title": "Owner, Harbor Lane Bookkeeping", "dur": 4.5},
 "captions": {"transcript": "transcript.json", "size": 64, "max_chars": 26}
}
```

`end_card` may be left out when the props file has a `render_static.mjs` style `copy` block (`hook`, `sub`, `url`, `cta`). `captions` also takes `color`, `box`, `box_alpha` and `font`, as the burned captions do. The transcript is `transcribe.py`'s output as it is: `{"words": [{"w": "Most", "start": 0.35, "end": 0.71}, ...]}`. Cues are grouped by a simplified port of `videolib.caption_lines` (sentences, at most two balanced lines of `max_chars`, no line ending on "the", "a", "to" and the like); a real integration should take the cues from `caption_lines` itself so burned and animated captions always break the same way.

## How it would plug into assemble_video.py

The end card works today as a plain video clip: the assembler treats every `"type": "card"` clip as a still picture, so the moving card goes in as B-roll with its own length, muted.

```json
{"src": "motion/HL-demo_endcard_{ratio}.mp4", "type": "broll", "in": 0, "out": 4.0}
```

One small change makes it first class: let a `card` clip whose `src` is a video play as video (in `segment()` and `clip_duration()`), so the captions keep stopping before it as they do for the PNG card.

The overlays need two additions to `edit.json`:

```json
"overlays": [
  {"src": "motion/HL-demo_lowerthird_{ratio}.mov", "at_word": "Most owners", "lead": 0.2}
],
"captions": {"mode": "motion", "transcript": "transcript.json", "src": "motion/HL-demo_captions_{ratio}.mov"},
"motion": {"props": "motion/props.json", "render": true}
```

- `overlays`: alpha videos laid over the joined timeline at `at` seconds, or at `at_word` from the transcript as cutaways already allow, with `overlay=eof_action=pass` and a `setpts` shift, the same pattern `demo.mjs` uses. They go on after cutaways and before the loudness pass, so the review sees them.
- `captions.mode: "motion"`: a fourth caption mode next to `burn`, `submagic` and `none`. The assembler overlays the captions video on the clean cut instead of burning an ASS file, and stops it before the end card as burned captions do now.
- `motion.render`: when true, the assembler runs `render.mjs` for the edit's ratios first, so one command still builds everything. The edit report would log the Remotion render like every other command.

## What it costs to run

On a 4-core machine (no GPU), 30 fps, Remotion 4.0.547, Chromium from Playwright:

| Piece (9:16) | Length | Render time |
|---|---|---|
| End card (H.264) | 4.0 s | about 11 s |
| Lower third (ProRes 4444) | 4.5 s | about 15 s |
| Captions (ProRes 4444) | 12.8 s | about 35 s |
| Bundle (once per run) | | 3 to 14 s |

The demo's ffmpeg overlay and join takes about 13 s more. Times grow with the video's length (captions) and the number of ratios; a 60-second cut in three ratios would take several minutes on a laptop.

A member's computer needs: Node 18 or newer, about 260 MB for `node_modules`, about 90 MB more if Remotion downloads its own browser (none if Chrome or Chromium is already there and `REMOTION_BROWSER` or `CHROME_PATH` points at it), ffmpeg (already required by the Video Director), and roughly 5 MB of disk per second of ProRes overlay while rendering.

## Licensing

Remotion is free for individuals and for companies of up to 3 people; larger companies need a company license. AI Momentum Labs' own use is being confirmed with Remotion before this ships to members. Each member's own business size decides whether they need a license for renders on their own computer. If a business holds a license, set `REMOTION_LICENSE_KEY` and `render.mjs` passes it to Remotion.

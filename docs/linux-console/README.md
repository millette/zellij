# Zellij on the Linux text console

Notes for retesting `~/term-layout.sh zellij`, a personal script that opens five
panes and a clock line on a 240x67 text console. These notes exist only on this
fork. Results are from 2026-12-13, with Zellij 0.46.1.

## Problems and workarounds

| Problem | Workaround in `term-layout.sh` | Upstream |
|---|---|---|
| A click at column 96 or beyond freezes the keyboard | `--mouse-mode false` on the text console | Not reported: [draft](drafts/invalid-utf8-freezes-keyboard.md) |
| A click at column 95 or before types stray text | same | [PR 5696](https://github.com/zellij-org/zellij/pull/5696), open |
| The clock line is hidden | `--pane-frame-style full` | Not reported: [draft](drafts/frame-style-hides-one-row-pane.md) |
| No drag, wheel or pointer motion | none, so the script refuses `--hover` with Zellij there | [Issue 2952](https://github.com/zellij-org/zellij/issues/2952) (gpm), open |

## Why clicks go wrong

Zellij asks for SGR mouse reports. The kernel console ignores that and sends the
old X10 format: `ESC [ M`, then one byte each for button, column and row, each
with 32 added. Two separate faults follow, both in
`zellij-utils/src/vendored/termwiz/input.rs`:

1. **No X10 parser.** The report is read as typed keys, hence the stray text.
2. **An invalid UTF-8 byte is never discarded.** From column 96, the column byte is
   0x80 or more, which is usually not valid UTF-8 here. `decode_one_char` returns
   `None`, and `process_bytes` takes that to mean "wait for more data". The byte
   stays at the front of the buffer, so nothing typed later gets through.

The second fault needs no mouse: a single 0xE9 byte also freezes the keyboard.
From reading the PR 5696 diff, it fixes the clicks, but not that byte.

`input.rs` is the same in v0.46.1 and in `main` at 4ddf76af8.

## Retest without a console

Both scripts start throwaway sessions with their own config, sockets and cache.
Pass another binary as the first argument to test a different build.

```sh
docs/linux-console/mouse-bytes.py    # about 1 minute, needs Python 3
docs/linux-console/frame-title.sh    # about 20 seconds, needs tmux
```

Results with 0.46.1:

| Input sent | Keyboard | Stray text in the pane |
|---|---|---|
| SGR click, column 120 | works | none |
| X10 click, column 50 | works | `M R4M#R4` |
| X10 click, column 95 | works | `M <DEL>4M#<DEL>4` |
| X10 click, column 96 | **frozen** | `M ` |
| X10 click, column 181 | **frozen** | `M ` |
| One byte 0xE9, no mouse | **frozen** | none |
| One byte 0x80, no mouse | **frozen** | none |

| Frame style | Clock line |
|---|---|
| `titles` (default) | **hidden** |
| `full` | visible |
| `none` | **hidden**, but 0.46.1 treats `none` as `titles` (fixed in `main` by PR 5621) |

## Retest on a real console

Do this once the scripts pass, since they only imitate the console.

1. Log in on a second console, ready to run `pkill -x -t ttyN zellij`, where `ttyN`
   is the console under test.
2. With `consolation` running, start `zellij --mouse-mode true` directly, not through
   `term-layout.sh`.
3. Click left of column 96, then right of it, typing a few letters after each click.
4. Pass: the clicked pane gets the focus, the letters arrive, and nothing else does.

## When upstream is fixed

In `start_zellij`, in `term-layout.sh`:

- **Clicks fixed:** remove the `--mouse-mode false` line. Two limits remain: the kernel
  cannot report clicks past column 223, and while Zellij reads the mouse,
  `consolation` no longer selects text.
- **Clock line fixed:** `--pane-frame-style full` becomes a matter of taste.
- **`--hover`:** keep refusing it. The kernel never reports motion, so it needs gpm
  support or a relay.

Then update the mouse section of the script's own documentation, `term-layout.md`.

## Drafts

Nothing in `drafts/` has been posted. `CONTRIBUTING.md` asks people not to use LLMs to
write issue text, and these drafts were written by one: **use them as notes and write
the issue in your own words.**

| Draft | Type | Before posting |
|---|---|---|
| [Invalid UTF-8 byte freezes the keyboard](drafts/invalid-utf8-freezes-keyboard.md) | new issue | ready to evaluate |
| [Frame style hides a one-row pane](drafts/frame-style-hides-one-row-pane.md) | new issue | test a build of `main` |
| [Console clicks and PR 5696](drafts/comment-pr-5696.md) | comment | build and test the PR |

No new issue for gpm: 2952 covers it, and 4516 was closed.

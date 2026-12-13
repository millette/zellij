---
title: "pane_frame_style \"titles\" draws over a one-row borderless pane at the top"
type: issue
repo: zellij-org/zellij
template: bug_report.md
labels: ["suspected bug"]
status: draft # test a build of main first
priority: medium
tested_version: 0.46.1
tested_on_main: false # main has related layout changes: 6077 and 5621
created_at: 2026-12-13
related: [6072, 6077, 5620, 5533]
llm_written: true # CONTRIBUTING.md: rewrite in your own words before posting
---

## Issue description

With the default `pane_frame_style "titles"`, a `size=1 borderless=true` terminal pane at
the top of a layout is invisible: the line above the panes below is drawn over it. With
`"full"` it is visible.

## Minimal reproduction

`layout.kdl`:

```kdl
layout {
    pane size=1 borderless=true {
        command "sh"
        args "-c" "while printf '\\r\\033[KCLOCK-LINE'; do sleep 1; done"
    }
    pane split_direction="vertical" {
        pane
        pane
    }
}
```

1. `zellij -n layout.kdl options --pane-frame-style titles`: `CLOCK-LINE` is not shown.
2. `zellij -n layout.kdl options --pane-frame-style full`: it is shown.

## Other relevant information

Zellij 0.46.1, Linux, 100x30. #6072 was similar, but with plugin bars at the bottom.

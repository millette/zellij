---
title: "Console clicks and PR 5696"
type: comment
repo: zellij-org/zellij
target: 5696
status: draft # build and test the PR first
priority: medium
tested_version: 0.46.1
tested_on_main: false
created_at: 2026-12-13
related: [2952]
llm_written: true # CONTRIBUTING.md: rewrite in your own words before posting
---

The Linux text console also needs this: it only sends X10 reports, for example with
`consolation`. On 0.46.1, a click left of column 96 types text into the pane, and a click
from column 96 on freezes the keyboard, because the column byte isn't valid UTF-8.

<!-- Add only after testing: "With this PR, both clicks work." -->

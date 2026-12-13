---
title: "A single invalid UTF-8 byte on stdin freezes all keyboard input"
type: issue
repo: zellij-org/zellij
template: bug_report.md
labels: ["suspected bug"]
status: draft
priority: high
tested_version: 0.46.1
tested_on_main: false # the code is unchanged there
created_at: 2026-12-13
related: [5696, 5742, 4650]
llm_written: true # CONTRIBUTING.md: rewrite in your own words before posting
---

## Issue description

If the client reads one byte that isn't valid UTF-8, it ignores everything typed
afterwards. The session has to be killed from another terminal.

`decode_one_char` (`vendored/termwiz/input.rs`) returns `None` both for an incomplete
character and for an invalid byte. `process_bytes` waits for more data in both cases,
so an invalid byte stays at the front of the buffer forever.

## Minimal reproduction

```python
import os, pty, sys, threading, time
pid, fd = pty.fork()
if pid == 0:
    os.execvp("zellij", ["zellij", "-s", "utf8-freeze"])
def show():
    while True:
        sys.stdout.buffer.write(os.read(fd, 65536)); sys.stdout.flush()
threading.Thread(target=show, daemon=True).start()
time.sleep(5); os.write(fd, b"echo before\r")
time.sleep(2); os.write(fd, b"\xe9")            # Latin-1 "é"
time.sleep(1); os.write(fd, b"echo after\r")    # never arrives
time.sleep(3)
```

Then run `zellij kill-session utf8-freeze`.

## Other relevant information

Zellij 0.46.1, Linux. I hit this on the Linux text console: it sends mouse clicks in
the X10 format, where the column byte is 0x80 or more from column 96. #5696 would parse
those clicks, but other invalid bytes would still freeze the input.

#5742 is a different invalid UTF-8 bug, in bracketed paste.

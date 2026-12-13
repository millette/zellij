#!/usr/bin/env python3
"""Replay console mouse bytes into zellij, without a console or a mouse.

Usage: mouse-bytes.py [ZELLIJ_BINARY]     (default: the zellij in PATH)

Each case starts a throwaway zellij (own config, sockets and cache) in a
240x67 pseudo-terminal. Its only pane records every byte it receives. The
script sends the case's bytes, then types "ok", and reports:
  stray     bytes the pane received that nobody typed
  keyboard  whether "ok" still arrived
"""
import fcntl, os, pty, select, shutil, signal, struct, subprocess, sys, tempfile
import termios, time

COLS, ROWS = 240, 67


def x10(button, col, row):
    """The only mouse report the Linux console can send."""
    return b"\x1b[M" + bytes((button + 32, col + 32, row + 32))


def click(col, row):
    return [x10(0, col, row), x10(3, col, row)]


CASES = [
    ("nothing sent (control)", []),
    ("SGR click, column 120 (control)", [b"\x1b[<0;120;20M", b"\x1b[<0;120;20m"]),
    ("X10 click, column 50", click(50, 20)),
    ("X10 click, column 95", click(95, 20)),
    ("X10 click, column 96", click(96, 20)),
    ("X10 click, column 181", click(181, 11)),
    ("no mouse: one byte 0xE9 (Latin-1 e acute)", [b"\xe9"]),
    ("no mouse: one byte 0x80", [b"\x80"]),
    ("no mouse: valid UTF-8 e acute (control)", ["é".encode()]),
]


def pump(fd, seconds):
    """Drain zellij's output, as a terminal would."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        if select.select([fd], [], [], left)[0]:
            try:
                if not os.read(fd, 65536):
                    return
            except OSError:
                return


def run(zellij, reports):
    tmp = tempfile.mkdtemp(prefix="zmouse-")
    record, config, layout = (f"{tmp}/{n}" for n in ("record", "config.kdl", "layout.kdl"))
    with open(config, "w") as f:
        f.write("show_startup_tips false\nshow_release_notes false\n"
                "session_serialization false\nmouse_mode true\n")
    with open(layout, "w") as f:
        f.write('layout {\n pane command="sh" {\n'
                f'  args "-c" "stty raw -echo; echo ready > {record}.ready; exec cat > {record}"\n'
                " }\n}\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ZELLIJ")}
    env.update(ZELLIJ_SOCKET_DIR=f"{tmp}/s", ZELLIJ_CONFIG_DIR=tmp,
               XDG_CACHE_HOME=f"{tmp}/cache", XDG_DATA_HOME=f"{tmp}/data", TERM="linux")
    session = "mouse-bytes"
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe(zellij, [zellij, "--config", config, "--session", session,
                            "--new-session-with-layout", layout], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    try:
        for _ in range(60):
            pump(fd, 0.5)
            if os.path.exists(record + ".ready"):
                break
        else:
            raise RuntimeError("zellij did not start its pane in 30 seconds")
        pump(fd, 2)
        before = os.path.getsize(record)
        for report in reports:
            os.write(fd, report)
            pump(fd, 0.3)
        pump(fd, 1)
        os.write(fd, b"ok")
        pump(fd, 1.5)
        with open(record, "rb") as f:
            return f.read()[before:]
    finally:
        subprocess.run([zellij, "kill-session", session], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
        os.close(fd)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    zellij = sys.argv[1] if len(sys.argv) > 1 else "zellij"
    print(subprocess.check_output([zellij, "--version"], text=True).strip())
    for name, reports in CASES:
        got = run(zellij, reports)
        alive = got.endswith(b"ok")
        stray = got[:-2] if alive else got
        print(f"{name:43} keyboard: {'works ' if alive else 'FROZEN'}  stray: {stray or '-'}",
              flush=True)


main()

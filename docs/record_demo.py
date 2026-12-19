"""Record the README's terminal demo from real CLI output.

    python docs/record_demo.py demo.cast
    npx svg-term-cli --in demo.cast --out docs/demo.svg --window --no-cursor

Builds a disposable project in which one study has already evaluated the holdout, runs
the commands below against it, and writes what they printed as an asciicast v2 file.
Only the typing speed and pauses are invented.
"""

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

WIDTH, HEIGHT = 100, 31
PROMPT = "\x1b[1;32m$\x1b[0m "
COMMENT = "\x1b[2m"
RESET = "\x1b[0m"

BACKTEST = """import json, pathlib, random
random.seed(7)
edge = sum(random.gauss(2.1, 9) for _ in range(5000)) / 5000
pathlib.Path("results").mkdir(exist_ok=True)
pathlib.Path("results/summary.json").write_text(json.dumps({"net_bps_per_trade": round(edge, 2)}))
print(f"net edge {edge:.2f} bps/trade")
"""


def main(destination: str) -> None:
    with tempfile.TemporaryDirectory(prefix="nullfield-demo-") as directory:
        root = Path(directory)
        work = root / "code"
        work.mkdir()
        (work / "backtest.py").write_text(BACKTEST)
        launcher = root / "bin" / "nullfield"
        launcher.parent.mkdir()
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m nullfield "$@"\n')
        launcher.chmod(0o755)
        env = {**os.environ, "NULLFIELD_HOME": str(root / "home"),
               "PATH": f"{launcher.parent}{os.pathsep}{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}

        def shell(command: str, check: bool = True) -> str:
            result = subprocess.run(["sh", "-c", command], cwd=work, env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if check and result.returncode:
                raise SystemExit(f"{command}\n{result.stdout}")
            return result.stdout

        def setup(*args: str) -> dict:
            return json.loads(shell(shlex.join(["nullfield", *args])))

        # Off screen: a first study freezes its plan and evaluates the holdout once.
        setup("project", "create", "momentum", "--name", "Momentum costs",
              "--objective", "Decide whether the signal survives realistic costs.")
        setup("sample", "define", "--project", "momentum", "train", "--dataset", "prices",
              "--start", "2010-01-01", "--end", "2013-12-31", "--role", "development")
        setup("sample", "define", "--project", "momentum", "holdout", "--dataset", "prices",
              "--start", "2014-01-01", "--end", "2016-12-31", "--role", "holdout")
        first = setup("study", "create", "--project", "momentum", "--title", "Does the signal survive costs?",
                      "--plan", "Reject if the holdout net edge is below 3 bps per trade. One evaluation.")["id"]
        setup("study", "freeze", "--project", "momentum", first)
        setup("run", "start", "--project", "momentum", "--study", first, "--cwd", ".",
              "--sample", "train:fit", "--sample", "holdout:evaluate", "--", "python", "backtest.py")
        second = setup("study", "create", "--project", "momentum", "--title", "Does a volatility filter rescue it?",
                       "--plan", "Trade only in low-volatility regimes. Reject below 3 bps per trade.")["id"][:8]
        setup("study", "freeze", "--project", "momentum", second)

        run = f"nullfield run start --project momentum --study {second} --cwd ."
        scenes = [
            ("# An earlier study spent the holdout. A new study tries a filtered variant on it.",
             f"{run} --sample holdout:evaluate -- python backtest.py"),
            ("# A new window over the same dates doesn't reset the history.",
             "nullfield sample define --project momentum recent --dataset prices "
             "--start 2015-01-01 --end 2016-06-30 --role development > /dev/null"),
            (None, f"{run} --sample recent:evaluate -- python backtest.py"),
            ("# The ledger shows what every sample has been used for.",
             "nullfield context --project momentum | grep -A3 '^## Evaluation'"),
        ]

        clock, events = 0.6, []

        def emit(text: str, pause: float) -> None:
            nonlocal clock
            events.append([round(clock, 3), "o", text.replace("\n", "\r\n")])
            clock += pause

        for comment, command in scenes:
            if comment:
                emit(f"{COMMENT}{comment}{RESET}\n", 1.4)
            emit(PROMPT, 0.4)
            for character in command:
                emit(character, 0.022)
            emit("\n", 0.5)
            emit(shell(command, check=False) + "\n", 3.2)
        emit("", 3.0)

    header = {"version": 2, "width": WIDTH, "height": HEIGHT, "env": {"TERM": "xterm-256color", "SHELL": "/bin/sh"}}
    lines = [json.dumps(header)] + [json.dumps(event, ensure_ascii=False) for event in events]
    Path(destination).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

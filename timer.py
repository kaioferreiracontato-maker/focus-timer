#!/usr/bin/env python3
import time
import sys
import os
import json
import signal
from datetime import datetime

WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
SESSIONS_BEFORE_LONG = 4

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
HISTORY_FILE = os.path.join(SCRIPT_DIR, "history.json")

ESC = "\033"
RESET       = f"{ESC}[0m"
BOLD        = f"{ESC}[1m"
DIM         = f"{ESC}[2m"
GREEN       = f"{ESC}[38;5;114m"
YELLOW      = f"{ESC}[38;5;221m"
CYAN        = f"{ESC}[38;5;116m"
RED         = f"{ESC}[38;5;203m"
PURPLE      = f"{ESC}[38;5;141m"
WHITE       = f"{ESC}[97m"
BG_GREEN    = f"{ESC}[48;5;22m"
BG_YELLOW   = f"{ESC}[48;5;58m"
BG_CYAN     = f"{ESC}[48;5;23m"
CLEAR_LINE  = f"{ESC}[2K\r"
HIDE_CURSOR = f"{ESC}[?25l"
SHOW_CURSOR = f"{ESC}[?25h"


def beep():
    sys.stdout.write("\a\a")
    sys.stdout.flush()


def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return {"sessions": []}


def save_session(kind, minutes, completed):
    data = load_history()
    data["sessions"].append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M"),
        "kind": kind,
        "minutes": minutes,
        "completed": completed,
    })
    with open(HISTORY_FILE, "w") as f:
        json.dump(data, f, indent=2)


def today_stats():
    data = load_history()
    today = datetime.now().strftime("%Y-%m-%d")
    sessions = [s for s in data["sessions"] if s["date"] == today and s["kind"] == "work" and s["completed"]]
    total_min = sum(s["minutes"] for s in sessions)
    return len(sessions), total_min


def bar(elapsed, total, width=28):
    filled = int(width * elapsed / total)
    pct = int(100 * elapsed / total)
    b = "▓" * filled + "░" * (width - filled)
    return b, pct


def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def divider(char="─", width=44):
    return f"{DIM}{char * width}{RESET}"


def run_phase(label, color, bg_color, icon, minutes, kind):
    total = minutes * 60
    interrupted = False

    def handle_sigint(sig, frame):
        nonlocal interrupted
        interrupted = True

    old = signal.signal(signal.SIGINT, handle_sigint)

    sys.stdout.write(HIDE_CURSOR)

    print(f"\n  {color}{BOLD}{icon}  {label}{RESET}")
    print(f"  {divider()}")

    start = time.time()
    while True:
        elapsed = time.time() - start
        remaining = total - elapsed

        if remaining <= 0 or interrupted:
            break

        b, pct = bar(elapsed, total)
        rem_str = format_time(remaining)
        elapsed_str = format_time(elapsed)

        line = (
            f"  {color}{b}{RESET}"
            f"  {BOLD}{WHITE}{rem_str}{RESET}"
            f"  {DIM}{pct:3d}%  +{elapsed_str}{RESET}"
        )
        sys.stdout.write(f"{CLEAR_LINE}{line}")
        sys.stdout.flush()
        time.sleep(0.25)

    sys.stdout.write(CLEAR_LINE)
    sys.stdout.write(SHOW_CURSOR)

    signal.signal(signal.SIGINT, old)
    completed = not interrupted
    save_session(kind, minutes, completed)

    if completed:
        beep()
        print(f"  {GREEN}{BOLD}✓  Concluído! +{minutes} min{RESET}\n")
    else:
        print(f"  {YELLOW}⏹  Interrompido{RESET}\n")

    return completed


def prompt(msg):
    print(f"  {DIM}{msg}{RESET}")
    try:
        input()
        return True
    except (KeyboardInterrupt, EOFError):
        return False


def header():
    os.system("clear")
    print()
    print(f"  {PURPLE}{BOLD}  Focus Timer{RESET}  {DIM}Pomodoro{RESET}")
    print(f"  {divider('═')}")
    print(f"  {DIM}🍅 {WORK_MIN}m foco  ·  ☕ {SHORT_BREAK_MIN}m pausa  ·  🌿 {LONG_BREAK_MIN}m pausa longa (a cada {SESSIONS_BEFORE_LONG}){RESET}")
    print(f"  {divider()}")


def show_history():
    data = load_history()
    print()
    print(f"  {PURPLE}{BOLD}  Histórico — últimos 7 dias{RESET}")
    print(f"  {divider('═')}")

    if not data["sessions"]:
        print(f"  {DIM}Nenhuma sessão registrada ainda.{RESET}\n")
        return

    by_date = {}
    for s in data["sessions"]:
        by_date.setdefault(s["date"], []).append(s)

    for date in sorted(by_date.keys(), reverse=True)[:7]:
        sessions = by_date[date]
        work = [s for s in sessions if s["kind"] == "work" and s["completed"]]
        total_min = sum(s["minutes"] for s in work)
        dots = f"{GREEN}{'●' * len(work)}{RESET}" if work else f"{DIM}–{RESET}"
        label = "hoje" if date == datetime.now().strftime("%Y-%m-%d") else date
        print(f"  {BOLD}{label:<12}{RESET}  {dots}  {DIM}{len(work)} sessões · {total_min} min{RESET}")

    print()


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("history", "h", "-h", "--history"):
        show_history()
        return

    session_count = 0

    while True:
        header()

        count_today, min_today = today_stats()
        fire = "🔥 " if count_today >= 4 else ""
        print(f"  {DIM}Hoje: {fire}{count_today} sessões · {min_today} min focados{RESET}")
        print()

        if not prompt(f"Enter para iniciar sessão #{session_count + 1}   Ctrl+C para sair"):
            break

        completed = run_phase(
            f"Sessão #{session_count + 1} — Foco", GREEN, BG_GREEN, "🍅", WORK_MIN, "work"
        )

        if not completed:
            continue

        session_count += 1

        if session_count % SESSIONS_BEFORE_LONG == 0:
            label, color, bg, icon, minutes, kind = "Pausa longa", CYAN, BG_CYAN, "🌿", LONG_BREAK_MIN, "long_break"
        else:
            label, color, bg, icon, minutes, kind = "Pausa curta", YELLOW, BG_YELLOW, "☕", SHORT_BREAK_MIN, "short_break"

        if not prompt(f"Enter para {label.lower()}   Ctrl+C para pular"):
            print(f"  {DIM}Pausa pulada.{RESET}\n")
            continue

        run_phase(label, color, bg, icon, minutes, kind)

    sys.stdout.write(SHOW_CURSOR)
    print(f"\n  {DIM}Até a próxima! 👋{RESET}\n")


if __name__ == "__main__":
    main()

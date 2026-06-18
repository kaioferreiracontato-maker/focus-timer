# Focus Timer 🍅

A Pomodoro timer that runs in the terminal, with session history saved locally.

## How it works

- **25 min** focus → **5 min** short break → repeat
- Every 4 sessions, a **15 min** long break kicks in
- Each completed session is saved to `history.json`

## Usage

**Double-click** `Focus Timer.command` to launch, or run directly:

```bash
python3 timer.py
```

View the last 7 days of history:

```bash
python3 timer.py history
```

## Requirements

Python 3 (no extra packages needed).

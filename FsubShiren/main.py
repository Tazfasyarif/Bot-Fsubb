#!/usr/bin/env python3
"""v13.4: Auto-restart wrapper with crash recovery."""
import os
import sys
import time
import logging
import traceback

logging.basicConfig(level=logging.INFO)
_log = logging.getLogger("main")

MAX_RESTARTS = 10
RESTART_DELAY = 5  # seconds

def run_bot():
    """Run bot with import."""
    from bot import Bot
    app = Bot()
    app.run()

if __name__ == "__main__":
    restarts = 0
    while restarts < MAX_RESTARTS:
        try:
            _log.info(f"Starting bot... (attempt {restarts + 1}/{MAX_RESTARTS})")
            run_bot()
            # If run() returns normally, exit cleanly
            _log.info("Bot stopped normally.")
            break
        except KeyboardInterrupt:
            _log.info("Bot stopped by user (Ctrl+C).")
            break
        except SystemExit as e:
            _log.info(f"Bot called sys.exit({e.code}).")
            break
        except Exception as e:
            restarts += 1
            _log.error(f"Bot crashed! Error: {e}")
            _log.error(traceback.format_exc())
            if restarts < MAX_RESTARTS:
                _log.info(f"Restarting in {RESTART_DELAY}s... ({restarts}/{MAX_RESTARTS})")
                time.sleep(RESTART_DELAY)
            else:
                _log.error(f"Max restarts ({MAX_RESTARTS}) reached. Giving up.")
                sys.exit(1)

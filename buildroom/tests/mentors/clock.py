#!/usr/bin/env python3
"""Runs one mentor script with the computer's clock set to a given day, for the suite only. The scripts themselves take
no day from anywhere but the clock (and MENTOR_TODAY within one day of it), so a test that needs another day runs the
script through this file:  python3 -B clock.py SCRIPT args...   with the day in the environment as MENTOR_SUITE_CLOCK."""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime, os, runpy  # noqa: E402

DAY = os.environ.get("MENTOR_SUITE_CLOCK")
if DAY:
    class date(datetime.date):
        @classmethod
        def today(cls):
            return cls.fromisoformat(DAY)
    datetime.date = date
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))  # as when the script is run by itself
runpy.run_path(sys.argv[0], run_name="__main__")

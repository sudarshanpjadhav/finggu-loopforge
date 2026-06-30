"""
FingguLoopForge — Autonomous Self-Improving AI Loop Engine
One prompt. AI writes, tests, fixes, improves, adds features — forever.
Built by Finggu (finggu.com) | Sudarshan Jadhav
"""

__version__ = "1.0.0"
__author__ = "Sudarshan Jadhav"
__company__ = "Finggu"
__email__ = "hello@finggu.com"
__url__ = "https://github.com/sudarshanpjadhav/finggu-loopforge"

FINGGU_VERSION = __version__
FINGGU_APP_NAME = "finggu-loopforge"
FINGGU_DESCRIPTION = (
    "One prompt. AI writes, tests, fixes, improves and ships — all by itself."
)

# Loop exit reasons
FINGGU_EXIT_DONE = "done"
FINGGU_EXIT_MAX_ITERATIONS = "max_iterations_reached"
FINGGU_EXIT_COST_LIMIT = "cost_limit_reached"
FINGGU_EXIT_ERROR = "error"
FINGGU_EXIT_MANUAL = "manual_stop"

"""Progress reports for the long-running tools: how much is done, how long it has taken, and about how long is left.

In a terminal the report is one line that updates in place a few times a second. When the output goes to a file
(for example  python3 tools/simulate_games.py > results.txt ), it prints a new line every 30 seconds instead, so the
file stays readable.
"""

import sys, time


def formatSeconds(seconds):
    """Turns a number of seconds into text such as 45s, 12m 05s or 1h 02m."""
    seconds = int(round(seconds))
    if seconds < 60:
        return '%ds' % seconds
    if seconds < 3600:
        return '%dm %02ds' % (seconds // 60, seconds % 60)
    return '%dh %02dm' % (seconds // 3600, seconds % 3600 // 60)


class Progress:
    """Call update() with the number of steps done so far, and finish() at the end. The time left is estimated
    from the average time per step so far, so it gets more accurate as the job goes on."""

    def __init__(self, total, label):
        self.total = total
        self.label = label
        self.start = time.time()
        self.lastReport = None
        self.inTerminal = sys.stdout.isatty()
        self.lastLength = 0

    def update(self, done, force=False):
        now = time.time()
        interval = 0.5 if self.inTerminal else 30
        if not force and self.lastReport is not None and now - self.lastReport < interval:
            return
        self.lastReport = now

        elapsed = now - self.start
        text = '%s: %d of %d (%.0f%%), %s so far' % (self.label, done, self.total, 100.0 * done / max(self.total, 1),
                                                  formatSeconds(elapsed))
        if 0 < done < self.total:
            left = elapsed / done * (self.total - done)
            text += ', about %s left (done around %s)' % (formatSeconds(left), time.strftime('%H:%M', time.localtime(now + left)))

        if self.inTerminal:
            # '\r' goes back to the start of the line; the padding wipes out a longer earlier report.
            sys.stdout.write('\r' + text + ' ' * max(self.lastLength - len(text), 0))
            self.lastLength = len(text)
        else:
            sys.stdout.write(text + '\n')
        sys.stdout.flush()

    def finish(self):
        """Shows the final report and moves on to a new line."""
        self.update(self.total, force=True)
        if self.inTerminal:
            sys.stdout.write('\n')
            sys.stdout.flush()

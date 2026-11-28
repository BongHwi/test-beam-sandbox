# SPDX-License-Identifier: LGPL-3.0-or-later
"""Hold back the sending of one producer during a stall or a throttle.

The device behind the producer keeps up with the stimulus source, so the
source and the other producers keep their pace; only the events this producer
hands on are delayed. Held events keep their order and are sent afterwards.
Used by the msensor producer and by the virtual ALPIDE board.
"""
import time


class Pace:
    def __init__(self, stall, throttle, run, set_tag):
        self.stall, self.throttle, self.run, self.set_tag = stall, throttle, run, set_tag
        self.stalled = self.throttled = False
        self.base = None  # (wall ns, event time ns) where the current throttle began
        set_tag('stalled', '0'); set_tag('throttled', '0')

    def release(self, held, time_ns, now_ns):
        """How many of the held events (oldest first) may be sent now; now_ns is the
        event time the device has reached, used when nothing is held."""
        stall = self.stall.active(self.run)
        # Throttle requests are answered during a stall too; a throttle restarts its
        # clock after the stall, so the stall does not count as throttled time.
        factor = self.throttle.active(self.run)
        if stall != self.stalled: self.stalled = stall; self.set_tag('stalled', '1' if stall else '0')
        if (factor is not None) != self.throttled:
            self.throttled = factor is not None; self.set_tag('throttled', '1' if self.throttled else '0')
        if stall:
            self.base = None
            return 0
        if factor is None:
            self.base = None
            return len(held)
        if self.base is None:
            self.base = (time.monotonic_ns(), time_ns(held[0]) if held else now_ns)
        limit = self.base[1] + int((time.monotonic_ns() - self.base[0]) * factor)
        count = 0
        while count < len(held) and time_ns(held[count]) < limit: count += 1
        return count

    def finish(self):
        self.stall.finish(); self.throttle.finish()

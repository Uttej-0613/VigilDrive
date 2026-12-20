import time

class ResponseChecker:
    def __init__(self, timeout_seconds=5):
        self.timeout = timeout_seconds
        self.active = False
        self.started_at = None

    def start(self):
        self.active = True
        self.started_at = time.time()

    def reset(self):
        self.active = False
        self.started_at = None

    def update(self, driver_recovered):
        if not self.active:
            return "NOT_ACTIVE"
        if driver_recovered:
            self.reset()
            return "RESPONDED"
        if time.time() - self.started_at >= self.timeout:
            self.reset()
            return "UNRESPONSIVE"
        return "WAITING"

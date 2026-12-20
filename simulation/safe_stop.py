class SafeStopSimulation:
    def __init__(self, starting_speed=80):
        self.starting_speed = starting_speed
        self.speed = starting_speed
        self.active = False
        self.complete = False

    def start(self):
        self.speed = self.starting_speed
        self.active = True
        self.complete = False

    def update(self, step=10):
        if not self.active:
            return self.speed
        self.speed = max(0, self.speed - step)
        if self.speed == 0:
            self.active = False
            self.complete = True
        return self.speed

    def reset(self):
        self.speed = self.starting_speed
        self.active = False
        self.complete = False

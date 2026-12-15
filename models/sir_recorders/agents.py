"""Agents for the SIR epidemic model."""

from mesa.discrete_space import CellAgent

SUSCEPTIBLE = "S"
INFECTED = "I"
RECOVERED = "R"


class Person(CellAgent):
    """A person who can be susceptible, infected or recovered.

    The attributes deliberately mix types (str, int, bool, float) so that the
    data recorders have something interesting to store.

    Attributes:
        state (str): "S", "I" or "R"
        days_infected (int): steps spent infected so far
        vaccinated (bool): vaccinated people are infected with a lower probability
        immunity (float): 0.0 to 1.0, rises after recovery
    """

    def __init__(self, model, cell, vaccinated: bool):
        super().__init__(model)
        self.cell = cell
        self.state = SUSCEPTIBLE
        self.days_infected = 0
        self.vaccinated = vaccinated
        self.immunity = 0.0

    def move(self):
        """Move to a random neighbouring cell."""
        self.cell = self.cell.neighborhood.select_random_cell()

    def infect_neighbours(self):
        """Try to infect susceptible people in the same and neighbouring cells."""
        scenario = self.model.scenario
        nearby = list(self.cell.agents) + [
            a for c in self.cell.neighborhood for a in c.agents
        ]
        for other in nearby:
            if other is self or other.state != SUSCEPTIBLE:
                continue
            p = scenario.infection_prob
            if other.vaccinated:
                p *= 1 - scenario.vaccine_efficacy
            if self.random.random() < p:
                other.state = INFECTED

    def progress(self):
        """Advance the illness by one step and recover when it has run its course."""
        self.days_infected += 1
        if self.days_infected >= self.model.scenario.recovery_days:
            self.state = RECOVERED
            self.immunity = 1.0

    def step(self):
        self.move()
        if self.state == INFECTED:
            self.infect_neighbours()
            self.progress()
        elif self.state == RECOVERED:
            # Immunity wanes slowly; once it is gone the person is susceptible again.
            self.immunity = max(0.0, self.immunity - self.model.scenario.immunity_decay)
            if self.immunity == 0.0:
                self.state = SUSCEPTIBLE
                self.days_infected = 0

"""SIR epidemic model whose data recorder can be swapped.

People move around a grid. Infected people infect susceptible neighbours,
recover after a fixed number of steps, and slowly lose their immunity again.

The point of this model is the data collection: the recorder is passed in, so
the same run (same seed) can be recorded with DataRecorder, JSONDataRecorder,
ParquetDataRecorder or SQLDataRecorder and the results compared.
"""

from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid
from mesa.experimental.data_collection import DataRecorder
from mesa.experimental.scenarios import Scenario

try:  # run as a package (python -m) or as a plain script from this folder
    from .agents import INFECTED, RECOVERED, SUSCEPTIBLE, Person
except ImportError:
    from agents import INFECTED, RECOVERED, SUSCEPTIBLE, Person


class SIRScenario(Scenario):
    """Parameters for the SIR model."""

    n: int = 200
    width: int = 20
    height: int = 20
    initial_infected: int = 5
    vaccinated_fraction: float = 0.3
    vaccine_efficacy: float = 0.7
    infection_prob: float = 0.15
    recovery_days: int = 7
    immunity_decay: float = 0.05


class SIRModel(Model):
    """SIR epidemic on a grid, with a pluggable data recorder.

    Args:
        scenario: an SIRScenario (pass rng=... for a reproducible run)
        recorder_factory: callable taking the model and returning a recorder,
            e.g. ``lambda m: SQLDataRecorder(m)``. Defaults to DataRecorder.
    """

    def __init__(self, scenario: SIRScenario = SIRScenario, recorder_factory=None):
        super().__init__(scenario=scenario)
        s = self.scenario

        self.grid = OrthogonalMooreGrid((s.width, s.height), random=self.random)

        cells = self.random.choices(self.grid.all_cells.cells, k=s.n)
        n_vaccinated = round(s.n * s.vaccinated_fraction)
        for i, cell in enumerate(cells):
            Person(self, cell, vaccinated=i < n_vaccinated)
        for person in self.random.sample(list(self.agents), s.initial_infected):
            person.state = INFECTED

        # Data collection: register what to track, then attach it to a recorder.
        factory = recorder_factory or DataRecorder
        self.recorder = factory(self)
        self.data_registry.track_agents(
            self.agents,
            "people",
            ["state", "days_infected", "vaccinated", "immunity"],
        ).record(self.recorder)
        self.data_registry.track_model(
            self,
            "epidemic",
            ["susceptible", "infected", "recovered", "infected_fraction"],
        ).record(self.recorder)

    def _count(self, state):
        return sum(1 for a in self.agents if a.state == state)

    @property
    def susceptible(self) -> int:
        return self._count(SUSCEPTIBLE)

    @property
    def infected(self) -> int:
        return self._count(INFECTED)

    @property
    def recovered(self) -> int:
        return self._count(RECOVERED)

    @property
    def infected_fraction(self) -> float:
        return self.infected / len(self.agents)

    def step(self):
        self.agents.shuffle_do("step")


if __name__ == "__main__":
    model = SIRModel(SIRScenario(rng=42))
    model.run_for(50)
    df = model.recorder.get_table_dataframe("epidemic")
    print(df.tail(10).to_string())

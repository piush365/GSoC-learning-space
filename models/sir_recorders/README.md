# SIR epidemic with swappable data recorders

## What the model does

People move around a 20×20 grid. An infected person can infect susceptible people in the same or a neighbouring cell. Each infected person recovers after a fixed number of steps, gains immunity, and slowly loses it again. Vaccinated people are less likely to be infected.

Each person has a mix of attribute types on purpose: `state` (str), `days_infected` (int), `vaccinated` (bool), `immunity` (float). Those different types give the data recorders something to get wrong.

The recorder is passed into the model, so the same seeded run can be recorded by `DataRecorder`, `JSONDataRecorder`, `ParquetDataRecorder` or `SQLDataRecorder`, and `compare_recorders.py` checks that they all return the same thing.

## Why I chose it

SIR is one of the simplest models that still has agents interacting and state that changes over time so I could focus more on Mesa instead of on the model's logic, I gave each person a mix of attribute types str, int, bool, float on purpose because I wanted to test Mesa's new data recorders rather than only use them.

The data layer is the part of Mesa I want to work on in GSoC, especially the performance and see the Pandas→Polars idea in mesa/mesa#3716. Before proposing changes to how data is stored I wanted to see by myself how the four recorders behave on the same run.

## Mesa features used

- `CellAgent` and `OrthogonalMooreGrid` (discrete space, Moore neighbourhood)
- `Scenario` for parameters and seeding (`SIRScenario(rng=42)`)
- `AgentSet.shuffle_do` for random activation
- The experimental data-collection API: `model.data_registry.track_agents(...)`, `track_model(...)`, `.record(recorder)`
- All four recorders in `mesa.experimental.data_collection`
- `Model.run_for`

Built against Mesa `4.0.0a2.dev` (main branch, December 2026).

## How to run

```bash
pip install -e "path/to/mesa[rec]" pyarrow   # Mesa main; pyarrow for Parquet
python model.py                               # one run, prints the epidemic curve
python compare_recorders.py --steps 100 --seed 7
```

## What the comparison found

| Recorder | Matches `DataRecorder`? |
|---|---|
| `JSONDataRecorder` | Yes |
| `ParquetDataRecorder` | Yes |
| `SQLDataRecorder` | Values match, but `vaccinated` comes back as `int64` (0/1) instead of `bool`, and `time` is the first column instead of the last |

- The bool problem is already reported as mesa/mesa#4527, with PRs open.
- The column order difference: not reported in the open issues as far as I can tell. I'm asking the maintainers whether it is intended before opening anything.

## What I learned

- The new recorders only exist on Mesa's main branch not in the PyPI release, so I installed Mesa from source in editable mode. Parquet output also needs `pyarrow` which is also installed separately.
- How the new data collection API is structured, you register what to track with `data_registry.track_agents()` / `track_mode)`, then attach it to a recorder with `.record(recorder)`. Storage is separated from what gets tracked which is why swapping recorders takes one argument.
- Seeding through `Scenario(rng=)` makes runs fully reproducible I got identical output on two different machines.
- Matching values don't mean matching data `SQLDataRecorder` stores the same numbers but the bool column comes back as 0/1 integers so `df[df["vaccinated"]]` breaks. Comparing dtypes not only values is what caught it.

### What was hard or surprising

- Cloning Mesa onto my NTFS data partition crashed git with `BUG: refs/files-backend.c ... existing refs`. Cloning onto my Linux partition fixed it.
- The bool bug I found was already reported (#4527) and had three PRs within days. Small obvious bugs get picked up very quickly so the value is in understanding an area deeply not in racing for issues.

### What I'd do differently

- Check dtypes and column order from the start instead of only eyeballing the DataFrame.
- Run at a larger scale earlier At 100 steps the timings are too small to say much.

## Next steps

- Run the comparison at 2,000+ steps and measure memory as well as time, to see whether file based recorders slow down as data grows.
- Try the analysis side in Polars to see what a Polars based recorder would look like.
- Model 2: a different domain with more data per agent.

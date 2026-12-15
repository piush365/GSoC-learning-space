# SIR epidemic with swappable data recorders

## What the model does

People move around a 20×20 grid. An infected person can infect susceptible people in the same or a neighbouring cell. Each infected person recovers after a fixed number of steps, gains immunity, and slowly loses it again. Vaccinated people are less likely to be infected.

Each person has a mix of attribute types on purpose: `state` (str), `days_infected` (int), `vaccinated` (bool), `immunity` (float). Those different types give the data recorders something to get wrong.

The recorder is passed into the model, so the same seeded run can be recorded by `DataRecorder`, `JSONDataRecorder`, `ParquetDataRecorder` or `SQLDataRecorder`, and `compare_recorders.py` checks that they all return the same thing.

## Why I chose it

<!-- In your own words: why SIR, why the recorders, how this connects to what you want to do in GSoC. -->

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
- The column order difference: <!-- check whether it is intended or already reported before opening anything -->

## What I learned

<!-- Write this yourself: what was hard, what surprised you, what you'd do differently. -->

## Next steps

<!-- Your own plan, e.g. larger runs to compare speed and memory, or a Polars version of the analysis. -->

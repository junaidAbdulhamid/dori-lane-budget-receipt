# Dori Lane Budget Receipt

Standalone, independent Python prototype inspired by [Sisyphus Labs' Dori](https://www.ycombinator.com/companies/sisyphus-labs). Dori's documented hourly loop already uses lane and start budgets, host safeguards and backlog state, and reports loop results. This prototype asks a different, prospective question: with one frozen queue, why would each lane start or wait under two proposed limits? It does not suggest Dori lacks overlapping features or reproduce Dori's scheduling algorithm.

## Run locally

Python 3.9+, no dependencies or networking.

```sh
python3 -B module.py demo.json
python3 -B -m unittest -v
```

The synthetic museum signage queue has one occupied lane. Raise the per-cycle start budget from one to three while keeping total capacity at three:

- Baseline would start `opening-caption`.
- Proposal would start `opening-caption` and `labels`.
- `typography` changes from start-budget limited to lane-capacity limited. The receipt shows the reason even though this task still would not start.
- `holiday-hours` stays in review and `display-icons` remains dependency-blocked regardless of priority.

## Model and input

One immutable JSON object, with `active_lanes`, `baseline` and `proposal` (each with `max_lanes` and `max_starts`), and `tasks` (each with `id`, `priority`, `state`). Ready tasks are considered by descending integer priority and then ascending ID (lexical tie break). A task needs a lane and a start in the same cycle. Non-ready reasons take precedence; when both limits prevent a start, lane capacity takes precedence. Over-capacity snapshots are visible and yield zero free lanes. Invalid fixtures exit 2; a valid receipt exits 0 even when all lanes wait.

The tool does not open sessions, dispatch agents, contact services, mutate files, or predict future starts. It neither integrates with Dori nor models its host health, locks, agent process lifetime, or runtime behavior.

Sources checked December 13, 2026: [Dori superagent README and configuration](https://github.com/sisyphuslabs/dori-superagent), [company](https://www.sisyphuslabs.ai/en), [YC jobs](https://www.ycombinator.com/companies/sisyphus-labs/jobs).

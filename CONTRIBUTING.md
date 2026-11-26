# How we work

Two people, one repository. These rules keep `main` working and the history readable.

## Branches

- `main` always works. Nobody commits to it directly; everything goes through a pull request.
- One branch per task, named `<type>/<short-name>`:
  - `feat/hmm-route-planner`, `data/opencellid`, `docs/simu5g-setup`, `fix/osm-bbox`, `exp/trigger-ablation`
- Keep branches short-lived (days, not weeks). Rebase or merge `main` in often.

## Commits

Format: `<type>: <what changed>` in the imperative, under ~72 characters.

```
data: add OpenCelliD filter script
docs: add Simu5G install guide for WSL2
feat(l4): implement A3 serving-gNB tracker
```

Types: `feat`, `fix`, `data`, `docs`, `exp` (experiment), `refactor`, `test`, `chore`.

## Pull requests

- The other member reviews every PR before it merges. A review is one careful read, not a formality.
- The PR description says what changed, how it was tested, and links the roadmap task.

## Documentation rules

Documentation is part of the work, not something done at the end. The thesis is written from these files.

| When you... | Write it in... |
|---|---|
| install or configure a tool | `docs/setup/` (exact versions, exact commands, errors you hit and how you fixed them) |
| download or process a dataset | `docs/data/` (source, date, licence, steps, row counts) |
| choose between two options | `docs/decisions/` (new numbered record, use the template) |
| have a team or supervisor meeting | `docs/meetings/YYYY-MM-DD.md` (use the template) |
| finish or start a task | tick it in `docs/roadmap.md` |

## Data and large files

- Never commit raw downloads (`data/raw/` is git-ignored). Commit the **script** that produces them and record the download date in `docs/data/`.
- Small processed files (< ~5 MB) may be committed to `data/processed/`.
- Never commit API tokens. Put them in `.env` (git-ignored); see `.env.example`.

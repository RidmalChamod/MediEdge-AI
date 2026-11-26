# Documentation

Start with **[STATUS.md](STATUS.md)**: where the project is right now.

| # | Folder | What is inside | When to update |
|---|---|---|---|
| — | [STATUS.md](STATUS.md) | Current phase, done / in progress / next, blockers | Weekly + every phase change |
| 00 | [00-project/](00-project/) | [Charter](00-project/charter.md) (problem, goals, targets), [team](00-project/team.md), [glossary](00-project/glossary.md) | When scope, team or roles change |
| 01 | [01-architecture/](01-architecture/) | [Current architecture](01-architecture/current.md) (**not final**), versions, changelog, original PDFs | When a phase discussion changes the design |
| 02 | [02-phases/](02-phases/) | One folder per phase: plan, progress log, review | Start, during and end of each phase |
| 03 | [03-setup/](03-setup/) | Tool install guides (OMNeT++/Simu5G, SUMO, dev environment) | When installing or fixing a tool |
| 04 | [04-data/](04-data/) | Dataset guides: source, licence, steps, records | When collecting or processing data |
| 05 | [05-experiments/](05-experiments/) | One entry per simulation experiment | Every run whose results we keep |
| — | [decisions/](decisions/) | Decision records: what we chose and why | Every important choice |
| — | [meetings/](meetings/) | Team and supervisor meeting notes | Same day as the meeting |

## Where does it go?

| I just... | Write it in |
|---|---|
| started or finished a task | the phase's `progress.md` + GitHub issue + `STATUS.md` |
| made a choice between options | `decisions/NNNN-....md` |
| changed how the system works | decision record → `01-architecture/` (follow its README) |
| installed a tool / hit an install error | `03-setup/` |
| downloaded or processed data | `04-data/` |
| ran an experiment | `05-experiments/` |
| had a meeting | `meetings/YYYY-MM-DD-....md` |

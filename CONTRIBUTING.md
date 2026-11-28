# How we work

Rules for working together on MediEdge AI. Read this before your first commit.
If a rule does not work for us, change it through a pull request like any other change.

## 1. Golden rules
1. **If it is not in the repo, it did not happen.** Decisions made in chat or calls are written into an issue, meeting note or decision record.
2. **`main` always works.** Nobody pushes to `main` directly; everything goes through a pull request.
3. **Every change is reviewed** by at least one other member.
4. **Documentation is part of the task.** A task is not done until its docs are updated.
5. **Nothing is final until agreed.** Architecture, study area and parameters are decided by the team, then recorded.

## 2. Tasks (GitHub Issues)
- Every piece of work is a **GitHub issue** (template: *Task*), assigned to one owner.
- Issues belong to the **milestone of their phase** (e.g. *Phase 0 — Foundation*).
- The **project board** columns: `To do` → `In progress` → `In review` → `Done`.
- Labels: `phase-0`, `docs`, `data`, `sim`, `L4`, `L5`, `bug`, `question`, `blocked`. Add a `phase-N` label when each new phase starts.

## 3. Branches
One branch per issue, named `<type>/<issue-number>-<short-name>`:
```
docs/12-simu5g-setup     data/15-opencellid     feat/21-hmm-planner     fix/30-osm-download
```
Keep branches short-lived (days, not weeks). Update from `main` often.

## 4. Commits
Format: `<type>: <what changed>` in the imperative, under ~72 characters.
```
docs: add Simu5G install errors and fixes
data: add OpenCelliD filter script
feat(l4): implement A3 serving-gNB tracker
```
Types: `feat`, `fix`, `data`, `docs`, `exp` (experiment), `refactor`, `test`, `chore`.

## 5. Pull requests
- Link the issue (`Closes #12`) so it closes automatically.
- Describe what changed, how it was tested, and which docs were updated (the template asks).
- At least one other member reviews: read it, run it if it is code, comment, then approve.
- Merge with **squash and merge**, then delete the branch.

## 6. Definition of done
A task is done when **all** are true:
- [ ] Its "done when" condition from the phase plan is met
- [ ] Code / data / docs are merged into `main` through a reviewed PR
- [ ] The phase file's **Log** has an entry
- [ ] Related docs are updated (setup, data, decisions, architecture if needed)
- [ ] The issue is closed

## 7. Documentation: where things go
| When you... | Write it in |
|---|---|
| start / finish / get blocked on a task | the issue + one line in the phase file's **Log** (`docs/phases/phase-N.md`) |
| install or configure a tool | `docs/setup.md` (exact versions, commands, errors and fixes) |
| download or process data | `docs/data.md` (source, date, licence, steps, counts) |
| choose between options | `docs/decisions.md` (new numbered record) |
| change how the system works | decision record + `docs/architecture/architecture.md` (follow "How to change the architecture") |
| run an experiment worth keeping | `docs/experiments.md` |
| have a meeting | `docs/meetings/YYYY-MM-DD-....md` (same day) |
| finish a phase | the phase file's **Review**, status in `docs/README.md`, `CHANGELOG.md`, README phase table |

Writing style: short sentences, tables over long paragraphs, dates as `YYYY-MM-DD`, link instead of copying.

## 8. Phases
Each phase has one file with three sections: **Plan** (written at the start meeting, after reviewing the architecture), **Log** and **Review** (written at the end).
Full cycle: [docs/phases/README.md](docs/phases/README.md).

## 9. Data and large files
- Never commit raw downloads (`data/raw/` is git-ignored). Commit the **script** that produces them and record the download in `docs/data.md`.
- Small processed files (< ~5 MB) may be committed to `data/processed/`.
- Never commit API tokens or passwords. Put them in `.env` (git-ignored); see `.env.example`.
- Never commit personal data (e.g. raw GPS drive logs).

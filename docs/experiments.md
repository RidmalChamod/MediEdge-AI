# Experiments

Every simulation run whose results we might use (thesis, paper, a decision) gets an entry here.
Starts being used from the phases that produce results.

## Rules
- One section per experiment, `EXP-NNN — Name`, copied from the [template](#template) and added at the bottom.
- Record the **git commit** and **architecture version** used, so the result can be reproduced.
- Raw result files stay out of git; write where they are stored.
- Save figures in `docs/img/`.
- A failed experiment is still recorded: it explains why something changed.

## Index
| ID | Name | Phase | Date | Result in one line |
|---|---|---|---|---|
| | | | | |

---

## Template

```markdown
## EXP-NNN — Name

| | |
|---|---|
| **Date** | |
| **Who** | |
| **Phase** | |
| **Git commit** | |
| **Architecture version** | |

### Question
What are we trying to find out?

### Setup
Scenario, method/baseline, parameters, number of trips, random seed, command used.

### Results
Numbers, tables, figures (save figures in `docs/img/`). Where raw results are stored.

### Conclusion
What it means. What we change because of it (link decision records if any).
```

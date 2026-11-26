# 01 — Development environment

Goal: all three members have the same environment, so a simulation that runs on one laptop runs on the others.

## Recommended layout

| What | Where | Why |
|---|---|---|
| OMNeT++ / INET / Simu5G | **WSL2 Ubuntu** (22.04 or 24.04) | Simu5G is developed and tested on Linux; builds are faster and fewer path problems than native Windows |
| SUMO | WSL2 Ubuntu (same place as OMNeT++) | SUMO ↔ Simu5G coupling (Phase 1) is simplest when both are in one OS. Installing the Windows build as well is fine for `sumo-gui` |
| Python (data scripts, L4, L5) | Windows or WSL2, in a `.venv` | Either works; pick one and use it consistently |
| Repository | Inside WSL (`~/projects/MediEdge-AI`) if you work mostly in WSL | Building from `/mnt/c` or `/mnt/d` is very slow |

GUI apps (Qtenv, sumo-gui) work from WSL2 on Windows 11 through WSLg, no extra X server needed.

## Steps

### 1. WSL2
```powershell
wsl --install -d Ubuntu-22.04      # skip if Ubuntu already exists (check: wsl -l -v)
wsl --update
```
Give WSL enough memory for building OMNeT++/INET (≥ 8 GB). Optional `%UserProfile%\.wslconfig`:
```ini
[wsl2]
memory=10GB
processors=6
```

### 2. Git identity (both Windows and WSL)
```bash
git config --global user.name  "Your Name"
git config --global user.email "your-university-email"
git config --global core.autocrlf input   # in WSL
```

### 3. Clone and Python environment
```bash
git clone <repo-url> MediEdge-AI
cd MediEdge-AI
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/check_env.py
```

### 4. VS Code
Install the **WSL** extension and open the folder with `code .` from inside WSL.

## Record what you installed

| Item | Member 1 | Member 2 | Member 3 |
|---|---|---|---|
| OS / WSL distro | | | |
| Python | | | |
| OMNeT++ | | | |
| INET | | | |
| Simu5G | | | |
| SUMO | | | |

## Problems and fixes
_Write every error you hit and how you solved it here. This saves the other members hours._

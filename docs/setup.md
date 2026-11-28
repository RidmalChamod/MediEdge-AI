# Setup

Goal: all three members have the same environment, so a simulation that runs on one laptop runs on the others.

1. [Development environment](#1-development-environment)
2. [OMNeT++ + INET + Simu5G](#2-omnet--inet--simu5g)
3. [SUMO](#3-sumo)
4. [Record what you installed](#4-record-what-you-installed)
5. [Problems and fixes](#5-problems-and-fixes)

---

## 1. Development environment

### Recommended layout

| What | Where | Why |
|---|---|---|
| OMNeT++ / INET / Simu5G | **WSL2 Ubuntu** (22.04 or 24.04) | Simu5G is developed and tested on Linux; builds are faster and fewer path problems than native Windows |
| SUMO | **Both:** Windows (pip, for our Python scripts) and WSL2 Ubuntu (for SUMO ↔ Simu5G later) | Our scripts run on Windows; the SUMO ↔ Simu5G link (Phase 1) is simplest when both are in Ubuntu. See §3 |
| Python (data scripts, L4, L5) | Windows or WSL2, in a `.venv` | Either works; pick one and use it consistently |
| Repository | Inside WSL (`~/projects/MediEdge-AI`) if you work mostly in WSL | Building from `/mnt/c` or `/mnt/d` is very slow |

GUI apps (Qtenv, sumo-gui) work from WSL2 on Windows 11 through WSLg, no extra X server needed.

### 1.1 WSL2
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

### 1.2 Git identity (both Windows and WSL)
```bash
git config --global user.name  "Your Name"
git config --global user.email "your-university-email"
git config --global core.autocrlf input   # in WSL
```

### 1.3 Clone and Python environment
```bash
git clone <repo-url> MediEdge-AI
cd MediEdge-AI
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/check_env.py
```

**Windows tips**
- Activate the environment every time you start working: `.\.venv\Scripts\Activate.ps1`. The prompt then starts with `(.venv)`. If PowerShell blocks it, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- If `python` runs another project's virtual environment (check with `(Get-Command python).Source`), create ours with the full path to your Python, e.g. `C:\Python313\python.exe -m venv .venv`.
- It's normal for `check_env.py` on Windows to show `sumo`, `netconvert` and `opp_run` as missing until §2 and §3 are done. OMNeT++ lives in WSL.

### 1.4 VS Code
Install the **WSL** extension and open the folder with `code .` from inside WSL.

---

## 2. OMNeT++ + INET + Simu5G

**Phase 0 task:** download, build and run one basic Simu5G 5G (NR) simulation.
**Verification:** an NR example runs to completion in Qtenv (GUI) and in Cmdenv (command line).

### 2.1 Pick matching versions first

Simu5G only builds against specific OMNeT++ and INET versions. Before downloading anything, open the
Simu5G download / install page (https://simu5g.org) and copy the compatibility row for the latest Simu5G release.
At the time of writing, recent releases pair as roughly:

| Simu5G | INET | OMNeT++ |
|---|---|---|
| 1.3.x | 4.5.x | 6.1.x |
| 1.2.x | 4.5.x | 6.0.x |

Use exactly the versions from the official table, then write them in decision record
[0001](decisions.md#0001--how-the-python-system-connects-to-the-simulators) and in the table in [section 4](#4-record-what-you-installed).
**All members must use the same versions.**

### 2.2 OMNeT++ (in WSL2 Ubuntu)

```bash
sudo apt update
sudo apt install -y build-essential clang lld gdb bison flex perl python3 python3-pip python3-venv \
  qt6-base-dev qt6-base-dev-tools libqt6opengl6-dev libxml2-dev zlib1g-dev doxygen graphviz \
  libwebkit2gtk-4.1-0 xdg-utils
# (the exact package list is in OMNeT++'s doc/InstallGuide.pdf for your Ubuntu version — follow that if it differs)

cd ~
tar xvfz omnetpp-6.x.y-linux-x86_64.tgz      # downloaded from https://omnetpp.org/download/
cd omnetpp-6.x.y
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install -r python/requirements.txt
source setenv
./configure
make -j$(nproc)
```

Add to `~/.bashrc` so every terminal has OMNeT++:
```bash
source ~/omnetpp-6.x.y/setenv -f
```
Check: `opp_run -v` prints the version. `omnetpp` opens the IDE.

### 2.3 INET

Easiest: in the OMNeT++ IDE, on first start accept *"Install INET"* — but that may install a version
newer than Simu5G supports. Safer: download the exact INET release tarball from
https://github.com/inet-framework/inet/releases, extract into the workspace, then
*File → Import → Existing projects into workspace*, and build (Ctrl+B). Command-line alternative:
```bash
cd ~/omnetpp-workspace/inet4.5
source setenv
make makefiles && make -j$(nproc) MODE=release
```

### 2.4 Simu5G

```bash
cd ~/omnetpp-workspace
git clone https://github.com/Unipisa/Simu5G.git simu5g
cd simu5g && git checkout v1.x.y          # the tag that matches your INET/OMNeT++
```
In the IDE: import the project, make sure *Project → Properties → Project References* points to `inet4.5`, build.
Command line: `source setenv && make makefiles && make -j$(nproc) MODE=release`.

### 2.5 Run the test simulation

1. In the IDE, open `simu5g/simulations/NR/` and pick a standalone NR example (e.g. `standalone/omnetpp.ini`).
2. Right-click `omnetpp.ini` → *Run As → OMNeT++ Simulation*. Pick a config, press *Run*.
3. Confirm it finishes without errors. Screenshot the Qtenv window and save it as `docs/img/simu5g-first-run.png`.
4. Also run it headless (Cmdenv) and confirm `.sca` / `.vec` results appear in the `results/` folder.

### 2.6 Coming in Phase 1 (not needed this week)
Simu5G + SUMO coupling goes through **Veins** (`veins_inet`), which connects OMNeT++ to SUMO over TraCI.
Check the Veins version that matches your INET before starting Phase 1.

---

## 3. SUMO

**Phase 0 task:** install SUMO and check it launches with a test road file.
**Verification:** `sumo-gui` opens; `scripts/sumo/build_sumo_net.py` converts the downloaded OSM file into a SUMO network and runs test traffic without errors.

### 3.1 Windows: comes with the Python environment
SUMO is in `requirements.txt` (package `eclipse-sumo`), so `pip install -r requirements.txt` (§1.3) already installs it.
Nothing else to do: our scripts find it automatically (`scripts/_bootstrap.py`).
- Check: `python scripts/check_env.py` shows `sumo` and `netconvert` as `[ok]`.
- Open the GUI: `sumo-gui` (with `.venv` activated).
- The warning *"SUMO_HOME is not set properly, disabling XML validation"* when you start `sumo-gui` by hand is harmless.

### 3.2 WSL2 Ubuntu: needed later to connect SUMO with Simu5G
Run in Ubuntu, **one line at a time** (asks for your Ubuntu password):
```bash
sudo add-apt-repository -y ppa:sumo/stable
sudo apt-get update
sudo apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=5 install -y sumo sumo-tools
echo 'export SUMO_HOME=/usr/share/sumo' >> ~/.bashrc
source ~/.bashrc
sumo --version | head -1
```
Use the same SUMO version as Windows (check both with `sumo --version`).

### 3.3 Test with a downloaded map

Needs an OSM file from [data.md §1](data.md#1-road-map-openstreetmap) first.

```bash
python scripts/sumo/build_sumo_net.py --name <area-name>          # add --lefthand if the area drives on the left
sumo-gui -c sim/sumo/<area-name>/<area-name>.sumocfg
```

What the script does:
1. `netconvert` turns `data/raw/osm/<area-name>.osm` into `sim/sumo/<area-name>/<area-name>.net.xml`
   with junction joining and traffic-light guessing (`--lefthand` only if you pass it).
2. `randomTrips.py` creates random car trips.
3. Writes `<area-name>.sumocfg` and runs SUMO headless, then prints a summary.

Generated `.net.xml` / `.rou.xml` files are git-ignored: anyone can regenerate them from the script.

### 3.4 Things to look at in sumo-gui
- Do the main roads look right?
- Are vehicles driving on the correct side of the road?
- Are there disconnected road pieces?

---

## 4. Record what you installed

| Item | RidmalChamod | Member 2 | Member 3 |
|---|---|---|---|
| OS / WSL distro | Windows 11 + WSL2 Ubuntu 24.04.2 | | |
| Python | 3.13.7 (Windows `.venv`) | | |
| OMNeT++ | | | |
| INET | | | |
| Simu5G | | | |
| Simu5G example that ran | | | |
| SUMO | 1.28.0 (Windows: pip `eclipse-sumo`; WSL: `ppa:sumo/stable`) | | |
| SUMO_HOME | Windows: automatic (`scripts/_bootstrap.py`); WSL: `/usr/share/sumo` | | |

---

## 5. Problems and fixes

_Write every error you hit and how you solved it here. This saves the other members hours._

### Dev environment
- **`python` used another project's venv** (prompt showed someone else's env). Fix: create `.venv` with the full Python path (see §1.3). *(RidmalChamod, 2026-11-28)*

### OMNeT++ / INET / Simu5G
-

### SUMO
- **`apt-get install` failed in WSL: "Network is unreachable" / "Connection timed out".** Ubuntu tried IPv6 first, which the network does not have. Fix: add `-o Acquire::ForceIPv4=true -o Acquire::Retries=5` (already in §3.2); if it still fails, run the same line again. *(RidmalChamod, 2026-11-28)*
- **`build_sumo_net.py` needed `SUMO_HOME` on Windows.** Fixed: `scripts/_bootstrap.py` now finds the pip-installed SUMO automatically. *(RidmalChamod, 2026-11-28)*

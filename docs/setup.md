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

**Phase 0 task:** build OMNeT++, INET and Simu5G in WSL2 Ubuntu and run one 5G (NR) example.
**Verification:** the NR handover example runs to the end in Cmdenv (command line) and Qtenv (GUI).

We use the **command line only** (no OMNeT++ IDE). All commands run in **Ubuntu** (type `wsl` in PowerShell).
Build time: about 30 min (tested 2026-11-28, 8 cores / 9 GB RAM: OMNeT++ 9 min, INET 14 min, Simu5G 4 min).

How the parts fit: **OMNeT++** (simulation engine) → **INET** (network parts: IP, UDP, mobility) → **Simu5G** (5G parts: gNB, UE, radio channel, handover).

### 2.1 Versions: all members use exactly these

| Tool | Version | Why |
|---|---|---|
| OMNeT++ | **6.4.0** | Simu5G v1.8.1 needs 6.4.0 or 6.5.0; Veins 5.4 (possible SUMO link, §2.9) supports 6.4.0 |
| INET | **4.7.0** | required by Simu5G v1.8.1 |
| Simu5G | **v1.8.1** | newest release (2026-11-10) |

Sources: release notes of [Simu5G v1.8.1](https://github.com/Unipisa/Simu5G/releases/tag/v1.8.1) and
[Veins 5.4](https://github.com/sommer/veins/releases/tag/veins-5.4), checked 2026-11-28.
Changing a version is a team decision: write a decision record first.

Everything goes into one folder:
```
~/simulators/
├── downloads/       the two downloaded .tgz files
├── omnetpp-6.4.0/
├── inet-4.7.0/
└── simu5g/
```

### 2.2 Ubuntu packages
From OMNeT++'s install guide for Ubuntu 24.04 (`doc/guides/installguide`). Paste as **one line**; asks for your password:
```bash
sudo apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=5 install -y make diffutils pkg-config ccache clang lld gdb lldb bison flex perl sed gawk python3 python3-pip python3-venv python3-dev libxml2-dev zlib1g-dev doxygen graphviz xdg-utils libdw-dev qt6-base-dev qt6-base-dev-tools qmake6 libqt6svg6 qt6-wayland libwebkit2gtk-4.1-0
```

### 2.3 Download
```bash
mkdir -p ~/simulators/downloads && cd ~/simulators/downloads
curl -L --http1.1 --retry 10 --retry-all-errors -C - -O https://github.com/omnetpp/omnetpp/releases/download/omnetpp-6.4.0/omnetpp-6.4.0-linux-x86_64.tgz
curl -L --http1.1 --retry 10 --retry-all-errors -C - -O https://github.com/inet-framework/inet/releases/download/v4.7.0/inet-4.7.0-src.tgz
```
If a download stops, run the same line again: `-C -` continues where it stopped.

### 2.4 OMNeT++
```bash
cd ~/simulators && tar xzf downloads/omnetpp-6.4.0-linux-x86_64.tgz
cd omnetpp-6.4.0
python3 -m venv .venv --upgrade-deps --clear --prompt "omnetpp/.venv"
source .venv/bin/activate
python3 -m pip install -r python/requirements.txt
sed -i 's/^WITH_OSG=yes/WITH_OSG=no/' configure.user
source setenv
./configure
make -j$(nproc)
opp_run -v
```
- `WITH_OSG=no`: no 3D view (we only need 2D), so OpenSceneGraph is not needed.
- `./configure` should say `checking for ccache... ccache` and find `libdw`; if not, redo §2.2.
- Two compiler warnings ("set but not used") are normal.

### 2.5 INET
```bash
cd ~/simulators && tar xzf downloads/inet-4.7.0-src.tgz
cd inet-4.7.0
source setenv
make makefiles
make -j$(nproc) MODE=release
ls -lh src/libINET.so
```
`MODE=release` = optimised for speed. Done when `src/libINET.so` exists (~118 MB).

### 2.6 Simu5G
```bash
cd ~/simulators
git clone --branch v1.8.1 --depth 1 https://github.com/Unipisa/Simu5G.git simu5g
cd simu5g
source setenv
make makefiles
make -j$(nproc) MODE=release
ls -lh src/libsimu5g.so
```
- The message *"You are in 'detached HEAD' state"* is normal: you have exactly v1.8.1.
- A few compiler warnings inside Simu5G are normal. Done when `src/libsimu5g.so` exists (~32 MB).

### 2.7 Load the simulators in every terminal
Run once; it adds 3 lines to `~/.bashrc`:
```bash
cat >> ~/.bashrc <<'EOF'

# MediEdge AI: load OMNeT++ 6.4.0 + INET 4.7.0 + Simu5G v1.8.1 (docs/setup.md §2)
source ~/simulators/omnetpp-6.4.0/setenv -q
source ~/simulators/inet-4.7.0/setenv -q
pushd ~/simulators/simu5g > /dev/null && source setenv > /dev/null; popd > /dev/null
EOF
```
Open a **new** Ubuntu terminal and check: `opp_run -v` shows 6.4.0, `echo $SIMU5G_ROOT` shows `~/simulators/simu5g`.
(Simu5G's `setenv` only works from inside its own folder, hence `pushd`/`popd`.)

### 2.8 Run the test simulation
The NR multi-cell handover example: 2 gNBs, 10 UEs, constant downlink traffic from a server, handover on, 20 s simulated.
```bash
cd ~/simulators/simu5g/simulations/nr/standalone_multicell
./run -u Cmdenv -c CBR-DL -r 1     # command line: ~5 s, results in results/CBR-DL/ (.sca, .vec)
./run -u Qtenv  -c CBR-DL -r 1     # GUI: press Run (▶) or Fast (⏩), close the window at the end
```
In Qtenv, the messages `MESA: error: ZINK: failed to choose pdev` / `libEGL warning` are harmless (WSL draws the window without the graphics card).

![Simu5G NR multi-cell example in Qtenv](img/simu5g-first-run.png)

### 2.9 Coming in Phase 1 (not needed now)
SUMO ↔ Simu5G coupling: [Veins 5.4](https://github.com/sommer/veins/releases/tag/veins-5.4) supports OMNeT++ 6.4.0, INET 4.7.0 and SUMO 1.23–1.28,
so it fits our versions. The coupling method is decided in task A4 ([decision 0001](decisions.md#0001--how-the-python-system-connects-to-the-simulators)).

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
| OMNeT++ | 6.4.0 (`~/simulators`, WSL) | | |
| INET | 4.7.0 | | |
| Simu5G | v1.8.1 | | |
| Simu5G example that ran | `nr/standalone_multicell` CBR-DL, Cmdenv + Qtenv | | |
| SUMO | 1.28.0 (Windows: pip `eclipse-sumo`; WSL: `ppa:sumo/stable`) | | |
| SUMO_HOME | Windows: automatic (`scripts/_bootstrap.py`); WSL: `/usr/share/sumo` | | |

---

## 5. Problems and fixes

_Write every error you hit and how you solved it here. This saves the other members hours._

### Dev environment
- **`python` used another project's venv** (prompt showed someone else's env). Fix: create `.venv` with the full Python path (see §1.3). *(RidmalChamod, 2026-11-28)*

### OMNeT++ / INET / Simu5G
- **`./configure`: "pkg-config program not found".** Fix: install the packages in §2.2 (includes `pkg-config`). *(RidmalChamod, test run 2026-11-28)*
- **Multi-line `apt-get` paste tried to install the wrong things.** Fix: paste the §2.2 command as one line. *(RidmalChamod, test run 2026-11-28)*
- **Simu5G `setenv` failed when sourced from another folder** ("does not look like a Simu5G root directory"). Fix: source it from inside `~/simulators/simu5g` (the `.bashrc` lines in §2.7 do this). *(RidmalChamod, 2026-11-28)*
- **Qtenv prints `MESA: error: ZINK…` / `libEGL warning`.** Harmless on WSL; the GUI works. *(RidmalChamod, 2026-11-28)*

### SUMO
- **`apt-get install` failed in WSL: "Network is unreachable" / "Connection timed out".** Ubuntu tried IPv6 first, which the network does not have. Fix: add `-o Acquire::ForceIPv4=true -o Acquire::Retries=5` (already in §3.2); if it still fails, run the same line again. *(RidmalChamod, 2026-11-28)*
- **`build_sumo_net.py` needed `SUMO_HOME` on Windows.** Fixed: `scripts/_bootstrap.py` now finds the pip-installed SUMO automatically. *(RidmalChamod, 2026-11-28)*

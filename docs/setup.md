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

### 2.9 Veins: connect SUMO to Simu5G
**Veins** moves Simu5G's 5G cars (`NrCar`) to where SUMO drives them, over TraCI ([decision 0001](decisions.md#0001--how-the-python-system-connects-to-the-simulators)).
[Veins 5.4](https://github.com/sommer/veins/releases/tag/veins-5.4) supports OMNeT++ 6.4.0, INET 4.7.0 and SUMO 1.23–1.28.
Needs SUMO in WSL (§3.2). Build time: under 1 min with ccache (tested 2026-11-29).

**1. Build Veins and veins_inet**
```bash
cd ~/simulators/downloads
curl -L --http1.1 --retry 10 --retry-all-errors -C - -o veins-5.4.tar.gz https://github.com/sommer/veins/archive/refs/tags/veins-5.4.tar.gz
cd ~/simulators && mkdir veins-5.4 && tar xzf downloads/veins-5.4.tar.gz -C veins-5.4 --strip-components=1
cd veins-5.4 && ./configure && make -j$(nproc) MODE=release
cd subprojects/veins_inet && ./configure --with-inet=$HOME/simulators/inet-4.7.0 && make -j$(nproc) MODE=release
```

**2. Patch Simu5G v1.8.1 and enable its "Cars" feature**
Simu5G v1.8.1 cannot run cars created during the simulation (open issue
[#316](https://github.com/Unipisa/Simu5G/issues/316)): no bearer for a new car, then a crash when a car leaves.
Our patch fixes both ([`sim/patches/simu5g-1.8.1-issue316.patch`](../sim/patches/simu5g-1.8.1-issue316.patch), 3 files, +46 lines).
Replace `<repo>` with the path of your MediEdge-AI clone (e.g. `/mnt/d/.../MediEdge-AI`):
```bash
cd ~/simulators/simu5g
git apply <repo>/sim/patches/simu5g-1.8.1-issue316.patch
opp_featuretool enable Simu5G_Cars
make makefiles && make -j$(nproc) MODE=release
```
Check: `git diff --stat` shows 3 files; `opp_featuretool list` shows `+ Simu5G_Cars`. Undo: `git checkout .`
Remove the patch once Simu5G releases a fix for #316. The fix was shared upstream as a comment on the issue (2026-11-29).

**2b. Patch: per-base-station radio values (needed for small cells)**
In Simu5G v1.8.1 the UE computes its serving downlink with its *own* `scenario`, `nodebHeight` and `antennGainEnB`,
so small cells (UMi, 10 m, decision 0005) were modelled like macro cells. Our patch makes the UE use the
**transmitting gNB's** values, and the interference sum the interfering gNB's antenna gain
([`sim/patches/simu5g-1.8.1-per-bs-radio.patch`](../sim/patches/simu5g-1.8.1-per-bs-radio.patch), 1 file + header, +34 lines):
```bash
cd ~/simulators/simu5g
git apply <repo>/sim/patches/simu5g-1.8.1-per-bs-radio.patch
cd src && make -j$(nproc) MODE=release
```
Check: `git diff --stat` now shows 5 files. Tested 2026-12-09: the task 2 test scenario (all macro) gives bit-identical
results; UMa and UMi path loss match TR 38.901 Table 7.4.1-1 (0.00 dB) for LOS/NLOS at 50–400 m. *(RidmalChamod)*

**2c. Patch: X2 optional (needed for the tower-layout scenarios)**
In Simu5G v1.8.1 a handover forwards the downlink over X2 and the new gNB waits for the End Marker relayed over X2.
Without an X2 link the simulation crashes (*"Address contains no value"*) or the downlink is held forever, and
X2 links to every neighbour make INET's network setup take many minutes. Our patch makes X2 optional
([`sim/patches/simu5g-1.8.1-x2-optional.patch`](../sim/patches/simu5g-1.8.1-x2-optional.patch), 7 files, +48 lines):
without an X2 link a handover has no data forwarding (the packets are dropped and counted in the scalar
`droppedNoX2`) and no End Marker wait. It also adds `handoverToX2NeighboursOnly` (UE, default `false`, not used now).
```bash
cd ~/simulators/simu5g
git apply <repo>/sim/patches/simu5g-1.8.1-x2-optional.patch
cd src && make -j$(nproc) MODE=release
```
Check: `git diff --stat` now shows 12 files. Tested 2026-12-09: the task 2 test scenario (with X2) gives bit-identical
results; `Hetnet` and `Uniform` (no X2) reach Gate 1 with 13 handovers and ~3 packets lost per handover. *(RidmalChamod)*

**2d. Patch: MIESM error model (decision 0012)**
Simu5G v1.8.1 judges every resource block of a transport block on its own: one RB below −14 dB, or one failed
per-RB draw, loses the whole block, so at a cell edge with fading almost every block fails (#52). Our patch adds
the parameter `useMiesm` (channel model, default `false`): the RBs' SINRs are mapped to one effective SINR through
the mutual information of the block's modulation, and one error rate is taken from Simu5G's BLER table
([`sim/patches/simu5g-1.8.1-miesm.patch`](../sim/patches/simu5g-1.8.1-miesm.patch), 3 files + new header
`MiesmTables.h`, +143 lines). Our `omnetpp.ini` sets `**.useMiesm = true`.
```bash
cd ~/simulators/simu5g
git apply <repo>/sim/patches/simu5g-1.8.1-miesm.patch
cd src && make -j$(nproc) MODE=release
```
Check: `git status --short` now shows 13 modified files and 1 new file (`MiesmTables.h`). The tables in the header are
made by `python scripts/sim/make_miesm_tables.py MiesmTables.h` (no need to run it; it is there to show how they were
made). With MIESM on, `rcvdSinrDl` is recorded for every decode attempt (before only for those that passed the
−14 dB check). Tested 2026-12-11: `useMiesm = false` gives bit-identical results (HetNet, 10 s, all 25,731 result
lines); `useMiesm = true` (HetNet seed 0, 60 s, 47 % load) delivers 2,835 of 2,846 packets (was 632), with no
block lost after 4 HARQ attempts. *(RidmalChamod)*

**2e. Patch: record every cell's beacon (task 4 traces)**
Every second each gNB sends a beacon, and the UE measures its SINR to choose a handover target, but Simu5G does not
record these values. The decision layer needs them to predict the next cell. Our patch records two vectors in the UE's
`ConnectionControlUe`, emitted together for every beacon before any filtering: `beaconCell` (cell ID) and
`beaconSinr` (dB), pairs with equal time stamps
([`sim/patches/simu5g-1.8.1-beacon-sinr.patch`](../sim/patches/simu5g-1.8.1-beacon-sinr.patch), 3 files, +15 lines;
needs 2c first). Our `omnetpp.ini` turns the two vectors on for the cars.
```bash
cd ~/simulators/simu5g
git apply <repo>/sim/patches/simu5g-1.8.1-beacon-sinr.patch
cd src && make -j$(nproc) MODE=release
```
Check: `git status --short` still shows 13 modified files and 1 new file (2e changes files that 2c already changed).
Tested 2026-12-19 (Paper1732, first 30 s): 609 beacons = 21 cells × 29 s; the strongest beacon each second is the
serving cell. *(RidmalChamod)*

**3. Test: Simu5G's highway example with cars**
```bash
VEINS=~/simulators/veins-5.4
cd ~/simulators/simu5g/simulations/nr/cars
$VEINS/bin/veins_launchd -vv -c sumo > /tmp/launchd.log 2>&1 &     # starts SUMO when OMNeT++ connects
opp_run -u Cmdenv -c VoIP-DL --result-dir=results/veins-test \
  -l $SIMU5G_ROOT/src/simu5g -l $VEINS/src/veins -l $VEINS/subprojects/veins_inet/src/veins_inet \
  -n $SIMU5G_ROOT/simulations:$SIMU5G_ROOT/emulation:$SIMU5G_ROOT/src:$INET_ROOT/src:$VEINS/src/veins:$VEINS/subprojects/veins_inet/src/veins_inet
kill %1                                                            # stop veins_launchd
```
Expected (tested 2026-11-29): runs to `t=100s`; 8 cars, all on NR, 14 handovers, 0 % VoIP loss, ~4.6 ms delay.
Without the patch it stops at t=0.15 s with *"SDAP TX: no DRB for QFI 0 … no default bearer is configured"*.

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

| Item | RidmalChamod | Dilumi26 | samadhiniperera |
|---|---|---|---|
| OS / WSL distro | Windows 11 + WSL2 Ubuntu 24.04.2 | Windows 11 + WSL2 Ubuntu 24.04.5 | Windows 11 + WSL2 Ubuntu 24.04.1 |
| Python | 3.13.7 (Windows `.venv`) | 3.14.0 (Windows `.venv`) | 3.12.3 (Windows `.venv`) |
| OMNeT++ | 6.4.0 (`~/simulators`, WSL) | 6.4.0 (`~/simulators`, WSL) | 6.4.0 (`~/simulators`, WSL) |
| INET | 4.7.0 | 4.7.0 | 4.7.0 |
| Simu5G | v1.8.1 | v1.8.1 | v1.8.1 |
| Simu5G example that ran | `nr/standalone_multicell` CBR-DL, Cmdenv + Qtenv | `nr/standalone_multicell` CBR-DL, Cmdenv + Qtenv | `nr/standalone_multicell` CBR-DL, Cmdenv + Qtenv |
| Veins | 5.4 + veins_inet; Simu5G patched for #316, `Simu5G_Cars` on | | |
| Veins example that ran | `nr/cars` VoIP-DL, Cmdenv | | |
| SUMO | 1.28.0 (Windows: pip `eclipse-sumo`; WSL: `ppa:sumo/stable`) | 1.28.0 (Windows: pip `eclipse-sumo`; WSL: `ppa:sumo/stable`); `sumo-gui` opens Colombo network | 1.28.0 (Windows: pip `eclipse-sumo`); `sumo-gui` opens Colombo network |
| SUMO_HOME | Windows: automatic (`scripts/_bootstrap.py`); WSL: `/usr/share/sumo` | Windows: automatic (`.venv`); WSL: `/usr/share/sumo` | Windows: `C:\Program Files (x86)\SUMO\` (separate SUMO install) |

---

## 5. Problems and fixes

_Write every error you hit and how you solved it here. This saves the other members hours._

### Dev environment
- **`python` used another project's venv** (prompt showed someone else's env). Fix: create `.venv` with the full Python path (see §1.3). *(RidmalChamod, 2026-11-28)*
- **`wsl` in the VS Code terminal closed at once, or got `.venv\Scripts\activate` typed into it** (VS Code's Python extension activates the venv in every new terminal). Fix: do the WSL builds in the Ubuntu app from the Start menu. *(samadhiniperera, 2026-12-08)*

### OMNeT++ / INET / Simu5G
- **`./configure`: "pkg-config program not found".** Fix: install the packages in §2.2 (includes `pkg-config`). *(RidmalChamod, test run 2026-11-28)*
- **Multi-line `apt-get` paste tried to install the wrong things.** Fix: paste the §2.2 command as one line. *(RidmalChamod, test run 2026-11-28)*
- **Simu5G `setenv` failed when sourced from another folder** ("does not look like a Simu5G root directory"). Fix: source it from inside `~/simulators/simu5g` (the `.bashrc` lines in §2.7 do this). *(RidmalChamod, 2026-11-28)*
- **Qtenv prints `MESA: error: ZINK…` / `libEGL warning`.** Harmless on WSL; the GUI works. *(RidmalChamod, 2026-11-28)*
- **Results overwritten:** every run writes to `results/<config>`, so a short Qtenv run replaced the Cmdenv results. Fix: `--result-dir=results/<experiment-name>` per run. *(RidmalChamod, 2026-11-29)*
- **Veins cars: "SDAP TX: no DRB for QFI 0 … no default bearer is configured"** (Simu5G v1.8.1, issue #316), then a segmentation fault in `ConnectionControlEnb::otherLegOf` when a car leaves. Fix: the patch in §2.9. *(RidmalChamod, 2026-11-29)*
- **Cars shown as red "?" in Qtenv** (`nr/cars`): Qtenv cannot find Veins' car icons. Fix: before `opp_run`, add `export OMNETPP_IMAGE_PATH="$OMNETPP_IMAGE_PATH:$HOME/simulators/veins-5.4/images"`. Only cosmetic. *(RidmalChamod, 2026-11-29)*
- **Laptop with 8 GB RAM (WSL gets ~5 GB):** `make -j$(nproc)` runs too many compile jobs for that memory, and INET can fail with `Killed` (out of memory). Fix: build with `make -j4` (or `-j2` if it still fails); `make` continues where it stopped. Worked for OMNeT++, INET and Simu5G with 5 GB RAM + 8 GB swap. *(Dilumi26, 2026-11-30)*
- **Cars never appear in Qtenv:** with ▶ Run every message is animated, so simulated time moves very slowly (the first car comes at t = 0.1 s). Fix: ⏩⏩ Express for 1–2 s, Stop, then ⏩ Fast. *(RidmalChamod, 2026-11-29)*
- **WSL gets only half the laptop's RAM by default** (3.7 GB + 1 GB swap on an 8 GB laptop): too little for INET. Fix: in PowerShell, ``Set-Content -Path "$env:USERPROFILE\.wslconfig" -Value "[wsl2]`nmemory=5GB`nswap=8GB`nprocessors=4"``, then `wsl --shutdown`; check with `free -h`. With `make -j2`, all three built without `Killed`. *(samadhiniperera, 2026-12-08)*
- **`curl` download from GitHub stuck at 0 bytes, then "Connection reset by peer".** Fix: force IPv4 with `curl -4 -L ...`. *(samadhiniperera, 2026-12-08)*
- **Commands pasted with Ctrl+V in the Ubuntu window got `^[[200~` at the start and `~` at the end.** Fix: paste with right-click or Ctrl+Shift+V. *(samadhiniperera, 2026-12-08)*

### SUMO
- **`apt-get install` failed in WSL: "Network is unreachable" / "Connection timed out".** Ubuntu tried IPv6 first, which the network does not have. Fix: add `-o Acquire::ForceIPv4=true -o Acquire::Retries=5` (already in §3.2); if it still fails, run the same line again. *(RidmalChamod, 2026-11-28)*
- **`build_sumo_net.py` needed `SUMO_HOME` on Windows.** Fixed: `scripts/_bootstrap.py` now finds the pip-installed SUMO automatically. *(RidmalChamod, 2026-11-28)*

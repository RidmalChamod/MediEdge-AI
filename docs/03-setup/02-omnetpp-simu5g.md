# 02 — OMNeT++ + INET + Simu5G

**Phase 0 task:** download, build and run one basic Simu5G 5G (NR) simulation.
**Verification:** an NR example runs to completion in Qtenv (GUI) and in Cmdenv (command line).

## 1. Pick matching versions first

Simu5G only builds against specific OMNeT++ and INET versions. Before downloading anything, open the
Simu5G download / install page (https://simu5g.org) and copy the compatibility row for the latest Simu5G release.
At the time of writing, recent releases pair as roughly:

| Simu5G | INET | OMNeT++ |
|---|---|---|
| 1.3.x | 4.5.x | 6.1.x |
| 1.2.x | 4.5.x | 6.0.x |

Use exactly the versions from the official table, then write them in decision record
[0001](../decisions/0001-simulation-toolchain.md) and in the table in [01-dev-environment.md](01-dev-environment.md).
**All members must use the same versions.**

## 2. OMNeT++ (in WSL2 Ubuntu)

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

## 3. INET

Easiest: in the OMNeT++ IDE, on first start accept *"Install INET"* — but that may install a version
newer than Simu5G supports. Safer: download the exact INET release tarball from
https://github.com/inet-framework/inet/releases, extract into the workspace, then
*File → Import → Existing projects into workspace*, and build (Ctrl+B). Command-line alternative:
```bash
cd ~/omnetpp-workspace/inet4.5
source setenv
make makefiles && make -j$(nproc) MODE=release
```

## 4. Simu5G

```bash
cd ~/omnetpp-workspace
git clone https://github.com/Unipisa/Simu5G.git simu5g
cd simu5g && git checkout v1.x.y          # the tag that matches your INET/OMNeT++
```
In the IDE: import the project, make sure *Project → Properties → Project References* points to `inet4.5`, build.
Command line: `source setenv && make makefiles && make -j$(nproc) MODE=release`.

## 5. Run the test simulation

1. In the IDE, open `simu5g/simulations/NR/` and pick a standalone NR example (e.g. `standalone/omnetpp.ini`).
2. Right-click `omnetpp.ini` → *Run As → OMNeT++ Simulation*. Pick a config, press *Run*.
3. Confirm it finishes without errors. Screenshot the Qtenv window and save it as `docs/03-setup/img/simu5g-first-run.png`.
4. Also run it headless (Cmdenv) and confirm `.sca` / `.vec` results appear in the `results/` folder.

## 6. Coming in Phase 1 (not needed this week)
Simu5G + SUMO coupling goes through **Veins** (`veins_inet`), which connects OMNeT++ to SUMO over TraCI.
Check the Veins version that matches your INET before starting Phase 1.

## Versions installed
| | Member 1 | Member 2 | Member 3 |
|---|---|---|---|
| OMNeT++ | | | |
| INET | | | |
| Simu5G | | | |
| Example that ran | | | |

## Problems and fixes
_Write every build error and its fix here._

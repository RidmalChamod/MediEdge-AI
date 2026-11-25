# 03 — SUMO

**Phase 0 task:** install SUMO and check it launches with a test road file.
**Verification:** `sumo-gui` opens; `scripts/sumo/build_sumo_net.py` converts the Kandy OSM file into a SUMO network and runs test traffic without errors.

## Install

### WSL2 Ubuntu (recommended, same OS as Simu5G)
```bash
sudo add-apt-repository ppa:sumo/stable
sudo apt update
sudo apt install -y sumo sumo-tools sumo-doc
echo 'export SUMO_HOME=/usr/share/sumo' >> ~/.bashrc
source ~/.bashrc
sumo --version
```

### Windows (optional, handy for sumo-gui)
Download the Windows installer from https://sumo.dlr.de/docs/Downloads.php. Tick *"Set SUMO_HOME"*.
Open a new terminal and run `sumo --version`.

## Test with the Kandy map

Needs the OSM file from [data guide 01](../data/01-osm-road-map.md) first.

```bash
python scripts/sumo/build_sumo_net.py
sumo-gui -c sim/sumo/kandy/kandy.sumocfg
```

What the script does:
1. `netconvert` turns `data/raw/osm/kandy_drive.osm` into `sim/sumo/kandy/kandy.net.xml`
   with **left-hand traffic** (`--lefthand`, Sri Lanka drives on the left), junction joining and traffic-light guessing.
2. `randomTrips.py` creates 100 random car trips.
3. Writes `kandy.sumocfg` and runs SUMO headless for 600 s, then prints a summary.

Generated `.net.xml` / `.rou.xml` files are git-ignored: anyone can regenerate them from the script.

## Things to look at in sumo-gui
- Do the main roads (Peradeniya Rd, William Gopallawa Mawatha, around the lake) look right?
- Are vehicles driving on the **left**?
- Are there disconnected road pieces? (Note them; Phase 1 cleans the network.)

## Versions installed
| | Member 1 | Member 2 |
|---|---|---|
| SUMO | | |
| SUMO_HOME | | |

## Problems and fixes
_Write errors and fixes here._

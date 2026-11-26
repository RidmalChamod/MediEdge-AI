# 03 — SUMO

**Phase 0 task:** install SUMO and check it launches with a test road file.
**Verification:** `sumo-gui` opens; `scripts/sumo/build_sumo_net.py` converts the downloaded OSM file into a SUMO network and runs test traffic without errors.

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

## Test with a downloaded map

Needs an OSM file from [data guide 01](../04-data/01-osm-road-map.md) first.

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

## Things to look at in sumo-gui
- Do the main roads look right?
- Are vehicles driving on the correct side of the road?
- Are there disconnected road pieces?

## Versions installed
| | Member 1 | Member 2 | Member 3 |
|---|---|---|---|
| SUMO | | | |
| SUMO_HOME | | | |

## Problems and fixes
_Write errors and fixes here._

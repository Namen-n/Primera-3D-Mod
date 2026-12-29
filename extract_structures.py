# SPDX-License-Identifier: AGPL-3.0-only
"""Refresh the DM type snapshot. Run only for a new, trusted local Primera checkout."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DUMP = r"""
/world/proc/model_catalog()
    var/list/records = list()
    for(var/obj/structure/entry as anything in typesof(/obj/structure))
        records["[entry]"] = list("[initial(entry.icon)]", "[initial(entry.icon_state)]", "[initial(entry.base_icon_state)]", initial(entry.density), initial(entry.anchored))
    var/list/others = list()
    for(var/obj/entry as anything in typesof(/obj))
        if(ispath(entry, /obj/structure) || !initial(entry.icon))
            continue
        others["[initial(entry.icon)]#[initial(entry.icon_state)]"] = TRUE
    text2file(json_encode(list("structures" = records, "others" = others)), "snapshot.json")
    shutdown()
""".replace("    ", "\t")


MACHINERY_DUMP = DUMP.replace('/obj/structure','/obj/machinery').replace('"structures"', '"machinery"').replace(
    'initial(entry.anchored))',
    '''initial(entry.anchored), initial(entry.opacity))
        if(ispath(entry, /obj/machinery/computer))
            var/obj/machinery/computer/console = entry
            records["[entry]"] += list("[initial(console.icon_screen)]", "[initial(console.icon_keyboard)]")
        if(ispath(entry, /obj/machinery/vending))
            var/obj/machinery/vending/vendor = entry
            records["[entry]"] += list("[initial(vendor.icon_vend)]", "[initial(vendor.icon_deny)]")'''.replace("    ", "\t")
).replace('|| !initial(entry.icon)', '|| ispath(entry, /obj/structure/showcase) || !initial(entry.icon)')


def extract(root, byond, machines=False):
    # Use an isolated compilation and runtime directory. Do not start a round,
    # read server config, or replace the game's tgstation.dmb / tgstation.rsc.
    project = (root / "tgstation.dme").read_text(encoding="utf-8-sig")
    world = (root / "code/game/world.dm").read_text(encoding="utf-8-sig")
    hook = "/world/New()\n"
    include = '#include "code\\game\\world.dm"'
    assert project.count(include) == 1 and world.count(hook) == 1
    world = world.replace(hook, hook + "\tif(1)\n\t\tmodel_catalog()\n\t\treturn\n")
    project = '#define CBT\n' + project.replace(include, world + "\n" + (MACHINERY_DUMP if machines else DUMP))
    project = project.replace('#include "interface\\skin.dmf"', '')
    with tempfile.TemporaryDirectory(prefix="structure_catalog_", dir=root) as temp:
        folder = Path(temp)
        # DME references must still resolve relative to the original source tree.
        project = project.replace('#include "', '#include "..\\').replace('#define FILE_DIR .', '#define FILE_DIR ..')
        (folder / "catalog.dme").write_text(project, encoding="utf-8")
        subprocess.run([byond / "dm.exe", "catalog.dme"], cwd=folder, check=True, timeout=240)
        subprocess.run([byond / "dd.exe", "catalog.dmb", "-invisible", "-safe", "-close"],
                       cwd=folder, check=True, timeout=60)
        data = json.loads((folder / "snapshot.json").read_text(encoding="utf-8-sig"))
    rows = data['machinery' if machines else 'structures']
    if ('/obj/machinery/computer' if machines else '/obj/structure/chair') not in rows:
        raise ValueError("Incomplete DM type snapshot")
    others = set(data.pop("others"))
    data["shared"] = sorted({f"{icon}#{state}" for icon, state, *_ in rows.values()} & others)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("byond", type=Path)
    parser.add_argument("--machines", action="store_true")
    args = parser.parse_args()
    catalog = extract(args.root.resolve(), args.byond.resolve(), args.machines)
    out = HERE / "models" / ("machinery.json" if args.machines else "primera.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(catalog, sort_keys=True, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(catalog['machinery' if args.machines else 'structures']), "types ->", out)

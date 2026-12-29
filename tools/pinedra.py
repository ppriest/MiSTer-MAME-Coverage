#!/usr/bin/env python3
"""Build docs/data/pinedra.json for the Pinedra tab.

Titles and their cores come from a clone of github.com/pinedra-collection/collection, read at its newest release
tag and not at the tip of its main, which can list titles that no release has. The catalogue is the
ports/*/port.toml files; up to v20261228c it was ports/config/config.c (GAMES, CORE_FILES), which is still read for
those releases and for the count over time. MAME (docs/data/coverage.json) is used only to
list every Atomiswave, NAOMI and System SP title, which Pinedra does not support yet, and for their
screenshots. INFO below holds what is filled in by hand; a title that is not in it takes its year, types and
platform from its port.toml.

usage: tools/pinedra.py COLLECTION_CLONE [SPEC_VR2_CLONE]      build from clones you have
       tools/pinedra.py --if-new                               the daily refresh: when the collection has a release
                                                               (a tag vYYYYMMDD[a-z]) newer than the one in
                                                               pinedra.json, clone both repositories into work/pinedra
                                                               and rebuild; otherwise do nothing
"""
import json, re, subprocess, sys, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/data/pinedra.json"
COLL = "https://github.com/pinedra-collection/collection"
SPEC = "https://github.com/pinedra-collection/pinedra-gpu-spec-vr2"
LIBRETRO = "https://raw.githubusercontent.com/libretro-thumbnails/%s/master/Named_Snaps/%s.png"

# id -> (year of the original game, [types], MAME set whose screenshot stands for it, libretro (system, name))
# types: PC, Arcade, Console. The year is the original release's.
INFO = {
    "quake": (1996, ["PC"], None, ("DOS", "Quake")),
    "armagon": (1997, ["PC"], None, ("DOS", "Quake Mission Pack No 1 Scourge of Armagon")),
    "dissolution": (1997, ["PC"], None, ("DOS", "Quake Mission Pack No 2 Dissolution of Eternity")),
    "q2": (1997, ["PC"], None, None),
    "reckoning": (1998, ["PC"], None, None),
    "groundzero": (1998, ["PC"], None, None),
    "q3": (1999, ["PC"], None, None),
    "teamarena": (2000, ["PC"], None, None),
    "doom": (1993, ["PC"], None, ("DOS", "DOOM")),
    "doom2": (1994, ["PC"], None, ("DOS", "DOOM II_ Hell on Earth")),
    "plutonia": (1996, ["PC"], None, ("DOS", "Final DOOM")),
    "tnt": (1996, ["PC"], None, ("DOS", "Final DOOM")),
    "hexen": (1995, ["PC"], None, ("DOS", "Hexen_ Beyond Heretic")),
    "deathkings": (1996, ["PC"], None, ("DOS", "Hexen_ Deathkings of the Dark Citadel")),
    "heretic": (1994, ["PC"], None, ("DOS", "Heretic")),
    "duke3d": (1996, ["PC"], None, ("DOS", "Duke Nukem 3D")),
    "openlara": (1996, ["PC"], None, None),
    "cavestory": (2004, ["PC"], None, None),
    "glexcess": (2001, ["PC"], None, None),
    "abuse": (1996, ["PC"], None, ("DOS", "Abuse")),
    "tyrian": (1995, ["PC"], None, ("DOS", "Tyrian")),
    "voodoo-lights": (1997, ["PC"], None, None),
    "homeworld": (1999, ["PC"], None, None),
    "mdk": (1997, ["PC"], None, ("DOS", "MDK")),
    "super-geometry-dust": (None, ["PC"], None, None),
    "mvc2": (2000, ["Arcade", "Console"], "mvsc2", ("Sega_-_Dreamcast", "Marvel vs. Capcom 2 (USA)")),
    "cvs2": (2001, ["Arcade", "Console"], "cvs2", ("Sega_-_Dreamcast", "Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan)")),
    "ikaruga": (2001, ["Arcade"], "ikaruga", None),
    "underdefeat": (2005, ["Arcade"], "undefeat", None),
    "th06": (2002, ["PC"], None, None),
    "th07": (2003, ["PC"], None, None),
    "animalcrossing": (2002, ["Console"], None, None),      # the USA GameCube disc the port needs (Japan: 2001)
    "pilotwings64": (1996, ["Console"], None, None),
    "darkforces": (1995, ["PC"], None, None),
    "gigawing2": (2000, ["Arcade"], "gwing2", None),
    "zerogunner2": (2001, ["Arcade"], "zerogu2", None),
    "chaosfield": (2004, ["Arcade"], "cfield", None),
    "kofneowave": (2004, ["Arcade"], "kofnw", None),
    "borderdown": (2003, ["Arcade"], "bdrdown", None),
    "virtuatennis2": (2001, ["Arcade"], "vtennis2", None),
    "powerstone2": (2000, ["Console"], "pstone2", None),    # the Dreamcast disc; the NAOMI set's pictures
    "maldita": (2012, ["PC"], None, None),
    "cvspro": (2001, ["Arcade", "Console"], "cvsgd", None),
    "lumines": (2004, ["Console"], None, None),
    "lumines2": (2006, ["Console"], None, None),
    "virtuafighter4": (2004, ["Arcade"], "vf4tuned", None),
    "cursedcastilla": (2016, ["PC"], None, None),
    "barhop": (2022, ["PC"], None, None),
    "sunstreak": (2026, ["PC"], None, None),
    "rrootage": (2003, ["PC"], None, None),
    "gunroar": (2005, ["PC"], None, None),
    "noiz2sa": (2002, ["PC"], None, None),
    "tumiki": (2004, ["PC"], None, None),
    "parsec47": (2003, ["PC"], None, None),
    "torustrooper": (2004, ["PC"], None, None),
    "donutdodo": (2022, ["PC"], None, None),
    "cashcowdx": (2024, ["PC"], None, None),
    "mw2": (1995, ["PC"], None, None),
    "undertale": (2015, ["PC"], None, None),
    "pvz": (2009, ["PC"], None, None),
    "crazytaxi": (1999, ["Arcade", "Console"], "crzytaxi", ("Sega_-_Dreamcast", "Crazy Taxi (USA)")),
}
# names shown instead of the catalogue's
NAME = {"kofneowave": "King of Fighters: Neowave"}
PLATFORM = {"mvc2": "NAOMI, Dreamcast", "cvs2": "NAOMI, Dreamcast", "ikaruga": "NAOMI", "underdefeat": "NAOMI",
            "crazytaxi": "NAOMI, Dreamcast", "gigawing2": "NAOMI", "zerogunner2": "NAOMI", "chaosfield": "NAOMI",
            "kofneowave": "Atomiswave", "borderdown": "NAOMI", "virtuatennis2": "NAOMI", "powerstone2": "Dreamcast",
            "animalcrossing": "GameCube", "pilotwings64": "Nintendo 64", "cvspro": "NAOMI, Dreamcast",
            "lumines": "PSP", "lumines2": "PSP", "virtuafighter4": "NAOMI 2"}
DRIVERS = {"sega/naomi.cpp": "NAOMI", "sega/dc_atomiswave.cpp": "Atomiswave", "sega/segasp.cpp": "System SP"}


def latest_tag():
    out = subprocess.run(["git", "ls-remote", "--tags", "--refs", COLL + ".git", "v2*"], capture_output=True, text=True, check=True).stdout
    tags = sorted(t for t in (l.split("refs/tags/")[-1] for l in out.splitlines()) if re.fullmatch(r"v\d{8}[a-z]?", t))
    return tags[-1] if tags else None


def git(clone, *a):
    return subprocess.run(["git", "-C", clone, *a], capture_output=True, check=True).stdout.decode("utf-8")


NOT_GAMES = {"crazytaxi-dc"}      # a second entry of Crazy Taxi in early releases
CORES = {"VR2": "pvr2", "ES2": "es2"}


def tomls(clone, rev):
    """the games of every ports/*/port.toml at a commit: id -> its [[game]] table, and "folder", the port's"""
    paths = [p for p in git(clone, "ls-tree", "-r", "--name-only", rev, "ports/").splitlines() if re.fullmatch(r"ports/[^/]+/port\.toml", p)]
    out = {}
    for p in paths:
        d = tomllib.loads(git(clone, "show", f"{rev}:{p}"))
        for g in d.get("game", []):
            out[g.get("id", d["id"])] = {**g, "folder": p.split("/")[1]}
    return out


def catalogue(clone, rev):
    """a commit's titles, in the catalogue's order: [(id, name, core)]"""
    src = git(clone, "show", f"{rev}:ports/config/config.c")
    block = re.search(r"static const game GAMES\[\] = \{(.*?)\n\};", src, re.S).group(1)
    if "gen/games.inc" in block:      # generated from the port.toml files at build time
        return [(i, g["title"], CORES.get(next((c["gpu"] for c in g.get("cores", []) if "gpu" in c), "").upper(), "gl"))
                for i, g in tomls(clone, rev).items() if i not in NOT_GAMES]
    core = dict(re.findall(r'\{ "([a-z0-9-]+)", (VR2|ES2)_CORE \}', src))
    return [(i, n, CORES.get(core.get(i), "gl")) for i, n in re.findall(r'^\s*\{ "([a-z0-9-]+)", "([^"]+)", "[^"]+", "', block, re.M) if i not in NOT_GAMES]


def guess(g):
    """(INFO's fields, platform) from a title's port.toml: platform is a list such as "Arcade (NAOMI)", "Dreamcast", "PC" """
    plats = g.get("platform", [])
    kind = lambda p: "Arcade" if p.startswith("Arcade") else "PC" if p in ("PC", "Browser", "OpenPandora", "RetroPie") else "Console"
    names = [re.sub(r"^Arcade \((.*)\)$", r"\1", p) for p in plats]
    return (g.get("year"), list(dict.fromkeys(map(kind, plats))) or ["PC"], None, None), ", ".join(names) or "PC"


def main():
    if sys.argv[1:2] == ["--if-new"]:
        have = json.load(open(OUT, encoding="utf-8"))["release"] if OUT.exists() else None
        new = latest_tag()
        if not new or new == have:
            print("Pinedra: no new release (have %s)" % have); return
        print("Pinedra: new release %s (have %s)" % (new, have))
        work = ROOT / "work/pinedra"
        subprocess.run(["rm", "-rf", str(work)], check=True)
        for n, u in (("collection", COLL), ("spec", SPEC)):
            subprocess.run(["git", "clone", "-q", u + ".git", str(work / n)], check=True, env={**__import__("os").environ, "GIT_LFS_SKIP_SMUDGE": "1"})
        sys.argv = [sys.argv[0], str(work / "collection"), str(work / "spec")]
    coll = sys.argv[1]
    tags = sorted(t for t in git(coll, "tag", "--list", "v2*").split() if re.fullmatch(r"v\d{8}[a-z]?", t))
    ver = tags[-1]
    cat = catalogue(coll, ver)
    had = len(json.load(open(OUT, encoding="utf-8"))["titles"]) if OUT.exists() else 0
    if len(cat) < max(1, had * 0.8):
        sys.exit("Pinedra: %d titles read from %s, %d before: has the catalogue's format changed? Nothing written." % (len(cat), ver, had))
    # the release's own port.toml files, or for a release from before them those of main
    info = tomls(coll, ver) or tomls(coll, "origin/HEAD")

    # titles over time: the catalogue at each commit that touches it (the repository's history starts 2026-12-02)
    series, prev = [], None
    for line in git(coll, "log", "--first-parent", "--reverse", "--format=%H %ad", "--date=short", ver, "--", "ports/config/config.c", "ports/*/port.toml").splitlines():
        h, d = line.split()
        ids = {i for i, _, _ in catalogue(coll, h)}
        if ids != prev:
            series.append([d, len(ids)]); prev = ids
    merged = {}
    for d, n in series: merged[d] = n
    series = sorted(merged.items())

    cov = json.load(open(ROOT / "docs/data/coverage.json", encoding="utf-8"))
    mame = {t["name"]: t for t in cov["titles"]}
    titles = []
    for i, name, core in cat:
        (year, types, mset, lr), plat = (INFO[i], PLATFORM.get(i, "PC")) if i in INFO else guess(info.get(i, {}))
        year = year or info.get(i, {}).get("year")
        img = None
        if mset and mset in mame and mame[mset]["img"].get("title"):
            img = {"mame": mame[mset]["img"]}
        # the others: docs/data/pinedra_images.json (title id -> bucket path), read by the page
        titles.append({"id": i, "name": NAME.get(i, name), "year": year, "types": types, "core": core,
                       "platform": plat, "img": img,
                       "readme": f"{COLL}/tree/main/ports/{info.get(i, {}).get('folder', i)}"})      # Doom II is in ports/doom

    mine = {INFO[i][2] for i, _, _ in cat if i in INFO and INFO[i][2]}
    unsupported = []
    for t in cov["titles"]:
        d = DRIVERS.get(t["sourcefile"])
        if d and t["name"] not in mine:
            unsupported.append({"name": t["name"], "desc": t["desc"], "year": t["year"], "manufacturer": t["manufacturer"],
                                "platform": d, "working": t["working"], "img": t["img"]})
    unsupported.sort(key=lambda u: u["desc"].lower())

    spec_ver = None
    if len(sys.argv) > 2:
        spec_ver = git(sys.argv[2], "log", "-1", "--format=%s").strip()
    out = {
        "release": ver, "spec_vr2": spec_ver,
        "mame_version": cov["meta"]["mame_version"],
        "titles": titles, "unsupported": unsupported, "over_time": series,
        "cores": [
            {"id": "gl", "name": "Pinedra GPU (the GL core)", "tag": "PNDR", "file": "pinedra/config/Pinedra Collection.rbf",
             "what": "Programs through the GL driver (libGL.so.1). The original core, shipped with the collection.",
             "link": COLL + "/releases/latest", "repo": COLL},
            {"id": "pvr2", "name": "Pinedra SPEC VR2", "tag": "PVR2", "file": "pinedra/vr2core/Pinedra SPEC VR2.rbf",
             "what": "A game's own program that writes the Dreamcast's and NAOMI's graphics chip commands; no driver.",
             "link": SPEC + "/releases", "repo": SPEC},
            {"id": "es2", "name": "Pinedra GPU, OpenGL ES 2 profile", "tag": "PES2", "file": "pinedra/es2core/Pinedra ES2.rbf",
             "what": "Programs through Mesa: OpenGL ES 2.0 and 1.1, desktop OpenGL 2.1.",
             "link": COLL + "/blob/main/ports/CORES.md", "repo": COLL},
        ],
    }
    OUT.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(len(titles), "titles,", len(unsupported), "unsupported,", series[-1], ver)


main()

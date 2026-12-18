"""Check a narrow two-process Development trace. Does not run the game or certify play."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from report_first_descent import digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse(data):
    events = []
    text = data.decode("utf-8-sig", errors="replace")
    require(not re.search(r"Fatal error|Unhandled Exception|Assertion failed:|LogWindows: Error:", text, re.I),
            "Failure in runtime log")
    for line in text.splitlines():
        match = re.search(r"\bEIDOLON_(QA|CHECKPOINT) (.*)$", line)
        if not match:
            continue
        fields = {}
        for word in match[2].split():
            key, sep, value = word.partition("=")
            require(sep and value and key not in fields, "Malformed probe line")
            fields[key] = value
        key = "event" if match[1] == "QA" else "operation"
        require(key in fields, "Missing event type")
        kind = fields.pop(key)
        require((kind in {"loaded", "written", "write_failed"}) == (match[1] == "CHECKPOINT"),
                "Unexpected probe channel")
        events.append((kind, fields))
    return events


def session(data, occupancy):
    events = parse(data)
    require(len(events) >= 4 and events[0][0] == "start" and events[-1][0] == "stop",
            "Expected one complete session including shutdown")
    start, stop = events[0][1], events[-1][1]
    for row in (start, stop):
        require(set(row) == {"profile", "run", "pid", "ticks"}, "Incomplete session identity")
        for key in ("profile", "run"):
            require(re.fullmatch("[a-fA-F0-9]{32}", row[key]) and int(row[key], 16), "Bad session identifier")
        for key in ("pid", "ticks"):
            require(row[key].isdecimal() and int(row[key]) > 0, "Bad PID or UTC ticks")
    require(all(start[k] == stop[k] for k in ("profile", "run", "pid"))
            and int(stop["ticks"]) > int(start["ticks"]), "Session identity or time changed")
    require(events[1] == ("slot", {"occupied": str(occupancy)}), "Unexpected QA slot state")
    return start, stop, events[2:-1]


def slot_digest(profile, before, after):
    require(before is not None and after is not None, "Two local slot copies required")
    name = f"EidolonQA_{profile}.sav".casefold()
    require(all(p.name.casefold() == name and p.is_file() and p.stat().st_size > 0
                for p in (before, after)) and not before.samefile(after), "Invalid isolated checkpoint copies")
    original = digest(before)
    require(original == digest(after), "Checkpoint bytes changed after restart")
    return original


def check(first, second, *, first_descent=False, before=None, after=None):
    a, closed, play = session(first, 0)
    b, _, resume = session(second, 1)
    require(a["profile"] == b["profile"] and a["run"] != b["run"] and a["pid"] != b["pid"]
            and int(closed["ticks"]) < int(b["ticks"]), "Expected two separate processes in the same isolated profile")

    initial = {"name": "ValdrisPrologue", "chapter": "1", "cursor": "0", "objective": "veyr_farewell"}
    require(play and play[0] == ("map", initial), "Missing Valdris binding at the start")
    # At most one grounded movement per Valdris pawn. Travel can spawn a new pawn.
    path = []
    moves = {}
    for kind, row in play:
        if kind != "move":
            path.append((kind, row))
            continue
        visit = len([event for event, _ in path if event == "map"])
        require(visit in (1, 3) and visit not in moves and row.get("map") == "ValdrisPrologue"
                and set(row) == {"map", "cm"} and row["cm"].isdecimal() and 100 <= int(row["cm"]) <= 852,
                "Missing or late player displacement")
        moves[visit] = int(row["cm"])
    require(1 in moves and play[-1][0] == "completed", "Missing or late player displacement")
    chapter = {"chapter": "2", "cursor": "0", "revision": "0"}
    saved = dict(chapter, cursor="1")
    expected = [("map", initial), ("written", chapter), ("written", saved),
                ("completed", {"objective": "guild_register", "chapter": "2", "cursor": "1"})]
    restored = {"name": "ValdrisPrologue", "chapter": "2", "cursor": "1", "objective": "abyss_floor_1"}
    if first_descent:
        expected.append(("map", dict(restored, name="AbyssFloor001")))
        expected.extend(("written", dict(chapter, cursor=str(i))) for i in range(2, 6))
        expected.append(("map", dict(restored, cursor="5", objective="dormitory_night")))
        saved = {"chapter": "3", "cursor": "7", "revision": "1"}
        expected.extend([("written", dict(chapter, cursor="6")), ("written", saved),
                         ("completed", {"objective": "noah_reveal", "chapter": "3", "cursor": "7"})])
        restored = dict(restored, chapter="3", cursor="7", objective="meet_riven")
        require(path == expected, "Expected full First Descent through Noah in order")
    else:
        require(before is None and after is None, "Slot copies require --first-descent")
        require(path == expected, "Expected one completed registration with both confirmed writes and no other changes")
    require(resume == [("loaded", saved), ("map", restored)],
            "Expected matching checkpoint and objective before any additional action")
    proof = ({"checkpoint_sha256": slot_digest(a["profile"], before, after), "restored_state": saved,
              "writes": 8, "floor": "AbyssFloor001"} if first_descent else {})
    return {**proof, "log_sha256": [sha256(data).hexdigest() for data in (first, second)],
            "map": initial["name"], "net_movement_cm": moves[1],
            "completed": expected[-1][1]["objective"], "restored": restored, "shutdown_and_restart": True,
            "playtest": "pending human review", "captures": "not inspected"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--package", type=Path, required=True, help="Local tested Win64 ZIP for the evidence index")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--first-descent", action="store_true", help="Require Noah, fresh pre-Riven load and identical QA saves")
    parser.add_argument("--save-before", type=Path)
    parser.add_argument("--save-after", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.commit):
        parser.error("Supply the full Game revision")
    result = check(args.first.read_bytes(), args.second.read_bytes(), first_descent=args.first_descent,
                   before=args.save_before, after=args.save_after)
    result["declared_game_commit"] = args.commit
    result["supplied_package_sha256"] = digest(args.package)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

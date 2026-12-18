"""Prepare an isolated 08 integration rehearsal or verify the two Game patches there."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

BASE = "863c0e14770bf5b4361c750bc9a2bda28c209f97"
TREE = "b0bfd1f917c5fa33b59c55e3a29b83176f2a7b11"
HOOKS = {
    "Source/Eidolon/EidolonCampaignSubsystem.h", "Source/Eidolon/EidolonArenaEnemy.h",
    "Source/Eidolon/EidolonArenaEnemy.cpp", "Source/Eidolon/World/EidolonValdrisPrologueGameMode.cpp",
    "scripts/create_authored_campaign_maps.py", "scripts/Package-Windows.ps1",
}


def git(path, *args, data=None):
    return subprocess.run(["git", *args], cwd=path, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True).stdout.decode().strip()


def prepare(game, staging, destination):
    if git(game, "rev-parse", "HEAD") != staging or git(game, "status", "--porcelain"):
        raise ValueError("Check staging revision and working tree")
    git(game, "merge-base", "--is-ancestor", BASE, staging)
    if destination.exists():
        raise ValueError("Use a new destination for each attempt")
    git(game, "clone", "-q", "--local", "--no-checkout", str(game), str(destination))
    git(destination, "switch", "-q", "--detach", staging)
    if git(destination, "status", "--porcelain"):
        raise ValueError("Rehearsal checkout is dirty")
    for name in sorted(HOOKS):
        old = git(destination, "rev-parse", f"{BASE}:{name}")
        new = git(destination, "rev-parse", f"{staging}:{name}")
        print("changed" if old != new else "same", name, old, new)
    audio = sorted((destination / "ContentSource/MineBorer/Audio").glob("*.wav"))
    if len(audio) != 3:
        raise ValueError("Expected three MineBorer WAVs")
    for path in audio:
        name = path.relative_to(destination).as_posix()
        actual = git(destination, "hash-object", "--no-filters", name)
        if actual != git(destination, "rev-parse", f"HEAD:{name}"):
            raise ValueError(f"Audio mismatch: {name}")
        print("raw Git blob matches", name, actual)
    print("prepared", staging)


def patches(folder):
    sums = {}
    for line in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        value, name = line.split(maxsplit=1)
        sums[name.lstrip("*").removeprefix("./")] = value
    result = []
    for name in ("patch/01-moduli-game.patch", "patch/02-innesti-game.patch"):
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != sums.get(name):
            raise ValueError(f"Unverified patch: {name}")
        result.append(data)
    return result


def rehearse(destination, staging, inputs):
    # First verify the producer tree using the index alone, avoiding old LFS checkout filters.
    git(destination, "read-tree", BASE)
    try:
        for i, patch in enumerate(inputs):
            before = git(destination, "write-tree")
            git(destination, "apply", "--cached", "--check", "-", data=patch)
            git(destination, "apply", "--cached", "-", data=patch)
            changes = git(destination, "diff", "--cached", "--no-renames", "--name-status", before)
            pairs = [line.split("\t") for line in changes.splitlines()]
            if i == 0 and (not pairs or any(kind != "A" for kind, name in pairs)):
                raise ValueError("Module patch must be additive")
            if i == 1 and ({name for kind, name in pairs} != HOOKS or any(kind != "M" for kind, name in pairs)):
                raise ValueError("Unexpected shared files in hook patch")
        if git(destination, "write-tree") != TREE:
            raise ValueError("The two patches do not reconstruct the producer's declared tree")
        print("verified Cloud tree", TREE)
    finally:
        git(destination, "read-tree", staging)
        git(destination, "update-index", "--refresh")
    # Apply only to the new detached copy. Never run supplied code automatically.
    for name, patch in zip(("modules", "hooks"), inputs):
        print("checking", name, flush=True)
        git(destination, "apply", "--check", "--index", "-", data=patch)
        git(destination, "apply", "--index", "-", data=patch)
    git(destination, "diff", "--cached", "--check")
    print("rehearsal tree", git(destination, "write-tree"))
    print("Review the staged changes and run tests separately. No merge or promotion.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("staging")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--pack", type=Path, help="Extracted Eidolon-campagna-08 directory")
    args = parser.parse_args()
    prepare(args.game.resolve(), args.staging, args.destination.resolve())
    if not args.pack:
        print("BLOCKED before git apply: no Game patches supplied")
        return 2
    rehearse(args.destination.resolve(), args.staging, patches(args.pack))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as failure:
        raise SystemExit(failure.stderr.decode(errors="replace"))

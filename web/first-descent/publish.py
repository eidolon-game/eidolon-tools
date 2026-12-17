"""One-time owner bootstrap. Without --publish, build and audit an isolated local export only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import build

TARGET = 'eidolon-game/eidolon-web'
RELEASE = 'release/web'
ROOT = build.ROOT.parents[1]
WEB = 'web/first-descent/'
WORKFLOW = '.github/workflows/first-descent-web.yml'
PATHS = [WORKFLOW] + [WEB + file for file in (
    'README.md', 'build.py', 'dist/index.html',
    'assets/title.webp', 'assets/depth.webp', 'assets/stone.webp',
    'src/world.js', 'src/ui.js', 'src/art.js', 'src/style.css', 'src/page.html',
    'tests/test_build.py', 'tests/world.test.cjs', 'tests/requirements.txt', 'tests/play.py'
)]


def run(*cmd, cwd=ROOT):
    return subprocess.check_output(cmd, cwd=cwd, text=True).strip()


def api(endpoint, *args):
    return json.loads(run('gh', 'api', '--hostname', 'github.com', endpoint, *args))


def prepare(target):
    # New history. No worktrees, Git remotes, private files or studio history are copied.
    if run('git', 'status', '--porcelain', '--', *PATHS):
        raise SystemExit('Commit and review the web files before exporting.')
    html = build.render()
    if (build.OUT / 'index.html').read_bytes() != html:
        raise SystemExit('Rebuild and review dist/index.html.')
    print('Pages:', sha256(html).hexdigest(), len(html), 'bytes')
    print('Repository:', TARGET, RELEASE)
    for name in PATHS:
        if (ROOT / name).resolve() != ROOT / name:
            raise SystemExit('Refusing symlink ' + name)
        data = subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT)
        if name == WEB + 'dist/index.html' and data != html:
            raise SystemExit('The committed bundle differs.')
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(sha256(data).hexdigest(), name)
    git = ['git', '-c', 'user.name=Eidolon Web', '-c', 'user.email=eidolon-web@users.noreply.github.com',
           '-c', 'core.autocrlf=false', '-c', 'commit.gpgsign=false']
    run(*git, 'init', '-b', RELEASE, cwd=target)
    run(*git, 'add', '--', WEB + 'README.md', cwd=target)
    run(*git, 'commit', '-m', 'docs: introduce Prima Discesa Web', cwd=target)
    seed = run(*git, 'rev-parse', 'HEAD', cwd=target)
    run(*git, 'add', '-f', '--', *PATHS, cwd=target)
    run(*git, 'commit', '-m', 'release: publish reviewed Prima Discesa prototype', cwd=target)
    if sorted(run(*git, 'ls-files', cwd=target).splitlines()) != sorted(PATHS):
        raise SystemExit('Unexpected export inventory.')
    return seed


def publish(target, seed):
    # The API refuses duplicate creation. Never repurpose, edit or overwrite an existing repository.
    repo = api('orgs/eidolon-game/repos', '-X', 'POST', '-f', 'name=eidolon-web',
               '-F', 'private=false', '-F', 'auto_init=false', '-f', 'description=EIDOLON · Prima Discesa | Prototipo web')
    if repo.get('full_name') != TARGET or repo.get('visibility') != 'public' or repo.get('has_pages'):
        raise SystemExit('Unexpected GitHub target. Stopping before push.')
    print(repo['html_url'])
    push = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential',
            'push', f'https://github.com/{TARGET}.git']
    run(*push, f'{seed}:refs/heads/{RELEASE}', cwd=target)
    pages = api('repos/' + TARGET + '/pages', '-X', 'POST', '-f', 'build_type=workflow')
    if pages.get('build_type') != 'workflow':
        raise SystemExit('Check Pages source before releasing.')
    run(*push, f'HEAD:refs/heads/{RELEASE}', cwd=target)
    print('Check verify, publish and live-test:', repo['html_url'] + '/actions')
    print('Release SHA:', run('git', 'rev-parse', 'HEAD', cwd=target))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true', help='Create the new public repository and enable Pages.')
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        staging = Path(work)
        first = prepare(staging)
        if args.publish:
            publish(staging, first)
        else:
            print('Local audit only. No GitHub changes.')

"""Prepare the standalone web repository, or publish once with an owner's GitHub CLI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

TARGET = 'eidolon-game/eidolon-web'
RELEASE = 'release/web'
EXPECTED_URL = 'https://eidolon-game.github.io/eidolon-web/'
WEB = 'web/first-descent/'
WORKFLOW = '.github/workflows/first-descent-web.yml'
PATHS = [WORKFLOW] + [WEB + file for file in (
    'README.md', 'build.py', 'dist/index.html',
    'assets/title.webp', 'assets/depth.webp', 'assets/stone.webp',
    'src/world.js', 'src/ui.js', 'src/art.js', 'src/style.css', 'src/page.html',
    'tests/test_build.py', 'tests/world.test.cjs', 'tests/requirements.txt', 'tests/play.py'
)]
ARCHIVE = getattr(__loader__, 'archive', None)
ROOT = Path.cwd() if ARCHIVE else Path(__file__).resolve().parents[2]


def run(*cmd, cwd=ROOT):
    return subprocess.check_output(cmd, cwd=cwd, text=True, encoding='utf-8').strip()


def api(endpoint, *args):
    return json.loads(run('gh', 'api', '--hostname', 'github.com', endpoint, *args))


def manifest(files):
    return ''.join(f'{sha256(data).hexdigest()}  {name}\n' for name, data in files.items()).encode()


def sources():
    if ARCHIVE:
        with ZipFile(ARCHIVE) as archive:
            expected = PATHS + ['SHA256SUMS', '__main__.py']
            if sorted(archive.namelist()) != sorted(expected):
                raise SystemExit('Unexpected kit inventory.')
            files = {name: archive.read(name) for name in PATHS}
            if archive.read('SHA256SUMS') != manifest(files):
                raise SystemExit('Kit digest mismatch.')
            return files
    if run('git', 'status', '--porcelain', '--', *PATHS, WEB + 'publish.py'):
        raise SystemExit('Commit and review the web files before exporting.')
    # Read the committed bytes. Windows line-ending conversion must not change the artifact.
    return {name: subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT)
            for name in PATHS}


def pack(path, files):
    if ARCHIVE or path.suffix != '.pyz':
        raise SystemExit('Create a .pyz file from the reviewed checkout.')
    entry = subprocess.check_output(['git', 'show', 'HEAD:' + WEB + 'publish.py'], cwd=ROOT)
    with ZipFile(path, 'x') as archive:
        for name, data in {**files, 'SHA256SUMS': manifest(files), '__main__.py': entry}.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    print(sha256(path.read_bytes()).hexdigest(), path)


def prepare(target, files):
    if set(files) != set(PATHS):
        raise SystemExit('Unexpected export inventory.')
    for name in PATHS:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[name])
    # Run only the local static build, with no external packages or network.
    run(sys.executable, '-I', '-B', 'build.py', cwd=target / WEB)
    if (target / WEB / 'dist/index.html').read_bytes() != files[WEB + 'dist/index.html']:
        raise SystemExit('The bundle is not reproducible.')
    print('Pages:', sha256(files[WEB + 'dist/index.html']).hexdigest(), 'dist/index.html')
    print('Public repository:', TARGET, RELEASE)
    print(manifest(files).decode(), end='')
    # No inherited history, local credentials, release helper or studio files.
    git = ['git', '-c', 'user.name=Eidolon Web', '-c', 'user.email=eidolon-web@users.noreply.github.com',
           '-c', 'core.autocrlf=false', '-c', 'commit.gpgsign=false']
    run(*git, 'init', '-b', RELEASE, cwd=target)
    run(*git, 'add', '-f', '--', WEB + 'README.md', cwd=target)
    run(*git, 'commit', '-m', 'docs: introduce Prima Discesa Web', cwd=target)
    seed = run(*git, 'rev-parse', 'HEAD', cwd=target)
    run(*git, 'add', '-f', '--', *PATHS, cwd=target)
    run(*git, 'commit', '-m', 'release: publish reviewed Prima Discesa prototype', cwd=target)
    if sorted(run(*git, 'ls-files', cwd=target).splitlines()) != sorted(PATHS):
        raise SystemExit('Unexpected Git inventory.')
    for name in PATHS:
        if subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=target) != files[name]:
            raise SystemExit('Git changed the reviewed bytes of ' + name)
    return seed


def verify_release(sha, attempts=90, interval=10):
    # A green run with skipped deployment jobs is not a verified site.
    endpoint = f'repos/{TARGET}/actions'
    for attempt in range(attempts):
        runs = api(f'{endpoint}/runs?head_sha={sha}&event=push&per_page=30')['workflow_runs']
        match = next((r for r in runs if r['head_sha'] == sha and r['path'] == WORKFLOW
                      and r['head_branch'] == RELEASE and r['event'] == 'push'), None)
        if match and match['status'] == 'completed':
            print('Actions:', match['html_url'])
            if match['conclusion'] != 'success':
                raise SystemExit('Workflow did not pass. Inspect Actions before retrying.')
            jobs = api(f"{endpoint}/runs/{match['id']}/jobs")['jobs']
            passed = {j['name'] for j in jobs if j['conclusion'] == 'success'}
            if not {'verify', 'publish', 'live-test'} <= passed:
                raise SystemExit('Missing successful build, deploy or browser test.')
            pages = api('repos/' + TARGET + '/pages')
            if pages.get('build_type') != 'workflow' or pages.get('html_url') != EXPECTED_URL:
                raise SystemExit('Unexpected Pages target. Verify the deployment manually.')
            current = api(f'repos/{TARGET}/git/ref/heads/{RELEASE}')['object']['sha']
            if current != sha:
                raise SystemExit('The release branch changed. Check its current workflow.')
            return pages['html_url']
        if attempt + 1 < attempts:
            time.sleep(interval)
    raise SystemExit('Verification is still pending. Check Actions. Do not recreate the repository.')


def publish(target, seed):
    if not shutil.which('gh'):
        raise SystemExit('GitHub CLI (gh) is required for publication.')
    # POST only. A duplicate target is a hard stop, never a request to edit it.
    repo = api('orgs/eidolon-game/repos', '-X', 'POST', '-f', 'name=eidolon-web',
               '-F', 'private=false', '-F', 'auto_init=false', '-f', 'description=EIDOLON | Prima Discesa | Prototipo web')
    if repo.get('full_name') != TARGET or repo.get('visibility') != 'public' or repo.get('has_pages'):
        raise SystemExit('Unexpected GitHub target. Stopping before push.')
    print(repo['html_url'], flush=True)
    push = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential',
            'push', f'https://github.com/{TARGET}.git']
    run(*push, f'{seed}:refs/heads/{RELEASE}', cwd=target)
    api('repos/' + TARGET + '/pages', '-X', 'POST', '-f', 'build_type=workflow')
    pages = api('repos/' + TARGET + '/pages')
    if pages.get('build_type') != 'workflow':
        raise SystemExit('Check Pages source before releasing.')
    run(*push, f'HEAD:refs/heads/{RELEASE}', cwd=target)
    sha = run('git', 'rev-parse', 'HEAD', cwd=target)
    print('Release SHA:', sha)
    print('Waiting for verify, publish and live-test:', repo['html_url'] + '/actions', flush=True)
    print('Verified URL:', verify_release(sha))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--publish', action='store_true', help='Create the new public repository and enable Pages.')
    mode.add_argument('--kit', type=Path, help='Build a local owner kit from this checkout, without publication.')
    mode.add_argument('--verify', help='Read-only verification of the full release SHA on GitHub.')
    args = parser.parse_args()
    if args.verify:
        if len(args.verify) != 40 or any(ch not in '0123456789abcdef' for ch in args.verify):
            parser.error('Expected a 40-character lowercase Git SHA.')
        print('Verified URL:', verify_release(args.verify))
        return
    if not shutil.which('git'):
        raise SystemExit('Git is required.')
    files = sources()
    with TemporaryDirectory() as work:
        staging = Path(work)
        first = prepare(staging, files)
        if args.publish:
            publish(staging, first)
        else:
            if args.kit:
                pack(args.kit, files)
            print('Local audit only. No GitHub changes.')


if __name__ == '__main__':
    main()

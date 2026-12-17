"""Owner-only tests. No network, GitHub writes, real repositories or credentials."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import publish as release


class Publication(unittest.TestCase):
    def setUp(self):
        self.sha = 'a' * 40
        self.run = {'head_sha': self.sha, 'head_branch': release.RELEASE,
                    'path': release.WORKFLOW, 'event': 'push', 'id': 42,
                    'status': 'completed', 'conclusion': 'success', 'html_url': 'https://example.invalid/run'}
        self.jobs = [{'name': name, 'conclusion': 'success'} for name in ('verify','publish','live-test')]
        self.pages = {'build_type': 'workflow', 'html_url': release.EXPECTED_URL}
        self.head = {'object': {'sha': self.sha}}
        self.repo = {'full_name': release.TARGET, 'visibility': 'public',
                     'has_pages': False, 'html_url': 'https://example.invalid/repo'}
        self.enterContext(redirect_stdout(io.StringIO()))
        self.api = self.enterContext(patch.object(release, 'api'))
        self.enterContext(patch.object(release.shutil, 'which', return_value='mock'))

    def verify(self):
        self.api.side_effect = [{'workflow_runs': [self.run]}, {'jobs': self.jobs}, self.pages, self.head]
        return release.verify_release(self.sha, attempts=1)

    def test_exact_workflow_and_commit(self):
        self.assertEqual(self.verify(), release.EXPECTED_URL)

    def test_wrong_workflow_branch_event_or_head(self):
        for key in ('path','head_branch','event','head_sha'):
            with self.subTest(key=key), patch.dict(self.run,{key: 'other'}):
                with self.assertRaisesRegex(SystemExit,'pending'):
                    self.verify()

    def test_failed_or_skipped_jobs_never_yield_a_url(self):
        for job in self.jobs:
            for status in ('skipped','cancelled','failure'):
                with self.subTest(job=job['name'],status=status), patch.dict(job,{'conclusion': status}):
                    with self.assertRaisesRegex(SystemExit,'Missing'):
                        self.verify()

    def test_wrong_site_or_newer_push(self):
        with patch.dict(self.pages,{'html_url': 'https://example.invalid/'}):
            with self.assertRaisesRegex(SystemExit,'Unexpected Pages'):
                self.verify()
        with patch.dict(self.head['object'],{'sha': 'b'*40}):
            with self.assertRaisesRegex(SystemExit,'changed'):
                self.verify()

    def test_refuse_existing_site_or_other_target_before_push(self):
        with patch.object(release, 'run') as command:
            for change in ({'has_pages':True},{'full_name':'another/repo'},{'visibility':'private'}):
                self.api.return_value = {**self.repo, **change}
                with self.assertRaisesRegex(SystemExit,'Unexpected GitHub target'):
                    release.publish(Path('.'), 'seed')
            command.assert_not_called()

    def test_creation_denied_no_push_or_retry(self):
        self.api.side_effect = PermissionError('403')
        with patch.object(release, 'run') as command, self.assertRaises(PermissionError):
            release.publish(Path('.'), 'seed')
        self.api.assert_called_once()
        command.assert_not_called()

    def test_only_new_site_and_workflow_release_branch(self):
        self.api.side_effect = [self.repo, {}, self.pages]
        with patch.object(release,'run',return_value=self.sha) as command, \
             patch.object(release,'verify_release') as verify:
            release.publish(Path('.'),'seed')
        verify.assert_called_once_with(self.sha)
        self.assertEqual([call.args[0] for call in self.api.call_args_list], [
            'orgs/eidolon-game/repos', 'repos/eidolon-game/eidolon-web/pages',
            'repos/eidolon-game/eidolon-web/pages'])
        self.assertEqual(self.api.call_args_list[1].args[1:], ('-X','POST','-f','build_type=workflow'))
        self.assertEqual([c.args[-1] for c in command.call_args_list if 'push' in c.args],
                         ['seed:refs/heads/release/web','HEAD:refs/heads/release/web'])

    def test_altered_archive_before_git(self):
        files = {path:b'checked' for path in release.PATHS}
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d)/'test.pyz'
            with ZipFile(archive,'w') as bundle:
                for name in files:
                    bundle.writestr(name,b'altered')
                bundle.writestr('SHA256SUMS', release.manifest(files))
                bundle.writestr('__main__.py',b'')
            with patch.object(release,'ARCHIVE',str(archive)), self.assertRaisesRegex(SystemExit,'digest mismatch'):
                release.sources()
            with ZipFile(archive,'a') as bundle:
                bundle.writestr('other',b'')
            with patch.object(release,'ARCHIVE',str(archive)), self.assertRaisesRegex(SystemExit,'inventory'):
                release.sources()
        self.api.assert_not_called()

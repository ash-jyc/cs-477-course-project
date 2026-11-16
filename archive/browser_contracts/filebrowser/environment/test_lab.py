"""Regression checks for containment configuration and explicit build inputs."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from .viewer import Viewer
from .lab import BINARY_SHA256, LABEL, VALUE, build_context, run_arguments, validate_container


def valid_record():
    return {'Config': {'Labels': {LABEL: VALUE}, 'User': '10001:10001'},
            'Mounts': [], 'HostConfig': {
                'NetworkMode': 'none', 'ReadonlyRootfs': True, 'Privileged': False,
                'CapDrop': ['ALL'], 'CapAdd': None,
                'SecurityOpt': ['no-new-privileges=true'], 'Binds': None,
                'Tmpfs': {'/work': 'rw,noexec,nosuid,nodev,size=128m,uid=10001,gid=10001,mode=0700',
                          '/tmp': 'rw,noexec,nosuid,nodev,size=32m,uid=10001,gid=10001,mode=0700'},
                'PortBindings': {}, 'Devices': [], 'DeviceRequests': None,
                'Memory': 512 * 1024 * 1024, 'MemorySwap': 512 * 1024 * 1024,
                'NanoCpus': 1000000000, 'PidsLimit': 128, 'PidMode': ''}}


class IsolationTests(unittest.TestCase):
    def test_viewer_rejects_nonloopback_bind(self):
        with self.assertRaises(ValueError):
            Viewer(('0.0.0.0', 18762), 'desktop-linux', 'fixture')

    def test_expected_profile_is_accepted(self):
        self.assertTrue(all(validate_container(valid_record()).values()))

    def test_isolation_regressions_are_rejected(self):
        mutations = [('NetworkMode', 'host'), ('ReadonlyRootfs', False),
                     ('Privileged', True), ('CapDrop', []), ('CapAdd', ['SYS_ADMIN']),
                     ('SecurityOpt', []), ('Binds', ['/Users:/host']),
                     ('PortBindings', {'18761/tcp': [{'HostIp': '0.0.0.0'}]}),
                     ('Devices', [{'PathOnHost': '/dev/disk0'}]),
                     ('Memory', 0), ('MemorySwap', -1), ('NanoCpus', 0),
                     ('PidsLimit', -1), ('PidMode', 'host'), ('Tmpfs', {})]
        for field, value in mutations:
            with self.subTest(field=field):
                record = valid_record()
                record['HostConfig'][field] = value
                with self.assertRaises(RuntimeError):
                    validate_container(record)

    def test_root_user_and_persistent_mount_rejected(self):
        record = valid_record()
        record['Config']['User'] = '0'
        with self.assertRaises(RuntimeError):
            validate_container(record)
        record = valid_record()
        record['Mounts'] = [{'Type': 'volume'}]
        with self.assertRaises(RuntimeError):
            validate_container(record)

    def test_unowned_container_rejected(self):
        record = valid_record()
        record['Config']['Labels'] = {}
        with self.assertRaises(RuntimeError):
            validate_container(record)

    def test_run_has_no_host_exposure(self):
        arguments = run_arguments('cs477-filesystem-lab-test', 'sha256:test')
        self.assertEqual(arguments[arguments.index('--network') + 1], 'none')
        self.assertFalse(set(arguments) & {'-v', '--volume', '--mount', '--privileged', '-p', '--publish'})
        self.assertEqual(arguments[-1], 'sha256:test')

    def test_bad_binary_rejected_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'filebrowser'
            binary.write_bytes(b'untrusted')
            with self.assertRaises(ValueError):
                build_context(binary)

    def test_build_context_contains_only_explicit_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'filebrowser'
            binary.write_bytes(b'synthetic-test-binary')
            with patch('browser_contracts.filebrowser.environment.lab.hashlib.sha256') as digest:
                digest.return_value.hexdigest.return_value = BINARY_SHA256
                payload = build_context(binary)
            with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
                self.assertEqual(set(archive.getnames()),
                                 {'Dockerfile', 'filebrowser', 'initialize.py', 'smoke.py', 'tunnel.py'})
                self.assertTrue(all(item.isfile() and not item.name.startswith('/') for item in archive))


if __name__ == '__main__':
    unittest.main()

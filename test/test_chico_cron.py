import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from gdo.dyndns.scripts import chico_cron


class ChicoCronTest(TestCase):
    def test_selects_only_public_ip_from_current_authorized_reporter(self):
        with patch.object(chico_cron.subprocess, 'run') as command:
            command.return_value.stdout = ''
            self.assertIsNone(chico_cron.latest_target('test'))
            sql = command.call_args.args[0][-1]
            self.assertIn("ddc_key = 'chico'", sql)
            self.assertIn('ddc_report_user = ddc_user', sql)
            self.assertIn('SELECT ddc_subdomain, ddc_last_ip', sql)
            for label, ip in (('chico', '10.0.0.1'), ('chico', '224.1.1.1'), ('chico', '2001:4860::1'),
                              ('chico', '8.8.8.8\n9.9.9.9'), ('outside.org', '8.8.8.8'),
                              ('*.chico', '8.8.8.8'), ('mogwai', '8.8.8.8'), ('-chico', '8.8.8.8')):
                command.return_value.stdout = f'{label}\t{ip}\n'
                with self.assertRaises(ValueError):
                    chico_cron.latest_target('test')
            command.return_value.stdout = 'chico-lab\t8.8.8.8\n'
            self.assertEqual(('chico-lab', '8.8.8.8'), chico_cron.latest_target('test'))

    def test_retries_failed_update_and_skips_unchanged_ip(self):
        with (TemporaryDirectory() as directory,
              patch.object(chico_cron, 'latest_target', return_value=None) as latest,
              patch.object(chico_cron.subprocess, 'run') as command):
            state = Path(directory)
            chico_cron.converge('test', state)
            command.assert_not_called()
            latest.return_value = ('chico', '8.8.8.8')
            command.side_effect = subprocess.CalledProcessError(1, 'updater')
            with self.assertRaises(subprocess.CalledProcessError):
                chico_cron.converge('test', state)
            self.assertFalse((state / 'chico.applied').exists())
            command.reset_mock(side_effect=True)
            chico_cron.converge('test', state)
            chico_cron.converge('test', state)
            command.assert_called_once_with([chico_cron.UPDATER, '--subdomain', 'chico', '8.8.8.8'],
                                            env={'PATH': '/usr/bin:/bin'}, check=True, timeout=45)
            latest.return_value = ('chico-lab', '8.8.8.8')
            chico_cron.converge('test', state)
            command.assert_called_with([chico_cron.UPDATER, '--subdomain', 'chico-lab', '8.8.8.8'],
                                       env={'PATH': '/usr/bin:/bin'}, check=True, timeout=45)
            self.assertEqual('chico-lab\t8.8.8.8\n', (state / 'chico.applied').read_text())

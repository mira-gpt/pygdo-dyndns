from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Message import Message
from gdo.base.Render import Mode
from gdo.dyndns.method.update import update


class DynDnsUpdateTest(IsolatedAsyncioTestCase):
    def setUp(self):
        Application.mode(Mode.render_telegram)

    @staticmethod
    def verified_message():
        return (Message('', Mode.render_telegram)
                .platform_identity(1234)
                .env_reply_to(Mock(get_id=lambda: '79')))

    async def test_only_the_verified_original_telegram_sender_can_notify(self):
        method = update()
        method.param_val = lambda name: {'key': 'Example', 'ip': '8.8.8.8'}[name]
        method._env_server = Mock(get_connector_name=lambda: 'telegram')
        method._env_channel = None
        method._message = self.verified_message()
        method._env_user = Mock(get_id=lambda: '27')
        method.err = Mock(return_value='rejected')
        method.reply = Mock(return_value='accepted')
        with (patch('gdo.dyndns.method.update.GDO_DynDnsClient.table') as table,
              patch('gdo.dyndns.method.update.module_enabled', return_value=True),
              patch('gdo.mira.util.send_to_mira') as send):
            client = table.return_value.get_by_id.return_value
            client.gdo_val.return_value = '27'
            self.assertEqual('rejected', await method.gdo_execute())
            send.assert_not_called()
            client.gdo_val.return_value = '79'
            method._message.platform_identity(1234, trusted=False)
            self.assertEqual('rejected', await method.gdo_execute())
            send.assert_not_called()
            client.save_val.assert_not_called()
            method._message.platform_identity(1234)
            send.side_effect = OSError('notification unavailable')
            self.assertEqual('rejected', await method.gdo_execute())
            client.save_val.assert_not_called()
            send.reset_mock(side_effect=True)
            self.assertEqual('accepted', await method.gdo_execute())
            table.return_value.get_by_id.assert_called_with('example')
            send.assert_called_once_with(
                'DynDNS notice: example reports IPv4 8.8.8.8. Notification only; do not update DNS.',
                interrupt=False)
            client.save_val.assert_called_once_with('ddc_last_ip', '8.8.8.8')

    async def test_chico_records_only_the_authorized_original_sender(self):
        method = update()
        method.param_val = lambda name: {'key': 'Chico', 'ip': '8.8.8.8'}[name]
        method._env_server = Mock(get_connector_name=lambda: 'telegram')
        method._env_channel = None
        method._message = self.verified_message()
        method._env_user = Mock(get_id=lambda: '27')
        method.err = Mock(return_value='rejected')
        method.reply = Mock(return_value='accepted')
        with (patch('gdo.dyndns.method.update.GDO_DynDnsClient.table') as table,
              patch('gdo.dyndns.method.update.module_enabled') as enabled):
            client = table.return_value.get_by_id.return_value
            client.gdo_val.return_value = '27'
            self.assertTrue(method.gdo_in_channels())
            for channel in (None, object()):
                with self.subTest(group=channel is not None):
                    method._env_channel = channel
                    client.gdo_val.return_value = '27'
                    self.assertEqual('rejected', await method.gdo_execute())
                    client.gdo_val.return_value = '79'
                    method._message.platform_identity(1234, trusted=False)
                    self.assertEqual('rejected', await method.gdo_execute())
                    client.save_vals.assert_not_called()
                    method._message.platform_identity(1234)
                    self.assertEqual('accepted', await method.gdo_execute())
                    client.save_vals.assert_called_once_with({'ddc_last_ip': '8.8.8.8', 'ddc_report_user': '79'})
                    method.reply.assert_called_once_with('msg_dyndns_saved', ('chico',))
                    client.save_vals.reset_mock()
                    method.reply.reset_mock()
            enabled.assert_not_called()

    async def test_non_public_or_non_ipv4_addresses_are_rejected(self):
        method = update()
        method._env_server = Mock(get_connector_name=lambda: 'telegram')
        method._env_channel = None
        method._message = self.verified_message()
        method.err = Mock()
        with patch('gdo.dyndns.method.update.GDO_DynDnsClient.table') as table:
            table.return_value.get_by_id.return_value.gdo_val.return_value = '79'
            for address in ('127.0.0.1', '10.0.0.1', '224.1.2.3', '2001:db8::1', '999.0.0.1'):
                method.param_val = lambda name: 'chico' if name == 'key' else address
                await method.gdo_execute()
                method.err.assert_called_with('err_dyndns_ipv4')

import asyncio
from ipaddress import IPv4Address
from subprocess import CalledProcessError

from gdo.base.Method import Method
from gdo.base.Util import module_enabled
from gdo.core.GDT_String import GDT_String
from gdo.dyndns.GDO_DynDnsClient import GDO_DynDnsClient
from gdo.net.GDT_IP import GDT_IP


class update(Method):
    def gdo_connectors(self):
        return 'telegram'

    def gdo_in_channels(self):
        return False

    def gdo_needs_authentication(self):
        return True

    def gdo_parameters(self):
        return [
            GDT_String('key').ascii().maxlen(32).pattern(r'^[A-Za-z0-9_-]+$').not_null().positional(),
            GDT_IP('ip').not_null().positional(),
        ]

    async def gdo_execute(self):
        # Check on every invocation, independently of the method permission cache.
        message = getattr(self, '_message', None)
        sender = getattr(self, '_env_reply_to', None)
        if (self._env_channel is not None or self._env_server.get_connector_name() != 'telegram'
                or getattr(message, '_platform_authenticated', None) is not True
                or sender is None):
            return self.err('err_dyndns_client')
        key = self.param_val('key').lower()
        client = GDO_DynDnsClient.table().get_by_id(key)
        if not client or client.gdo_val('ddc_user') != sender.get_id():
            return self.err('err_dyndns_client')
        try:
            ip = IPv4Address(self.param_val('ip'))
        except ValueError:
            return self.err('err_dyndns_ipv4')
        if not ip.is_global or ip.is_multicast:
            return self.err('err_dyndns_ipv4')
        if key == 'chico':
            # Only freshly authenticated reports can reach the DNS worker. A Mira
            # outage must not prevent the cron job from seeing a valid report.
            client.save_vals({'ddc_last_ip': str(ip), 'ddc_report_user': sender.get_id()})
            return self.reply('msg_dyndns_saved', (key,))
        if not module_enabled('mira'):
            return self.err('err_dyndns_delivery')
        from gdo.mira.util import send_to_mira
        try:
            await asyncio.to_thread(send_to_mira,
                                    f'DynDNS notice: {key} reports IPv4 {ip}. Notification only; do not update DNS.',
                                    interrupt=False)
        except (OSError, CalledProcessError):
            return self.err('err_dyndns_delivery')
        client.save_val('ddc_last_ip', str(ip))
        return self.reply('msg_dyndns_submitted', (key,))

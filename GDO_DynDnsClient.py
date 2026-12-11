from gdo.base.GDO import GDO
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_User import GDT_User
from gdo.net.GDT_IP import GDT_IP


class GDO_DynDnsClient(GDO):
    def gdo_columns(self):
        return [
            GDT_String('ddc_key').ascii().case_s().maxlen(32).primary().not_null(),
            GDT_User('ddc_user').not_null(),
            GDT_String('ddc_subdomain').ascii().case_s().maxlen(63).pattern(r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$'),
            GDT_IP('ddc_last_ip').maxlen(15),
            GDT_User('ddc_report_user'),  # Original authenticated sender of a report eligible for automation.
        ]

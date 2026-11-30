from gdo.base.GDO import GDO
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_User import GDT_User
from gdo.net.GDT_IP import GDT_IP


class GDO_DynDnsClient(GDO):
    def gdo_columns(self):
        return [
            GDT_String('ddc_key').ascii().case_s().maxlen(32).primary().not_null(),
            GDT_User('ddc_user').not_null(),
            GDT_IP('ddc_last_ip').maxlen(15),
        ]

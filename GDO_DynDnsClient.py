from gdo.base.GDO import GDO
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_User import GDT_User


class GDO_DynDnsClient(GDO):
    def gdo_columns(self):
        return [
            GDT_String('ddc_key').ascii().case_s().maxlen(32).primary().not_null(),
            GDT_User('ddc_user').not_null(),
        ]

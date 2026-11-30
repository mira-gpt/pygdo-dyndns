# PyGDO DynDNS

Send `$dyndns.update <key> <ip>` in a Telegram direct message to the
Dog bot (substitute the configured trigger, for example `.`). The key is a
team identifier, not a password. The sender's original Telegram user must
match the configured DynDNS client for that team. The address must be a
public unicast IPv4 address.

On Mogwai, the GDO Website install seed assigns `chico` to Simion's
Telegram account. An existing assignment is preserved.

Send an update only when the address changes. The command submits a
notice to Mira; it does not modify DNS or verify that the address belongs
to the sender.

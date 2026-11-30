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

## Existing Mogwai Namecheap updater

Mogwai's **root crontab** runs the updater every 30 minutes (at :00 and
:30). No matching job was found in the `mira` or `gizmore` user crontabs.
The command portion of the root entry is:

```cron
*/30 * * * * /home/gizmore/www/pygdo/gdo/mira/scripts/dyndns.sh
```

The script lives in `pygdo-mira` at `gdo/mira/scripts/dyndns.sh`, not in
this module. With no arguments it updates the A records for
`mogwai.mira-gpt.org` and `*.mogwai.mira-gpt.org`. It omits the IP
parameter, so Namecheap uses the source IPv4 of the request.

A separate, manual invocation with `--chico <public-IPv4>` updates
`chico.mira-gpt.org` and `*.chico.mira-gpt.org` with the supplied IPv4.
The scheduled invocation does not update Chico, and the Telegram notice
does not call the script.

The updater requires root and reads its Namecheap credential from
`/etc/mira/dyndns.env` by default (override: `MIRA_DYNDNS_CONFIG`).
Keep that file root-owned and mode `0600`. The cron job currently runs
the script from a non-root-owned checkout; for a hardened setup, install
a reviewed copy at a root-owned path that other users cannot modify and
point root's cron entry there.

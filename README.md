# PyGDO DynDNS

Send `$dyndns.update <key> <ip>` in a Telegram direct message to the
Dog bot (substitute the configured trigger, for example `.`). The key is a
team identifier, not a password. The sender's original Telegram user must
match the configured DynDNS client for that team. The address must be a
public unicast IPv4 address.

On Mogwai, the GDO Website install seed assigns `chico` to Simion's
Telegram account. An existing assignment is preserved.

Each team has one configured Telegram sender and one nullable
`ddc_last_ip` in `gdo_dyndnsclient`. The command stores the last reported
IPv4 after submitting a notice to Mira. It does not change DNS, confirm
Mira processed the notice, or verify that the IP belongs to the sender.
The Chico-side timer should submit only when the public address changes.

For an existing installation, migrate the module with
`./gdo_adm.sh migrate dyndns` before using the updated command. The new
column starts empty and the existing sender assignment is preserved.

## Existing Mogwai Namecheap updater

Mogwai's **root crontab** runs the updater every 30 minutes (at :00 and
:30). No matching job was found in the `mira` or `gizmore` user crontabs.
The existing root entry is:

```cron
*/30 * * * * /home/gizmore/www/pygdo/gdo/mira/scripts/dyndns.sh >>/var/log/mira-dyndns.log 2>&1
```

The script lives in `pygdo-mira` at `gdo/mira/scripts/dyndns.sh`, not in
this module. With no arguments it updates the A records for
`mogwai.mira-gpt.org` and `*.mogwai.mira-gpt.org`. It omits the IP
parameter, so Namecheap uses the source IPv4 of the request.

A separate, manual invocation with `--chico <public-IPv4>` updates
`chico.mira-gpt.org` and `*.chico.mira-gpt.org` with the supplied IPv4.
The scheduled invocation does not update Chico, and the Telegram notice
does not call the script.

This alpha is limited to Namecheap and the `mira-gpt.org` zone. The
script uses [Namecheap's HTTPS Dynamic DNS endpoint](https://www.namecheap.com/support/knowledgebase/article.aspx/29/11/how-to-dynamically-update-the-hosts-ip-with-an-https-request/)
with the zone's Dynamic DNS password, not the account password.
Enable Dynamic DNS in Advanced DNS and set up the intended IPv4 records
as [A+ Dynamic DNS records](https://www.namecheap.com/support/knowledgebase/article.aspx/43/11/how-do-i-set-up-a-host-for-dynamic-dns/).

The updater requires root and reads its Namecheap credential from
`/etc/mira/dyndns.env` by default (override: `MIRA_DYNDNS_CONFIG`).
Keep that file root-owned and mode `0600`. The cron job currently runs
the script from a non-root-owned checkout; for a hardened setup, install
a reviewed copy at a root-owned path that other users cannot modify and
point root's cron entry there.

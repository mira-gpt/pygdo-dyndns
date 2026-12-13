# PyGDO DynDNS

Send `$dyndns.update <key> <ip>` in a Telegram DM to Dog or in a Telegram
group where Dog receives commands (substitute the configured trigger, for
example `.`). The key is a team identifier, not a password. Dog checks
the verified sender of each message against the configured DynDNS client
for that team. Group membership and linked accounts do not grant access.
The address must be a public unicast IPv4 address. Use a DM if you don't
want to post the address to the group.

On Mogwai, the GDO Website install seed assigns `chico` to Simion's
Telegram account and sets `ddc_subdomain` to `chico`. The client key and
the target label are separate fields. Reinstalling fills in a missing
target without replacing a configured target or sender.

Each team has one configured Telegram sender and one nullable
`ddc_last_ip` in `gdo_dyndnsclient`. For Chico, a fresh authorized report
records both the address and the original Telegram sender, even when Mira
is offline. Dog does not make the DNS request. Other teams remain
notification-only. The reporter is trusted to supply its public IP; the
bot does not independently verify address ownership.

For an existing installation, migrate the module with
`./gdo_adm.sh migrate dyndns` before rerunning the Mogwai website install
seed (`./gdo_adm.sh install --reinstall gdo_website`) and restarting Dog. The
new sender-proof column starts empty: even if an old address is stored,
send a fresh report after the restart to initialize automatic updates.

## Automatic Chico worker (Mogwai)

The separate root cron job checks every minute. It only reads the
fixed `chico` row, and only when its saved reporter still matches the
configured Telegram sender and a target label is configured. The worker
updates `<label>.mira-gpt.org` and `*.<label>.mira-gpt.org`; the report
cannot override the target. Dots, wildcards, and the reserved `mogwai`
label are not valid targets. After both records update successfully, it
remembers the last applied label and IP in `/var/lib/mira-dyndns` and skips
repeats.
Provider errors leave the report pending for the next run. The job does
not require Mira, and does not update Mogwai's own records.

After migration and a Dog restart, install reviewed, root-owned copies
from the PyGDO root:

```sh
sudo install -o root -g root -m 0755 gdo/mira/scripts/dyndns.sh /usr/local/sbin/mira-dyndns-update
sudo install -o root -g root -m 0755 gdo/dyndns/scripts/chico_cron.py /usr/local/sbin/mira-dyndns-chico
```

Check the local PyGDO database name in
[`mira-dyndns-chico.cron.example`](scripts/mira-dyndns-chico.cron.example)
and install it as `/etc/cron.d/mira-dyndns-chico` (root-owned, mode
`0644`). The worker uses local MariaDB socket authentication as root;
it never runs mutable PyGDO checkout code as root. The current Namecheap
configuration remains at `/etc/mira/dyndns.env`.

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
The Mogwai scheduled invocation does not update Chico. The separate
Chico worker uses `--subdomain <label> <public-IPv4>` with the stored label.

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

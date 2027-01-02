# Security policy

Kids Galaxy Projector is built for a trusted local network in a home,
classroom, or daycare. Keep the room computer, the tablets, and the projector
on that private network. The app should not be exposed to the internet.

## Supported versions

Security fixes land on `main` and in the newest tagged release.

| Version | Supported |
| --- | --- |
| 1.7.x (current release) | Yes |
| `main` after 1.7.0 | Yes, until the next tag |
| 1.6.x and older | No. Update to the current release |

A room should run a tagged version after the checks in
[docs/release-readiness.md](docs/release-readiness.md). Download the current
Windows installer from
[the latest release](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest).

## Report a vulnerability in private

Please report a security problem in private. Leave it out of public issues,
pull requests, and discussions.

Use GitHub private vulnerability reporting:

1. Open the [Security tab](https://github.com/Leon-Barriault/kids-galaxy-projector/security)
   of this repository.
2. Choose **Report a vulnerability**.
3. Describe the problem, the version, and how to reproduce it.

If **Report a vulnerability** is missing, open a public issue that only asks
for a private contact. Leave the vulnerability details out of that issue.

Include, when you can:

- the affected version or commit
- whether the room used the Windows installer, Docker, or a development bench
- the steps to reproduce
- the impact you observed
- logs or screenshots with children's names, drawings, certificates, PINs, and
  linking codes removed

## What to expect

Léon reviews private reports. You should hear whether the report is accepted
and what the next step is. Please keep the details private until a fix is
released.

## Local network only

Field deployments use mutual TLS on the tablet door (port 8443). FastAPI stays
on loopback. The manager page answers only on the room computer.

A development bench may set `INSECURE_DEV=1` and publish port 8000. That path
is for a trusted machine on a private network. It is not a field setup, and it
should stay off the public internet.

If a tablet, a certificate, or a room PIN may have leaked, treat that as a
security report and send it through the private channel above.

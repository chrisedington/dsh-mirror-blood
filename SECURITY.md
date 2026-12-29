# Security

Please report a problem in private, through [GitHub's form](https://github.com/chrisedington/dsh-mirror-blood/security/advisories/new). Say which version you use and how to see the problem. Fixes go into the newest release.

**DSH's address is a secret.** The `?token=…` in it gives full use of your DSH, including sending prompts to an agent that can run commands. Leave it out of issues, logs and pictures. A DSH that restarts makes a new token, and the old one stops working.

What the mirror does about it:

- It never shows, logs or saves the token, and takes it out of any DSH output that it shows.
- It takes the address from `DSH_MIRROR_URL` too, because other users of a computer can see a program's arguments.
- It takes control characters out of everything that comes from a session.
- It starts DSH from your home folder, where a project's `.npmrc` and `node_modules` have no say.
- It stops the DSH it started, even when it is killed itself.

What it can't do: Blood's TLS hasn't been audited, so don't rely on `https://` to protect the token on a network that you don't trust.

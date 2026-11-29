# Security policy

## Supported versions

Only the latest catalog release (the newest `YYYY.MM.DD` tag, and `main`) is supported. Clients pin a commit, so a fix ships as a new release that clients then pin.

## What counts as a security problem here

- a pinned file in this repo, or an upstream URL, that serves bytes other than its pinned SHA-256 (a swapped or tampered file);
- a path in `index.json` that escapes the repository (`..`, absolute paths) or otherwise tricks a client;
- a player page, `serve.py` or Dockerfile in a console or template image that exposes more than the player (for example a listener that serves arbitrary files, or script injection);
- an entry that ships malware, or a ROM that exploits an emulator;
- a weakness in `tools/validate.py` that lets any of the above pass CI.

Licence problems (a game that should not be listed) are not security issues: open a normal issue and a maintainer will hold the entry.

## Reporting a vulnerability

Please report privately. Do not open a public issue, discussion or pull request for a security problem.

Use GitHub's private vulnerability reporting: open this repository's **Security** tab and choose **Report a vulnerability**. Include the release or commit, the entry id, what an attacker gains, and a proof of concept if you have one. Use homebrew or synthetic files only, never commercial ROMs or firmware.

You should get an acknowledgement within 7 days. Once a fix is released, the advisory is published with credit to you, unless you ask to stay anonymous.

## Out of scope

Vulnerabilities in the Kitty app, CLI or SDK (report them to [the app repo](https://github.com/EnzoVezzaro/game-composer/security)), in upstream emulators or cores, or in third-party games. Report those to their own projects.

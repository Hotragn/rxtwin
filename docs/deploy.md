# Running and deploying RxTwin

RxTwin runs four ways. All four read the same store, `store/rxtwin.rl`, through the same query templates, `rxtwin/templates.json`, so an answer has the same `rows_sha256` wherever it comes from.

| Way | Command | What you get | Needs |
|---|---|---|---|
| Static, no server | `make web` | The site at http://localhost:8000. Every check runs in your browser tab on Relate's WebAssembly engine. | Python 3 |
| Local server | `make serve` | The site plus the HTTP API (`/api/...`, docs at `/api/docs`). | `make relate`, `make setup` |
| Docker | `make docker` | The same as `make serve`, in one container. | Docker |
| Docker Compose | `docker compose up` | The same, with a read-only container filesystem. | Docker Compose |

## Install Relate 1.6.0: `make relate`
`make relate` runs `scripts/install-relate.sh`. It follows the pinned install steps in Relate's own docs ("Install a pinned relate"). It downloads the 1.6.0 binary for your system, `SHA256SUMS` and `SHA256SUMS.sig`, then makes three checks:
1. The signature on `SHA256SUMS` matches the Relate release key (fingerprint `SHA256:BfnIA0YD0h+ldihdq8V1k/xFY91lm8mRCuVS21+3kzA`).
2. The first line of `SHA256SUMS` names v1.6.0.
3. The binary's SHA-256 matches its line in `SHA256SUMS`.

If any check fails, it installs nothing. If they all pass, it installs `relate` to `~/.local/bin`. If `relate --version` already prints `Relate v1.6.0`, it does nothing. The Dockerfile and the CI workflow use the same script.

## The container
`Dockerfile` has three stages:
1. **relate:** installs Relate 1.6.0 with `scripts/install-relate.sh`.
2. **deps:** installs the pinned Python packages from `requirements.txt` and `requirements-api.txt` (fastapi and uvicorn, kept apart because `requirements.txt` is part of the frozen eval manifest) into a virtual environment.
3. **runtime:** `python:3.13-slim` with only the Relate binary, the virtual environment, `rxtwin/`, `store/rxtwin.rl` and `web/`. No compilers and no curl. The server runs as an unprivileged user (uid 10001).

The store belongs to root and the server user cannot write to it. That is deliberate: the API opens the store read-only, and a what-if runs on a temporary copy, so the store's contents never change. A healthcheck asks `/api/health` every 30 seconds.

`compose.yaml` adds a read-only container filesystem (only `/tmp` is writable), drops all Linux capabilities, and publishes the port on 127.0.0.1 only.

## Check a running server: `make smoke`
`scripts/smoke.sh [url]` checks a server started by `make serve`, `make docker` or `docker compose up`:
- `/api/health` and `/api/tools` answer.
- The Fenwal check (`0942-0641` against `helene-2024` on 2024-09-26) returns `SAME_PLANT`.
- A `CREATE` sent to `/api/cypher` is refused: the reply has `"refused":true` and Relate's query type `w`, and nothing is written.
- `/api/docs`, the story page, the workspace and the graph export are served.

## Continuous integration
`.github/workflows/ci.yml` runs on every push and pull request:
1. `make relate`, then `make setup`, then `npm ci` in `tests/wasm` and `tests/e2e`.
2. `make test`, then `make numbers`.

These are the same commands a judge runs. The headless browser tests skip when the runner has no Chrome, and the workflow prints whether it found one.

## Publishing the static site
`.github/workflows/deploy-pages.yml` publishes `web/` to GitHub Pages. It runs only when someone starts it by hand and types `publish`. **It has not been run, and it must not run until Hotragn approves publishing.**
- Before it uploads anything, it checks that the committed `web/data/graph.json` matches the store.
- A static deploy has no API. The page answers with the in-tab engine, which is the key-free path.
- Not checked: whether GitHub Pages is available for this repository's plan while the repository is private.

### Dry run: `make pages-dry-run`
`scripts/pages-dry-run.sh` builds the same artifact on your machine and uploads nothing:
1. It clones HEAD fresh, as the workflow's checkout does, and runs the workflow's export check.
2. It packs `web/` with the exact `tar` command of `actions/upload-pages-artifact@v5`, which leaves out hidden files.
3. It unpacks the result under `/rxtwin/`, the path a project site gets on github.io, and serves it on a free port.
4. It runs qa's `tests/e2e/minute.mjs` there and checks the judge's minute: the Fenwal verdict, the three presets, the explorer's date slider, the Cypher console and every page with no failed request.
5. It runs qa's `tests/e2e/test_judge_minute.py` on the same artifact served at `/`.

It needs Chrome and `npm ci --prefix tests/e2e`.

## What has been proven, and where
This box has no Docker, so the image has not been built here. Each step it runs has been run on this box without Docker:
- `make relate`, in a fresh HOME with a clean PATH: all three checks pass and it installs v1.6.0. A second run skips. A copy pinned to a wrong key prints "Could not verify signature." and installs nothing. (Output in `team/out/kg.md`.)
- The store answers from a file and a folder the server user cannot write: the CLI and the Python tools both returned the Fenwal `SAME_PLANT` verdict.
- The CI steps, run in order in a fresh clone (results in `team/out/kg.md`).

`scripts/image-rehearsal.sh` runs the image's steps without Docker:
1. It stages only the files the image copies.
2. It installs Relate with the same script and a fresh virtual environment from both requirements files.
3. It makes the store unwritable and starts `python -m rxtwin.api` as the image does.
4. It runs the image's healthcheck command, then `scripts/smoke.sh`.
5. It checks that the store's bytes did not change.

It picks a free port and refuses one that is already in use.

What needs a machine with Docker: `docker build`, then `docker run` with the healthcheck, then `make smoke` against it.

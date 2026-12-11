# Third-party notices

RxTwin ships or vendors the third-party work below. Each entry gives its licence and where the licence text is. This file lists third-party work only. The data sources (openFDA, DailyMed, the FDA establishment registration file, RxClass) and their terms are in `data/SOURCES.md`.

## In the website (`web/`, which is also the static site artifact)

| Component | Version | Licence | Licence text | Notes |
|---|---|---|---|---|
| `@relate/relate-wasm`, the Relate graph engine built for WebAssembly | 1.6.0 | Apache-2.0 | `web/wasm/vendor/relate-wasm/LICENSE` | Copyright 2026 Neo4j, Inc. The npm package ships no licence file (its `package.json` says `"license": "Apache-2.0"`), so the LICENSE here is the one Relate ships in the `relate-db` 1.6.0 wheel (`relate_db-1.6.0.dist-info/licenses/LICENSE`, sha256 `64bba3e697b86317...`). The other files are byte-identical to the npm package (`cmp` against `tests/wasm/node_modules/@relate/relate-wasm`). |
| Lenis, smooth scrolling on the story pages | 1.3.30 | MIT | `web/vendor/lenis/LICENSE` | Copyright (c) 2024 darkroom.engineering. Where it came from and its checksums: `web/vendor/lenis/SOURCE.md`. |
| Public Sans (`web/fonts/public-sans.woff2`, `public-sans-italic.woff2`) | font revision 2.001 | SIL Open Font License 1.1 | `web/fonts/LICENSE-public-sans.txt` | Copyright 2015 The Public Sans Project Authors. |
| IBM Plex Mono (`web/fonts/plex-mono-400.woff2`, `plex-mono-600.woff2`) | font revision 2.003 | SIL Open Font License 1.1 | `web/fonts/LICENSE-ibm-plex-mono.txt` | Copyright 2017 IBM Corp. |

The font revisions are read from each file's `head` table (`fc-scan --format '%{fontversion}'`, 131138 and 131268 in 16.16 fixed point).

## In the Docker image

The image holds everything in `web/` above, plus:

| Component | Version | Licence | Licence text |
|---|---|---|---|
| Relate CLI (`/opt/relate/bin/relate`), installed by `scripts/install-relate.sh` from the signed GitHub release | 1.6.0 | Apache 2.0 (`relate --version` prints `License: Apache 2.0 (binary)`) | The Apache-2.0 text, as Relate ships it in the `relate-db` 1.6.0 wheel, is in `web/wasm/vendor/relate-wasm/LICENSE`. Relate's changelog says each release also attaches `THIRDPARTY-NOTICES.md` for the third-party crates and libraries built into its binaries. |
| Python 3.13 on Debian (`python:3.13-slim` base image) | 3.13 | PSF License for Python; each Debian package under its own licence | Debian keeps each package's terms in `/usr/share/doc/<package>/copyright`. Not checked inside the image: Docker is not on the machine this file was written on. |
| Python packages below | | | each package's `*.dist-info/licenses/` folder in `/opt/venv/lib/python3.13/site-packages/` |

### Python packages pinned in `requirements.txt` and `requirements-api.txt`

These are also what `make setup` installs.

| Package | Version | Licence (package metadata) | Pinned in |
|---|---|---|---|
| annotated-doc | 0.0.7 | MIT | `requirements-api.txt` |
| anthropic | 2.19.0 | Apache-2.0 | `requirements.txt` |
| duckdb | 2.0.1 | MIT License | `requirements.txt` |
| fastapi | 0.167.0 | MIT | `requirements-api.txt` |
| litellm | 1.113.1 | MIT | `requirements.txt` |
| lxml | 6.2.1 | BSD-3-Clause | `requirements.txt` |
| mcp | 2.3.0 | MIT | `requirements.txt` |
| pandas | 3.1.2 | BSD-3-Clause | `requirements.txt` |
| pytest | 9.2.0 | MIT | `requirements.txt` |
| relate-db | 1.6.0 | Apache Software License | `requirements.txt` |
| requests | 2.34.2 | Apache-2.0 | `requirements.txt` |
| uvicorn | 0.56.0 | BSD-3-Clause | `requirements-api.txt` |

### Python packages they depend on

Installed by pip from the pins above, in a fresh Python 3.13 virtual environment on December 11, 2026.

| Package | Version | Licence (package metadata) |
|---|---|---|
| aiohappyeyeballs | 2.7.1 | PSF-2.0 |
| aiohttp | 3.14.5 | Apache-2.0 AND MIT |
| aiosignal | 1.4.0 | Apache 2.0 |
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| attrs | 26.1.0 | MIT |
| boto3 | 1.44.23 | Apache-2.0 |
| botocore | 1.44.23 | Apache-2.0 |
| certifi | 2026.11.20 | MPL-2.0 |
| cffi | 2.1.1 | MIT-0 |
| charset-normalizer | 3.5.3 | MIT |
| click | 8.5.1 | BSD-3-Clause |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| docstring_parser | 0.18.0 | MIT |
| fastuuid | 0.14.0 | BSD License |
| filelock | 4.5.0 | MIT |
| frozenlist | 1.8.0 | Apache-2.0 |
| fsspec | 2026.9.0 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| h2 | 4.4.1 | MIT |
| hf-xet | 1.8.2 | Apache-2.0 |
| hpack | 4.2.0 | MIT |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpcore2 | 2.18.1 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |
| httpx2 | 2.18.1 | BSD-3-Clause |
| huggingface_hub | 2.7.0 | Apache-2.0 |
| hyperframe | 6.1.0 | MIT License |
| idna | 3.22 | BSD-3-Clause |
| importlib_metadata | 8.9.0 | Apache-2.0 |
| iniconfig | 2.3.1 | MIT |
| jinja2 | 3.1.6 | BSD License |
| jiter | 0.19.0 | MIT |
| jmespath | 1.1.0 | MIT |
| jsonschema | 4.26.0 | MIT |
| jsonschema-specifications | 2025.9.1 | MIT |
| markupsafe | 3.0.4 | BSD-3-Clause |
| mcp-types | 2.3.0 | MIT |
| multidict | 7.2.1 | Apache-2.0 |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| openai | 3.66.0 | Apache-2.0 |
| opentelemetry-api | 1.46.1 | Apache-2.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | MIT |
| propcache | 0.5.4 | Apache-2.0 |
| pycparser | 3.12 | BSD-3-Clause |
| pydantic | 2.14.4 | MIT |
| pydantic-settings | 2.16.4 | MIT |
| pydantic_core | 2.50.5 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| pyjwt | 2.15.1 | MIT |
| python-dateutil | 2.9.0.post0 | Dual License |
| python-dotenv | 1.2.4 | BSD-3-Clause |
| python-multipart | 0.0.34 | Apache-2.0 |
| pyyaml | 6.0.4 | MIT |
| referencing | 0.37.0 | MIT |
| regex | 2026.12.10 | Apache-2.0 AND CNRI-Python |
| rpds-py | 2026.9.1 | MIT |
| s3transfer | 0.19.3 | Apache License 2.0 |
| six | 1.17.0 | MIT |
| sniffio | 1.3.1 | MIT OR Apache-2.0 |
| sse-starlette | 3.7.1 | BSD-3-Clause |
| starlette | 1.10.0 | BSD-3-Clause |
| tiktoken | 0.14.0 | MIT (the License field holds the full MIT text) |
| tokenizers | 0.23.3 | Apache Software License |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |
| truststore | 0.10.5 | MIT |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| urllib3 | 2.8.0 | MIT |
| yarl | 1.25.1 | Apache-2.0 |
| zipp | 4.1.2 | MIT |

Licences are copied from each package's metadata: the `License-Expression` field when the package has one, else its `License` field, else its licence classifiers. Where the two differ, the licence file in the package is the one that counts. tokenizers ships no licence file in its dist-info folder; the licence above is from its metadata.

## Used only to test, not shipped

| Package | Version | Licence | Where |
|---|---|---|---|
| puppeteer-core | 24.43.1 | Apache-2.0 | `tests/wasm`, `tests/e2e` (npm) |
| axe-core | 4.14.1 | MPL-2.0 | `tests/e2e` (npm) |

pytest (MIT) is pinned in `requirements.txt` and listed above. It is installed in the image but only the tests use it.

## How this list was made

```
python3 -m venv /tmp/v && /tmp/v/bin/pip install -r requirements.txt -r requirements-api.txt
/tmp/v/bin/python -c "import importlib.metadata as m; [print(d.metadata['Name'], d.version, d.metadata.get('License-Expression') or d.metadata.get('License')) for d in m.distributions()]"
cat web/wasm/vendor/relate-wasm/package.json web/vendor/lenis/SOURCE.md
relate --version
fc-scan --format '%{family[0]} %{fontversion}\n' web/fonts/*.woff2
```

## Used only to make the demo video, not shipped

The video toolchain (`scripts/video/`) runs on one machine and writes into the git-ignored `video/` folder. None of these tools is in the repository, the site or the image. Versions, licences and setup are in `scripts/video/README.md`:

| Tool | Version | Licence |
|---|---|---|
| Kokoro-82M voice model (ONNX export v1.0) | v1.0 | Apache-2.0 |
| kokoro-onnx | 0.4.9 | MIT |
| onnxruntime | 1.32.0 | MIT |
| espeakng-loader (bundles libespeak-ng 1.52.0) | 0.2.4 | MIT; espeak-ng is GPL-3.0-or-later |
| phonemizer-fork | 3.3.2 | GPL-3.0 |
| soundfile | 0.14.0 | BSD-3-Clause |
| FFmpeg (Debian 13) | 7.1.5 | LGPL-2.1-or-later, with GPL parts (libx264) |

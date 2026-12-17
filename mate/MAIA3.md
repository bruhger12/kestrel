# Maia-3 dependency and checkpoint

The full Kestrel mate-aware mode uses the external Maia-3 package and a Maia-3
checkpoint. Kestrel does not bundle either one.

## Pinned dependency

`mate/requirements.txt` installs `maia3` from the CSSLab repository at commit
`1e13597c42d4858b7cfd7cfdae01e297263364b2`, plus `torch==2.4.0`,
`numpy<2`, and `python-chess`.

Maia-3 source: <https://github.com/CSSLab/maia3>

## Default checkpoint

The default model is `maia3-5m`:

- Hugging Face repository: `UofTCSSLab/Maia3-5M`
- Checkpoint file: `maia3-5m.pt`

`mate/maia3_model.py` uses the standard Maia-3 resolver. By default this repo
sets `HF_HOME` to `.cache/hf` inside the repository, so the download stays with
the checkout. An explicit `HF_HOME` or `HF_HUB_CACHE` still overrides it.

Download the default checkpoint after installing the requirements:

```bash
.venv/Scripts/python.exe -m maia3.cache --model maia3-5m --cache-dir .cache/hf
```

On Linux or macOS use `.venv/bin/python`. The first `isready` in `mate/uci.py`
also downloads the checkpoint if it is missing.

Other built-in aliases include `maia3-23m` and `maia3-79m`; they are larger and
not required for the accepted configuration.

## License

The Maia-3 package is licensed under AGPL-3.0. The checkpoint is a separate
research asset from CSSLab. Neither is covered by Kestrel's MIT license. Check
the upstream repository and model card before redistributing them.

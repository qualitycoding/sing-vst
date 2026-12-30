---
id: L-20261230T195419Z-hf-cli-login-oauth-vs-token-jobs-write
title: "hf auth login without --token starts browser OAuth lacking job.write; pass --token and verify auth type"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:huggingface-hub, tech:huggingface-jobs, kind:process, kind:cli, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T19:54:19Z
---
## Trigger
Setting up HF Jobs CLI authentication on a user's machine (huggingface_hub 2.8.0) to run `hf jobs uv run ...` or manage Jobs via `/api/jobs/...`.
## What went wrong
Two stacked traps made a valid `job.write` token appear broken:
1. `hf auth login` run interactively (no `--token`) starts a **browser OAuth** flow by default (docstring: `Login from your browser, or using a token...`; code comment: `--token` bypasses any prompt). It saved an OAuth credential named `oauth-<username>`, for which `/api/whoami-v2` reported `auth.type == "oauth"`. Re-running plain `hf auth login` after minting a new fine-grained token overwrote the active credential with OAuth again, so the fine-grained token was never actually used.
2. That OAuth credential **partially worked**: it successfully uploaded the Job script into the user's private `jobs-artifacts` bucket, then failed at `https://huggingface.co/api/jobs/me` with `403 Forbidden: ... missing permissions: job.write` — pointing suspicion at token settings when the root cause was the wrong credential type. Separately: (a) `hf` script not on PATH after `pip install huggingface_hub[cli]` is a scripts-directory PATH issue (`python -m huggingface_hub.cli.hf` works directly — entry point `hf = huggingface_hub.cli.hf:main` and `cli/hf.py` has `if __name__ == "__main__": main()`); (b) on the fine-grained token form `job.write` is the API scope name, not the label (UI label under the `Jobs` section is "start and manage Jobs on your behalf"), and fine-grained prefill links ignore permission parameters unless `preset=custom` (`tokenType=fineGrained&preset=custom&ownUserPermissions=job.write`); (c) `HF_TOKEN` or `HUGGING_FACE_HUB_TOKEN` environment variables take priority over stored login in `huggingface_hub.utils.get_token()`.
## Correction
Login explicitly with the token string: `hf auth login --token <TOKEN>` (in bash avoid shell history via `read -s -p "Paste token: " TOK; echo; hf auth login --token "$TOK"; unset TOK`). Immediately verify without printing the token secret:
`python -c "from huggingface_hub import HfApi; info = HfApi().whoami(); print(info['auth'].get('type'), 'job.write' in str(info))"` — confirm auth type is NOT `oauth` and `job.write` is present (or classic token role `write`). Check `hf auth list` to confirm the active token (leading `*`, name not `oauth-...`); use `hf auth switch` when multiple tokens are stored. Confirm `os.environ.get("HF_TOKEN")` is unset/false if login still seems ignored. If fine-grained `job.write` is awkward in the UI, an official fallback is a classic `Write` token (`tokenType=write`), which HF's setup guide confirms can run Jobs — revoke it after use since it grants broad repo write scope.
## Prevention rule
Never diagnose a `job.write` 403 by editing token scopes alone before checking `whoami` `auth.type`. Always run `hf auth login --token ...` when intending to use an API token (not OAuth), verify the effective credential (`HfApi().whoami()['auth']`) and permissions before launching Jobs, and invoke the CLI via `python -m huggingface_hub.cli.hf` when `hf` is not on PATH. Pass `HF_TOKEN` into remote Jobs with `--secrets HF_TOKEN`, never inline on command lines.
## Detection check
`hf auth whoami --raw` shows `auth.type` other than `"oauth"` (for API tokens); `HfApi().whoami()` check reports `'job.write' in str(info)` True (or classic role `write`); lesson ID matches file name and `python3 tools/check_schema.py` exits 0.
## Evidence
Owner CLI output on 2026-12-30 (`hf auth list` active token name `oauth-DrBoots`, `whoami --raw` `"auth": { "type": "oauth", "expiresAt": ... }`, prior `403 Forbidden ... missing permissions: job.write` on `https://huggingface.co/api/jobs/me` after successful `jobs-artifacts` script upload); inspected `huggingface_hub==2.8.0` wheel `entry_points.txt`, `huggingface_hub/cli/auth.py` (`auth_login` `--token` bypass and `auth_switch`/`auth_list` commands) and `huggingface_hub/utils/_auth.py` (`HF_TOKEN` env precedence); HF OpenAPI (`https://huggingface.co/.well-known/openapi.json`) permission enums confirming `job.write` scope and HF `security-tokens.md` prefill rules (`preset=custom`).

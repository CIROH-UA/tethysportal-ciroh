#!/usr/bin/env bash
set -euo pipefail

# CIROH: inject OAuth secrets (HydroShare, OIDC, Google, GitHub, ORCID) from env into OAUTH_CONFIG. Runs in every
# container via portal-config.sh, so both the init/provision path and the web pods pick them up.
if [ -n "${HYDROSHARE_CLIENT_ID:-}" ]; then
  tethys settings --set OAUTH_CONFIG.SOCIAL_AUTH_HYDROSHARE_KEY "${HYDROSHARE_CLIENT_ID}"
  tethys settings --set OAUTH_CONFIG.SOCIAL_AUTH_HYDROSHARE_SECRET "${HYDROSHARE_SECRET_ID:?HYDROSHARE_SECRET_ID is required with HYDROSHARE_CLIENT_ID}"
fi
if [ -n "${OIDC_RSA_PRIVATE_KEY:-}" ]; then
  tethys settings --set OAUTH_CONFIG.OAUTH2_PROVIDER.OIDC_RSA_PRIVATE_KEY "${OIDC_RSA_PRIVATE_KEY}"
fi

# More sign-in options. Each provider is added (credentials and login button) only
# when its client id is in the env, so a missing secret never shows a broken button.
add_provider() {  # <backend class> <settings prefix> <id env var> <secret env var>
  local cls=$1 prefix=$2 id_var=$3 secret_var=$4
  [ -n "${!id_var:-}" ] || return 0
  [ -n "${!secret_var:-}" ] || { echo "$secret_var is required with $id_var" >&2; exit 1; }
  tethys settings --set "OAUTH_CONFIG.SOCIAL_AUTH_${prefix}_KEY" "${!id_var}"
  tethys settings --set "OAUTH_CONFIG.SOCIAL_AUTH_${prefix}_SECRET" "${!secret_var}"
  python - "$TETHYS_HOME/portal_config.yml" "$cls" <<'PY'
import sys, yaml
path, cls = sys.argv[1:]
with open(path) as f:
    cfg = yaml.safe_load(f) or {}
backends = cfg.setdefault("settings", {}).setdefault("AUTHENTICATION_BACKENDS", [])
if cls not in backends:
    backends.append(cls)
with open(path, "w") as f:
    yaml.safe_dump(cfg, f, default_flow_style=False, sort_keys=False)
PY
  echo "Sign-in with ${prefix} enabled"
}
add_provider social_core.backends.google.GoogleOAuth2 GOOGLE_OAUTH2 GOOGLE_OAUTH2_CLIENT_ID GOOGLE_OAUTH2_CLIENT_SECRET
add_provider social_core.backends.github.GithubOAuth2 GITHUB GITHUB_OAUTH_CLIENT_ID GITHUB_OAUTH_CLIENT_SECRET
add_provider social_core.backends.orcid.ORCIDOAuth2 ORCID ORCID_CLIENT_ID ORCID_CLIENT_SECRET

#!/usr/bin/env bash
set -euo pipefail

# ─── Config ─────────────────────────────────────────────────────────────────
AWS_REGION="${AWS_REGION:-eu-central-1}"
TF_DIR="$(cd "$(dirname "$0")/terraform" && pwd)"

# ─── Helpers ────────────────────────────────────────────────────────────────
log() { echo "[$(date '+%H:%M:%S')] $*"; }
die() { echo "ERROR: $*" >&2; exit 1; }

# ─── Preflight checks ───────────────────────────────────────────────────────
command -v aws       >/dev/null || die "aws CLI not found"
command -v terraform >/dev/null || die "terraform not found"
command -v docker    >/dev/null || die "docker not found"

log "AWS identity: $(aws sts get-caller-identity --query 'Arn' --output text)"

# ─── Load secrets from .env if present ──────────────────────────────────────
if [ -f "$(dirname "$0")/.env" ]; then
  # shellcheck disable=SC1091
  set -o allexport && source "$(dirname "$0")/.env" && set +o allexport
  log "Loaded .env"
fi

# ─── Require Google credential vars for Terraform ────────────────────────────
: "${GOOGLE_CLIENT_ID:?Set GOOGLE_CLIENT_ID in .env or environment}"
: "${GOOGLE_CLIENT_SECRET:?Set GOOGLE_CLIENT_SECRET in .env or environment}"
: "${GOOGLE_REFRESH_TOKEN:?Set GOOGLE_REFRESH_TOKEN in .env or environment}"
: "${MCP_API_KEY:?Set MCP_API_KEY in .env or environment}"

# ─── Terraform init + apply ──────────────────────────────────────────────────
log "Initialising Terraform..."
terraform -chdir="$TF_DIR" init -upgrade -input=false

log "Planning..."
terraform -chdir="$TF_DIR" plan \
  -var="aws_region=$AWS_REGION" \
  -var="google_client_id=$GOOGLE_CLIENT_ID" \
  -var="google_client_secret=$GOOGLE_CLIENT_SECRET" \
  -var="google_refresh_token=$GOOGLE_REFRESH_TOKEN" \
  -var="mcp_api_key=$MCP_API_KEY" \
  -out="$TF_DIR/tfplan"

log "Applying..."
terraform -chdir="$TF_DIR" apply -input=false "$TF_DIR/tfplan"
rm -f "$TF_DIR/tfplan"

# ─── Print the connector URL ─────────────────────────────────────────────────
MCP_URL=$(terraform -chdir="$TF_DIR" output -raw mcp_server_url)
log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log "Deploy complete."
log "Add this URL as a custom connector in Claude:"
log "  $MCP_URL"
log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

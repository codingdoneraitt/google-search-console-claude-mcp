#!/usr/bin/env bash
# Runs an OAuth flow to obtain a fresh Google refresh token.
# Writes the new GOOGLE_REFRESH_TOKEN into .env (in-place).
#
# Usage:
#   cd google-search-console
#   ./refresh_token.sh
#
# Prerequisites: python3 in PATH (no extra packages required).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"

# ─── Load .env ───────────────────────────────────────────────────────────────
if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: .env not found at $ENV_FILE" >&2
  exit 1
fi
# shellcheck disable=SC1091
set -o allexport && source "$ENV_FILE" && set +o allexport

: "${GOOGLE_CLIENT_ID:?GOOGLE_CLIENT_ID missing from .env}"
: "${GOOGLE_CLIENT_SECRET:?GOOGLE_CLIENT_SECRET missing from .env}"

# ─── Run OAuth flow via Python ───────────────────────────────────────────────
NEW_TOKEN=$(python3 - "$GOOGLE_CLIENT_ID" "$GOOGLE_CLIENT_SECRET" <<'PYEOF'
import json
import sys
import socket
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

CLIENT_ID     = sys.argv[1]
CLIENT_SECRET = sys.argv[2]
PORT          = 9876
REDIRECT_URI  = f"http://localhost:{PORT}"
SCOPES        = " ".join([
    "https://www.googleapis.com/auth/webmasters",
    "https://www.googleapis.com/auth/indexing",
])

auth_url = (
    "https://accounts.google.com/o/oauth2/auth"
    f"?client_id={urllib.parse.quote(CLIENT_ID)}"
    f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
    "&response_type=code"
    f"&scope={urllib.parse.quote(SCOPES)}"
    "&access_type=offline"
    "&prompt=consent"
)

code_holder = []

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silence access log
        pass

    def do_GET(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        code_holder.append(qs.get("code", [""])[0])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<h2>Auth complete. You can close this tab.</h2>")

server = HTTPServer(("localhost", PORT), Handler)
print(f"\nOpening browser for Google OAuth...", file=sys.stderr)
webbrowser.open(auth_url)
print(f"Waiting for callback on http://localhost:{PORT} ...", file=sys.stderr)
server.handle_request()

code = code_holder[0]
if not code:
    print("ERROR: No auth code received.", file=sys.stderr)
    sys.exit(1)

# Exchange code for tokens
data = urllib.parse.urlencode({
    "code":          code,
    "client_id":     CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "redirect_uri":  REDIRECT_URI,
    "grant_type":    "authorization_code",
}).encode()

req = urllib.request.Request(
    "https://oauth2.googleapis.com/token",
    data=data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
)
with urllib.request.urlopen(req) as resp:
    tokens = json.loads(resp.read())

refresh_token = tokens.get("refresh_token", "")
if not refresh_token:
    print("ERROR: No refresh_token in response. Try revoking access and re-running.", file=sys.stderr)
    sys.exit(1)

print(refresh_token)
PYEOF
)

if [ -z "$NEW_TOKEN" ]; then
  echo "ERROR: Failed to obtain refresh token." >&2
  exit 1
fi

# ─── Update .env in-place ────────────────────────────────────────────────────
if grep -q "^GOOGLE_REFRESH_TOKEN=" "$ENV_FILE"; then
  # Replace existing line (sed portable across macOS and Linux)
  sed -i.bak "s|^GOOGLE_REFRESH_TOKEN=.*|GOOGLE_REFRESH_TOKEN=$NEW_TOKEN|" "$ENV_FILE"
  rm -f "$ENV_FILE.bak"
else
  echo "GOOGLE_REFRESH_TOKEN=$NEW_TOKEN" >> "$ENV_FILE"
fi

echo ""
echo "✓ GOOGLE_REFRESH_TOKEN updated in .env"
echo "  You can now run ./deploy.sh"

#!/usr/bin/env bash
# Start the Cartwheel review app from Codex's Run action or a terminal.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"
review_url="http://127.0.0.1:8021"
review_fragment=""
review_python="$repo_root/.venv/bin/python"
review_pid=""

fail() { echo "$*" >&2; exit 1; }
app_ready() {
    local page
    page="$(curl --fail --silent --max-time 2 "$review_url/" 2>/dev/null)" || return 1
    [[ "$page" == *'<title>Cartwheel · Trace review</title>'* ]]
}
open_review() {
    echo "Review app ready: $review_url/$review_fragment"
    open "$review_url/$review_fragment"
}
cleanup() {
    if [[ -n "$review_pid" ]] && kill -0 "$review_pid" 2>/dev/null; then
        kill "$review_pid" 2>/dev/null || true
        wait "$review_pid" 2>/dev/null || true
    fi
}

start_review() {
    echo "Keep this terminal running. Press Ctrl+C to stop this review-server instance."
    trap cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    "$review_python" -u -m analysis.review_app.server "$@" &
    review_pid=$!
    for ((attempt=0; attempt<180; attempt++)); do
        if app_ready; then
            open_review
            wait "$review_pid"
            return
        fi
        kill -0 "$review_pid" 2>/dev/null || fail "Review app exited before it became ready. See the output above."
        sleep 1
    done
    fail "Review app did not become ready within three minutes."
}

check_review_port() {
    if app_ready; then
        echo "Reusing the review app already running on port 8021."
        open_review
        exit 0
    fi
    if "$review_python" -c 'import socket; s=socket.create_connection(("127.0.0.1",8021),timeout=1); s.close()' 2>/dev/null; then
        fail "Port 8021 is occupied but is not responding as the review app. Check its terminal before starting another instance."
    fi
}

[[ -x "$review_python" ]] || fail "Missing .venv/bin/python. Follow README.md to set up this checkout first."
command -v curl >/dev/null || fail "curl is required to check the review app."
if [[ "${1:-}" == "--hw5" ]]; then
    review_fragment="#hw5"
    check_review_port
    start_review --include-hw5 --offline-reason 'HW5 review of saved Cartwheel traces. HW5 judgments save locally.'
    exit
fi

if command -v docker >/dev/null; then
    review_docker="$(command -v docker)"
elif [[ -x /Applications/Docker.app/Contents/Resources/bin/docker ]]; then
    review_docker="/Applications/Docker.app/Contents/Resources/bin/docker"
else
    fail "Docker Desktop is required for local Langfuse. Install it, then run this action again."
fi

if ! "$review_docker" info >/dev/null 2>&1; then
    echo "Starting Docker Desktop…"
    open -a Docker
    docker_ready=false
    for ((attempt=0; attempt<90; attempt++)); do
        if "$review_docker" info >/dev/null 2>&1; then docker_ready=true; break; fi
        sleep 1
    done
    [[ "$docker_ready" == true ]] || fail "Docker is not ready. Finish any Docker Desktop startup prompts, then run this action again."
fi

echo "Starting local Langfuse services…"
"$review_docker" compose -f observability/docker-compose.yml up -d
check_review_port

echo "Waiting for local Langfuse to become ready…"
langfuse_ready=false
for ((attempt=0; attempt<90; attempt++)); do
    if curl --fail --silent --max-time 2 http://127.0.0.1:3000/api/public/health >/dev/null 2>&1; then
        langfuse_ready=true
        break
    fi
    sleep 1
done
[[ "$langfuse_ready" == true ]] || fail "Local Langfuse is not ready on port 3000. Check Docker Desktop and run this action again."

echo "Starting review app and loading live traces. Saved annotations stay in analysis/state/."
start_review

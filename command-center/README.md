# SINGULARITY // COMMAND CENTER

A dark cybernetic dashboard for the `singularity2033` GitHub identity.

## Features

- Live public GitHub profile, repository and public-event data.
- Live clock and measured browser-to-GitHub API round-trip latency.
- Animated radar visualizer and latency history chart.
- Interactive local alert manager (stored in browser localStorage).
- Command terminal with a small, intentionally limited command set.
- Optional local telemetry agent for real Windows CPU and memory readings and NVIDIA GPU telemetry via `nvidia-smi`.

## GitHub Pages deployment

The repository workflow at `.github/workflows/pages.yml` deploys the `command-center/` folder to GitHub Pages after a push to `main`.

1. In the repository, open **Settings → Pages**.
2. Under **Build and deployment**, select **GitHub Actions** if it is not already selected.
3. Push a change to `main` or run the **Deploy Command Center** workflow manually.
4. Your site URL will be `https://singularity2033.github.io/singularity2033/`.

## Local hardware telemetry (optional)

The browser cannot directly read live CPU/GPU utilization. To display genuine local readings:

1. Install Python 3.9+ on your Windows machine.
2. Download this repository and open its root folder in a terminal.
3. Run:

```bash
python agent/server.py
```

4. Open the deployed dashboard and press **Refresh telemetry**.

The agent listens only on `127.0.0.1:8765`, exposes one read-only `GET /telemetry` endpoint, and does not accept remote commands. NVIDIA GPU readings require the NVIDIA driver utility `nvidia-smi` to be available in PATH. CPU readings are currently implemented for Windows; other platforms show N/A.

## Terminal commands

```text
help
status
github
repos
alerts
time
open github
open thermal
clear
```

## Data and privacy

- GitHub information is public data fetched directly from `api.github.com`.
- Alerts stay in the current browser's local storage.
- The radar is a visual animation, not a network scanner.
- The dashboard does not transmit local telemetry to a server. The local agent is bound to loopback and only returns read-only metrics.
- No GitHub token is embedded in the frontend.

## Project structure

```text
command-center/
  index.html
  README.md
agent/
  server.py
.github/
  workflows/
    pages.yml
assets/
  command-center-preview.svg
```

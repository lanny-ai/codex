# Build Room OS 2.0 private preview

This standalone test server is separate from the production connector and its Docker image. It relies on an authenticated owner-only hosting portal for access control. Do not expose it directly on a public network.

From this directory, use Python 3.11 or newer to run `python3 -B serve.py` behind that portal. The server binds to port 3000 and builds a fixed set of pages in memory at launch. Restart to pick up edits. With Playwright for Python and Chromium installed, run `python3 -B check.py` in another terminal on the same host.

The preview loads the branch's guide, sample build, setup, Skydive and Business File viewer. It generates the six-draft example using the fictional pilot fixture. The browser simulates signup, approval, undo and the weekly result. Setup links use a deliberately invalid domain. Do not install them. This server has no member database, external connector, form submissions or live AI execution.

Use fictional data only. The walkthrough saves the current step in local browser storage. Reset it on the home page. The viewer has its own optional storage and forget control.

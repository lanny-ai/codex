# Build Room OS 2.0 private workspace

Serve only behind the authenticated, owner-only Cloud preview. The HTTP server relies on the portal for access control. Never expose the listener directly or give multiple customers access to this environment. It has no production connector routes, member database or deployment step.

## Try the tools

1. Open **My business**. Enter details or import a Markdown or text copy of your Business File. Omit personal records and secrets. Review the file before saving.
2. Choose a quick start or search all 50 tools. Expand **Review business context** to edit what goes into the first message. Each new session starts a fresh conversation.
3. Choose **Connect ChatGPT**, then **Start secure sign-in**. Only enter a code from your own session on the official OpenAI page. Never send it to another person. Return and choose **Send to ChatGPT**. Sign-in alone sends no business profile.
4. Edit the answer and save or export it before leaving. Follow-ups use the existing conversation. To include manual edits, paste them in your request or continue a saved draft. Select the connected account button to disconnect.

The in-page experience uses Codex through the member’s eligible ChatGPT plan. Device sign-in must be allowed by their account and workspace. Plan limits and any enabled extra usage apply. Disable additional usage and auto-reload to stay within included usage. There is no API key field or API billing fallback.

**Use my own app** downloads the selected skill and references. Attach that file to a new ChatGPT or Claude chat and separately paste your reviewed request. Return the answer to Draft manually. **Desktop setup** supplies both Codex and Claude Code project skills, scripts and references. Use a new test folder, test copies, subscription sign-in and disabled external connectors. Local apps run with their own permissions, outside the preview’s controls.

## Privacy and boundaries

The browser uses tab storage by default for the profile and saved drafts. Remembering them uses unencrypted local storage on this origin. **Clear local data** clears this tab’s session and stored profile, drafts and viewer copy. Other tabs, downloads, clipboard and provider records have their own lifetimes. The guide, viewer and fictional sample workspace are separate. Demo signup and approval are simulated and its setup links use an invalid domain.

The server accepts same-site JSON session requests with a custom header and a random session handle. Each sign-in launches a fresh Codex app-server process with a temporary home, in-memory credentials, an empty working directory and read-only ephemeral threads. No account is inherited. Browser sessions generate text only. External apps, shell, web search and image tools are disabled. The server keeps the latest response while connected. Disconnect ends that process and removes its temporary directory. Idle sessions expire after 30 minutes and incomplete logins after 15 minutes, with cleanup every 30 seconds. Closing a tab alone does not immediately revoke a pending session. The provider’s data handling terms apply to submitted text.

## Run and check

Use Python 3.11+ and a Codex CLI supporting app-server device login and ephemeral credential storage. Run `python3 -B serve.py` from this directory behind the portal. It binds port 3000 and loads the branch’s assets once at startup. If required, configure the hosting environment’s approved HTTPS proxy for the server. Keep credentials out of the launcher.

Run `python3 -B -m unittest test_subscription` for offline package and session checks. With Playwright and Chromium installed, run `python3 -B check.py` against the local server. Browser checks use simulated sign-in and generated answers. Only the owner can verify a real signed-in turn. Use a non-sensitive example first and disconnect when done.

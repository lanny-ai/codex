# Private remote MCP test

This separate Vercel project serves the test branch’s 50 instructions and Markdown references over stateless Streamable HTTP. Members use their own MCP host for the conversation and AI subscription. No model calls, member database, production reports, file uploads, script execution or draft synchronization run on this service. The web preview remains separate. This is a snapshot and does not follow main or auto-deploy from Git.

## Connect

Use the complete private link as the custom connector URL in Claude, or choose Streamable HTTP in Codex. Leave additional authentication blank. Disable the live Build Room connector in the test chat. Ask the app to call `buildroom_test_status`, list the test sessions and then start a session. The other tools are `buildroom_test_catalog`, `buildroom_test_start` and `buildroom_test_reference`. Keep business details in your conversation. The connector needs only the listed skill identifier, optional reference name and page number.

The full path is a bearer credential. Anyone with it can retrieve test materials. Keep it out of Git, screenshots and public links. The host and MCP clients may record request paths. Each build expires after 60 days. To revoke early, remove or disable the affected test deployment including any immutable aliases. A replacement alone does not revoke earlier deployments.

## Check and package

With Node 22+ and Python 3.11+, run `node mcp/check.cjs` from the preview folder. Run `node mcp/build.cjs /absolute/new/private/directory` outside Git for a new encrypted snapshot. The builder creates a fresh directory. Deploy **only** the generated `api/mcp/[key].js` to the dedicated test project. Never deploy or commit the sibling access file. Its random value forms the final path component after `/api/mcp/`. A regular browser GET receives a method error on a valid link. Use an MCP client to verify initialization, discovery and tool calls.

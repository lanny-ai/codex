# GoHighLevel endpoints the YouTube Engine uses

Every call `scripts/ghl_youtube.py` makes. A test reads the table below and compares it with `ENDPOINTS` in the script: a call the script makes must be here. Read this file only when a call fails or names an endpoint.

Last checked December 2026: the three pages were read for the Social Engine's endpoint reference (December 6, 2026) and for AI Momentum Studio research on YouTube (December 2026). None of them has been run against a real sub-account for a YouTube draft, so `ghl-setup.md` says beta and test with one video first.

## Every request

- Base address: `https://services.leadconnectorhq.com`. The script refuses any other host, except 127.0.0.1 for the test server, and only with `STUDIO_TEST_FAKE_GHL=1` in the process environment [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/llms.txt].
- Headers: `Authorization: Bearer <the builder's Private Integration key>`, `Version: v3`, `Accept: application/json`, and `Content-Type: application/json` on a JSON body [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/llms.txt].
- The key: the one Private Integration key the Key Ring saves for every AI Momentum Studio tool. The builder adds the three permissions below to that same integration; the key stays the same [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/Authorization/PrivateIntegrationsToken.md].
- Errors: a 401 or 403 whose message mentions a scope names the missing permission. On a read, a 429 is waited out at most twice, and a read is asked again after an error on GoHighLevel's side. The one write is sent once and never again by the same run: a 408, 409, 425, 429 or any answer in the 500s on the create, a timeout or a reset is an unclear answer; the log records it and the script stops. A redirect is never followed, so the key never goes to another address. A clear refusal of the draft (a 400 or 422) is reported as GoHighLevel worded it, with the by-hand step. A create answer counts as a draft made only when it is a success that carries the new post's id at `results.post._id`; a success with no id there, an id that is not one ("undefined", "null", shorter than 8 characters, with a space, or holding the key), an empty answer, "queued", a `success` that is not true or a `statusCode` of 400 or more in the body is an unclear answer, handled like a lost one (the builder looks in Social Planner, then `yt_log.py wrote`).

## Confirmed

| Part | Method | Path | Version | Permission | Request fields used | Response fields read | Doc page | Checked |
|---|---|---|---|---|---|---|---|---|
| Social Planner accounts | GET | `/social-media-posting/{locationId}/accounts` | v3 | `socialplanner/account.readonly` | none | `results.accounts[]`: `id`, `name`, `platform`, `isExpired`, `active` | https://marketplace.gohighlevel.com/docs/ghl/social-planner/get-account | [GoHighLevel official, Dec 6, 2026] |
| Get posts | POST | `/social-media-posting/{locationId}/posts/list` | v3 | `socialplanner/post.readonly` | `type` "all", `accounts` (the one account id), `skip` and `limit` as numeric strings | `results.posts[]`: `_id`, `accountId`, `accountIds`, `summary`, `youtubePostDetails.title` | https://marketplace.gohighlevel.com/docs/ghl/social-planner/get-posts | [GoHighLevel official, Dec 6, 2026] |
| Create post | POST | `/social-media-posting/{locationId}/posts` | v3 | `socialplanner/post.write` | `type` "post", `accountIds` (one account), `summary` (the description), `status` "draft" and nothing else, `youtubePostDetails` (`type` "video" or "short", `title`, `privacyLevel`), and `media[]` (`url`, `type`) only when the builder saved a hosted link | `results.post._id` | https://marketplace.gohighlevel.com/docs/ghl/social-planner/create-post | [GoHighLevel official, Dec 2026] |

## What the pages say that the script follows

- **A draft.** `status` accepts "draft", and a draft skips most checks. The script sends no other status, no schedule date and no user id, and has no option that could [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/ghl/social-planner/create-post].
- **One request per account.** One create request makes one post for the accounts it names, so the script sends one request for one item and one YouTube account [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/ghl/social-planner/create-post].
- **YouTube fields.** `youtubePostDetails` holds the kind, a title of up to 100 characters and the privacy level. The privacy level has no default in this skill: the builder names it [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/ghl/social-planner/create-post].
- **Media.** A media item is a public https address and its type, so a video must already be hosted. The script passes a link only when the builder saved one [GoHighLevel official, Dec 2026; https://marketplace.gohighlevel.com/docs/ghl/social-planner/create-post].

## Not confirmed

- Whether a YouTube draft with no media is accepted. The script handles a refusal and says so [AI Momentum Studio research, Dec 2026: not confirmed on a real account].
- Whether the API carries the altered content answer, the audience setting or paid promotion. The builder sets them in YouTube Studio [AI Momentum Studio research, Dec 2026: not found in the pages read].
- The exact shape of a YouTube post in the posts list. The script reads the title from `youtubePostDetails.title` and the description from `summary`; when the shape differs, the look finds nothing and the record in `youtube/ghl/` still stops a second send [AI Momentum Studio research, Dec 2026: not confirmed on a real account].

## Left out

- **Media upload** (`/medias/upload-file`): the Social Engine's reference records it at 25 MB a file, far under a video. Never called here.
- **Edit post, delete post, bulk actions, statistics, comments, messages:** never called.
- **Any YouTube, TikTok or Instagram API:** never called by this skill.

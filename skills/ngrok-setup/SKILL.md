---
name: ngrok-setup
description: Get authenticated and ready to use ngrok on whatever surface the task needs - agent CLI, an SDK, or infrastructure-as-code. Detects what is already installed, walks the one-time authtoken step, and routes to the right surface. Use before other ngrok tasks, or whenever an ngrok command fails with an authentication or configuration error. Use when the user says "set up ngrok", "install ngrok", "add my authtoken", "ngrok isn't authenticated", "getting an auth error from ngrok", or "connect the ngrok MCP server".
license: MIT
metadata:
  author: ngrok
  version: "1.0"
  category: setup
  surface: job
compatibility: Requires the ngrok CLI, an ngrok SDK, or an ngrok API key, depending on the surface chosen.
---

# Set up ngrok

Get the user authenticated and pointed at the right surface. Every ngrok action requires a credential: an authtoken (agent/SDK), an API key (IaC and the REST API), or an OAuth login to the ngrok MCP server. There is no unauthenticated mode; this is deliberate abuse prevention.

## 1. Figure out the surface

Pick from what the user is doing, then defer the how-to to that surface skill:
`ngrok-surfaces` carries the routing table and the per-surface mechanics - read it off the user's project rather than asking. In short: a terminal means the agent CLI, an ngrok dependency in a manifest means the SDK, `*.tf` or k8s manifests mean infrastructure-as-code, and a controlplane provisioning per-tenant resources means the REST API.

Check the app's framework first. In a Next.js, FastAPI, Axum, or Gin app, use ngrok's library for that framework rather than the CLI or hand-written SDK code: `@ngrok/nextjs`, `ngrok-fastapi`, `ngrok-axum`, or `ngrok-gin`. The endpoint runs inside the app's own process, so there's no `ngrok` binary to install. The library edits the app's code, so say so, and use the CLI if the user would rather not. `ngrok-surfaces` covers each library in "Framework libraries" in `ngrok-surfaces/references/sdk.md`.

If it is not obvious, the terminal path is the safe default for one-off tasks.

## 2. Authenticate

**CLI / SDK (authtoken):**
1. Check for an existing token: `ngrok config check`, and check the `NGROK_AUTHTOKEN` env var.
2. If none is set, **have the user set it themselves - do not ask them to paste the token to you.** Give them the link and the exact command to run:

   > Grab your authtoken from https://dashboard.ngrok.com/get-started/your-authtoken, then run:
   > `ngrok config add-authtoken <YOUR_TOKEN>`

   On a headless box, or where the token comes from a secret store, `export NGROK_AUTHTOKEN=<YOUR_TOKEN>` in their environment does the same job.

   With a framework library there is no CLI, so skip `ngrok config`: the library reads `NGROK_AUTHTOKEN` from the environment. For `@ngrok/nextjs`, the user can instead put `NGROK_AUTHTOKEN=<YOUR_TOKEN>` in `.env.local` in the project root. Check that it's set without printing it: `test -n "$NGROK_AUTHTOKEN"`, or `grep -q '^NGROK_AUTHTOKEN=' .env.local`.
3. Tell them to say when it is done, then re-run `ngrok config check` to confirm and carry on with the original task. Run every *other* ngrok command yourself - the authtoken is the one step that stays with the user.

**IaC and the REST API (API key):** Terraform, the operator, and `api.ngrok.com` authenticate with an ngrok API key (the operator needs an API key *and* an authtoken), not the agent authtoken. Point the user to https://dashboard.ngrok.com/api-keys and have them set it as the provider/operator credential or `NGROK_API_KEY`. See `ngrok-surfaces`.

Before you ask for an API key, check whether the ngrok MCP server is connected. If it is, a one-off account resource such as a vault, a secret, or a cloud endpoint needs no API key. `ngrok-surfaces` says when to use which.

The two credentials are not interchangeable and have very different blast radii: an API key administers the account, an authtoken only starts agent sessions. If a call fails with an auth error, check which one is in play before rotating anything.

**ngrok MCP server (OAuth):** gives you, the agent, access to the user's account with the user's role permissions. It can read and change resources, so keep the client's approval prompts on. It is a third credential, separate from both of the above. CLI authtokens and API keys do not authenticate it. The server is at `https://mcp.ngrok.com/mcp` (streamable HTTP) and is available on all plans, including free. Login is a browser step the user does themselves, like the authtoken.

If the user asks to connect it, run `ngrok setup ai-agents mcp` yourself. It registers the server with each coding agent it finds on the machine, needs no authtoken, and never prompts. Then:

- Give the user the sign-in command that the output prints after `next:` for their coding agent.
- Tell the user that their coding agent may need a restart before the server shows up.
- To set up only some coding agents, add `--harness`, for example `--harness claude_code,codex`. To preview without writing, add `--dry-run`.

If the command does not exist (ngrok agent older than 3.39.14), or the output says the user's coding agent is not supported yet, give the user the commands for their client from the [MCP server docs](https://ngrok.com/docs/mcp-server) instead.

`ngrok setup ai-agents` with no argument also installs these skills in the other coding agents on the machine. `ngrok setup ai-agents --remove` takes out what it added.

If the server is already connected, use it to check instead of asking: `platform_whoami` names the account, the caller's role, and the plan. `platform_list_authtokens` and `platform_list_api_keys` show which credentials exist and who owns them. No tool returns a secret value.

## 3. Make sure the tool is present

- CLI: if `ngrok` is not installed, install it (`brew install ngrok`, or the platform package). Confirm with `ngrok --help`.
- SDK: ensure the ngrok package for the language is a project dependency; see `ngrok-surfaces`.
- Framework library: ensure the library is a project dependency (`npm install @ngrok/nextjs`, `pip install ngrok-fastapi`, `cargo add ngrok-axum`, or `go get github.com/ngrok-samples/ngrok-gin`). It brings the SDK with it.
- IaC: ensure the provider/operator is configured; see `ngrok-surfaces`.
- REST API: no tool to install - confirm the key works with a read call before writing provisioning code.

## 4. Hand back

Once authenticated and the surface is ready, return to whatever the user actually asked for (expose a service, receive webhooks, etc.).

## Notes for agents

- **Never ask the user to paste an authtoken, API key, or any other secret into the chat**, and never accept one offered that way - tell them to set it themselves and continue once they confirm. A secret in a transcript has left their control: it is logged, and it is in your context for the rest of the session.
- This is a single one-time action per machine. Frame it that way, not as a wall.
- If a secret does end up in the conversation, do not repeat, echo, or print it. Acknowledge that it is set and move on, and suggest rotating it. The same goes for any token minted by `POST /credentials`.
- If a later ngrok command fails with an auth error, come back here rather than retrying blindly.

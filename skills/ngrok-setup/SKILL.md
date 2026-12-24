---
name: ngrok-setup
description: Get authenticated and ready to use ngrok on whatever surface the task needs - agent CLI, an SDK, or infrastructure-as-code. Detects what is already installed, walks the one-time authtoken step, and routes to the right surface. Use before other ngrok tasks, or whenever an ngrok command fails with an authentication or configuration error. Use when the user says "set up ngrok", "install ngrok", "add my authtoken", "ngrok isn't authenticated", "getting an auth error from ngrok", or "connect the ngrok MCP server".
license: MIT
metadata:
  author: ngrok
  version: "1.0"
  category: setup
  surface: job
compatibility: Requires an ngrok account, and the ngrok CLI, an ngrok SDK, or an ngrok access token, depending on the surface chosen.
---

# Set up ngrok

Get the user authenticated and pointed at the right surface. Every ngrok action requires a credential. There is no unauthenticated mode; this is deliberate abuse prevention.

| Credential | Works with | Limited by |
| --- | --- | --- |
| **Access token** (starts with `ngrok_pat_`) | Agent CLI, SDKs, REST API, `ngrok api`, IaC, ngrok MCP server | The scopes the user picks, the owner's role, and optional ACLs |
| Authtoken | Agent CLI and SDKs | Optional ACLs |
| API key | REST API, `ngrok api`, IaC | Nothing: it administers the account |
| OAuth login | ngrok MCP server | The user's role |

Use an access token for anything new. Authtokens and API keys that are already set up keep working, so do not ask the user to replace them.

Scopes and ACLs limit different things. Scopes limit API and MCP calls, and whether the token can start an agent at all. ACLs limit what that agent can do: `bind:` rules limit which endpoints it can start, and `traffic_policy:deny` stops it from setting a Traffic Policy. For a token that only runs one agent, give it the `tunnel:start` scope alone and a `bind:` rule. A token that also has `endpoints:write` can get around its ACL through the API. ACLs depend on the plan: ERR_NGROK_620 means the plan does not include them.

## 1. Figure out the surface

Pick from what the user is doing, then defer the how-to to that surface skill:
`ngrok-surfaces` carries the routing table and the per-surface mechanics - read it off the user's project rather than asking. In short: a terminal means the agent CLI, and an ngrok dependency in a manifest means the SDK. The SDK also covers apps on a framework with an ngrok library. `*.tf` or k8s manifests mean infrastructure-as-code, and a controlplane provisioning per-tenant resources means the REST API.

If it is not obvious, the terminal path is the safe default for one-off tasks.

## 2. Authenticate

**CLI / SDK:** an access token goes wherever an authtoken goes, including `NGROK_AUTHTOKEN`.
1. Check for an existing token of either kind. The CLI reads its config file and `NGROK_AUTHTOKEN`: run `ngrok config check`. An SDK or framework library reads only `NGROK_AUTHTOKEN`: check it without printing it, with `test -n "$NGROK_AUTHTOKEN"`. `@ngrok/nextjs` also reads it from `.env.local` in the project root, so for a Next.js app check that too, with `grep -q '^NGROK_AUTHTOKEN=' .env.local`.
2. If none is set, **have the user set it themselves - do not ask them to paste the token to you.** Give them the link and the exact command to run:

   > Create an access token with the `tunnel:start` scope at https://dashboard.ngrok.com/access-tokens, then run:
   > `ngrok config add-authtoken <YOUR_TOKEN>`

   For an SDK or framework library, on a headless box, or where the token comes from a secret store, have them set `NGROK_AUTHTOKEN=<YOUR_TOKEN>` in the app's environment instead.
3. Tell them to say when it is done, then run the same check again to confirm and carry on with the original task. Run every *other* ngrok command yourself - the token is the one step that stays with the user.

**IaC and the REST API:** an access token goes wherever an API key goes, including `NGROK_API_KEY` and `ngrok config add-api-key`. Point the user to https://dashboard.ngrok.com/access-tokens, tell them which scopes the task needs, and have them set the token as the provider/operator credential or `NGROK_API_KEY`. The CLI reference in `ngrok-surfaces` lists the scopes for common resources. An authtoken does not work here.

Before you ask for a token, check whether the ngrok MCP server is connected. If it is, a one-off account resource such as a vault, a secret, or a cloud endpoint needs no token. `ngrok-surfaces` says when to use which.

**If a call fails with an auth error**, check these before rotating anything:

- **Wrong kind of credential.** An authtoken does not work with the API, and an API key does not start an agent.
- **Missing scope.** The access token is valid but lacks a scope: ERR_NGROK_29001 from the API, or ERR_NGROK_15014 when an agent starts without `tunnel:start`. The error names the scope. Have the user edit the token in the dashboard to add it. The value stays the same.
- **Expired or revoked token.** ERR_NGROK_107 from the agent, or ERR_NGROK_203 from the API. The user creates a new token.

**ngrok MCP server (OAuth):** gives you, the agent, access to the user's account with the user's role permissions. It can read and change resources, so keep the client's approval prompts on. Authtokens and API keys do not authenticate it. The server is at `https://mcp.ngrok.com/mcp` (streamable HTTP) and is available on all plans, including free. Login is a browser step the user does themselves.

If the user asks to connect it, run `ngrok setup ai-agents mcp` yourself. It registers the server with each coding agent it finds on the machine, needs no token, and never prompts. Then:

- Give the user the sign-in command that the output prints after `next:` for their coding agent.
- Tell the user that their coding agent may need a restart before the server shows up.
- To set up only some coding agents, add `--harness`, for example `--harness claude_code,codex`. To preview without writing, add `--dry-run`.

If the command does not exist (ngrok agent older than 3.39.14), or the output says the user's coding agent is not supported yet, give the user the commands for their client from the [MCP server docs](https://ngrok.com/docs/mcp-server) instead.

If the client cannot sign in with OAuth, use an access token. Have the user create one with the scopes for what they want you to do (see [Tools and scopes](https://ngrok.com/docs/mcp-server/tools)), and set the header `Authorization: Bearer <YOUR_TOKEN>` in the client's config for the server themselves. A token with only read scopes limits the server to reading.

`ngrok setup ai-agents` with no argument also installs these skills in the other coding agents on the machine. `ngrok setup ai-agents --remove` takes out what it added.

If the server is already connected, use it to check instead of asking: `platform_whoami` names the account, the caller's role, and the plan. `platform_list_access_tokens`, `platform_list_authtokens`, and `platform_list_api_keys` show which credentials exist and who owns them. No tool returns a secret value.

## 3. Make sure the tool is present

- CLI: if `ngrok` is not installed, install it (`brew install ngrok`, or the platform package). Confirm with `ngrok --help`.
- SDK: ensure the ngrok package for the language, or the framework library, is a project dependency; see `ngrok-surfaces`.
- IaC: ensure the provider/operator is configured; see `ngrok-surfaces`.
- REST API: no tool to install - confirm the token works with a read call (this needs a read scope) before writing provisioning code.

## 4. Hand back

Once authenticated and the surface is ready, return to whatever the user actually asked for (expose a service, receive webhooks, etc.).

## Notes for agents

- **Never ask the user to paste an access token, authtoken, API key, or any other secret into the chat**, and never accept one offered that way - tell them to set it themselves and continue once they confirm. A secret in a transcript has left their control: it is logged, and it is in your context for the rest of the session.
- This is a single one-time action per machine. Frame it that way, not as a wall.
- If a secret does end up in the conversation (an ngrok access token starts with `ngrok_pat_`), do not repeat, echo, or print it. Acknowledge that it is set and move on, and suggest rotating it. The same goes for any token minted by `POST /credentials`.
- If a later ngrok command fails with an auth error, come back here rather than retrying blindly.

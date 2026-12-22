---
name: troubleshoot-ngrok
description: Diagnose and fix ngrok errors and connection problems. Looks up the ERR_NGROK code (or the error message) in ngrok's error docs, then checks the account's live state - endpoints, agents, traffic, limits - to find the specific cause. Also answers what is happening with the user's ngrok traffic when there is no error code, such as which requests fail, what an endpoint serves, or whether an agent is online. Covers offline endpoints (ERR_NGROK_3200), upstream connection failures (ERR_NGROK_8012), agent authentication and session limits, Traffic Policy errors, and TLS errors. Use when an ngrok URL returns an error, an agent won't start or stay connected, or the user pastes an ngrok error code or message. Use when the user says "ngrok says endpoint offline", "ERR_NGROK_3200", "my tunnel isn't working", "why is my ngrok URL down", or "what does this ngrok error mean". Use when the user says "what's happening with my traffic", "why are my requests failing", "is my endpoint up", or "show me my ngrok traffic".
license: MIT
metadata:
  author: ngrok
  version: "1.2"
  category: troubleshooting
  surface: job
compatibility: Works best with the ngrok MCP server connected, for error lookup and live account state. Without it, needs web access to ngrok.com/docs and the ngrok CLI.
---

# Troubleshoot ngrok

Diagnose a failing ngrok endpoint or agent in three steps: get the error, read its docs page, then check live state to find which cause applies.

## Before you start: is the ngrok MCP server connected?

The ngrok MCP server (`https://mcp.ngrok.com/mcp`) reads the user's own account: Traffic Inspector, endpoints, agents, connections, and limits. It is the only way to see what is actually happening to their traffic. Check whether its tools (such as `gw_query_traffic_inspector`) are available.

If they are not, tell the user in one line that the ngrok MCP server can answer this from their account, and offer to connect it. Do not connect it without their OK.

- With ngrok agent 3.39.14 or later: `NGROK_CLIENT_SOURCE=skills/troubleshoot-ngrok ngrok setup ai-agents mcp`. It registers the server with each coding agent on the machine and prints how to sign in.
- Otherwise, or for one client by hand: https://ngrok.com/docs/mcp-server/index.md

Adding the server usually means restarting the client. Until then, continue with the steps below without it.

## 1. Get the error

ngrok errors carry an `ERR_NGROK_<code>` code. It shows on the error page in the browser, in agent output, in API responses, and in the traffic inspector. Some codes are numbers (`ERR_NGROK_8012`) and some are names (`ERR_NGROK_AGENT_NOT_FOUND`).

Get the code. If the user has only the message, keep the exact text, with its values. If there is no error at all, go to [By symptom](#by-symptom-no-error).

## 2. Read the error's docs page

Every code has a page with its causes and fixes. Do not explain a code from memory: codes are specific, and a near guess sends the user down the wrong path.

- **ngrok MCP server with `docs_get_error`:** call it with `code`, or with `message` when there is no code. If it returns several codes for one message, ask the user for the code. Do not pick one.
- **Otherwise:** if you only have a message, obtain the code from the error page or agent output, or ask the user for it; do not guess a code from the message. Once you have the code, fetch `https://ngrok.com/docs/errors/err_ngrok_<code>.md`, with the code in lowercase and without the `ERR_NGROK_` prefix. For example, `ERR_NGROK_8012` is `err_ngrok_8012.md`. A 404 means the code is wrong; check it with the user.

`docs_search` does not find error pages. Do not use it for an error code.

## 3. Find which cause applies

An error page lists the possible causes. Check the account to find the one that applies, instead of asking the user to check each one.

With the ngrok MCP server:

| Question | Tool |
| --- | --- |
| Is anything serving this URL? | `get_resource` with the URL. `gw_list_endpoints` shows what the account serves; a near-miss URL is a common cause. |
| Is the agent connected, and is its version current? | `gw_list_agents`: connected agents, versions, and any deprecation deadline. |
| What happened to this one request? | `gw_get_traffic_inspector_request` with the request ID from the ngrok error page. |
| Which requests failed? | `gw_query_traffic_inspector`: each row carries its ngrok error code. Filter by host, status, or path. |
| TCP or TLS endpoint failures | `gw_query_connections` (it filters by error code), then `gw_get_connection`. |
| Is a TCP or TLS connection stalled? | `gw_get_connection_progress` with the `connection_id`: bytes over time, and how long since bytes last moved. |
| Is the account at a limit? | `platform_get_limits`: each limit's cap, usage, status, and the error code it rejects with. Match the user's code to its row. |
| Is the Traffic Policy valid? | `gw_validate_traffic_policy` reports each problem with its line and column. |

Without the server, use the agent's own output, the local inspector at `http://localhost:4040`, and the [dashboard](https://dashboard.ngrok.com). To see the agent's output:

```bash
NGROK_CLIENT_SOURCE=skills/troubleshoot-ngrok ngrok http <port> --log stdout
```

Then apply the fix from the page, and send the failing request again to confirm.

## Notes on the most common codes

The docs page has the full fix. These notes are what the page does not say.

- **ERR_NGROK_3200 (endpoint offline).** Nothing is serving the URL that was visited. Check two things: is an agent connected, and does it serve *exactly* this URL? A different subdomain or a typo gives the same error. When a *visitor* reports 3200, the owner's agent has usually stopped. There may be nothing for the visitor to fix.
- **ERR_NGROK_8012 (upstream connection failed).** ngrok works; the local service does not answer. Confirm the service runs on exactly the port and scheme the agent forwards to (`http` vs `https`, `localhost` vs `127.0.0.1` vs a container address).
- **Authentication errors** (for example ERR_NGROK_4018). Missing or invalid credential. Check which credential is in play first: an access token (`ngrok_pat_`) works with the agent, the API, and IaC, an authtoken only with the agent, and an API key only with the API and IaC. If an access token is missing a scope, the error is ERR_NGROK_29001 (API) or ERR_NGROK_15014 (agent, needs `tunnel:start`). Hand off to `ngrok-setup`.
- **Session limits** (for example ERR_NGROK_108). Another agent with the same account is already connected. `gw_list_agents` shows where it runs.

## By symptom (no error)

- **"What's happening with my traffic?"** With the ngrok MCP server, call `gw_query_traffic_inspector` for the endpoint's recent requests (filter by host, status, or path), and `gw_list_endpoints` and `gw_list_agents` for what is online. Summarize the failures by status and error code, then go to step 2 for the top code. Without the server, offer to connect it (see [Before you start](#before-you-start-is-the-ngrok-mcp-server-connected)).

- **Works on localhost, 400 or rejected through the ngrok URL.** The app or dev server rejects the ngrok `Host` header. See `expose-localhost/references/TROUBLESHOOTING.md`. For internal endpoints, `--host-header=rewrite` (see `run-mcp-gateway`).
- **Agent exits at once on start.** A credential problem (see `ngrok-setup`) or a config file that does not parse. Run `ngrok config check`.
- **Traffic Policy has no effect.** The policy is not attached to the endpoint being hit, or an earlier rule ends the chain. Confirm the attachment on the user's surface (see `ngrok-surfaces`). See `ngrok-engine` for rule order.
- **A TCP or TLS connection hangs with no error.** With the ngrok MCP server, find the connection with `gw_query_connections`, then call `gw_get_connection_progress` with its `connection_id`. It shows bytes over time, and how long since bytes last moved.
- **TLS or certificate errors on an ngrok domain.** First check for an incident at [status.ngrok.com](https://status.ngrok.com). If there is none, something on the user's network is likely intercepting TLS: an ISP filter, a VPN, or endpoint security software on a managed machine. Ask the user to try another network, and to compare the certificate issuer with `openssl s_client -connect <host>:443 -servername <host>`.

## Attribution

Prefix each `ngrok` command you run with `NGROK_CLIENT_SOURCE=skills/troubleshoot-ngrok`, as the examples do. Leave it out of files you write for the user. See "Attribution" in `ngrok-surfaces`.

## Notes for agents

- Run the checks yourself when you have the MCP server or a shell. Give the user the cause and the fix, not a list of things to check.
- Work from the code. If the code names the cause, do not guess around it.
- If the cause is a credential or a policy, hand off to `ngrok-setup` or `ngrok-engine`. Do not repeat their content here.

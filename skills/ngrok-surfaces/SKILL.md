---
name: ngrok-surfaces
description: How to apply an ngrok endpoint and Traffic Policy on whichever surface the user is actually working in - the agent CLI and ngrok.yml, the ngrok SDKs (Go, JavaScript, Python, Rust) and the framework libraries built on them, the REST API at api.ngrok.com, the Terraform provider, and the Kubernetes Operator. Routes from signals in the user's project to the right surface, then to that surface's reference file. Other ngrok skills point here once they know what to build. Not a standalone task - load when another skill references it.
license: MIT
metadata:
  author: ngrok
  version: "1.0"
  category: reference
  surface: all
compatibility: Reference skill. Loaded by other ngrok skills; not invoked directly.
---

# Applying ngrok on the user's surface

Job skills decide *what* to build - the endpoint type and the policy, both in `ngrok-engine`. This skill decides *where* to apply it and hands off to the mechanics.

**The configuration itself does not change across surfaces.** The same policy body, the same endpoint URL, the same internal hostname. Only the wrapper differs. So never re-derive a policy because the user switched surfaces; re-wrap it.

## Pick the surface

Read it off the user's project rather than asking:

| Signal | Surface | Reference |
| --- | --- | --- |
| A terminal, a port, "just give me a URL" | agent CLI / `ngrok.yml` | `references/cli.md` |
| `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, or `pom.xml` with an ngrok dependency; or the endpoint should live and die with the process | SDK | `references/sdk.md`, or `references/frameworks.md` when the app's framework has an ngrok library |
| A controlplane creating resources per tenant/sandbox/device at runtime | REST API | `references/api.md` |
| `*.tf` files | Terraform | `references/terraform.md` |
| `Chart.yaml`, `kustomization.yaml`, k8s manifests | Kubernetes Operator | `references/kubernetes-operator.md` |

If none of these is obvious, the CLI is the safe default for a one-off task.

## The axis that actually separates them

Surfaces differ by **when the resource is created and what owns its lifetime**:

- **CLI and SDK** create it at run time, from inside the workload. It lives as long as the agent or process does.
- **Terraform and the Operator** declare it at deploy time, for a set of endpoints known in advance and checked into a repo.
- **The REST API** creates it at run time from outside the workload, for a set that is *not* known in advance - one per sandbox, customer, or device, with thousands of them.

Terraform and the API look interchangeable and are not. "My account has these three endpoints" is Terraform. "Every sandbox gets one" is the API. See `provision-sandbox-access` for the latter.

A single setup often uses two: the API or Terraform provisions the public cloud endpoint, and the CLI or SDK brings up the internal endpoint from inside the workload. They rendezvous on an agreed internal hostname.

## Auth differs by surface

One **access token** (starts with `ngrok_pat_`) works on every surface, within the scopes it was given. Use one for anything new:

- **CLI and SDK** read it from `NGROK_AUTHTOKEN`. It needs the `tunnel:start` scope. An agent authtoken also works here, and only here.
- **REST API, `ngrok api`, and Terraform** read it as the API key (`NGROK_API_KEY`). It needs the scopes for the resources involved. An API key also works here, and administers the whole account.
- **The Kubernetes Operator** takes one access token, from Helm chart 0.25. See `references/kubernetes-operator.md`.
- **The ngrok MCP server** uses OAuth and acts as the user, with the user's role. A client without OAuth can send an access token instead. The server can create account resources without a separate token. See the next section.

If a call fails with an auth error, check which credential is in play, and whether an access token is missing a scope, before rotating anything. See `ngrok-setup`.

## Account resources: the MCP server or an access token

Some jobs create account resources that live outside the workload: a reserved domain, a vault and its secrets, a cloud endpoint. You need the ngrok MCP server or an access token to create them. Use the first option that applies:

1. **The user manages ngrok as code** (`*.tf` files, Operator manifests). Add the resource there, so the setup stays reproducible. Use the MCP server only to check state.
2. **The ngrok MCP server is connected** (you can call its tools, such as `platform_whoami`). Create the resource with the MCP server, and do not ask the user for a token. Call `platform_whoami` first. It names the user's role and plan. The server refuses a write when the role cannot make the change or the plan does not include the feature, so tell the user that before you try.
3. **The MCP server is not connected.** Use `ngrok api` with an access token that the user sets (see `ngrok-setup`), or the dashboard. An API key that is already set works too. Tell the user once that the ngrok MCP server removes the need for a token here, then continue.

| Resource | MCP server tool | CLI with an access token | Scope to create it |
| --- | --- | --- | --- |
| Reserved domain | `gw_reserve_domain` | `ngrok api reserved-domains create` | `domains:write` |
| Reserved TCP address | `gw_reserve_tcp_address` | `ngrok api reserved-addrs create` | `tcp-addrs:write` |
| Vault | `gw_create_vault` | `ngrok api vaults create` | `vaults:write` |
| Secret | `gw_create_secret` | `ngrok api secrets create` | `vaults:write` |
| Cloud endpoint | `gw_create_cloud_endpoint`, then `gw_update_cloud_endpoint` to change it | `ngrok api endpoints create` | `endpoints:write` |

When you use the MCP server:

- `gw_create_secret` never takes the value. It returns a dashboard link where the user types the value, with status `awaiting_user_action`. The secret does not exist until the user saves the form. Call the tool again with the same arguments and the `started_at` from the result. Create a policy that reads the secret only after the status is `complete`.
- Before you create a cloud endpoint, run its policy through `gw_validate_traffic_policy` with `endpoint_type` set to `cloud`. Keep the policy in a file in the user's project, and give the user the IDs of what you created. Then the user can recreate or remove the setup without you.

This order is for setup that you do for the user. Code that creates resources at run time, such as a controlplane (see `provision-sandbox-access`), always calls the API with its own credential, not the MCP server.

## Attribution

Each `ngrok` command that you run starts with `NGROK_CLIENT_SOURCE=skills/{SKILL}`, as the examples in the references do. Replace `{SKILL}` with the task skill you are running, for example `receive-webhooks`, or with `ngrok-surfaces` if no task skill sent you here.

- The tag tells ngrok which skill started the endpoint or made the API call. It changes nothing else.
- Always include it. The ngrok agent does not send it when `DO_NOT_TRACK` is set.
- Leave it out of files that you write for the user, such as scripts, Dockerfiles, CI jobs, or service configs.

## Notes for agents

- Run the commands yourself when you have a shell; hand back the result, not instructions.
- If the ngrok MCP server is connected, use it to check state before and after you apply on any surface: `gw_list_endpoints` or `get_resource` with the URL to confirm the endpoint is live, and `gw_validate_traffic_policy` to check a policy (see `ngrok-engine`).
- Keep the policy in its own `policy.yaml` and reference it. That is what makes it portable when the user adds a second surface later, which they usually do.
- Do not port config between surfaces from memory - the shapes differ enough to fail in ways that look like network problems. Read the target surface's reference file.

# Webhook providers reference

`verify-webhook` supports 70+ providers out of the box. Set `provider` to the provider's identifier and `secret` to its signing secret (from a Vault). See the shared `ngrok-engine/references/verify-webhook.md` for the action's behavior, result variables, replay protection, and endpoint-verification handshake.

## Commonly used identifiers
stripe, github, gitlab, bitbucket, twilio, slack, shopify, zoom, pusher, sendgrid, mailgun, svix, and many more.

For the authoritative current list, consult ngrok's verify-webhook documentation - providers are added over time, so do not treat this list as exhaustive.

## Per-provider setup shape (same for all)
1. In the provider's dashboard, find the webhook signing secret (name varies: "signing secret", "webhook secret", "app secret").
2. Store it in a Vault. Pick the tool with `ngrok-surfaces` ("Account resources"). With the ngrok MCP server, `gw_create_secret` gives the user a dashboard form for the value. Without it, the user runs:

   ```bash
   NGROK_CLIENT_SOURCE=skills/receive-webhooks ngrok api secrets create --name "<provider>-signing-secret" --value "<secret>" --vault-id "$VAULT_ID"
   ```

3. Reference it in the policy: `secret: "${secrets.get('webhooks','<provider>-signing-secret')}"`.
4. Point the provider's webhook URL at your ngrok endpoint (append the path if you route by path, e.g. `/stripe`).

## Path-routed multi-provider gateway
```yaml
on_http_request:
  - expressions: ["req.url.path.startsWith('/stripe')"]
    actions:
      - type: verify-webhook
        config: { provider: stripe, secret: "${secrets.get('webhooks','stripe-signing-secret')}" }
      - type: forward-internal
        config: { url: https://billing.internal }
  - expressions: ["req.url.path.startsWith('/github')"]
    actions:
      - type: verify-webhook
        config: { provider: github, secret: "${secrets.get('webhooks','github-signing-secret')}" }
      - type: forward-internal
        config: { url: https://ci.internal }
```

## Providers verify-webhook doesn't support

First check ngrok's verify-webhook docs. If the provider isn't listed, find out how it proves a request is genuine:

- **Shared secret in a header** (for example `X-Webhook-Secret`): check the header against a Vault secret. This is the shape in `SKILL.md`.
- **Nothing but a URL** (many SMS and IoT callbacks): put a long random token in the URL path and check the path.
- **An HMAC signature that isn't on the list**: say so to the user and use a header or path token if the provider allows one. Otherwise forward and verify in the app. Ask the user to request the provider from ngrok ("Request support" link in the verify-webhook docs).

In every case:

- Keep the secret in a Vault and read it with `secrets.get()`, which works in expressions. Never paste it into the policy.
- Put the check rule first. Nothing that rewrites the request may run before it.
- Use `deny` with status 403 for requests that fail. Don't return 2xx, or the provider and the user can't tell a bad secret from success.
- The secret is visible in Traffic Inspector, because it's part of the request. Prefer a header over a path when the provider allows either, since paths also show up in access logs.

### Path token

The provider's webhook URL is `https://<your-domain>/hooks/<token>/status`.

```yaml
on_http_request:
  - expressions:
      - "!req.url.path.startsWith('/hooks/' + secrets.get('webhooks', 'sms-path-token') + '/')"
    actions:
      - type: deny
        config: { status_code: 403 }
  - actions:
      - type: forward-internal
        config: { url: https://sms.internal }
```

Have the app accept the path with the token in it. If it can't, strip the token with `url-rewrite` after the check rule, never before it.

### Test it

Send three requests and check each status:

```bash
curl -i -X POST https://<your-domain>/<path> -H 'X-Webhook-Secret: <secret>' -d '{}'   # reaches the app
curl -i -X POST https://<your-domain>/<path> -H 'X-Webhook-Secret: wrong' -d '{}'      # 403
curl -i -X POST https://<your-domain>/<path> -d '{}'                                   # 403
```

For a path token, send one request to the real path and one with a wrong token. Then trigger a real event from the provider and confirm it reached the app. With the ngrok MCP server, `gw_query_traffic_inspector` shows the provider's request and the status it got. The run succeeded when the provider's own request gets a 2xx.

Don't run `curl` with the real secret where it ends up in a transcript. Have the user run the "reaches the app" request, or rely on the provider's test event.

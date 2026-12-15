# Agent SDKs (Go, JavaScript, Python, Rust)

Source of truth: <https://ngrok.com/docs/agent-sdks/> and each SDK's own docs.

For embedding ngrok in a running program. The endpoint comes up when the app starts
and dies with it - no separate agent process to install or supervise.

Authenticate with an agent **authtoken**, normally from `NGROK_AUTHTOKEN`.

The Traffic Policy body is identical to every other surface: pass the same YAML as a
string (or a file path, where the SDK supports it).

## Pattern, same across languages

1. Import the SDK.
2. Start a listener or forwarder against your local port or handler.
3. Supply the authtoken, usually from the environment.
4. Attach the Traffic Policy.
5. For a private receiver, give it a `.internal` URL.

## Framework libraries

For five frameworks, ngrok publishes a library on top of the SDK. In an app on one of
them, use the library rather than writing SDK code by hand. Each one takes the app's own
startup and shutdown, so the endpoint comes up and goes down with the app.

| Framework | Detect | Install | Wire it in | Local port |
| --- | --- | --- | --- | --- |
| Next.js | `next` in `package.json` | `npm install @ngrok/nextjs` | Run `npx @ngrok/nextjs dev` instead of `next dev` | Still served |
| Express | `express` in `package.json`, and not `next` | `npm install @ngrok/express` | `await forward(3000)` in the `app.listen(3000, ...)` callback | Still served |
| FastAPI | `fastapi` in `pyproject.toml` or `requirements.txt` | `pip install ngrok-fastapi` | `ngrok_fastapi.attach(app, ngrok_fastapi.Config(port=8000))` after `app = FastAPI()` | Still served |
| Axum | `axum` in `Cargo.toml` | `cargo add ngrok-axum` | `ngrok_axum::serve(app, ngrok_axum::Config::default()).await?` in place of `axum::serve` | Gone |
| Gin | `github.com/gin-gonic/gin` in `go.mod` | `go get github.com/ngrok-samples/ngrok-gin` | `ngrokgin.Serve(ctx, router, ngrokgin.Config{})` in place of `router.Run()` | Gone |

"Gone" means the library replaces the app's listener: the app answers only on its ngrok
URL, not on `localhost`. Tell the user before you make that change.

FastAPI's `Config(port=...)` is the port uvicorn serves on. It defaults to `8000`, so set
it when the app runs elsewhere.

`@ngrok/express` also has `listen(app)`, which starts the server itself with no local
port. Use `forward()` unless the user doesn't need `localhost`. Import both from
`@ngrok/express`.

Every library takes the same settings as the other surfaces, in its own config. The
Traffic Policy body is the same YAML string everywhere:

| Setting | Next.js (`ngrok.config.ts`) | Express (options) | FastAPI (`Config`) | Axum (`Config`) | Gin (`Config`) |
| --- | --- | --- | --- | --- | --- |
| Reserved domain | `url` | `url` | `url` | `url` | `URL` |
| Traffic Policy | `trafficPolicy` | `trafficPolicy` | `traffic_policy` | `traffic_policy` | `TrafficPolicy` |
| Pooling | `pooling` | `pooling` | `pooling` | `pooling` | `Pooling` |
| Binding | `binding` | `binding` | not supported | `binding` | `Binding` |

Each library reads the authtoken from `NGROK_AUTHTOKEN`. `@ngrok/nextjs` also reads it
from `.env.local` in the project root. Without a reserved domain, each one uses the
account's dev domain.

If an Express app reads `req.protocol`, `req.ip`, or `req.hostname`, or sets
`trust proxy`, pass `forwardedHeaders: true`. Without it, a visitor can spoof those
values through `X-Forwarded-*` headers. The README's "`req.protocol` is `http` behind
ngrok" section has the matching `trust proxy` value for each mode.

For multiple endpoints, the full config, and working examples, read the library's
README:

- Next.js: <https://github.com/ngrok-samples/ngrok-nextjs>
- Express: <https://github.com/ngrok-samples/ngrok-express>
- FastAPI: <https://github.com/ngrok-samples/ngrok-fastapi>
- Axum: <https://github.com/ngrok-samples/ngrok-axum>
- Gin: <https://github.com/ngrok-samples/ngrok-gin>

For any other framework, use the SDK for the app's language as below.

## Detecting the surface

`package.json` with `@ngrok/ngrok`, a `pyproject.toml`/import of `ngrok`, a `go.mod`
with `golang.ngrok.com/ngrok/v2`, or a `Cargo.toml` with the `ngrok` crate.

## JavaScript / TypeScript

Verified against ngrok's JavaScript quickstart.

```javascript
const ngrok = require("@ngrok/ngrok");

const listener = await ngrok.forward({
  addr: 8080,
  authtoken_from_env: true,
  // a policy string, or a path to a policy file
  traffic_policy: '{"on_http_request":[{"actions":[{"type":"oauth","config":{"provider":"google"}}]}]}',
});
console.log(`Ingress established at ${listener.url()}`);
```

Docs: <https://ngrok.github.io/ngrok-javascript/>

## Python

Verified against ngrok-python's README, which documents `traffic_policy` as a
keyword argument alongside `authtoken_from_env` and `proto`.

```python
import ngrok

listener = ngrok.forward(
    "localhost:8080",
    authtoken_from_env=True,
    traffic_policy=open("policy.yaml").read(),
)
print(f"Ingress established at: {listener.url()}")
```

Docs: <https://ngrok.github.io/ngrok-python/>

## Go

Module `golang.ngrok.com/ngrok/v2`.

```go
import (
    "context"

    "golang.ngrok.com/ngrok/v2"
)

// Listen: you accept connections yourself.
ln, err := ngrok.Listen(ctx, ngrok.WithTrafficPolicy(policyYAML))

// Forward: ngrok proxies to an upstream for you.
fwd, err := ngrok.Forward(ctx,
    ngrok.WithUpstream("http://localhost:8080"),
    ngrok.WithURL("https://my-app.ngrok.app"),
)
```

`ngrok.Listen(ctx)` reads `NGROK_AUTHTOKEN` from the environment on its own. To pass
one explicitly, build an agent with `ngrok.NewAgent(ngrok.WithAuthtoken(token))`.

**Do not use `config.HTTPEndpoint(..)` or `ngrok.WithAuthtokenFromEnv()`.**.

Docs: <https://pkg.go.dev/golang.ngrok.com/ngrok/v2>

## Rust

Verified against ngrok-rust: `traffic_policy(policy_str)` is a builder method on
the endpoint config (`ngrok/src/config/http.rs`). Note the crate also has an older
`policy()` method that is deprecated in favour of it.

```rust
use ngrok::prelude::*;

let listener = ngrok::Session::builder()
    .authtoken_from_env()
    .connect()
    .await?
    .http_endpoint()
    .traffic_policy(policy_yaml)
    .listen()
    .await?;
```

For a TCP endpoint on a reserved address, the documented form is
`session.tcp_endpoint().remote_addr("1.tcp.ngrok.io:12345").listen()`.

Docs: <https://docs.rs/ngrok/latest/ngrok/>

## Notes for agents

- The policy file is shared. The same `policy.yaml` works from the CLI, IaC, and an
  SDK - do not rewrite it when moving surfaces.
- Check the project's lockfile for the SDK version before emitting code. These SDKs
  version independently of each other and of the agent.
- Check the project's lockfile before emitting code. A wrong method name fails at
  compile time if you are lucky and at runtime if you are not.

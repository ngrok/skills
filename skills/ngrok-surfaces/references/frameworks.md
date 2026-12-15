# Framework libraries

ngrok publishes a library on top of the SDK for some web frameworks. In an app on one of
them, use the library rather than writing SDK code by hand. The library hooks into the
app's startup and shutdown, so the endpoint comes up and goes down with the app. This is
still the SDK surface: it uses an authtoken, and the endpoint lives with the process.

The library changes the app's code. Tell the user before you add it.

| Framework | Detect | Install | Wire it in | Local port |
| --- | --- | --- | --- | --- |
| Next.js | `next` in `package.json` | `npm install @ngrok/nextjs` | Run `npx @ngrok/nextjs dev` instead of `next dev` | Still served |
| FastAPI | `fastapi` in `pyproject.toml` or `requirements.txt` | `pip install ngrok-fastapi` | `ngrok_fastapi.attach(app, ngrok_fastapi.Config(port=8000))` after `app = FastAPI()` | Still served |
| Axum | `axum` in `Cargo.toml` | `cargo add ngrok-axum` | `ngrok_axum::serve(app, ngrok_axum::Config::default()).await?` in place of `axum::serve` | Gone |
| Gin | `github.com/gin-gonic/gin` in `go.mod` | `go get github.com/ngrok-samples/ngrok-gin` | `ngrokgin.Serve(ctx, router, ngrokgin.Config{})` in place of `router.Run()` | Gone |

"Gone" means the library replaces the app's listener: the app answers only on its ngrok
URL, not on `localhost`. Tell the user before you make that change.

FastAPI's `Config(port=...)` is the port uvicorn serves on. It defaults to `8000`, so set
it when the app runs elsewhere.

Each library reads the authtoken from `NGROK_AUTHTOKEN`. `@ngrok/nextjs` also reads it
from `.env.local` in the project root. Without a reserved domain, each one uses the
account's dev domain.

Each library takes the same settings as the other surfaces: a URL, a Traffic Policy,
pooling, and binding. The Traffic Policy body is the same YAML string everywhere. Field
names, multiple endpoints, and working examples are in each library's README. Read it
before you write the config:

- Next.js: <https://github.com/ngrok-samples/ngrok-nextjs>
- FastAPI: <https://github.com/ngrok-samples/ngrok-fastapi>
- Axum: <https://github.com/ngrok-samples/ngrok-axum>
- Gin: <https://github.com/ngrok-samples/ngrok-gin>

For any other framework, use the SDK for the app's language. See `sdk.md`.

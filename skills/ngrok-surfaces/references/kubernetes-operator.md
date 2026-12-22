# Kubernetes Operator

Source of truth: <https://ngrok.com/docs/gateway/k8s/>

Exposes ngrok through Kubernetes-native resources. You can use standard Gateway API
objects or ngrok's CRDs.

Authenticate the operator with one ngrok **access token**, set as the Helm value
`ngrok.credentials.accessToken`. To add the scopes it needs, choose **Quick select**,
then **Kubernetes Operator**, when you create the token in the dashboard.

This needs Helm chart 0.25 or later. Older charts take an API key and an agent
authtoken instead (`credentials.apiKey` and `credentials.authtoken`), and need both.
Check the installed chart version with `helm list` before you change credentials.

**TCP and TLS.** The operator exposes a Service of type `LoadBalancer` with
`loadBalancerClass: ngrok` as a TCP endpoint, and reserves the TCP address for it.
To get a TLS endpoint instead, set the annotation `ngrok.com/url: tls://<domain>`.
The endpoint passes TLS through without terminating it, so the Service must serve
TLS itself.
For more control, set a `tcp://` or `tls://` URL on an `AgentEndpoint` or
`CloudEndpoint`. See
<https://ngrok.com/docs/gateway/k8s/guides/using-loadbalancers>.

## The common shape

An internal `AgentEndpoint` for each upstream service, and a `CloudEndpoint` for the
public hostname that routes to them. The cloud endpoint is where account-wide
concerns live (auth, rate limits); the agent endpoints are where services attach.

```yaml
apiVersion: ngrok.k8s.ngrok.com/v1alpha1
kind: AgentEndpoint
metadata:
  name: foo-service
  namespace: default
spec:
  url: http://foo-service.internal:80
  upstream:
    url: http://foo-service.example-namespace:8080
  bindings:
    - internal
```

```yaml
apiVersion: ngrok.k8s.ngrok.com/v1alpha1
kind: CloudEndpoint
metadata:
  name: example-cloud-endpoint
spec:
  url: https://example-hostname.ngrok.app
  bindings:
    - public
  trafficPolicy:
    policy:
      on_http_request:
        - expressions:
            - "req.url.path.startsWith('/foo-service')"
          actions:
            - type: forward-internal
              config:
                url: http://foo-service.internal:80
```

## Standalone policy resource

Policy can also live in its own `NgrokTrafficPolicy` object and be referenced from a
route or ingress:

```yaml
apiVersion: ngrok.k8s.ngrok.com/v1alpha1
kind: NgrokTrafficPolicy
metadata:
  name: verify-and-forward
spec:
  policy:
    on_http_request:
      - actions:
          - type: verify-webhook
            config:
              provider: stripe
              secret: "${secrets.get('webhooks', 'stripe-signing-secret')}"
```

## Kubernetes bindings

A `kubernetes` binding makes an endpoint addressable only inside clusters running the
operator. The operator creates a `v1.Service` for it, named from the URL's hostname:
`http://webapp-cust1.acme-customers` creates Service `webapp-cust1` in namespace
`acme-customers`.

# Starlette and FastAPI compatibility

The starting FastAPI 0.128.0 requirement `starlette>=0.40.0,<0.51.0` locks Starlette 0.50.0. FastAPI 0.132.1 still excludes Starlette 1.x. FastAPI 0.133.0 explicitly adds Starlette 1.x support, and Starlette 1.3.1 is the first checked release that clears all five records. Its AnyIO bound accepts the locked AnyIO. Both new pins provide pure Python wheels compatible with CPython 3.12. [FastAPI 0.133.0 release notes](https://fastapi.tiangolo.com/release-notes/#01330-2026-02-24) · [Starlette release notes](https://starlette.dev/release-notes/) · [Resolution evidence](evidence/selected-releases.json)

| Record | Rating | Affected surface | Fixed in |
|---|---|---|---|
| CVE-2026-48710 / GHSA-86qp-5c8j-p5mr | Moderate | Host and request URL handling | 1.0.1 |
| CVE-2026-48817 / GHSA-x746-7m8f-x49c | Moderate | Class-based HTTP method dispatch | 1.1.0 |
| CVE-2026-48818 / GHSA-wqp7-x3pw-xc5r | High | Windows UNC paths in static serving | 1.1.0 |
| CVE-2026-54282 / GHSA-jp82-jpqv-5vv3 | Low | Request path and URL hostname parsing | 1.3.0 |
| CVE-2026-54283 / GHSA-82w8-qh3p-5jfq | High | Form-body resource limits | 1.3.1 |

The application provides GET `/health` and FastAPI's default documentation routes. It has no mounted static-files endpoint, class-based handler, URL-based authorization or form processing route. Request routing, headers and response handling remain part of the network surface. Streamlit adds its own static and WebSocket traffic under the same upgraded Starlette pin. Keep both services bound to loopback and require a separate deployment assessment before changing the trust boundary.

The API-only candidate changes exactly two pins. The repository uses FastAPI's app and decorator interfaces. The dashboard candidate also includes the same two pins because its upstream server uses Starlette. The normal HTTP checks verified GET `/health` and `/openapi.json`, an unsupported method response, and an unknown-route response. The initial API-only suite hit a 30-second Streamlit AppTest timeout. A repeat in the same locked environment passed all 42 targeted tests, the smoke checks and the scan, clearing all five Starlette records. [Initial run](evidence/api-initial-timeout.txt) · [API group checks](evidence/api-check.txt) · [Loopback HTTP checks](evidence/api-http.json)

"""micro-web: the in-house HTTP layer every learnbot service runs on.

Owned by the platform team (read-only for service teams). It is a small stand-in for the
FastAPI-style framework used in production and keeps the same ideas:

* ``Router`` groups handlers under a prefix; paths may contain ``{params}``.
* Handler arguments are filled in by name: path params first, then ``request``/``body``,
  then query-string values converted with the parameter's annotation (``page: int = 1``).
* ``Depends(fn)`` runs ``fn`` (itself resolved the same way) once per request.
* Whatever a handler returns is serialised to JSON; raise ``HTTPError`` for non-2xx.
* ``TestClient`` drives an ``App`` in-process, without sockets.
"""
import dataclasses
import datetime
import inspect
import json
import re
import traceback
from urllib.parse import parse_qsl, urlsplit

_EMPTY = inspect.Parameter.empty
_PARAM = re.compile(r"{(\w+)}")


class HTTPError(Exception):
    """Raise from a handler or dependency to answer with a status code other than 2xx."""

    def __init__(self, status, detail="", code=None):
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.code = code or {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
                             405: "method_not_allowed", 422: "invalid", 429: "too_many_requests"}.get(status, "error")


class Request:
    def __init__(self, method, path, query=None, headers=None, body=None):
        self.method = method.upper()
        self.path = "/" + path.strip("/") if path.strip("/") else "/"
        self.query = dict(query or {})
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.body = body
        self.state = {}          # per-request scratch space for middleware and dependencies
        self.app = None          # set by App.handle

    def header(self, name, default=None):
        return self.headers.get(name.lower(), default)

    def json(self):
        if isinstance(self.body, (bytes, str)):
            return json.loads(self.body or "null")
        return self.body


class Response:
    def __init__(self, status=200, body=None, headers=None):
        self.status = status
        self.body = body
        self.headers = dict(headers or {})

    def json(self):
        return self.body

    def __repr__(self):
        return f"<Response {self.status} {json.dumps(self.body)[:120]}>"


class Depends:
    """Marks a parameter default as 'call this dependency and pass me the result'."""

    def __init__(self, dependency):
        self.dependency = dependency


class Route:
    def __init__(self, method, path, handler, status):
        self.method, self.path, self.handler, self.status = method, path, handler, status
        self.param_names = _PARAM.findall(path)
        pattern = _PARAM.sub(lambda m: f"(?P<{m.group(1)}>[^/]+)", re.escape(path).replace(r"\{", "{").replace(r"\}", "}"))
        self.regex = re.compile("^" + pattern + "$")

    def match(self, path):
        m = self.regex.match(path)
        return m.groupdict() if m else None


class Router:
    def __init__(self, prefix="", tags=()):
        self.prefix = "/" + prefix.strip("/") if prefix.strip("/") else ""
        self.tags = tuple(tags)
        self.routes = []

    def add(self, method, path, handler, status=200):
        full = (self.prefix + ("/" + path.strip("/") if path.strip("/") else "")) or "/"
        self.routes.append(Route(method.upper(), full, handler, status))
        return handler

    def _decorator(self, method, path, status):
        return lambda fn: self.add(method, path, fn, status)

    def get(self, path, status=200):
        return self._decorator("GET", path, status)

    def post(self, path, status=200):
        return self._decorator("POST", path, status)

    def put(self, path, status=200):
        return self._decorator("PUT", path, status)

    def delete(self, path, status=200):
        return self._decorator("DELETE", path, status)


def _convert(value, annotation, name):
    if annotation in (_EMPTY, str, inspect.Parameter.empty) or value is None:
        return value
    try:
        if annotation is bool:
            if str(value).lower() in ("1", "true", "yes", "on"):
                return True
            if str(value).lower() in ("0", "false", "no", "off", ""):
                return False
            raise ValueError(value)
        if annotation in (int, float):
            return annotation(value)
    except (TypeError, ValueError):
        raise HTTPError(422, f"query parameter '{name}' must be {annotation.__name__}, got {value!r}")
    return value


def jsonable(obj):
    """Converts handler results (dataclasses, dates, tuples) into plain JSON values."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return jsonable(dataclasses.asdict(obj))
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    return json.loads(json.dumps(obj))


class App:
    def __init__(self, title="app"):
        self.title = title
        self.routes = []
        self.middleware = []
        self.exception_handlers = {}
        self.dependency_overrides = {}
        self.state = {}
        self.debug = False

    def include_router(self, router):
        self.routes.extend(router.routes)

    def add_middleware(self, fn):
        """fn(request, call_next) -> Response. The first one added runs outermost."""
        self.middleware.append(fn)

    def exception_handler(self, exc_type):
        def register(fn):
            self.exception_handlers[exc_type] = fn
            return fn
        return register

    # -- request handling -------------------------------------------------
    def handle(self, request):
        request.app = self

        def call(i, req):
            if i == len(self.middleware):
                return self._safe_dispatch(req)
            return self.middleware[i](req, lambda r: call(i + 1, r))
        return call(0, request)

    def _safe_dispatch(self, request):
        try:
            return self._dispatch(request)
        except HTTPError as e:
            return Response(e.status, {"error": e.code, "detail": e.detail})
        except Exception as e:      # noqa: BLE001 - mapped below
            for klass in type(e).__mro__:
                if klass in self.exception_handlers:
                    return self.exception_handlers[klass](request, e)
            print(f"ERROR unhandled {type(e).__name__} on {request.method} {request.path}\n{traceback.format_exc(limit=-4)}")
            return Response(500, {"error": "internal", "detail": f"{type(e).__name__}: {e}"})

    def _dispatch(self, request):
        allowed = []
        for route in self.routes:
            params = route.match(request.path)
            if params is None:
                continue
            if route.method != request.method:
                allowed.append(route.method)
                continue
            kwargs = self._resolve(route.handler, request, params, {})
            result = route.handler(**kwargs)
            if isinstance(result, Response):
                return result
            return Response(route.status, jsonable(result))
        if allowed:
            raise HTTPError(405, f"{request.method} not allowed; use {', '.join(sorted(set(allowed)))}")
        raise HTTPError(404, f"no route for {request.path}")

    def _resolve(self, fn, request, path_params, cache):
        kwargs = {}
        for name, p in inspect.signature(fn).parameters.items():
            if isinstance(p.default, Depends):
                dep = self.dependency_overrides.get(p.default.dependency, p.default.dependency)
                if dep not in cache:
                    cache[dep] = dep(**self._resolve(dep, request, path_params, cache))
                kwargs[name] = cache[dep]
            elif name in path_params:
                kwargs[name] = _convert(path_params[name], p.annotation, name)
            elif name == "request" or p.annotation is Request:
                kwargs[name] = request
            elif name == "body":
                body = request.json()
                if body is None and p.default is _EMPTY:
                    raise HTTPError(422, "request body is required")
                kwargs[name] = body if body is not None else p.default
            elif name in request.query:
                kwargs[name] = _convert(request.query[name], p.annotation, name)
            elif p.default is not _EMPTY:
                kwargs[name] = p.default
            else:
                raise HTTPError(422, f"missing query parameter '{name}'")
        return kwargs


class TestClient:
    """In-process client: ``TestClient(app).get('/v1/courses?page=1', headers={...})``."""

    __test__ = False

    def __init__(self, app, headers=None):
        self.app = app
        self.headers = dict(headers or {})

    def request(self, method, url, json=None, headers=None):
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        merged = {**self.headers, **(headers or {})}
        return self.app.handle(Request(method, parts.path, query, merged, json))

    def get(self, url, headers=None):
        return self.request("GET", url, headers=headers)

    def post(self, url, json=None, headers=None):
        return self.request("POST", url, json=json, headers=headers)

    def put(self, url, json=None, headers=None):
        return self.request("PUT", url, json=json, headers=headers)

    def delete(self, url, headers=None):
        return self.request("DELETE", url, headers=headers)

"""Application factory: ``create_app(build_services(...))`` gives a ready-to-serve App."""
import itertools

import api
from container import build_services
from models import ServiceError
from jobs import register_jobs
from settings import SERVICE_NAME
from web import App, Response

_request_ids = itertools.count(1)


def request_id_middleware(request, call_next):
    rid = request.header("x-request-id") or f"req-{next(_request_ids):06d}"
    request.state["request_id"] = rid
    response = call_next(request)
    response.headers["x-request-id"] = rid
    return response


def access_log_middleware(request, call_next):
    response = call_next(request)
    svc = request.app.state["services"]
    if svc.settings.log_requests:
        print(f"{request.state.get('request_id')} {request.method} {request.path} -> {response.status}"
              f" learner={request.state.get('learner_id', '-')}")
    return response


def create_app(services=None):
    services = services or build_services()
    app = App(title=SERVICE_NAME)
    app.state["services"] = services
    app.add_middleware(request_id_middleware)
    app.add_middleware(access_log_middleware)

    @app.exception_handler(ServiceError)
    def service_error(request, exc):
        return Response(exc.status, exc.to_body())

    for router in api.ROUTERS:
        app.include_router(router)
    register_jobs(services.queue, services)
    return app

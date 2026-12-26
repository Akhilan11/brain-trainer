"""Authentication dependencies: bearer tokens -> Learner."""
from container import get_services
from models import Forbidden, Unauthorized
from web import Depends, Request


def bearer_token(request: Request):
    raw = request.header("authorization", "")
    scheme, _, token = raw.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise Unauthorized("missing or malformed Authorization header")
    return token.strip()


def current_learner(request: Request, svc=Depends(get_services)):
    learner_id = svc.sessions.learner_id_for(bearer_token(request))
    learner = svc.learners.get(learner_id) if learner_id else None
    if learner is None:
        raise Unauthorized("session expired or invalid")
    request.state["learner_id"] = learner.id
    return learner


def require_admin(learner=Depends(current_learner)):
    if not learner.is_admin:
        raise Forbidden("admin only")
    return learner


def login(svc, email):
    """Dev/test login by email (production uses the SSO service, which calls sessions.issue)."""
    learner = svc.learners.by_email(email)
    if learner is None:
        raise Unauthorized("unknown email")
    return svc.sessions.issue(learner.id)

"""Builds the service graph once per process. Handlers get it through Depends(get_services)."""
from dataclasses import dataclass

from clock import SystemClock
from docstore import Database
from hints import HintService
from kvcache import KVCache
from llm import FakeLLM
from notifications import NotificationService
from quotas import QuotaService
from repos import CourseRepo, LearnerRepo, LessonRepo, OutboxRepo, PracticeRepo, SessionRepo
from search import SearchService
from settings import SESSION_TTL_S, Settings
from streaks import StreakService
from taskqueue import TaskQueue
from vectorindex import VectorIndex
from web import Request


@dataclass
class Services:
    settings: Settings
    clock: object
    db: Database
    cache: KVCache
    llm: object
    index: VectorIndex
    queue: TaskQueue
    learners: LearnerRepo
    courses: CourseRepo
    lessons: LessonRepo
    practice: PracticeRepo
    sessions: SessionRepo
    outbox: OutboxRepo
    search: SearchService
    quotas: QuotaService
    hints: HintService
    streaks: StreakService
    notifications: NotificationService


def build_services(clock=None, llm=None, settings=None):
    """Wires everything. Tests pass a FrozenClock and a scripted FakeLLM."""
    settings = settings or Settings()
    clock = clock or SystemClock()
    llm = llm or FakeLLM()      # TODO: real gateway client once learnbot moves off the stub in dev
    db = Database()
    cache = KVCache(clock)
    index = VectorIndex("lessons")
    learners, lessons, practice = LearnerRepo(db, clock), LessonRepo(db), PracticeRepo(db)
    outbox = OutboxRepo(db, clock)
    search = SearchService(index, lessons)
    quotas = QuotaService(cache, clock)
    return Services(
        settings=settings, clock=clock, db=db, cache=cache, llm=llm, index=index, queue=TaskQueue(),
        learners=learners, courses=CourseRepo(db), lessons=lessons, practice=practice,
        sessions=SessionRepo(db, clock, SESSION_TTL_S), outbox=outbox, search=search, quotas=quotas,
        hints=HintService(llm, cache, search, lessons, quotas, settings),
        streaks=StreakService(practice, clock),
        notifications=NotificationService(learners, practice, outbox, clock, settings),
    )


def get_services(request: Request):
    return request.app.state["services"]

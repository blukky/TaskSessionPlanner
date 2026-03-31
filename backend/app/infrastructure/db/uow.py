from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from types import TracebackType

from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.db.session_history_repository import (
    InMemorySessionHistoryRepository,
    SessionHistoryRepository,
    SQLAlchemySessionHistoryRepository,
)
from app.infrastructure.repositories.audit_repository import (
    AuditRepository,
    InMemoryAuditRepository,
    SQLAlchemyAuditRepository,
)
from app.infrastructure.repositories.organization_repository import (
    InMemoryOrganizationRepository,
    OrganizationRepository,
    SQLAlchemyOrganizationRepository,
)

UnitOfWorkFactory = Callable[[], "AbstractUnitOfWork"]


class AbstractUnitOfWork(ABC):
    organization_repository: OrganizationRepository
    audit_repository: AuditRepository
    session_history_repository: SessionHistoryRepository

    @abstractmethod
    def __enter__(self) -> "AbstractUnitOfWork":
        raise NotImplementedError

    @abstractmethod
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback(self) -> None:
        raise NotImplementedError


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> SqlAlchemyUnitOfWork:
        self._session = self._session_factory()
        self.organization_repository = SQLAlchemyOrganizationRepository(self._session)
        self.audit_repository = SQLAlchemyAuditRepository(self._session)
        self.session_history_repository = SQLAlchemySessionHistoryRepository(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        if exc_type is not None:
            self._session.rollback()
        self._session.close()
        self._session = None

    def commit(self) -> None:
        if self._session is not None:
            self._session.commit()

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()


class InMemoryUnitOfWork(AbstractUnitOfWork):
    def __init__(
        self,
        organization_repository: InMemoryOrganizationRepository,
        audit_repository: InMemoryAuditRepository,
        session_history_repository: InMemorySessionHistoryRepository,
    ) -> None:
        self._organization_repository = organization_repository
        self._audit_repository = audit_repository
        self._session_history_repository = session_history_repository

    def __enter__(self) -> InMemoryUnitOfWork:
        self.organization_repository = self._organization_repository
        self.audit_repository = self._audit_repository
        self.session_history_repository = self._session_history_repository
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    def commit(self) -> None:
        return None

    def rollback(self) -> None:
        return None


def build_in_memory_uow_factory(
    organization_repository: InMemoryOrganizationRepository | None = None,
    audit_repository: InMemoryAuditRepository | None = None,
    session_history_repository: InMemorySessionHistoryRepository | None = None,
) -> UnitOfWorkFactory:
    shared_organization_repository = organization_repository or InMemoryOrganizationRepository()
    shared_audit_repository = audit_repository or InMemoryAuditRepository()
    shared_session_history_repository = (
        session_history_repository or InMemorySessionHistoryRepository()
    )

    def _factory() -> InMemoryUnitOfWork:
        return InMemoryUnitOfWork(
            organization_repository=shared_organization_repository,
            audit_repository=shared_audit_repository,
            session_history_repository=shared_session_history_repository,
        )

    return _factory


def build_sqlalchemy_uow_factory(session_factory: sessionmaker[Session]) -> UnitOfWorkFactory:
    def _factory() -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory=session_factory)

    return _factory

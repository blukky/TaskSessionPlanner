from __future__ import annotations

from functools import lru_cache
from typing import Any

from dependency_injector import containers, providers

from app.application.agent.branch_logic import BranchLogic
from app.application.agent.orchestrator import AgentOrchestrator
from app.application.agent.state_machine import StateMachine
from app.application.rag.retriever import Retriever
from app.application.settings.settings_service import SettingsService
from app.application.session.session_service import SessionService
from app.application.validation.input_validator import InputValidator
from app.application.validation.output_validator import OutputValidator
from app.core.config import Settings, get_settings
from app.core.security import SecurityValidator
from app.infrastructure.db.session import create_db_engine, create_session_factory
from app.infrastructure.db.uow import build_in_memory_uow_factory, build_sqlalchemy_uow_factory
from app.infrastructure.jira.client import InMemoryJiraAdapter
from app.infrastructure.llm.langchain_analyzer import LangChainTranscriptAnalyzer
from app.infrastructure.llm.mcp_client import MCPClient
from app.infrastructure.redis.client import build_redis_client
from app.infrastructure.repositories.audit_repository import InMemoryAuditRepository
from app.infrastructure.repositories.organization_repository import InMemoryOrganizationRepository
from app.infrastructure.repositories.session_repository import InMemorySessionRepository, RedisSessionRepository
from app.infrastructure.db.session_history_repository import InMemorySessionHistoryRepository


class Container(containers.DynamicContainer):
    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self.settings_provider = providers.Object(settings)

        self.db_engine_provider = providers.Singleton(create_db_engine, dsn=settings.postgres_dsn)
        self.db_session_factory_provider = providers.Singleton(
            create_session_factory,
            engine=self.db_engine_provider,
        )

        self.in_memory_organization_repository_provider = providers.Singleton(InMemoryOrganizationRepository)
        self.in_memory_audit_repository_provider = providers.Singleton(InMemoryAuditRepository)
        self.in_memory_session_history_repository_provider = providers.Singleton(
            InMemorySessionHistoryRepository
        )

        self.in_memory_uow_factory_provider = providers.Singleton(
            build_in_memory_uow_factory,
            organization_repository=self.in_memory_organization_repository_provider,
            audit_repository=self.in_memory_audit_repository_provider,
            session_history_repository=self.in_memory_session_history_repository_provider,
        )
        self.sqlalchemy_uow_factory_provider = providers.Singleton(
            build_sqlalchemy_uow_factory,
            session_factory=self.db_session_factory_provider,
        )

        if settings.use_in_memory_stores:
            self.session_repository_provider = providers.Singleton(InMemorySessionRepository)
            self.uow_factory_provider = self.in_memory_uow_factory_provider
        else:
            self.redis_client_provider = providers.Singleton(
                build_redis_client,
                redis_dsn=settings.redis_dsn,
            )
            self.session_repository_provider = providers.Singleton(
                RedisSessionRepository,
                redis_client=self.redis_client_provider,
            )
            self.uow_factory_provider = self.sqlalchemy_uow_factory_provider

        self.jira_adapter_provider = providers.Singleton(InMemoryJiraAdapter)
        self.settings_service_provider = providers.Singleton(
            SettingsService,
            uow_factory=self.uow_factory_provider,
            jira_adapter=self.jira_adapter_provider,
        )
        self.session_service_provider = providers.Singleton(
            SessionService,
            session_repository=self.session_repository_provider,
            uow_factory=self.uow_factory_provider,
        )

        self.mcp_client_provider = providers.Singleton(MCPClient, base_url=settings.mcp_base_url)
        self.retriever_provider = providers.Singleton(
            Retriever,
            mcp_client=self.mcp_client_provider,
            default_top_k=settings.top_k_context_chunks,
        )

        self.orchestrator_provider = providers.Singleton(
            AgentOrchestrator,
            settings=self.settings_provider,
            session_service=self.session_service_provider,
            input_validator=providers.Singleton(
                InputValidator,
                settings=self.settings_provider,
                uow_factory=self.uow_factory_provider,
            ),
            output_validator=providers.Singleton(OutputValidator),
            security_validator=providers.Singleton(SecurityValidator),
            retriever=self.retriever_provider,
            analyzer=providers.Singleton(
                LangChainTranscriptAnalyzer,
                settings=self.settings_provider,
            ),
            state_machine=providers.Singleton(StateMachine),
            branch_logic=providers.Singleton(BranchLogic, settings=self.settings_provider),
            mcp_client=self.mcp_client_provider,
        )

    @property
    def session_service(self) -> SessionService:
        return self.session_service_provider()

    @property
    def settings_service(self) -> SettingsService:
        return self.settings_service_provider()

    @property
    def orchestrator(self) -> AgentOrchestrator:
        return self.orchestrator_provider()

    @property
    def retriever(self) -> Retriever:
        return self.retriever_provider()

    @property
    def mcp_client(self) -> MCPClient:
        return self.mcp_client_provider()

    @mcp_client.setter
    def mcp_client(self, client: Any) -> None:
        self.mcp_client_provider.override(providers.Object(client))
        self.retriever_provider.reset()
        self.orchestrator_provider.reset()


@lru_cache(maxsize=1)
def get_container() -> Container:
    settings = get_settings()
    return Container(settings)

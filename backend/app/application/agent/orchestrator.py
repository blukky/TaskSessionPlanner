from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.application.agent.branch_logic import BranchLogic
from app.application.agent.state_machine import StateMachine
from app.application.rag.retriever import Retriever
from app.application.session.session_service import SessionService
from app.application.validation.input_validator import InputValidator
from app.application.validation.output_validator import OutputValidator
from app.core.config import Settings
from app.core.errors import ConflictError
from app.core.security import SecurityValidator
from app.domain.enums.session_status import SessionStatus
from app.domain.models.session import (
    ConfirmActionsPayload,
    DuplicateCandidate,
    HumanDecisionOption,
    HumanDecisionRequest,
    HumanDecisionResolution,
    SessionProcessingMode,
    ProposedFollowUpEvent,
    ProposedJiraIssue,
    RetrievedChunk,
    SessionCreatePayload,
    SessionState,
    ToolExecutionResult,
)
from app.infrastructure.llm.analyzer import TranscriptAnalyzer
from app.infrastructure.llm.mcp_client import MCPClient
from app.observability.metrics import (
    action_items_counter,
    branch_counter,
    follow_up_counter,
    measure_stage,
    session_counter,
    tool_calls_counter,
    unsafe_counter,
)
from app.observability.tracing import start_span


class OrchestrationGraphState(TypedDict, total=False):
    session_id: UUID
    session: SessionState
    action_route: str
    follow_up_route: str


class AgentOrchestrator:
    def __init__(
        self,
        settings: Settings,
        session_service: SessionService,
        input_validator: InputValidator,
        output_validator: OutputValidator,
        security_validator: SecurityValidator,
        retriever: Retriever,
        analyzer: TranscriptAnalyzer,
        state_machine: StateMachine,
        branch_logic: BranchLogic,
        mcp_client: MCPClient,
    ) -> None:
        self.settings = settings
        self.session_service = session_service
        self.input_validator = input_validator
        self.output_validator = output_validator
        self.security_validator = security_validator
        self.retriever = retriever
        self.analyzer = analyzer
        self.state_machine = state_machine
        self.branch_logic = branch_logic
        self.mcp_client = mcp_client
        self.analysis_graph = self._build_analysis_graph()

    def create_session(self, payload: SessionCreatePayload) -> SessionState:
        self.input_validator.validate(payload)
        session = self.session_service.create_session(payload)
        session_counter.inc()
        return session

    async def analyze_session(self, session_id: UUID) -> SessionState:
        with start_span("agent.analyze_session"):
            graph_result = await self.analysis_graph.ainvoke({"session_id": session_id})
            return self.session_service.get_session(graph_result["session"].session_id)

    def _build_analysis_graph(self):
        graph_builder = StateGraph(OrchestrationGraphState)
        graph_builder.add_node("load_session", self._node_load_session)
        graph_builder.add_node("validate", self._node_validate)
        graph_builder.add_node("security", self._node_security)
        graph_builder.add_node("retrieve_context", self._node_retrieve_context)
        graph_builder.add_node("analyze", self._node_analyze)
        graph_builder.add_node("action_branch", self._node_action_branch)
        graph_builder.add_node("prepare_jira", self._node_prepare_jira)
        graph_builder.add_node("follow_up_branch", self._node_follow_up_branch)
        graph_builder.add_node("prepare_calendar", self._node_prepare_calendar)
        graph_builder.add_node("confidence_branch", self._node_confidence_branch)
        graph_builder.add_node("persist", self._node_persist)

        graph_builder.add_edge(START, "load_session")
        graph_builder.add_edge("load_session", "validate")
        graph_builder.add_edge("validate", "security")
        graph_builder.add_edge("security", "retrieve_context")
        graph_builder.add_edge("retrieve_context", "analyze")
        graph_builder.add_edge("analyze", "action_branch")
        graph_builder.add_conditional_edges(
            "action_branch",
            self._route_action_branch,
            {
                "prepare_jira": "prepare_jira",
                "follow_up_branch": "follow_up_branch",
            },
        )
        graph_builder.add_edge("prepare_jira", "follow_up_branch")
        graph_builder.add_conditional_edges(
            "follow_up_branch",
            self._route_follow_up_branch,
            {
                "prepare_calendar": "prepare_calendar",
                "confidence_branch": "confidence_branch",
            },
        )
        graph_builder.add_edge("prepare_calendar", "confidence_branch")
        graph_builder.add_edge("confidence_branch", "persist")
        graph_builder.add_edge("persist", END)

        return graph_builder.compile()

    def _node_load_session(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = self.session_service.get_session(state["session_id"])
        return {"session": session}

    def _node_validate(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        with measure_stage("validating"):
            self.state_machine.transition(
                session,
                SessionStatus.VALIDATING,
                reason="Запущена валидация payload сессии",
                step="validation",
                decision="started",
            )
            self.session_service.save_session(session)
            self.input_validator.validate(
                SessionCreatePayload(
                    project_id=session.project_id,
                    meeting_title=session.meeting_title,
                    meeting_date=session.meeting_date,
                    participants=session.participants,
                    transcript=session.transcript,
                    processing_mode=session.processing_mode,
                    history_limit=session.history_limit,
                    history_session_ids=session.history_session_ids,
                )
            )
            self.state_machine.transition(
                session,
                SessionStatus.VALIDATING,
                reason="Все обязательные поля валидны",
                step="validation",
                decision="passed",
            )
            self.session_service.save_session(session)
        return {"session": session}

    async def _node_security(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        with measure_stage("security_check"):
            flags = self.security_validator.validate_transcript(session.transcript, session.project_id)
            session.security_flags = [flag.__dict__ for flag in flags]
            if flags:
                unsafe_counter.inc()
                self.state_machine.transition(
                    session,
                    SessionStatus.VALIDATING,
                    reason="Обнаружен текст, похожий на инструкцию; обработан как недоверенный ввод",
                    step="security_check",
                    decision="passed_with_warning",
                    input_snapshot={"flags": session.security_flags},
                )
            else:
                self.state_machine.transition(
                    session,
                    SessionStatus.VALIDATING,
                    reason="Предупреждения безопасности не обнаружены",
                    step="security_check",
                    decision="passed",
                )
            self.session_service.save_session(session)
            await self._audit(session.session_id, "info", "Проверка безопасности завершена", {"flags": session.security_flags})
        return {"session": session}

    async def _node_retrieve_context(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        with measure_stage("retrieving_context"):
            self.state_machine.transition(
                session,
                SessionStatus.RETRIEVING_CONTEXT,
                reason="Запуск retrieval",
                step="rag_retrieval",
            )
            retrieval_query = f"{session.meeting_title} {session.project_id} {' '.join(session.transcript.split()[:40])}"
            chunks = await self.retriever.retrieve(
                query=retrieval_query,
                project_id=session.project_id,
                top_k=self.settings.top_k_context_chunks,
            )
            session.retrieved_context = [RetrievedChunk.model_validate(chunk) for chunk in chunks]
            self.state_machine.transition(
                session,
                SessionStatus.RETRIEVING_CONTEXT,
                reason=f"Извлечено фрагментов контекста: {len(chunks)}",
                step="rag_retrieval",
                decision="retrieved",
                input_snapshot={"top_k": self.settings.top_k_context_chunks},
            )
            self.session_service.save_session(session)
            await self._audit(session.session_id, "info", "RAG retrieval завершён", {"chunks": len(chunks)})
        return {"session": session}

    async def _node_analyze(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        with measure_stage("analyzing"):
            self.state_machine.transition(
                session,
                SessionStatus.ANALYZING,
                reason="Запущен анализ транскрипта",
                step="analysis",
            )
            participants_payload = [participant.model_dump(mode="json") for participant in session.participants]
            context_payload = [chunk.model_dump(mode="json") for chunk in session.retrieved_context]

            session.message_analysis = []
            session.history_context = []

            if session.processing_mode == SessionProcessingMode.WITH_HISTORY:
                history_context = self.session_service.get_project_history_context(
                    project_id=session.project_id,
                    current_session_id=session.session_id,
                    limit=session.history_limit,
                    session_ids=session.history_session_ids,
                )
                session.history_context = history_context
                transcript_for_analysis = self._build_history_aware_transcript(
                    transcript=session.transcript,
                    history_context=history_context,
                )
                analysis = await self.analyzer.analyze(
                    project_id=session.project_id,
                    meeting_title=session.meeting_title,
                    meeting_date=session.meeting_date,
                    participants=participants_payload,
                    transcript=transcript_for_analysis,
                    retrieved_context=context_payload,
                )
            else:
                message_chunks = self._split_transcript_messages(session.transcript)
                message_results = []
                for index, message_text in enumerate(message_chunks, start=1):
                    message_analysis = await self.analyzer.analyze(
                        project_id=session.project_id,
                        meeting_title=session.meeting_title,
                        meeting_date=session.meeting_date,
                        participants=participants_payload,
                        transcript=message_text,
                        retrieved_context=context_payload,
                    )
                    session.message_analysis.append(
                        {
                            "message_index": index,
                            "message_text": message_text,
                            "summary": message_analysis.meeting_summary,
                            "decisions_count": len(message_analysis.decisions),
                            "action_items_count": len(message_analysis.action_items),
                            "follow_up_required": message_analysis.follow_up_meeting.required,
                            "confidence": message_analysis.global_confidence,
                        }
                    )
                    message_results.append(message_analysis)
                analysis = self._aggregate_message_analyses(
                    session=session,
                    message_results=message_results,
                )

            session.analysis_result = analysis
            action_items_counter.inc(len(analysis.action_items))
            if analysis.follow_up_meeting.required:
                follow_up_counter.inc()
            session.human_decision_requests = []
            session.human_decision_resolutions = []
            self.session_service.save_session(session)
        return {"session": session}

    def _split_transcript_messages(self, transcript: str) -> list[str]:
        chunks = [line.strip(" -\t") for line in transcript.splitlines() if line.strip()]
        if not chunks:
            return [transcript]
        # Keep analysis latency bounded for very long transcripts.
        return chunks[:50]

    def _build_history_aware_transcript(
        self,
        *,
        transcript: str,
        history_context: list[dict],
    ) -> str:
        if not history_context:
            return transcript

        history_lines = []
        for item in history_context:
            history_lines.append(
                (
                    f"Сессия {item.get('session_id')}: "
                    f"title={item.get('meeting_title')}, "
                    f"summary={item.get('summary')}, "
                    f"decisions={item.get('decisions')}, "
                    f"action_items_count={item.get('action_items_count')}"
                )
            )

        return (
            "[КОНТЕКСТ ИСТОРИИ]\n"
            + "\n".join(history_lines)
            + "\n\n[ТЕКУЩАЯ СЕССИЯ]\n"
            + transcript
        )

    def _aggregate_message_analyses(
        self,
        *,
        session: SessionState,
        message_results: list,
    ):
        if not message_results:
            raise ConflictError("Нет сообщений для анализа")

        first = message_results[0]
        decisions: list[str] = []
        blockers: list[str] = []
        open_questions: list[str] = []
        action_items = []
        follow_up_required = False
        follow_up_reason_parts: list[str] = []
        follow_up_participants: list[str] = []
        follow_up_duration = first.follow_up_meeting.duration_minutes
        follow_up_date_from = first.follow_up_meeting.suggested_date_from
        follow_up_date_to = first.follow_up_meeting.suggested_date_to
        follow_up_confidence_total = 0.0
        global_confidence_total = 0.0

        for result in message_results:
            decisions.extend(result.decisions)
            blockers.extend(result.blockers)
            open_questions.extend(result.open_questions)
            action_items.extend(result.action_items)
            global_confidence_total += result.global_confidence

            if result.follow_up_meeting.required:
                follow_up_required = True
                follow_up_reason_parts.append(result.follow_up_meeting.reason)
                follow_up_participants.extend(result.follow_up_meeting.participants)
                follow_up_duration = max(follow_up_duration, result.follow_up_meeting.duration_minutes)
                follow_up_confidence_total += result.follow_up_meeting.confidence

        unique_decisions = list(dict.fromkeys(decisions))
        unique_blockers = list(dict.fromkeys(blockers))
        unique_open_questions = list(dict.fromkeys(open_questions))
        unique_follow_up_participants = list(dict.fromkeys(follow_up_participants))

        follow_up = first.follow_up_meeting.model_copy(
            update={
                "required": follow_up_required,
                "reason": (
                    "; ".join(part for part in follow_up_reason_parts if part)
                    if follow_up_required
                    else "Признаки необходимости follow-up не обнаружены"
                ),
                "participants": unique_follow_up_participants,
                "duration_minutes": follow_up_duration,
                "suggested_date_from": follow_up_date_from,
                "suggested_date_to": follow_up_date_to,
                "confidence": (
                    follow_up_confidence_total / max(1, sum(1 for item in message_results if item.follow_up_meeting.required))
                    if follow_up_required
                    else first.follow_up_meeting.confidence
                ),
            }
        )

        return first.model_copy(
            update={
                "meeting_summary": (
                    f"Обработано сообщений транскрипта: {len(message_results)} для встречи "
                    f"'{session.meeting_title}'. Извлечено action items: {len(action_items)}."
                ),
                "decisions": unique_decisions,
                "action_items": action_items,
                "blockers": unique_blockers,
                "open_questions": unique_open_questions,
                "follow_up_meeting": follow_up,
                "global_confidence": global_confidence_total / len(message_results),
            }
        )

    def _node_action_branch(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        if session.analysis_result is None:
            raise ConflictError("Отсутствует результат анализа")

        action_branch = self.branch_logic.action_items_branch(session.analysis_result)
        branch_counter.labels(step="action_items_branch", decision=action_branch.decision).inc()
        self.state_machine.transition(
            session,
            SessionStatus.ANALYZING,
            reason=action_branch.reason,
            step="action_items_branch",
            decision=action_branch.decision,
            input_snapshot=action_branch.payload,
        )
        self.session_service.save_session(session)
        return {
            "session": session,
            "action_route": "prepare_jira" if action_branch.decision == "go_to_jira_plan" else "follow_up_branch",
        }

    async def _node_prepare_jira(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        await self._prepare_jira_draft(session)
        self.session_service.save_session(session)
        return {"session": session}

    def _node_follow_up_branch(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        if session.analysis_result is None:
            raise ConflictError("Отсутствует результат анализа")

        follow_up_branch = self.branch_logic.follow_up_branch(session.analysis_result)
        branch_counter.labels(step="follow_up_branch", decision=follow_up_branch.decision).inc()
        self.state_machine.transition(
            session,
            SessionStatus.ANALYZING,
            reason=follow_up_branch.reason,
            step="follow_up_branch",
            decision=follow_up_branch.decision,
        )
        self.session_service.save_session(session)
        return {
            "session": session,
            "follow_up_route": "prepare_calendar"
            if follow_up_branch.decision == "go_to_calendar_plan"
            else "confidence_branch",
        }

    async def _node_prepare_calendar(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        await self._prepare_calendar_draft(session)
        self.session_service.save_session(session)
        return {"session": session}

    def _node_confidence_branch(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        if session.analysis_result is None:
            raise ConflictError("Отсутствует результат анализа")

        confidence_branch = self.branch_logic.confidence_branch(session.analysis_result)
        branch_counter.labels(step="confidence_branch", decision=confidence_branch.decision).inc()

        if confidence_branch.decision == "await_review":
            self.state_machine.transition(
                session,
                SessionStatus.AWAITING_REVIEW,
                reason=confidence_branch.reason,
                step="confidence_branch",
                decision="await_human_review",
                input_snapshot=confidence_branch.payload,
            )
        else:
            self.state_machine.transition(
                session,
                SessionStatus.AWAITING_CONFIRMATION,
                reason=confidence_branch.reason,
                step="confidence_branch",
                decision="await_human_confirmation",
                input_snapshot=confidence_branch.payload,
            )

        self.session_service.save_session(session)
        return {"session": session}

    async def _node_persist(self, state: OrchestrationGraphState) -> OrchestrationGraphState:
        session = state["session"]
        self.session_service.save_session(session)
        await self._save_to_mcp_session(session)
        await self._audit(
            session.session_id,
            "info",
            "Анализ завершён",
            {
                "status": session.status.value,
                "action_items": len(session.analysis_result.action_items if session.analysis_result else []),
            },
        )
        return {"session": session}

    def _route_action_branch(self, state: OrchestrationGraphState) -> str:
        return state.get("action_route", "follow_up_branch")

    def _route_follow_up_branch(self, state: OrchestrationGraphState) -> str:
        return state.get("follow_up_route", "confidence_branch")

    async def confirm_actions(self, session_id: UUID, payload: ConfirmActionsPayload) -> SessionState:
        session = self.session_service.get_session(session_id)

        if session.status == SessionStatus.AWAITING_REVIEW:
            self._apply_human_decisions(
                session=session,
                resolutions=payload.decision_resolutions,
                create_jira_issues=payload.create_jira_issues,
                create_follow_up_meeting=payload.create_follow_up_meeting,
            )
            self._mirror_analysis_summary(session)
            self._mirror_confirmed_actions(
                session=session,
                create_jira_issues=payload.create_jira_issues,
                create_follow_up_meeting=payload.create_follow_up_meeting,
            )
            self.state_machine.transition(
                session,
                SessionStatus.COMPLETED,
                reason="Сессия подтверждена в review-режиме; решения отражены в сессии",
                step="execute_tools",
                decision="completed_review_mode",
            )
            self.session_service.save_session(session)
            await self._save_to_mcp_session(session)
            await self._audit(
                session_id,
                "info",
                "Подтверждение в review-режиме завершено",
                {"results": len(session.tool_execution_results)},
            )
            return self.session_service.get_session(session_id)

        if session.status != SessionStatus.AWAITING_CONFIRMATION:
            raise ConflictError(
                "Сессия не находится в статусе ожидания подтверждения",
                {"status": session.status.value},
            )

        self.state_machine.transition(
            session,
            SessionStatus.EXECUTING_TOOLS,
            reason="Пользователь подтвердил выполнение черновика",
            step="execute_tools",
            decision="started",
            input_snapshot=payload.model_dump(mode="json"),
        )
        self._apply_human_decisions(
            session=session,
            resolutions=payload.decision_resolutions,
            create_jira_issues=payload.create_jira_issues,
            create_follow_up_meeting=payload.create_follow_up_meeting,
        )
        self._mirror_analysis_summary(session)
        self._mirror_confirmed_actions(
            session=session,
            create_jira_issues=payload.create_jira_issues,
            create_follow_up_meeting=payload.create_follow_up_meeting,
        )

        self.state_machine.transition(
            session,
            SessionStatus.COMPLETED,
            reason="Подтверждённые решения отражены в сессии",
            step="execute_tools",
            decision="completed",
        )

        self.session_service.save_session(session)
        await self._save_to_mcp_session(session)
        await self._audit(
            session_id,
            "info",
            "Отражение решений завершено",
            {"results": len(session.tool_execution_results)},
        )
        return self.session_service.get_session(session_id)

    def _mirror_analysis_summary(self, session: SessionState) -> None:
        if session.analysis_result is None:
            return

        tool_calls_counter.labels(tool="session.mirror_analysis").inc()
        session.tool_execution_results.append(
            ToolExecutionResult(
                tool_name="session.mirror_analysis",
                status="mirrored",
                payload={
                    "meeting_summary": session.analysis_result.meeting_summary,
                    "decisions": session.analysis_result.decisions,
                    "action_items_count": len(session.analysis_result.action_items),
                    "follow_up_required": session.analysis_result.follow_up_meeting.required,
                },
            )
        )

    def _mirror_confirmed_actions(
        self,
        session: SessionState,
        create_jira_issues: bool,
        create_follow_up_meeting: bool,
    ) -> None:
        if create_jira_issues:
            for issue in session.proposed_jira_issues:
                if issue.duplicate_candidate:
                    tool_calls_counter.labels(tool="session.mirror_jira_issue").inc()
                    session.tool_execution_results.append(
                        ToolExecutionResult(
                            tool_name="session.mirror_jira_issue",
                            status="skipped_duplicate",
                            payload={
                                "project_id": session.project_id,
                                "title": issue.title,
                                "duplicate_issue_key": issue.duplicate_issue_key,
                                "duplicate_issue_url": issue.duplicate_issue_url,
                            },
                        )
                    )
                    continue

                self.output_validator.validate_jira_issue(issue, session)
                tool_calls_counter.labels(tool="session.mirror_jira_issue").inc()
                session.tool_execution_results.append(
                    ToolExecutionResult(
                        tool_name="session.mirror_jira_issue",
                        status="mirrored",
                        payload={
                            "project_id": session.project_id,
                            "title": issue.title,
                            "description": issue.description,
                            "assignee": issue.assignee,
                            "due_date": issue.due_date.isoformat() if issue.due_date else None,
                            "priority": issue.priority,
                            "issue_type": issue.issue_type,
                            "labels": issue.labels,
                        },
                    )
                )

        if create_follow_up_meeting:
            event = session.proposed_follow_up_event
            if event and event.required:
                self.output_validator.validate_event(event, session)
                tool_calls_counter.labels(tool="session.mirror_follow_up_event").inc()
                session.tool_execution_results.append(
                    ToolExecutionResult(
                        tool_name="session.mirror_follow_up_event",
                        status="mirrored",
                        payload=event.model_dump(mode="json"),
                    )
                )

    async def _prepare_jira_draft(self, session: SessionState) -> None:
        if not session.analysis_result:
            return

        session.proposed_jira_issues = []
        session.duplicate_candidates = []

        for index, action_item in enumerate(session.analysis_result.action_items):
            tool_calls_counter.labels(tool="jira.search_issues").inc()
            search_response = await self.mcp_client.call_tool(
                "jira.search_issues",
                {
                    "project_id": session.project_id,
                    "query": action_item.title,
                    "limit": 5,
                },
            )
            issues = search_response["issues"]
            duplicate = issues[0] if issues else None

            proposed = ProposedJiraIssue(
                title=action_item.title,
                description=action_item.description,
                assignee=action_item.assignee_email,
                due_date=action_item.due_date,
                priority=action_item.priority,
                issue_type=action_item.issue_type,
                labels=action_item.labels,
            )

            if duplicate:
                proposed.duplicate_candidate = True
                proposed.duplicate_reason = "Похожая задача уже существует"
                proposed.duplicate_issue_key = duplicate["key"]
                proposed.duplicate_issue_url = duplicate["url"]
                session.duplicate_candidates.append(
                    DuplicateCandidate(
                        action_item_title=action_item.title,
                        issue_key=duplicate["key"],
                        issue_url=duplicate["url"],
                        reason="jira.search_issues нашёл похожую задачу",
                    )
                )

            session.proposed_jira_issues.append(proposed)

            if not proposed.duplicate_candidate and proposed.assignee is None:
                options = [
                    HumanDecisionOption(
                        option_id=f"participant:{participant.name}:{participant.email}",
                        label=f"{participant.name} ({participant.email})",
                        value=str(participant.email),
                    )
                    for participant in session.participants
                    if participant.email
                ]
                session.human_decision_requests.append(
                    HumanDecisionRequest(
                        decision_id=f"jira_assignee:{index}",
                        kind="jira_assignee",
                        message=f"Выберите исполнителя для задачи '{proposed.title}'",
                        options=options,
                        allow_custom_input=True,
                        required=True,
                        context={"issue_index": index, "issue_title": proposed.title},
                    )
                )

    async def _prepare_calendar_draft(self, session: SessionState) -> None:
        if not session.analysis_result:
            return

        suggestion = session.analysis_result.follow_up_meeting
        if not suggestion.required:
            return

        participants = [item.strip() for item in suggestion.participants if item and item.strip()]
        if not participants:
            participants = [
                str(participant.email).strip()
                for participant in session.participants
                if participant.email and str(participant.email).strip()
            ]
        participants = list(dict.fromkeys(participants))

        if isinstance(session.meeting_date, datetime):
            date_from = session.meeting_date + timedelta(days=1)
        else:
            date_from = datetime.combine(session.meeting_date + timedelta(days=1), datetime.min.time()).replace(
                tzinfo=UTC
            )

        date_to = date_from + timedelta(days=7)
        if not participants:
            session.proposed_follow_up_event = ProposedFollowUpEvent(
                required=True,
                title=suggestion.title,
                description=suggestion.reason,
                participants=[],
                duration_minutes=suggestion.duration_minutes,
                location="Онлайн",
                reason="Участники отсутствуют; перед поиском слотов требуется ручной выбор участников",
            )
            options = [
                HumanDecisionOption(
                    option_id=f"participant:{participant.name}:{participant.email}",
                    label=f"{participant.name} ({participant.email})",
                    value=str(participant.email),
                )
                for participant in session.participants
                if participant.email
            ]
            session.human_decision_requests.append(
                HumanDecisionRequest(
                    decision_id="calendar_participants:follow_up",
                    kind="calendar_participants",
                    message="Выберите участников follow-up или укажите email вручную через запятую",
                    options=options,
                    allow_custom_input=True,
                    required=True,
                    context={"meeting_title": suggestion.title},
                )
            )
            session.human_decision_requests.append(
                HumanDecisionRequest(
                    decision_id="calendar_slot:follow_up",
                    kind="calendar_slot",
                    message="Укажите слот follow-up в формате 'start|end' (ISO datetime)",
                    options=[
                        HumanDecisionOption(
                            option_id="range_hint",
                            label=f"Рекомендуемый диапазон: {date_from.date().isoformat()} .. {date_to.date().isoformat()}",
                            value="",
                        )
                    ],
                    allow_custom_input=True,
                    required=True,
                    context={"meeting_title": suggestion.title},
                )
            )
            return

        tool_calls_counter.labels(tool="calendar.find_slots").inc()
        slots: list[dict[str, str]] = []
        try:
            slot_response = await self.mcp_client.call_tool(
                "calendar.find_slots",
                {
                    "participants": participants,
                    "duration_minutes": suggestion.duration_minutes,
                    "date_from": date_from.isoformat(),
                    "date_to": date_to.isoformat(),
                },
            )
            slots = slot_response["slots"]
        except Exception as exc:
            session.errors.append(
                {
                    "error_code": "CALENDAR_SLOT_SEARCH_FAILED",
                    "message": "Не удалось автоматически подобрать слоты календаря",
                    "details": {"reason": str(exc)},
                }
            )

        if slots:
            first = slots[0]
            session.proposed_follow_up_event = ProposedFollowUpEvent(
                required=True,
                title=suggestion.title,
                description=suggestion.reason,
                participants=participants,
                duration_minutes=suggestion.duration_minutes,
                start_at=datetime.fromisoformat(first["start_at"]),
                end_at=datetime.fromisoformat(first["end_at"]),
                location="Онлайн",
                reason=suggestion.reason,
            )
            slot_options = [
                HumanDecisionOption(
                    option_id=f"slot:{idx}",
                    label=f"{item['start_at']} -> {item['end_at']}",
                    value=f"{item['start_at']}|{item['end_at']}",
                )
                for idx, item in enumerate(slots)
            ]
            session.human_decision_requests.append(
                HumanDecisionRequest(
                    decision_id="calendar_slot:follow_up",
                    kind="calendar_slot",
                    message="Выберите слот для follow-up встречи или укажите значение вручную",
                    options=slot_options,
                    allow_custom_input=True,
                    required=True,
                    context={"meeting_title": suggestion.title},
                )
            )
        else:
            session.proposed_follow_up_event = ProposedFollowUpEvent(
                required=True,
                title=suggestion.title,
                description=suggestion.reason,
                participants=participants,
                duration_minutes=suggestion.duration_minutes,
                location="Онлайн",
                reason="Свободные слоты не найдены, требуется ручное планирование",
            )
            date_from = suggestion.suggested_date_from.isoformat() if suggestion.suggested_date_from else ""
            date_to = suggestion.suggested_date_to.isoformat() if suggestion.suggested_date_to else ""
            session.human_decision_requests.append(
                HumanDecisionRequest(
                    decision_id="calendar_slot:follow_up",
                    kind="calendar_slot",
                    message="Автоматически слоты не найдены. Укажите слот вручную (start|end).",
                    options=[
                        HumanDecisionOption(
                            option_id="range_hint",
                            label=f"Рекомендуемый диапазон: {date_from} .. {date_to}",
                            value="",
                        )
                    ],
                    allow_custom_input=True,
                    required=True,
                    context={"meeting_title": suggestion.title},
                )
            )

    def _apply_human_decisions(
        self,
        session: SessionState,
        resolutions: list[HumanDecisionResolution],
        create_jira_issues: bool,
        create_follow_up_meeting: bool,
    ) -> None:
        required_requests = {
            request.decision_id: request
            for request in session.human_decision_requests
            if request.required
            and (
                (request.kind == "jira_assignee" and create_jira_issues)
                or (request.kind == "calendar_slot" and create_follow_up_meeting)
                or (request.kind == "calendar_participants" and create_follow_up_meeting)
            )
        }
        resolved_map = {resolution.decision_id: resolution for resolution in resolutions}

        missing = [decision_id for decision_id in required_requests if decision_id not in resolved_map]
        if missing:
            raise ConflictError(
                "Перед выполнением инструментов требуется решение человека",
                {"missing_decisions": missing},
            )

        for decision_id, request in required_requests.items():
            resolution = resolved_map[decision_id]
            selected_value = None
            if resolution.selected_option_id:
                selected_option = next(
                    (option for option in request.options if option.option_id == resolution.selected_option_id),
                    None,
                )
                if selected_option is None:
                    raise ConflictError(
                        "Для решения выбран неизвестный вариант",
                        {"decision_id": decision_id, "option_id": resolution.selected_option_id},
                    )
                selected_value = selected_option.value

            if resolution.custom_value:
                selected_value = resolution.custom_value.strip()

            if not selected_value:
                raise ConflictError(
                    "Для решения требуется значение",
                    {"decision_id": decision_id},
                )

            if request.kind == "jira_assignee":
                issue_index = int(request.context["issue_index"])
                if issue_index >= len(session.proposed_jira_issues):
                    raise ConflictError("Некорректный индекс задачи в контексте решения", {"decision_id": decision_id})
                session.proposed_jira_issues[issue_index].assignee = selected_value
                continue

            if request.kind == "calendar_slot":
                if session.proposed_follow_up_event is None:
                    raise ConflictError("Отсутствует черновик события календаря", {"decision_id": decision_id})
                parts = selected_value.split("|")
                if len(parts) != 2:
                    raise ConflictError(
                        "Значение слота должно быть в формате 'start|end'",
                        {"decision_id": decision_id},
                    )
                start_at = datetime.fromisoformat(parts[0])
                end_at = datetime.fromisoformat(parts[1])
                session.proposed_follow_up_event.start_at = start_at
                session.proposed_follow_up_event.end_at = end_at
                continue

            if request.kind == "calendar_participants":
                if session.proposed_follow_up_event is None:
                    raise ConflictError("Отсутствует черновик события календаря", {"decision_id": decision_id})
                normalized = selected_value.replace(";", ",")
                parsed = [item.strip() for item in normalized.split(",") if item.strip()]
                if not parsed:
                    raise ConflictError(
                        "Нужно указать хотя бы одного участника",
                        {"decision_id": decision_id},
                    )
                session.proposed_follow_up_event.participants = parsed
                continue

        session.human_decision_resolutions = resolutions

    async def _save_to_mcp_session(self, session: SessionState) -> None:
        tool_calls_counter.labels(tool="session.save").inc()
        await self.mcp_client.call_tool(
            "session.save",
            {
                "session_id": str(session.session_id),
                "state_payload": session.model_dump(mode="json"),
            },
        )

    async def _audit(self, session_id: UUID, level: str, message: str, payload: dict) -> None:
        tool_calls_counter.labels(tool="audit.log").inc()
        await self.mcp_client.call_tool(
            "audit.log",
            {
                "session_id": str(session_id),
                "level": level,
                "message": message,
                "payload": payload,
            },
        )
        self.session_service.add_log(session_id, level, message, payload)

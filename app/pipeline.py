"""Two-stage prompt improvement pipeline, gate logic, and merged mode."""

from __future__ import annotations

from app.llm.base import LLMCallMeta
from app.llm.router import LLMRouter
from app.prompts import (
    ANALYZE_PROMPT,
    PROMPT_VERSION,
    build_system_prompt,
    format_analyze_input,
    format_build_input,
    format_merge_input,
    merge_system_prompt,
)
from app.schemas import (
    AnalysisResult,
    BuildResult,
    ImproveClarificationResponse,
    ImproveMode,
    ImproveOkResponse,
    ImprovePassthroughResponse,
    MergedResult,
    ResponseMeta,
)

ImproveResponse = (
    ImproveOkResponse | ImproveClarificationResponse | ImprovePassthroughResponse
)


def analyze(
    query: str,
    router: LLMRouter,
    *,
    use_cache: bool = True,
    provider_name: str | None = None,
    allow_fallback: bool = True,
) -> tuple[AnalysisResult, LLMCallMeta]:
    """Run Stage 1 intent analysis on the raw query."""
    return router.complete_json(
        stage="analyze",
        system=ANALYZE_PROMPT,
        user=format_analyze_input(query),
        schema_cls=AnalysisResult,
        prompt_version=PROMPT_VERSION,
        use_cache=use_cache,
        provider_name=provider_name,
        allow_fallback=allow_fallback,
    )


def build(
    query: str,
    analysis: AnalysisResult,
    router: LLMRouter,
    *,
    answers: str | None = None,
    mode: ImproveMode = "default",
    use_cache: bool = True,
    provider_name: str | None = None,
    allow_fallback: bool = True,
) -> tuple[BuildResult, LLMCallMeta]:
    """Run Stage 2 prompt generation from the query, Stage 1 analysis, and optional answers."""
    return router.complete_json(
        stage=f"build:{mode}",
        system=build_system_prompt(mode),
        user=format_build_input(query, analysis, answers),
        schema_cls=BuildResult,
        prompt_version=PROMPT_VERSION,
        use_cache=use_cache,
        provider_name=provider_name,
        allow_fallback=allow_fallback,
    )


def _apply_gate(
    query: str,
    analysis: AnalysisResult,
    answers: str | None,
) -> ImproveClarificationResponse | ImprovePassthroughResponse | None:
    if analysis.complexity == "simple":
        return ImprovePassthroughResponse(improved_prompt=query, reason="simple query")
    has_answers = bool(answers and answers.strip())
    if analysis.ambiguity == "high" and not has_answers:
        return ImproveClarificationResponse(questions=analysis.clarifying_questions[:3])
    return None


def _to_ok_response(
    analysis: AnalysisResult,
    built_prompt: str,
    assumptions: list[str],
    meta: LLMCallMeta,
) -> ImproveOkResponse:
    return ImproveOkResponse(
        improved_prompt=built_prompt,
        assumptions=assumptions,
        analysis=analysis,
        meta=ResponseMeta(
            provider=meta.provider,
            model=meta.model,
            cached=meta.cached,
            prompt_version=meta.prompt_version,
        ),
    )


def improve_query(
    query: str,
    router: LLMRouter,
    *,
    answers: str | None = None,
    mode: ImproveMode = "default",
    merge_stages: bool = False,
    force_improve: bool = False,
    use_cache: bool = True,
    provider_name: str | None = None,
    allow_fallback: bool = True,
) -> ImproveResponse:
    """Run Stage 1 -> Gate -> Stage 2 (or merged single-call mode) and return API response."""
    if merge_stages:
        merged, meta = router.complete_json(
            stage=f"merge:{mode}",
            system=merge_system_prompt(mode),
            user=format_merge_input(query, answers),
            schema_cls=MergedResult,
            prompt_version=PROMPT_VERSION,
            use_cache=use_cache,
            provider_name=provider_name,
            allow_fallback=allow_fallback,
        )
        gated = None if force_improve else _apply_gate(query, merged.analysis, answers)
        if gated is not None:
            return gated
        if merged.improved_prompt:
            return _to_ok_response(
                merged.analysis,
                merged.improved_prompt,
                merged.assumptions,
                meta,
            )
        # If answers/force_improve bypassed gate and merged left prompt blank, finish Stage 2.
        built, build_meta = build(
            query,
            merged.analysis,
            router,
            answers=answers,
            mode=mode,
            use_cache=use_cache,
            provider_name=provider_name,
            allow_fallback=allow_fallback,
        )
        return _to_ok_response(
            merged.analysis,
            built.improved_prompt,
            built.assumptions,
            build_meta,
        )

    analysis, _ = analyze(
        query,
        router,
        use_cache=use_cache,
        provider_name=provider_name,
        allow_fallback=allow_fallback,
    )
    gated = None if force_improve else _apply_gate(query, analysis, answers)
    if gated is not None:
        return gated

    built, meta = build(
        query,
        analysis,
        router,
        answers=answers,
        mode=mode,
        use_cache=use_cache,
        provider_name=provider_name,
        allow_fallback=allow_fallback,
    )
    return _to_ok_response(analysis, built.improved_prompt, built.assumptions, meta)

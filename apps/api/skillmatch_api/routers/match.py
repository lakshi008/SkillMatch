from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from core.config import get_settings
from ml.matching import METHODS, Profile
from ml.resume import ResumeParseError, extract_resume_text
from ml.skill_gap import skill_gap
from pipelines.skills.taxonomy import get_taxonomy
from pipelines.text import TECH_FAMILIES
from skillmatch_api.deps import get_state
from skillmatch_api.ratelimit import limiter
from skillmatch_api.schemas import MatchResponse, MatchResult, SkillGapRequest, SkillGapResponse
from skillmatch_api.state import AppState

router = APIRouter(tags=["matching"])


def normalise_skills(raw: list[str]) -> tuple[list[str], list[str]]:
    tax = get_taxonomy()
    known: list[str] = []
    unknown: list[str] = []
    for s in raw:
        s = s.strip()
        if not s:
            continue
        c = tax.canonical(s)
        (known if c else unknown).append(c or s)
    return sorted(set(known)), sorted(set(unknown))


@router.post(
    "/match",
    response_model=MatchResponse,
    summary="Rank jobs for a resume (PDF/DOCX) or a skill list, with explanations",
)
@limiter.limit(get_settings().match_rate_limit)
async def match(
    request: Request,
    file: UploadFile | None = File(
        None, description="Resume, PDF or DOCX. Processed in memory only."
    ),
    skills: str | None = Form(None, max_length=2000, description="Comma-separated skills"),
    method: str | None = Form(None),
    top_k: int = Form(20, ge=1, le=50),
    role_family: str | None = Form(None),
    remote_only: bool = Form(False),
    st: AppState = Depends(get_state),
) -> MatchResponse:
    if method and method not in METHODS:
        raise HTTPException(422, f"method must be one of {METHODS}")
    if role_family and role_family not in TECH_FAMILIES:
        raise HTTPException(422, "unknown role_family")
    text = ""
    extracted: list[str] = []
    if file is not None and file.filename:
        limit = get_settings().max_upload_mb * 1024 * 1024
        data = await file.read(limit + 1)
        if len(data) > limit:
            raise HTTPException(413, f"File is larger than {get_settings().max_upload_mb} MB")
        try:
            text = extract_resume_text(data, file.filename, file.content_type or "")
        except ResumeParseError as exc:
            raise HTTPException(422, str(exc)) from exc
        finally:
            del data  # the upload is never stored
        if st.extractor:
            extracted = [e.skill for e in st.extractor.extract(text)]
    typed = [s for s in (skills or "").split(",")]
    known, unknown = normalise_skills(typed + extracted)
    if not known and not text:
        raise HTTPException(422, "Provide a resume file or at least one recognised skill")
    profile = Profile(skills=known, text=text)
    chosen = method if method in st.engine.available_methods() else st.engine.default_method()
    results = st.engine.match(
        profile, method=chosen, top_k=top_k, role_family=role_family, remote_only=remote_only
    )
    notice = None
    if not st.engine.ready:
        notice = "No jobs are indexed yet. Run the data pipeline first."
    elif method and method != chosen:
        notice = f"'{method}' is not available yet, so '{chosen}' was used."
    del text
    return MatchResponse(
        profile_skills=known,
        unrecognised_skills=unknown,
        method=chosen,
        available_methods=st.engine.available_methods(),
        results=[MatchResult.model_validate(r) for r in results],
        notice=notice,
    )


@router.post(
    "/skill-gap",
    response_model=SkillGapResponse,
    summary="Rank missing skills by how many more jobs each one would unlock",
)
@limiter.limit("60/minute")
def gap(
    request: Request, body: SkillGapRequest, st: AppState = Depends(get_state)
) -> SkillGapResponse:
    if body.role_family and body.role_family not in TECH_FAMILIES:
        raise HTTPException(422, "unknown role_family")
    known, unknown = normalise_skills(body.skills)
    if not st.engine.ready or st.engine.corpus is None:
        return SkillGapResponse(
            role_family=body.role_family,
            threshold=body.threshold,
            jobs_considered=0,
            low_sample_warning=True,
            eligible_now=0,
            marginal=[],
            path=[],
            unrecognised_skills=unknown,
        )
    res = skill_gap(st.engine.corpus, known, body.role_family, threshold=body.threshold)
    return SkillGapResponse(**res, unrecognised_skills=unknown)

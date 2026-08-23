from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.db.models.candidate import CandidateProfile
from app.schemas.candidate import CandidateProfileRead, CandidateProfileUpsert

router = APIRouter(prefix="/profile", tags=["candidate-profile"])


@router.get("", response_model=CandidateProfileRead)
async def get_profile(current_user: CurrentUser, db: DbSession) -> CandidateProfileRead:
    profile = await db.get(CandidateProfile, current_user.id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate profile not created")
    return profile


@router.put("", response_model=CandidateProfileRead)
async def upsert_profile(
    payload: CandidateProfileUpsert,
    current_user: CurrentUser,
    db: DbSession,
) -> CandidateProfileRead:
    profile = await db.get(CandidateProfile, current_user.id)
    values = payload.model_dump()

    if profile is None:
        profile = CandidateProfile(user_id=current_user.id, **values)
        db.add(profile)
    else:
        for field, value in values.items():
            setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return profile

from pydantic import BaseModel, ConfigDict


class SkillBase(BaseModel):
    nom: str


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    nom: str | None = None


class SkillResponse(SkillBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class MemberSkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    member_id: str
    skill_id: int

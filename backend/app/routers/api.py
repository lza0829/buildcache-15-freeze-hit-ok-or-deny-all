from __future__ import annotations
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services import build as S

router = APIRouter()


class ChangeIn(BaseModel):
    工程ID: int = 1
    路径: str
    摘要: str


class HitIn(BaseModel):
    工程ID: int = 1
    键摘要: str
    强制未命中: bool = False


class InvalidateIn(BaseModel):
    工程ID: int = 1
    条目ID: int | None = None
    键摘要: str | None = None


class PolicyIn(BaseModel):
    上限条数: int | None = None
    TTL分钟: int | None = None
    自动作废: str | None = None
    冻结: str | None = None
    坏纹处置: Literal["隔离", "硬删"] | None = None


class HalfStartIn(BaseModel):
    工程ID: int = 1
    目标键: str


class HalfFinishIn(BaseModel):
    半编ID: int
    成功: bool = True


class VerifyIn(BaseModel):
    工程ID: int = 1
    投影: str


class FpIn(BaseModel):
    工程ID: int = 1
    指纹: str


class BadBlobIn(BaseModel):
    工程ID: int = 1
    键摘要: str
    指纹: str = ""
    缘由: str = "校验失败"


@router.get("/总览")
def overview(工程ID: int = 1):
    return S.overview(工程ID)


@router.get("/工程册")
def projects():
    return {"列表": S.list_projects()}


@router.get("/模块")
def modules(工程ID: int = 1):
    return {"列表": S.list_modules(工程ID)}


@router.get("/变更加")
def changes(工程ID: int = 1):
    return {"列表": S.list_changes(工程ID)}


@router.post("/变更加")
def add_change(body: ChangeIn):
    return S.add_change(body.工程ID, body.路径, body.摘要)


@router.get("/编译队")
def jobs(工程ID: int = 1):
    return {"列表": S.list_jobs(工程ID)}


@router.get("/缓存格")
def cache(工程ID: int = 1, 键摘要: str | None = None, 态: str | None = None):
    return {"列表": S.list_cache(工程ID, 键摘要, 态)}


@router.get("/产物纹")
def arts(工程ID: int = 1, 键摘要: str | None = None, 指纹: str | None = None, 仅坏纹: bool = False):
    return {"列表": S.list_artifacts(工程ID, 键摘要, 指纹, 仅坏纹)}


@router.get("/坏纹簿")
def bad_blobs(工程ID: int = 1, 键摘要: str | None = None):
    return {"列表": S.list_bad_blobs(工程ID, 键摘要)}


@router.post("/坏纹处置")
def bad_blob_dispose(body: BadBlobIn):
    return S.dispose_bad_blob(body.工程ID, body.键摘要, body.指纹, body.缘由)


@router.get("/策钉页")
def policy_get():
    return S.get_policy()


@router.post("/策钉页")
def policy_set(body: PolicyIn):
    return S.set_policy(
        max_entries=body.上限条数,
        ttl_min=body.TTL分钟,
        auto_invalidate=body.自动作废,
        freeze=body.冻结,
        bad_blob_policy=body.坏纹处置,
    )  # keys map inside service


@router.post("/命中判")
def hit(body: HitIn):
    return S.decide_hit(body.工程ID, body.键摘要, body.强制未命中)


@router.post("/作废手")
def inv(body: InvalidateIn):
    return S.invalidate(body.工程ID, body.条目ID, body.键摘要)


@router.get("/半编途")
def half_list(工程ID: int = 1):
    return {"列表": S.list_inflight(工程ID)}


@router.post("/半编途/起")
def half_start(body: HalfStartIn):
    return S.start_half(body.工程ID, body.目标键)


@router.post("/半编途/收")
def half_finish(body: HalfFinishIn):
    return S.finish_half(body.半编ID, body.成功)


@router.get("/台账读")
def events(工程ID: int = 1):
    return {"列表": S.list_events(工程ID)}


@router.get("/对照屏")
def verify(工程ID: int = 1):
    return S.get_verify(工程ID)


@router.post("/对照屏")
def verify_set(body: VerifyIn):
    return S.set_verify(body.工程ID, body.投影)


@router.post("/指纹核")
def fp(body: FpIn):
    return S.fingerprint_check(body.工程ID, body.指纹)

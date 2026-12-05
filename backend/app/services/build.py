from __future__ import annotations
from app.db import db
from app.services.common import now, row, rows

STATE_VALID = "有效"
STATE_QUARANTINE = "检疫"
POLICY_QUARANTINE = "隔离"
POLICY_DELETE = "硬删"
BAD_POLICIES = {POLICY_QUARANTINE, POLICY_DELETE}


def overview(project_id: int = 1) -> dict:
    with db() as conn:
        p = row(conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone())
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        depth = conn.execute(
            "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["c"]
        size = conn.execute(
            "SELECT COALESCE(SUM(size_kb),0) AS s FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["s"]
        return {"工程": p, "策钉": pol, "有效条数": depth, "占用KB": size}


def list_projects() -> list[dict]:
    with db() as conn:
        return rows(conn.execute("SELECT * FROM projects ORDER BY id").fetchall())


def list_modules(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM modules WHERE project_id=? ORDER BY id", (project_id,)
            ).fetchall()
        )


def list_changes(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM changes WHERE project_id=? ORDER BY id DESC LIMIT 40",
                (project_id,),
            ).fetchall()
        )


def add_change(project_id: int, path: str, digest: str) -> dict:
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO changes(project_id, path, digest, state, at) VALUES (?,?,?,?,?)",
            (project_id, path, digest, "待编", now()),
        )
        cid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "变更", f"{path}:{digest}", now()),
        )
        return row(conn.execute("SELECT * FROM changes WHERE id=?", (cid,)).fetchone())


def list_jobs(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM jobs WHERE project_id=? ORDER BY id DESC LIMIT 40",
                (project_id,),
            ).fetchall()
        )


def list_cache(project_id: int, key: str | None = None, state: str | None = None) -> list[dict]:
    where = ["project_id=?"]
    args: list = [project_id]
    if key:
        where.append("key_digest=?")
        args.append(key)
    if state:
        where.append("state=?")
        args.append(state)
    sql = "SELECT * FROM cache_entries WHERE " + " AND ".join(where) + " ORDER BY id"
    with db() as conn:
        return rows(conn.execute(sql, args).fetchall())


def list_artifacts(
    project_id: int, key: str | None = None, fp: str | None = None, bad_only: bool = False
) -> list[dict]:
    where = ["a.project_id=?"]
    args: list = [project_id]
    if fp:
        where.append("a.fingerprint=?")
        args.append(fp)
    if key:
        where.append("(c.key_digest=? OR b.key_digest=?)")
        args.extend([key, key])
    if bad_only:
        where.append("b.id IS NOT NULL")
    sql = (
        "SELECT a.*, c.key_digest AS key_digest, b.id AS bad_id, b.state AS bad_mark "
        "FROM artifacts a "
        "LEFT JOIN cache_entries c ON c.artifact_fp=a.fingerprint AND c.project_id=a.project_id "
        "LEFT JOIN bad_blobs b ON b.fingerprint=a.fingerprint AND b.project_id=a.project_id "
        "WHERE " + " AND ".join(where) + " ORDER BY a.id DESC LIMIT 40"
    )
    with db() as conn:
        return rows(conn.execute(sql, args).fetchall())


def get_policy() -> dict:
    with db() as conn:
        return row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())


def set_policy(**kwargs) -> dict:
    allowed = {"max_entries", "ttl_min", "auto_invalidate", "freeze", "bad_blob_policy"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if "bad_blob_policy" in fields and fields["bad_blob_policy"] not in BAD_POLICIES:
        return get_policy()
    if not fields:
        return get_policy()
    sets = ", ".join(f"{k}=?" for k in fields)
    with db() as conn:
        conn.execute(f"UPDATE policy SET {sets} WHERE id=1", tuple(fields.values()))
        if "bad_blob_policy" in fields:
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (1, '坏纹听法', ?, ?)",
                (f"坏纹处置听法拨为 {fields['bad_blob_policy']}", now()),
            )
        else:
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (1, '策钉', ?, ?)",
                (str(fields), now()),
            )
        return row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())


def decide_hit(project_id: int, key_digest: str, force_miss: bool = False) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒裁", "命中": "否", "说明": "策钉冻结中"}
        # 坏纹处置权威：坏纹簿在册的键不得再按健康命中，且不得重生有效行
        bad = row(
            conn.execute(
                "SELECT * FROM bad_blobs WHERE project_id=? AND key_digest=? ORDER BY id DESC LIMIT 1",
                (project_id, key_digest),
            ).fetchone()
        )
        if bad:
            conn.execute(
                "INSERT INTO jobs(project_id, change_id, kind, state, cache_hit, at) VALUES (?,?,?,?,?,?)",
                (project_id, None, "命中判", "坏纹拒裁", "否", now()),
            )
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
                (
                    project_id,
                    "坏纹拒裁",
                    f"{key_digest} 已按{bad['policy']}处置({bad['state']})，不计健康命中",
                    now(),
                ),
            )
            return {
                "结果": "坏纹拒裁",
                "命中": "否",
                "说明": f"该键坏纹在簿，处置={bad['policy']}/{bad['state']}，不加击次、不落新格",
            }
        ent = row(
            conn.execute(
                "SELECT * FROM cache_entries WHERE project_id=? AND key_digest=? AND state='有效'",
                (project_id, key_digest),
            ).fetchone()
        )
        hit = bool(ent) and not force_miss
        cur = conn.execute(
            "INSERT INTO jobs(project_id, change_id, kind, state, cache_hit, at) VALUES (?,?,?,?,?,?)",
            (project_id, None, "命中判", "完成", "是" if hit else "否", now()),
        )
        jid = cur.lastrowid
        if hit:
            conn.execute(
                "UPDATE cache_entries SET hits=hits+1 WHERE id=?", (ent["id"],)
            )
            detail = f"命中 {key_digest}"
        else:
            fp = f"fp-{key_digest[-4:]}-{jid}"
            size = 100 + (jid % 50)
            depth = conn.execute(
                "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
                (project_id,),
            ).fetchone()["c"]
            if depth >= int(pol["max_entries"]):
                oldest = conn.execute(
                    "SELECT id FROM cache_entries WHERE project_id=? AND state='有效' ORDER BY id LIMIT 1",
                    (project_id,),
                ).fetchone()
                if oldest:
                    conn.execute(
                        "UPDATE cache_entries SET state='驱逐' WHERE id=?", (oldest["id"],)
                    )
            conn.execute(
                "INSERT INTO cache_entries(project_id, key_digest, artifact_fp, size_kb, hits, state, at) VALUES (?,?,?,?,0,'有效',?)",
                (project_id, key_digest, fp, size, now()),
            )
            conn.execute(
                "INSERT INTO artifacts(project_id, job_id, name, fingerprint, size_kb, at) VALUES (?,?,?,?,?,?)",
                (project_id, jid, f"out-{jid}.o", fp, size, now()),
            )
            detail = f"未命中落缓存 {key_digest}"
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "命中判", detail, now()),
        )
        return {
            "结果": "完成",
            "命中": "是" if hit else "否",
            "任务ID": jid,
            "说明": detail,
        }


def invalidate(project_id: int, entry_id: int | None = None, key_digest: str | None = None) -> dict:
    with db() as conn:
        if entry_id:
            conn.execute(
                "UPDATE cache_entries SET state='作废' WHERE id=? AND project_id=?",
                (entry_id, project_id),
            )
            target = f"id={entry_id}"
        elif key_digest:
            conn.execute(
                "UPDATE cache_entries SET state='作废' WHERE key_digest=? AND project_id=? AND state='有效'",
                (key_digest, project_id),
            )
            target = key_digest
        else:
            return {"结果": "失败", "说明": "缺目标"}
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "作废", target, now()),
        )
        return {"结果": "完成", "目标": target}


def list_bad_blobs(project_id: int, key: str | None = None) -> list[dict]:
    where = ["project_id=?"]
    args: list = [project_id]
    if key:
        where.append("key_digest=?")
        args.append(key)
    sql = "SELECT * FROM bad_blobs WHERE " + " AND ".join(where) + " ORDER BY id DESC LIMIT 50"
    with db() as conn:
        return rows(conn.execute(sql, args).fetchall())


def dispose_bad_blob(project_id: int, key_digest: str, fingerprint: str, reason: str = "校验失败") -> dict:
    """校验失败确认后，按策钉页坏纹处置听法执行唯一处置权威。"""
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        mode = pol.get("bad_blob_policy") or POLICY_QUARANTINE
        if mode not in BAD_POLICIES:
            mode = POLICY_QUARANTINE
        t = now()
        ent = row(
            conn.execute(
                "SELECT * FROM cache_entries WHERE project_id=? AND key_digest=? ORDER BY id DESC LIMIT 1",
                (project_id, key_digest),
            ).fetchone()
        )
        fp = fingerprint or (ent.get("artifact_fp") if ent else "")
        if mode == POLICY_QUARANTINE:
            # 隔离检疫：缓存格与产物纹改成检疫态，行迹保留可核
            if ent:
                conn.execute(
                    "UPDATE cache_entries SET state=? WHERE id=?",
                    (STATE_QUARANTINE, ent["id"]),
                )
            conn.execute(
                "UPDATE artifacts SET state=? WHERE project_id=? AND fingerprint=?",
                (STATE_QUARANTINE, project_id, fp),
            )
            bad_state = STATE_QUARANTINE
            detail = f"{reason}：{key_digest}/{fp} 隔离检疫，停止健康命中但保留行迹"
        else:
            # 当场硬删：缓存格与产物纹旧行物理删除，坏纹簿留墓碑行迹
            if ent:
                conn.execute(
                    "DELETE FROM cache_entries WHERE project_id=? AND key_digest=?",
                    (project_id, key_digest),
                )
            conn.execute(
                "DELETE FROM artifacts WHERE project_id=? AND fingerprint=?",
                (project_id, fp),
            )
            bad_state = "已硬删"
            detail = f"{reason}：{key_digest}/{fp} 当场硬删，缓存格与产物纹旧行不可再命中"
        cur = conn.execute(
            "INSERT INTO bad_blobs(project_id, key_digest, fingerprint, policy, state, detail, at) "
            "VALUES (?,?,?,?,?,?,?)",
            (project_id, key_digest, fp, mode, bad_state, detail, t),
        )
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "坏纹处置", detail, t),
        )
        return {
            "结果": "完成",
            "坏纹ID": cur.lastrowid,
            "听法": mode,
            "处置态": bad_state,
            "键摘要": key_digest,
            "指纹": fp,
            "说明": detail,
        }


def start_half(project_id: int, target: str) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        snap = f"max={pol['max_entries']};ttl={pol['ttl_min']}"
        cur = conn.execute(
            "INSERT INTO inflight(project_id, kind, target, state, policy_snap, at) VALUES (?,?,?,?,?,?)",
            (project_id, "半编", target, "进行中", snap, now()),
        )
        return {"结果": "已起", "半编ID": cur.lastrowid, "策钉快照": snap}


def finish_half(half_id: int, success: bool = True) -> dict:
    with db() as conn:
        h = row(conn.execute("SELECT * FROM inflight WHERE id=?", (half_id,)).fetchone())
        if not h or h["state"] != "进行中":
            return {"结果": "失败", "说明": "无进行中半编"}
        state = "成功" if success else "失败"
        conn.execute("UPDATE inflight SET state=? WHERE id=?", (state, half_id))
        if not success:
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
                (h["project_id"], "半编失败", h["target"], now()),
            )
            return {"结果": "完成", "半编态": state}
        project_id = h["project_id"]
        target = h["target"]
    decide = decide_hit(project_id, target, force_miss=True)
    return {"结果": "完成", "半编态": state, "收口": decide}


def list_inflight(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM inflight WHERE project_id=? ORDER BY id DESC LIMIT 20",
                (project_id,),
            ).fetchall()
        )


def list_events(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM events WHERE project_id=? ORDER BY id DESC LIMIT 50",
                (project_id,),
            ).fetchall()
        )


def get_verify(project_id: int) -> dict:
    with db() as conn:
        proj = row(
            conn.execute(
                "SELECT * FROM verify_proj WHERE project_id=? ORDER BY id DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        )
        depth = conn.execute(
            "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["c"]
        quarantined = conn.execute(
            "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='检疫'",
            (project_id,),
        ).fetchone()["c"]
        bad_rows = conn.execute(
            "SELECT policy, state, COUNT(*) AS c FROM bad_blobs WHERE project_id=? GROUP BY policy, state",
            (project_id,),
        ).fetchall()
        bad_summary = [dict(x) for x in bad_rows]
        deleted = sum(r["c"] for r in bad_rows if r["state"] == "已硬删")
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        measured = f"有效{depth}条/上限{pol['max_entries']}"
        explain = []
        if quarantined:
            explain.append(f"{quarantined} 条检疫中，不计入有效深度（隔离听法）")
        if deleted:
            explain.append(f"{deleted} 条已硬删，旧行不残留（硬删听法）")
        return {
            "投影": proj,
            "实测": measured,
            "深度": depth,
            "上限": pol["max_entries"],
            "检疫条数": quarantined,
            "硬删条数": deleted,
            "坏纹簿": bad_summary,
            "深度解释": "；".join(explain) if explain else "无坏纹处置，深度未受影响",
            "坏纹听法": pol.get("bad_blob_policy", POLICY_QUARANTINE),
        }


def set_verify(project_id: int, projection: str) -> dict:
    with db() as conn:
        conn.execute(
            "INSERT INTO verify_proj(project_id, kind, projection, at) VALUES (?,?,?,?)",
            (project_id, "缓存深度", projection, now()),
        )
        return get_verify(project_id)


def fingerprint_check(project_id: int, fingerprint: str) -> dict:
    with db() as conn:
        art = row(
            conn.execute(
                "SELECT * FROM artifacts WHERE project_id=? AND fingerprint=?",
                (project_id, fingerprint),
            ).fetchone()
        )
        cache = row(
            conn.execute(
                "SELECT * FROM cache_entries WHERE project_id=? AND artifact_fp=?",
                (project_id, fingerprint),
            ).fetchone()
        )
        bad = row(
            conn.execute(
                "SELECT * FROM bad_blobs WHERE project_id=? AND fingerprint=? ORDER BY id DESC LIMIT 1",
                (project_id, fingerprint),
            ).fetchone()
        )
        ok = bool(art) and bool(cache) and cache.get("state") == "有效"
        return {
            "结果": "一致" if ok else "不一致",
            "产物": art,
            "缓存格": cache,
            "坏纹簿": bad,
            "坏纹态": bad.get("state") if bad else "",
        }

import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Policy() {
  const [p, setP] = useState(null);
  const [msg, setMsg] = useState("");
  const load = async () => setP(await api.policy());
  useEffect(() => { load().catch(console.error); }, []);
  const save = async () => {
    const r = await api.setPolicy({
      上限条数: +p.max_entries,
      TTL分钟: +p.ttl_min,
      自动作废: p.auto_invalidate,
      冻结: p.freeze,
      坏纹处置: p.bad_blob_policy,
    });
    setP(r);
    setMsg(JSON.stringify(r, null, 2));
  };
  if (!p) return <div>加载中…</div>;
  return (
    <div>
      <h1>策钉页</h1>
      <p className="lead">缓存上限、TTL、自动作废、冻结，以及坏纹处置听法（校验失败后唯一处置权威）。</p>
      <div className="row">
        <label>上限条数<input type="number" value={p.max_entries} onChange={(e) => setP({ ...p, max_entries: e.target.value })} /></label>
        <label>TTL分钟<input type="number" value={p.ttl_min} onChange={(e) => setP({ ...p, ttl_min: e.target.value })} /></label>
        <label>自动作废
          <select value={p.auto_invalidate} onChange={(e) => setP({ ...p, auto_invalidate: e.target.value })}>
            <option>是</option><option>否</option>
          </select>
        </label>
        <label>冻结
          <select value={p.freeze} onChange={(e) => setP({ ...p, freeze: e.target.value })}>
            <option>否</option><option>是</option>
          </select>
        </label>
        <label className="bad-policy">坏纹处置听法
          <select value={p.bad_blob_policy || "隔离"} onChange={(e) => setP({ ...p, bad_blob_policy: e.target.value })}>
            <option value="隔离">隔离检疫（留行迹、停止健康命中）</option>
            <option value="硬删">当场硬删（旧行删净、坏纹簿留墓碑）</option>
          </select>
        </label>
        <button onClick={save}>保存</button>
      </div>
      <div className="panel">
        <strong>当前听法：{p.bad_blob_policy || "隔离"}</strong>
        <p className="lead" style={{ margin: "8px 0 0" }}>
          隔离档：校验失败后缓存格与产物纹标「检疫」，命中判对该键拒裁且不加击次，坏纹簿/台账留行迹。
          硬删档：校验失败后缓存格与产物纹旧行物理删除，旧键检索为空、命中判未命中，坏纹簿/台账仍留处置墓碑。
          同拍只有这一种处置权威，其它开关与旁读列表不能代替。
        </p>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}

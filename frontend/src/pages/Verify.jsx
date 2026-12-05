import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Verify() {
  const [v, setV] = useState(null);
  const [proj, setProj] = useState("深度正常可复用");
  const [badKey, setBadKey] = useState("dig-core-01");
  const [badFp, setBadFp] = useState("fp-a11");
  const [msg, setMsg] = useState("");
  const [badList, setBadList] = useState([]);
  const load = async () => {
    setV(await api.verify(1));
    setBadList((await api.badBlobs(1)).列表 || []);
  };
  useEffect(() => { load().catch(console.error); }, []);
  const save = async () => {
    const r = await api.setVerify({ 工程ID: 1, 投影: proj });
    setV(r);
    setMsg(JSON.stringify(r, null, 2));
  };
  // 校验失败确认：未点确认前态与成员保持不动；确认后按策钉页坏纹处置听法唯一处置
  const confirmFail = async () => {
    const r = await api.disposeBad({ 工程ID: 1, 键摘要: badKey, 指纹: badFp, 缘由: "verify-fail-jia" });
    setMsg(JSON.stringify(r, null, 2));
    await load();
  };
  return (
    <div>
      <h1>对照屏</h1>
      <p className="lead">投影文案与实测有效条数对照。校验失败确认后，坏纹按策钉页当前听法（{v?.坏纹听法 || "隔离"}）处置。</p>
      <div className="row">
        <label>投影文案<input value={proj} onChange={(e) => setProj(e.target.value)} style={{minWidth:280}} /></label>
        <button onClick={save}>写入投影</button>
        <button className="secondary" onClick={load}>刷新</button>
      </div>
      <div className="panel">
        <strong>校验失败夹具（verify-fail-jia）</strong>
        <div className="row" style={{ marginTop: 10 }}>
          <label>坏键摘要<input value={badKey} onChange={(e) => setBadKey(e.target.value)} /></label>
          <label>坏产物指纹<input value={badFp} onChange={(e) => setBadFp(e.target.value)} /></label>
          <button className="danger" onClick={confirmFail}>确认校验失败并按听法处置</button>
        </div>
        <p className="lead" style={{ margin: 0 }}>
          点确认前不改任何缓存格/产物纹态；确认后：隔离档收为检疫态并留行迹，硬删档删净旧行并留墓碑。
        </p>
      </div>
      {v && (
        <div className="kpi">
          <div className="cell"><div className="n">{v.深度}</div><div className="l">实测有效深度</div></div>
          <div className="cell"><div className="n">{v.上限}</div><div className="l">上限</div></div>
          <div className="cell"><div className="n">{v.检疫条数}</div><div className="l">检疫条数(隔离)</div></div>
          <div className="cell"><div className="n">{v.硬删条数}</div><div className="l">硬删条数</div></div>
          <div className="cell"><div className="n" style={{fontSize:15}}>{v.坏纹听法}</div><div className="l">当前坏纹听法</div></div>
          <div className="cell"><div className="n" style={{fontSize:13}}>{v.深度解释}</div><div className="l">深度变化解释</div></div>
        </div>
      )}
      <div className="panel">
        <strong>坏纹簿（两档均留行迹，外发/台账可抄）</strong>
        <table style={{ marginTop: 8 }}>
          <thead><tr><th>ID</th><th>键摘要</th><th>指纹</th><th>听法</th><th>处置态</th><th>详情</th><th>时间</th></tr></thead>
          <tbody>{badList.map((x) => (
            <tr key={x.id} className={x.state === "检疫" ? "row-quarantine" : ""}>
              <td>{x.id}</td><td>{x.key_digest}</td><td>{x.fingerprint}</td>
              <td>{x.policy}</td><td><span className={`state state-${x.state}`}>{x.state}</span></td>
              <td>{x.detail}</td><td>{x.at}</td>
            </tr>
          ))}</tbody>
        </table>
        {badList.length === 0 && <p className="lead">尚无坏纹处置行迹。</p>}
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}

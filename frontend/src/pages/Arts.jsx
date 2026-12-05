import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Arts() {
  const [list, setList] = useState([]);
  const [key, setKey] = useState("");
  const [fp, setFp] = useState("");
  const [badOnly, setBadOnly] = useState(false);
  const load = async () =>
    setList((await api.arts(1, { 键摘要: key, 指纹: fp, 仅坏纹: badOnly })).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  return (
    <div>
      <h1>产物纹</h1>
      <p className="lead">编译产物名称与指纹。隔离下可按键或坏纹标记找到检疫行；硬删下同一检索必须为空，行迹只存坏纹簿。</p>
      <div className="row">
        <label>按键摘要检索<input value={key} onChange={(e) => setKey(e.target.value)} placeholder="如 dig-core-01" /></label>
        <label>按指纹检索<input value={fp} onChange={(e) => setFp(e.target.value)} placeholder="如 fp-a11" /></label>
        <label>仅看坏纹
          <select value={badOnly ? "是" : "否"} onChange={(e) => setBadOnly(e.target.value === "是")}>
            <option value="否">否</option><option value="是">是</option>
          </select>
        </label>
        <button onClick={load}>检索</button>
        <button className="secondary" onClick={() => { setKey(""); setFp(""); setBadOnly(false); }}>清空条件</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>名称</th><th>指纹</th><th>KB</th><th>任务</th><th>键摘要</th><th>态</th><th>坏纹标记</th></tr></thead>
          <tbody>{list.map((x) => (
            <tr key={x.id} className={x.state === "检疫" ? "row-quarantine" : ""}>
              <td>{x.id}</td><td>{x.name}</td><td>{x.fingerprint}</td><td>{x.size_kb}</td>
              <td>{x.job_id || "-"}</td><td>{x.key_digest || "-"}</td>
              <td><span className={`state state-${x.state || "有效"}`}>{x.state || "有效"}</span></td>
              <td>{x.bad_mark ? <span className="state state-检疫">{x.bad_mark}</span> : "-"}</td>
            </tr>
          ))}</tbody>
        </table>
        {list.length === 0 && <p className="lead">检索为空：硬删档下坏键旧产物纹不应再被抄到。</p>}
      </div>
    </div>
  );
}

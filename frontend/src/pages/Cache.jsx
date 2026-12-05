import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Cache() {
  const [list, setList] = useState([]);
  const [key, setKey] = useState("");
  const [state, setState] = useState("");
  const load = async () => setList((await api.cache(1, { 键摘要: key, 态: state })).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  return (
    <div>
      <h1>缓存格</h1>
      <p className="lead">有效 / 检疫 / 作废 / 驱逐条目与占用。检疫态由坏纹隔离处置写入，不得再按健康命中加击次。</p>
      <div className="row">
        <label>按键摘要检索<input value={key} onChange={(e) => setKey(e.target.value)} placeholder="如 dig-core-01" /></label>
        <label>按态检索
          <select value={state} onChange={(e) => setState(e.target.value)}>
            <option value="">全部</option>
            <option>有效</option>
            <option>检疫</option>
            <option>作废</option>
            <option>驱逐</option>
          </select>
        </label>
        <button onClick={load}>检索</button>
        <button className="secondary" onClick={() => { setKey(""); setState(""); }}>清空条件</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>键摘要</th><th>产物指纹</th><th>KB</th><th>命中次数</th><th>态</th></tr></thead>
          <tbody>{list.map((x) => (
            <tr key={x.id} className={x.state === "检疫" ? "row-quarantine" : ""}>
              <td>{x.id}</td><td>{x.key_digest}</td><td>{x.artifact_fp}</td>
              <td>{x.size_kb}</td><td>{x.hits}</td><td><span className={`state state-${x.state}`}>{x.state}</span></td>
            </tr>
          ))}</tbody>
        </table>
        {list.length === 0 && <p className="lead">该键在当前条件下无缓存格行（硬删后旧键检索应为空）。</p>}
      </div>
    </div>
  );
}

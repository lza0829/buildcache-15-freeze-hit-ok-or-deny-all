const BASE = "/api";

async function req(path, opts = {}) {
  const r = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export const api = {
  health: () => req("/健康"),
  overview: (id = 1) => req("/总览?工程ID=" + id),
  projects: () => req("/工程册"),
  modules: (id = 1) => req("/模块?工程ID=" + id),
  changes: (id = 1) => req("/变更加?工程ID=" + id),
  addChange: (body) => req("/变更加", { method: "POST", body: JSON.stringify(body) }),
  jobs: (id = 1) => req("/编译队?工程ID=" + id),
  cache: (id = 1, q = {}) => {
    const p = new URLSearchParams({ 工程ID: id });
    if (q.键摘要) p.set("键摘要", q.键摘要);
    if (q.态) p.set("态", q.态);
    return req("/缓存格?" + p.toString());
  },
  arts: (id = 1, q = {}) => {
    const p = new URLSearchParams({ 工程ID: id });
    if (q.键摘要) p.set("键摘要", q.键摘要);
    if (q.指纹) p.set("指纹", q.指纹);
    if (q.仅坏纹) p.set("仅坏纹", "true");
    return req("/产物纹?" + p.toString());
  },
  badBlobs: (id = 1, key) => {
    const p = new URLSearchParams({ 工程ID: id });
    if (key) p.set("键摘要", key);
    return req("/坏纹簿?" + p.toString());
  },
  disposeBad: (body) => req("/坏纹处置", { method: "POST", body: JSON.stringify(body) }),
  policy: () => req("/策钉页"),
  setPolicy: (body) => req("/策钉页", { method: "POST", body: JSON.stringify(body) }),
  hit: (body) => req("/命中判", { method: "POST", body: JSON.stringify(body) }),
  invalidate: (body) => req("/作废手", { method: "POST", body: JSON.stringify(body) }),
  half: (id = 1) => req("/半编途?工程ID=" + id),
  halfStart: (body) => req("/半编途/起", { method: "POST", body: JSON.stringify(body) }),
  halfFinish: (body) => req("/半编途/收", { method: "POST", body: JSON.stringify(body) }),
  events: (id = 1) => req("/台账读?工程ID=" + id),
  verify: (id = 1) => req("/对照屏?工程ID=" + id),
  setVerify: (body) => req("/对照屏", { method: "POST", body: JSON.stringify(body) }),
  fp: (body) => req("/指纹核", { method: "POST", body: JSON.stringify(body) }),
};

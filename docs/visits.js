// Only the deployed lab records visits. #stats is a read-only view.
(async function countVisits() {
  const label = document.getElementById('counts');
  const url = 'https://burningmoon111.github.io/robotics-lab/';
  if (location.origin !== new URL(url).origin ||
      !['/robotics-lab/', '/robotics-lab/index.html'].includes(location.pathname)) {
    label.textContent = '本地预览 · 未计数';
    return;
  }
  const endpoint = 'https://events.vercount.one/api/v2/log';
  const key = 'robotics-lab:visited:v1';
  const readOnly = location.hash === '#stats' || navigator.doNotTrack === '1' ||
    navigator.globalPrivacyControl === true || navigator.webdriver || document.prerendering;
  const options = {cache:'no-store', credentials:'omit', referrerPolicy:'no-referrer'};
  async function update() {
    let first = false;
    try { first = localStorage.getItem(key) === null; } catch {}
    const response = await fetch(readOnly ? endpoint+'?url='+encodeURIComponent(url) : endpoint, {
      ...options, signal:AbortSignal.timeout(8000),
      ...(readOnly ? {} : {method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({url,isNewUv:first})})
    });
    if (!response.ok) throw Error('Unavailable');
    const json = await response.json();
    const data = json.data || json;
    if (json.status === 'error' || ![data.site_uv,data.page_pv].every(n=>Number.isSafeInteger(n)&&n>=0))
      throw Error('Invalid counts');
    if (!readOnly && first) try { localStorage.setItem(key,'1'); } catch {}
    const fmt = n => n.toLocaleString('zh-CN');
    label.textContent = '站点访客 '+fmt(data.site_uv)+'  ·  本页浏览 '+fmt(data.page_pv)+(readOnly?'  ·  只读':'');
  }
  try {
    if (navigator.locks && !readOnly) await navigator.locks.request(key, update);
    else await update();
  } catch { label.textContent='访客统计暂不可用'; }
})();

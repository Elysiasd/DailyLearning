export async function requestJson(url, options) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options
  });
  if (!response.ok) {
    const raw = await response.text();
    let detail = raw;
    try {
      detail = JSON.parse(raw).detail || raw;
    } catch {
      detail = raw;
    }
    if (response.status === 404) {
      throw new Error('没有找到对应内容。若刚更新过代码，请确认后端服务已重启。');
    }
    throw new Error(detail || '请求失败，请稍后重试。');
  }
  return response.json();
}

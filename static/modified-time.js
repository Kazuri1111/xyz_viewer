// API の mtime は Unix 時刻（秒）。月は概算として30日で換算する。
function formatModifiedTime(mtime, now = Date.now()) {
  if (typeof mtime !== "number" || !Number.isFinite(mtime)) return "";
  const seconds = Math.max(0, now / 1000 - mtime);
  if (seconds < 60) return "直近";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分前`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}時間前`;
  if (seconds < 30 * 86400) return `${Math.floor(seconds / 86400)}日前`;
  if (seconds < 365 * 86400) return `${Math.floor(seconds / (30 * 86400))}か月前`;
  return "だいぶ前";
}

function appendModifiedTime(element, mtime) {
  const label = formatModifiedTime(mtime);
  if (!label) return;
  const time = document.createElement("time");
  time.className = "small modified-time";
  time.dateTime = new Date(mtime * 1000).toISOString();
  time.title = "最終更新: " + new Date(mtime * 1000).toLocaleString("ja-JP");
  time.textContent = label;
  element.appendChild(time);
}

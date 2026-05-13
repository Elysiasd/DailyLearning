export const RESOURCE_TYPES = ['全部', 'course', 'book', 'repo', 'article', 'paper-feed', '玩法指南', '效率技巧'];

export const DIFFICULTY_FILTERS = [
  ['全部', '全部难度'],
  ['2', '入门 <= 2'],
  ['3', '进阶 <= 3'],
  ['4', '深入 <= 4']
];

export const TIME_FILTERS = [
  ['全部', '全部耗时'],
  ['60', '<= 1 小时'],
  ['180', '<= 3 小时'],
  ['480', '<= 8 小时']
];

export const INBOX_QUALITY_FILTERS = ['默认', '高价值学习线索', '工具动态', '待判断', '闲聊噪声'];

export const INBOX_TOPIC_FILTERS = ['全部', 'AI玩法', 'Token效率', 'Agent工作流', 'MCP', '开发技巧'];

export const TASK_STATUS_FILTERS = [
  ['全部', '全部'],
  ['not_started', '未开始'],
  ['active', '进行中'],
  ['done', '完成'],
  ['skipped', '跳过']
];

export const STATUS_LABELS = {
  not_started: '未开始',
  active: '进行中',
  blocked: '卡住',
  done: '完成',
  skipped: '跳过',
  low_priority: '低优先级',
  pending: '待判断',
  ready: '已归类'
};

export const LESSON_SECTIONS = [
  ['overview', '导学'],
  ['plain', '短讲义'],
  ['terms', '必须掌握'],
  ['example', '最小例子'],
  ['practice', '今天要做'],
  ['resources', '资源']
];

export const VIEW_COPY = {
  dashboard: ['每日学习台', '今天只推进一个知识点、一个任务和少量资源'],
  tracks: ['学习路线', '知道下一步该学什么，而不是看百分比'],
  lessons: ['学堂', '短讲义优先，深读内容按需展开'],
  resources: ['资源库', '课程 / 仓库 / 论文 / 社区线索的统一索引'],
  inbox: ['情报', '只留下能服务当前学习节点的信息'],
  tasks: ['任务', '用可交付练习验证理解']
};

export function formatDate(value) {
  if (!value) return '未知时间';
  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  }).format(new Date(value));
}

export function minutes(value) {
  const total = Number(value || 0);
  if (!total) return '时间未定';
  if (total < 60) return `${total} 分钟`;
  return `${Math.round(total / 60)} 小时`;
}

export function paragraphs(value) {
  return String(value || '')
    .split(/\n+/)
    .map((part) => part.trim())
    .filter(Boolean);
}

export function uniqueResources(resources) {
  const seen = new Set();
  return resources.filter((resource) => {
    const key = resource.url || resource.external_id || resource.title;
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

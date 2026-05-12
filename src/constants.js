export const RESOURCE_TYPES = ['全部', 'course', 'book', 'repo', 'article', 'paper-feed'];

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
  ['plain', '白话解释'],
  ['terms', '核心术语'],
  ['model', '理解模型'],
  ['example', '最小例子'],
  ['pitfalls', '常见误区'],
  ['steps', '学习顺序'],
  ['practice', '动手练习']
];

export const VIEW_COPY = {
  dashboard: ['总览', '系统态势 / 学习焦点 / 下一步动作'],
  goal: ['Goal', '本地学习中枢的产品边界'],
  tracks: ['学习路线', '从基础、算法到 Agent 工程的推进路径'],
  lessons: ['学堂', '可长时间阅读的知识讲义与行动入口'],
  resources: ['资源库', '课程 / 仓库 / 论文 / 社区线索的统一索引'],
  inbox: ['情报收件箱', '把外部动态归入学习节点'],
  tasks: ['实战任务', '把知识点推进到可交付练习'],
  progress: ['进度面板', '掌握度、瓶颈和下一批节点']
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

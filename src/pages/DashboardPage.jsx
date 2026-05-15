import { Archive, BarChart3, BookOpen, Inbox, Layers3, Target } from 'lucide-react';
import { STATUS_LABELS, minutes } from '../constants';
import { EmptyState, SectionHeading, StatusPill, Tag } from '../ui.jsx';

function shortText(value, limit = 120) {
  const text = String(value || '').replace(/\s+/g, ' ').trim();
  if (text.length <= limit) return text;
  return `${text.slice(0, limit - 1).trim()}...`;
}

export function DashboardPage({ studyToday, dashboard, onNavigate, onOpenLesson, onTaskStatus, onCollect, onClassify, loading }) {
  const stats = studyToday?.stats || dashboard?.stats || {};
  const lesson = studyToday?.lesson;
  const task = studyToday?.task;
  const node = studyToday?.focus_node;
  const taskCounts = studyToday?.task_counts || {};
  const playRadar = studyToday?.play_radar || [];

  if (!studyToday && !dashboard) {
    return <EmptyState icon={BarChart3} title="暂无学习台数据" description="后端启动后会自动聚合今日节点、短讲义、任务和情报。" />;
  }

  return (
    <section className="study-desk">
      <section className="today-hero">
        <div>
          <span className="eyebrow">今日学习台</span>
          <h2>{lesson?.node_title || node?.node_title || '先选一个知识点开始'}</h2>
          <p>{studyToday?.suggestion || '今天只推进一个知识点：先读短讲义，再完成一个可交付任务。'}</p>
        </div>
        <div className="hero-actions">
          {node && (
            <button className="primary-button" onClick={() => onOpenLesson(node.node_slug)}>
              <BookOpen size={18} />
              读 3 分钟
            </button>
          )}
          {task && (
            <button className="secondary-button" onClick={() => onTaskStatus(task.id, task.status === 'active' ? 'done' : 'active')}>
              <Target size={18} />
              {task.status === 'active' ? '完成任务' : '开始任务'}
            </button>
          )}
        </div>
      </section>

      <article className="study-card primary-study-card">
        <SectionHeading eyebrow={lesson?.track_title || node?.track_title || '学习焦点'} title="今天学什么" description={lesson ? '用 3 分钟建立直觉，完整讲义在学堂展开。' : '暂无讲义内容，先进入学堂选择一个知识点。'} />
        <div className="brief-list">
          {(lesson?.key_points || []).slice(0, 1).map((point) => <p key={point}>{shortText(point, 96)}</p>)}
          {lesson?.example && <p><strong>最小例子：</strong>{shortText(lesson.example, 96)}</p>}
        </div>
        <div className="term-strip">
          {(lesson?.terms || []).slice(0, 5).map((term) => <Tag key={term.term}>{term.term}</Tag>)}
        </div>
        <div className="card-actions">
          {node && <button className="primary-small" onClick={() => onOpenLesson(node.node_slug)}>打开学堂</button>}
          <button className="secondary-button" onClick={() => onNavigate('tracks')}>看路线</button>
        </div>
      </article>

      <article className="study-card task-focus-card">
        <SectionHeading eyebrow="今天只做一个" title={task?.title || '暂无推荐任务'} description={task?.goal || '从任务页选择一个练习，用交付物验证理解。'} />
        {task ? (
          <>
            <div className="task-steps compact">
              {(task.steps || []).slice(0, 3).map((step) => <span key={step}>{step}</span>)}
            </div>
            <div className="deliverable">
              <strong>交付物</strong>
              <span>{task.deliverable}</span>
            </div>
            <div className="card-actions">
              <Tag tone="blue">{minutes(task.estimated_minutes)}</Tag>
              <StatusPill status={task.status || 'not_started'} labels={STATUS_LABELS} />
              <button className="primary-small" onClick={() => onTaskStatus(task.id, task.status === 'active' ? 'done' : 'active')}>
                {task.status === 'active' ? '完成' : '开始'}
              </button>
            </div>
          </>
        ) : (
          <EmptyState icon={Target} title="暂无任务" description="先到学习路线或任务页选择一个节点。" />
        )}
      </article>

      <article className="study-card">
        <SectionHeading eyebrow="精选资源" title="今天看什么" action={<button className="text-button" onClick={() => onNavigate('resources')}>资源库</button>} />
        <div className="mini-list quiet">
          {(studyToday?.resources || []).map((resource) => (
            <a key={resource.external_id} href={resource.url} target="_blank" rel="noreferrer">
              <span>{resource.title}</span>
              <Tag tone="blue">{minutes(resource.estimated_minutes)}</Tag>
            </a>
          ))}
          {(studyToday?.resources || []).length === 0 && <EmptyState icon={Archive} title="暂无资源" />}
        </div>
      </article>

      <article className="study-card play-radar-card">
        <SectionHeading eyebrow="玩法雷达" title="AI 新玩法与 Token 效率" action={<button className="text-button" onClick={() => onNavigate('inbox')}>查看全部</button>} />
        <div className="mini-list quiet play-radar-list">
          {playRadar.slice(0, 3).map((item) => {
            const action = item.action_card || {};
            return (
              <a key={item.id} href={item.url} target="_blank" rel="noreferrer">
                <span>
                  <strong>{item.title}</strong>
                  <small>{action.next_action || action.why_relevant || '打开原文，提取一个今天能试的技巧。'}</small>
                </span>
                <Tag tone={item.topics?.includes('Token效率') ? 'amber' : 'teal'}>
                  {item.topics?.includes('Token效率') ? '省 Token' : (item.topics?.[0] || item.source)}
                </Tag>
              </a>
            );
          })}
          {playRadar.length === 0 && <EmptyState icon={Layers3} title="暂无玩法雷达" description="点击抓取后会收集官方更新、开发社区和效率技巧。" />}
        </div>
      </article>

      <article className="study-card calm-stats">
        <SectionHeading eyebrow="学习库存" title="只看有用数字" />
        <div className="metric-grid">
          <span><strong>{taskCounts.active || 0}</strong>进行中任务</span>
          <span><strong>{taskCounts.done || 0}</strong>已完成任务</span>
          <span><strong>{stats.resources || 0}</strong>资源</span>
          <span><strong>{stats.action_cards || 0}</strong>情报</span>
        </div>
        <div className="card-actions">
          <button className="secondary-button" onClick={onClassify} disabled={loading}>归类情报</button>
          <button className="secondary-button" onClick={onCollect} disabled={loading}>抓取情报</button>
        </div>
      </article>

      <article className="study-card">
        <SectionHeading eyebrow="情报" title="最多处理三条" action={<button className="text-button" onClick={() => onNavigate('inbox')}>查看情报</button>} />
        <div className="mini-list quiet">
          {(studyToday?.inbox || []).slice(0, 3).map((item) => (
            <button key={item.id} onClick={() => onNavigate('inbox')}>
              <span>{item.action_card?.headline || item.title}</span>
              <Tag tone={item.action_card?.status === 'pending' ? 'amber' : 'teal'}>{item.action_card?.quality_label || item.source}</Tag>
            </button>
          ))}
          {(studyToday?.inbox || []).length === 0 && <EmptyState icon={Inbox} title="暂无待处理情报" />}
        </div>
      </article>
    </section>
  );
}

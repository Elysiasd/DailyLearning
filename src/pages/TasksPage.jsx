import { Target } from 'lucide-react';
import { STATUS_LABELS, TASK_STATUS_FILTERS, minutes } from '../constants';
import { Difficulty, EmptyState, SectionHeading, StatusPill, Tag } from '../ui.jsx';

function updateFilter(onFiltersChange, key, value) {
  onFiltersChange((current) => ({ ...current, [key]: value }));
}

function TaskCard({ task, onTaskStatus }) {
  return (
    <article className="task-card">
      <header className="card-header">
        <div className="source-line">
          <span className="source-badge">{task.track_title}</span>
          <span className="category">{task.node_title}</span>
        </div>
        <Difficulty value={task.difficulty} />
      </header>
      <h3>{task.title}</h3>
      <p>{task.goal}</p>
      <ol>{(task.steps || []).map((step) => <li key={step}>{step}</li>)}</ol>
      <div className="deliverable">
        <strong>交付物</strong>
        <span>{task.deliverable}</span>
      </div>
      <footer className="card-actions">
        <Tag tone="blue">{minutes(task.estimated_minutes)}</Tag>
        <StatusPill status={task.status || 'not_started'} labels={STATUS_LABELS} />
        <button className="secondary-button" onClick={() => onTaskStatus(task.id, 'active')}>开始任务</button>
        <button className="primary-small" onClick={() => onTaskStatus(task.id, 'done')}>完成任务</button>
        <button className="secondary-button" onClick={() => onTaskStatus(task.id, 'skipped')}>跳过</button>
      </footer>
    </article>
  );
}

export function TasksPage({ tasks, tracks, filters, onFiltersChange, onTaskStatus }) {
  const currentTask = tasks.find((task) => task.status === 'active') || tasks[0];

  return (
    <section className="task-workbench">
      <div className="filter-matrix">
        <SectionHeading eyebrow="执行清单" title="把知识点推进到可交付" description={`${tasks.length} 个任务匹配当前条件`} />
        <div className="filter-group">
          <span>路线</span>
          <div className="filter-row">
            <button className={filters.trackSlug === '全部' ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'trackSlug', '全部')}>全部</button>
            {tracks.map((track) => (
              <button key={track.slug} className={filters.trackSlug === track.slug ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'trackSlug', track.slug)}>
                {track.title}
              </button>
            ))}
          </div>
        </div>
        <div className="filter-group">
          <span>任务状态</span>
          <div className="filter-row">
            {TASK_STATUS_FILTERS.map(([value, label]) => (
              <button key={value} className={filters.status === value ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'status', value)}>
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>
      <section className="task-stage">
        <div className="task-list">
          {tasks.length === 0 ? <EmptyState icon={Target} title="暂无实战任务" description="换个状态筛选，或先查看学习路线。" /> : tasks.map((task) => (
            <TaskCard key={task.id} task={task} onTaskStatus={onTaskStatus} />
          ))}
        </div>
        <aside className="current-task-panel">
          {currentTask ? (
            <>
              <SectionHeading eyebrow="当前任务" title={currentTask.title} description={currentTask.goal} />
              <div className="deliverable">
                <strong>交付物</strong>
                <span>{currentTask.deliverable}</span>
              </div>
              <div className="goal-list">
                {(currentTask.steps || []).slice(0, 5).map((step) => (
                  <div key={step}><Target size={16} /><span>{step}</span></div>
                ))}
              </div>
              <div className="card-actions">
                <button className="secondary-button" onClick={() => onTaskStatus(currentTask.id, 'active')}>开始</button>
                <button className="primary-small" onClick={() => onTaskStatus(currentTask.id, 'done')}>完成</button>
              </div>
            </>
          ) : (
            <EmptyState icon={Target} title="暂无当前任务" description="选择一个任务开始执行。" />
          )}
        </aside>
      </section>
    </section>
  );
}

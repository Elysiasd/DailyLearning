import React from 'react';
import {
  Archive,
  BarChart3,
  BookMarked,
  BookOpen,
  Check,
  ChevronRight,
  Clock,
  ExternalLink,
  FileText,
  Filter,
  Inbox,
  Layers3,
  ListChecks,
  Play,
  RefreshCw,
  Star,
  Target,
  X
} from 'lucide-react';
import {
  LESSON_SECTIONS,
  DIFFICULTY_FILTERS,
  INBOX_QUALITY_FILTERS,
  RESOURCE_TYPES,
  STATUS_LABELS,
  TASK_STATUS_FILTERS,
  TIME_FILTERS,
  formatDate,
  minutes,
  paragraphs,
  uniqueResources
} from './constants';
import {
  Difficulty,
  EmptyState,
  ErrorState,
  IconButton,
  OpenLink,
  ProgressBar,
  SectionHeading,
  StatusPill,
  Tag
} from './ui.jsx';
import { PRODUCT_GOAL } from './goal';

function scrollToLessonSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

export function DashboardPage({ dashboard, onNavigate, onOpenLesson, onProgress, onCollect, onClassify, loading }) {
  if (!dashboard) {
    return <EmptyState icon={BarChart3} title="暂无总览数据" description="后端启动后会自动聚合路线、资源、任务和情报。" />;
  }

  const stats = dashboard.stats || {};
  const focus = dashboard.learning_focus;
  const completion = dashboard.completion || {};
  const today = dashboard.today || {};
  const signalCards = [
    ['路线', stats.tracks || 0, 'tracks', BookOpen],
    ['讲义', stats.lessons || 0, 'lessons', FileText],
    ['资源', stats.resources || 0, 'resources', Archive],
    ['情报卡', stats.action_cards || 0, 'inbox', Inbox]
  ];

  return (
    <section className="dashboard-grid">
      <section className="hero-console">
        <div>
          <span className="eyebrow">AI Frontier Learning Command Center</span>
          <h2>把今天的信息变成下一步学习动作</h2>
          <p>路线、学堂、资源、社区情报和实战任务现在汇总到一个本地驾驶舱里。优先处理学习焦点，再清理情报和任务。</p>
        </div>
        <div className="hero-actions">
          <button className="primary-button" onClick={() => onNavigate('lessons')}>
            <BookOpen size={18} />
            进入学堂
          </button>
          <button className="secondary-button" onClick={onCollect} disabled={loading}>
            <RefreshCw size={18} />
            抓取情报
          </button>
          <button className="secondary-button" onClick={onClassify} disabled={loading}>
            <Layers3 size={18} />
            归类
          </button>
        </div>
      </section>

      <div className="signal-strip">
        {signalCards.map(([label, value, viewKey, Icon]) => (
          <button className="signal-card" key={label} onClick={() => onNavigate(viewKey)}>
            <Icon size={20} />
            <span>{label}</span>
            <strong>{value}</strong>
          </button>
        ))}
      </div>

      <article className="command-card focus-card mission-card">
        <SectionHeading
          eyebrow="今日主线"
          title={today.focus_node?.node_title || focus?.node_title || '从第一条路线开始'}
          description={today.suggestion || (focus ? `${focus.track_title} / ${focus.phase}` : '暂无节点时，先运行 seed-resources 初始化学习内容。')}
          action={focus && <StatusPill status={focus.status} labels={STATUS_LABELS} />}
        />
        {focus ? (
          <>
            <div className="focus-meter">
              <span>掌握度 {Math.round((focus.mastery_score || 0) * 100)}%</span>
              <ProgressBar value={focus.mastery_score || 0} />
            </div>
            <div className="card-actions">
              <button className="secondary-button" onClick={() => onOpenLesson(focus.node_slug)}>
                <FileText size={17} />
                打开学堂
              </button>
              <button className="primary-small" onClick={() => onProgress(focus.node_slug, { status: 'active' })}>
                <Play size={16} />
                开始
              </button>
              <button className="primary-small" onClick={() => onProgress(focus.node_slug, { status: 'done', mastery_score: 1 })}>
                <Check size={16} />
                完成
              </button>
            </div>
          </>
        ) : (
          <EmptyState icon={BookOpen} title="暂无学习焦点" />
        )}
      </article>

      <article className="command-card">
        <SectionHeading eyebrow="进度趋势" title={`${Math.round((completion.percent || 0) * 100)}% 完成`} description={`${completion.done_nodes || 0}/${completion.total_nodes || 0} 个节点完成`} />
        <ProgressBar value={completion.percent || 0} />
        <div className="metric-grid">
          <span><strong>{completion.active_nodes || 0}</strong>进行中</span>
          <span><strong>{completion.blocked_nodes || 0}</strong>卡住</span>
          <span><strong>{stats.favorites || 0}</strong>收藏</span>
        </div>
      </article>

      <article className="command-card">
        <SectionHeading eyebrow="今日任务" title={today.task?.title || '选择一个可交付任务'} description={today.task ? `${today.task.track_title} / ${minutes(today.task.estimated_minutes)}` : '从实战任务页启动一个任务。'} />
        <div className="mini-list">
          {(today.resources || []).slice(0, 2).map((resource) => (
            <button key={resource.external_id} onClick={() => onNavigate('resources')}>
              <span>{resource.title}</span>
              <Tag tone="blue">{minutes(resource.estimated_minutes)}</Tag>
            </button>
          ))}
          {today.task && (
            <button onClick={() => onNavigate('tasks')}>
              <span>{today.task.title}</span>
              <Tag tone="teal">执行</Tag>
            </button>
          )}
          {!today.task && (!today.resources || today.resources.length === 0) && <EmptyState icon={Target} title="暂无今日建议" />}
        </div>
      </article>

      <article className="command-card wide">
        <SectionHeading eyebrow="待处理情报" title="高价值动作卡" action={<button className="text-button" onClick={() => onNavigate('inbox')}>查看全部</button>} />
        <div className="mini-list">
          {(dashboard.inbox_highlights || []).slice(0, 5).map((item) => (
            <button key={item.id} onClick={() => onNavigate('inbox')}>
              <span>{item.action_card?.headline || item.title}</span>
              <Tag tone={item.action_card?.status === 'pending' ? 'amber' : 'teal'}>{item.action_card?.status === 'pending' ? '待归类' : item.source}</Tag>
            </button>
          ))}
          {(dashboard.inbox_highlights || []).length === 0 && <EmptyState icon={Inbox} title="暂无待处理情报" />}
        </div>
      </article>

      <article className="command-card wide">
        <SectionHeading eyebrow="下一批任务" title="把学习推进到可交付" action={<button className="text-button" onClick={() => onNavigate('tasks')}>查看任务</button>} />
        <div className="mini-list">
          {(dashboard.next_tasks || []).slice(0, 5).map((task) => (
            <button key={task.id} onClick={() => onNavigate('tasks')}>
              <span>{task.title}</span>
              <Tag tone="blue">{minutes(task.estimated_minutes)}</Tag>
            </button>
          ))}
          {(dashboard.next_tasks || []).length === 0 && <EmptyState icon={Target} title="暂无实战任务" />}
        </div>
      </article>
    </section>
  );
}

export function GoalPage({ onNavigate }) {
  return (
    <section className="goal-workbench">
      <article className="goal-hero">
        <div>
          <span className="eyebrow">Product Goal</span>
          <h2>{PRODUCT_GOAL.title}</h2>
          <p>{PRODUCT_GOAL.subtitle}</p>
        </div>
        <div className="goal-actions">
          <button className="primary-button" onClick={() => onNavigate('dashboard')}>
            回到总览
          </button>
          <button className="secondary-button" onClick={() => onNavigate('lessons')}>
            进入学堂
          </button>
        </div>
      </article>

      <article className="command-card goal-card">
        <SectionHeading eyebrow="原则" title="系统应该坚持什么" />
        <div className="goal-list">
          {PRODUCT_GOAL.principles.map((item) => (
            <div key={item}>
              <Check size={17} />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </article>

      <article className="command-card goal-card">
        <SectionHeading eyebrow="界面职责" title="每个页面回答一个问题" />
        <div className="goal-surface-grid">
          {PRODUCT_GOAL.surfaces.map(([name, description]) => (
            <div key={name}>
              <strong>{name}</strong>
              <span>{description}</span>
            </div>
          ))}
        </div>
      </article>

      <article className="command-card goal-card wide">
        <SectionHeading eyebrow="近期优先级" title="下一阶段只推进这些事" />
        <ol className="goal-ordered">
          {PRODUCT_GOAL.priorities.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ol>
      </article>

      <article className="command-card goal-card">
        <SectionHeading eyebrow="验收标准" title="怎么算真正可用" />
        <div className="goal-list">
          {PRODUCT_GOAL.acceptance.map((item) => (
            <div key={item}>
              <Check size={17} />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </article>

      <article className="command-card goal-card">
        <SectionHeading eyebrow="以后再做" title="先不进入当前 MVP" />
        <div className="tag-row">
          {PRODUCT_GOAL.later.map((item) => (
            <Tag key={item} tone="blue">{item}</Tag>
          ))}
        </div>
      </article>
    </section>
  );
}

export function TrackCard({ track, active, onOpen }) {
  return (
    <button className={active ? 'track-card active' : 'track-card'} onClick={() => onOpen(track.slug)}>
      <div className="track-top">
        <span>{track.level}</span>
        <strong>{Math.round((track.completion || 0) * 100)}%</strong>
      </div>
      <h3>{track.title}</h3>
      <p>{track.description}</p>
      <ProgressBar value={track.completion || 0} />
      <div className="meta-row">
        <span>{track.node_count || 0} 节点</span>
        <span>{track.resource_count || 0} 资源</span>
        <span>{track.task_count || 0} 任务</span>
      </div>
    </button>
  );
}

function NodeRow({ node, onProgress, onOpenLesson }) {
  const status = node.progress?.status || 'not_started';
  return (
    <article className="node-row">
      <div className="node-index">
        <span>{String(node.position || 1).padStart(2, '0')}</span>
      </div>
      <div>
        <span className="eyebrow">{node.phase}</span>
        <h3>{node.title}</h3>
        <p>{node.summary}</p>
        <div className="tag-row">
          <Difficulty value={node.difficulty} />
          {(node.topics || []).slice(0, 3).map((topic) => <Tag key={topic}>{topic}</Tag>)}
        </div>
      </div>
      <div className="node-actions">
        <StatusPill status={status} labels={STATUS_LABELS} />
        <IconButton title="打开学堂" onClick={() => onOpenLesson(node.slug)}><FileText size={17} /></IconButton>
        <IconButton title="标记进行中" onClick={() => onProgress(node.slug, { status: 'active' })}><Play size={17} /></IconButton>
        <IconButton title="标记完成" onClick={() => onProgress(node.slug, { status: 'done', mastery_score: 1 })}><Check size={17} /></IconButton>
      </div>
    </article>
  );
}

export function TracksPage({ tracks, selectedTrack, onOpenTrack, onProgress, onOpenLesson }) {
  return (
    <section className="split-layout track-workbench">
      <div className="track-list">
        {tracks.length === 0 ? <EmptyState icon={BookOpen} title="暂无学习路线" /> : tracks.map((track) => (
          <TrackCard key={track.slug} track={track} active={selectedTrack?.slug === track.slug} onOpen={onOpenTrack} />
        ))}
      </div>
      <div className="detail-panel route-timeline">
        {!selectedTrack ? (
          <EmptyState icon={BookOpen} title="暂无学习路线" description="运行 seed-resources 后会出现路线。" />
        ) : (
          <>
            <SectionHeading eyebrow={selectedTrack.level} title={selectedTrack.title} description={selectedTrack.description} />
            <div className="node-list">
              {(selectedTrack.nodes || []).map((node) => (
                <NodeRow key={node.slug} node={node} onProgress={onProgress} onOpenLesson={onOpenLesson} />
              ))}
            </div>
          </>
        )}
      </div>
    </section>
  );
}

function LessonCard({ lesson, active, onOpen }) {
  return (
    <button className={active ? 'lesson-card active' : 'lesson-card'} onClick={() => onOpen(lesson.node_slug)}>
      <div className="track-top">
        <span>{lesson.track_title}</span>
        <strong>{lesson.node_phase || '知识点'}</strong>
      </div>
      <h3>{lesson.node_title}</h3>
      <div className="lesson-card-meta">
        <span>难度 {lesson.node_difficulty || 1}</span>
        <span>{(lesson.key_terms || []).length} 术语</span>
      </div>
      <div className="tag-row compact">
        {(lesson.key_terms || []).slice(0, 3).map((term) => {
          const label = typeof term === 'string' ? term : term.term;
          return <Tag key={label}>{label}</Tag>;
        })}
      </div>
    </button>
  );
}

function LessonSection({ id, title, children, tone }) {
  return (
    <section className={tone ? `lesson-section ${tone}` : 'lesson-section'} id={id}>
      <h4>{title}</h4>
      <div>{children}</div>
    </section>
  );
}

function LessonReader({ lesson, onProgress }) {
  if (!lesson) {
    return <EmptyState icon={FileText} title="暂无讲义" description="请选择左侧知识点。" />;
  }
  const resources = uniqueResources([...(lesson.resources || []), ...(lesson.further_reading || [])]);
  return (
    <article className="lesson-reader">
      <header className="lesson-hero" id="overview">
        <div>
          <span className="eyebrow">{lesson.track_title} / {lesson.node_phase}</span>
          <h2>{lesson.node_title}</h2>
          <p>{lesson.overview}</p>
        </div>
        <div className="lesson-hero-meta">
          <Difficulty value={lesson.node_difficulty} />
          <Tag tone="teal">{(lesson.key_terms || []).length} 个术语</Tag>
          <Tag tone="blue">{(lesson.learn_steps || []).length} 步学习</Tag>
        </div>
      </header>

      <div className="lesson-actions">
        <button className="secondary-button" onClick={() => onProgress(lesson.node_slug, { status: 'active' })}>
          <Play size={17} />
          进行中
        </button>
        <button className="primary-small" onClick={() => onProgress(lesson.node_slug, { status: 'done', mastery_score: 1 })}>
          <Check size={17} />
          完成
        </button>
      </div>

      <LessonSection id="plain" title="白话解释" tone="prose">
        {paragraphs(lesson.plain_explanation).map((text) => <p key={text}>{text}</p>)}
      </LessonSection>

      <LessonSection id="terms" title="核心术语">
        <div className="term-grid">
          {(lesson.key_terms || []).map((term) => {
            const label = typeof term === 'string' ? term : term.term;
            const explanation = typeof term === 'string' ? '' : term.explanation;
            return (
              <div className="term-card" key={label}>
                <strong>{label}</strong>
                {explanation && <span>{explanation}</span>}
              </div>
            );
          })}
        </div>
      </LessonSection>

      <LessonSection id="model" title="理解模型" tone="prose">
        {paragraphs(lesson.mental_model).map((text) => <p key={text}>{text}</p>)}
      </LessonSection>

      <LessonSection id="example" title="最小例子" tone="example">
        {paragraphs(lesson.mini_example).map((text) => <p key={text}>{text}</p>)}
      </LessonSection>

      <LessonSection id="pitfalls" title="常见误区">
        <ul>{(lesson.common_misunderstandings || []).map((item) => <li key={item}>{item}</li>)}</ul>
      </LessonSection>

      <LessonSection id="steps" title="推荐学习顺序">
        <ol>{(lesson.learn_steps || []).map((step) => <li key={step}>{step}</li>)}</ol>
      </LessonSection>

      <LessonSection id="practice" title="动手练习" tone="practice">
        {paragraphs(lesson.practice_prompt).map((text) => <p key={text}>{text}</p>)}
      </LessonSection>

      <LessonSection id="resources" title="关联资源">
        <div className="lesson-links">
          {resources.map((resource) => (
            <a key={resource.url || resource.external_id || resource.title} href={resource.url} target="_blank" rel="noreferrer">
              <span>{resource.title}</span>
              <ExternalLink size={15} />
            </a>
          ))}
          {resources.length === 0 && <span className="muted-text">暂无关联资源</span>}
        </div>
      </LessonSection>

      {(lesson.tasks || []).length > 0 && (
        <LessonSection id="tasks" title="实战任务">
          <div className="lesson-task-list">
            {lesson.tasks.map((task) => (
              <div className="lesson-task" key={task.id}>
                <strong>{task.title}</strong>
                <span>{task.goal}</span>
                <Tag tone="blue">{minutes(task.estimated_minutes)}</Tag>
              </div>
            ))}
          </div>
        </LessonSection>
      )}
    </article>
  );
}

function LessonToc({ lesson, onProgress, activeSection }) {
  if (!lesson) return null;
  const resources = uniqueResources([...(lesson.resources || []), ...(lesson.further_reading || [])]);
  return (
    <aside className="lesson-toc">
      <section className="toc-card next-card">
        <span className="eyebrow">下一步</span>
        <h3>{lesson.node_title}</h3>
        <div className="toc-actions">
          <button className="secondary-button" onClick={() => onProgress(lesson.node_slug, { status: 'active' })}>
            <Play size={16} />
            开始学习
          </button>
          <button className="primary-small" onClick={() => onProgress(lesson.node_slug, { status: 'done', mastery_score: 1 })}>
            <Check size={16} />
            标记完成
          </button>
        </div>
      </section>

      <section className="toc-card">
        <span className="eyebrow">章节</span>
        <nav className="toc-links">
          {LESSON_SECTIONS.map(([id, label]) => (
            <button key={id} className={activeSection === id ? 'active' : ''} onClick={() => scrollToLessonSection(id)}>
              <ChevronRight size={15} />
              {label}
            </button>
          ))}
        </nav>
      </section>

      <section className="toc-card">
        <span className="eyebrow">资源</span>
        <div className="toc-stack">
          {resources.slice(0, 4).map((resource) => (
            <a key={`${resource.title}-${resource.url}`} href={resource.url} target="_blank" rel="noreferrer">
              <BookMarked size={15} />
              <span>{resource.title}</span>
            </a>
          ))}
          {resources.length === 0 && <span className="muted-text">暂无关联资源</span>}
        </div>
      </section>

      <section className="toc-card">
        <span className="eyebrow">任务</span>
        <div className="toc-stack">
          {(lesson.tasks || []).slice(0, 3).map((task) => (
            <button key={task.id} onClick={() => scrollToLessonSection('tasks')}>
              <ListChecks size={15} />
              <span>{task.title}</span>
            </button>
          ))}
          {(lesson.tasks || []).length === 0 && <span className="muted-text">暂无实战任务</span>}
        </div>
      </section>
    </aside>
  );
}

export function LessonsPage({ tracks, lessons, selectedLesson, selectedLessonTrackSlug, onSelectTrack, onOpenLesson, onProgress, onRetry, errorMessage }) {
  const [activeSection, setActiveSection] = React.useState('overview');

  React.useEffect(() => {
    if (!selectedLesson) return undefined;
    setActiveSection('overview');
    let observer;
    const frame = window.requestAnimationFrame(() => {
      const nodes = LESSON_SECTIONS.map(([id]) => document.getElementById(id)).filter(Boolean);
      observer = new IntersectionObserver((entries) => {
        const visibleEntry = entries
          .filter((entry) => entry.isIntersecting)
          .sort((left, right) => left.boundingClientRect.top - right.boundingClientRect.top)[0];
        if (visibleEntry) setActiveSection(visibleEntry.target.id);
      }, { rootMargin: '-140px 0px -62% 0px', threshold: [0, 0.12, 0.24] });
      nodes.forEach((node) => observer.observe(node));
    });
    return () => {
      window.cancelAnimationFrame(frame);
      observer?.disconnect();
    };
  }, [selectedLesson?.node_slug]);

  return (
    <section className="lesson-workspace">
      <aside className="lesson-browser">
        <div className="lesson-browser-head">
          <span className="eyebrow">文本学堂</span>
          <h2>知识点</h2>
        </div>
        <div className="filter-row lesson-filter-row">
          <button className={!selectedLessonTrackSlug ? 'topic-tab active' : 'topic-tab'} onClick={() => onSelectTrack(null)}>全部</button>
          {tracks.map((track) => (
            <button key={track.slug} className={selectedLessonTrackSlug === track.slug ? 'topic-tab active' : 'topic-tab'} onClick={() => onSelectTrack(track.slug)}>
              {track.title}
            </button>
          ))}
        </div>
        <div className="lesson-list">
          {errorMessage ? (
            <ErrorState message={errorMessage} onRetry={onRetry} />
          ) : lessons.length === 0 ? (
            <EmptyState icon={FileText} title="暂无讲义" description="试试清空搜索或重新加载。" action={<button className="secondary-button" onClick={onRetry}>重新加载</button>} />
          ) : lessons.map((lesson) => (
            <LessonCard key={lesson.node_slug} lesson={lesson} active={selectedLesson?.node_slug === lesson.node_slug} onOpen={onOpenLesson} />
          ))}
        </div>
      </aside>

      <main className="lesson-reading-shell">
        {errorMessage ? <ErrorState message={errorMessage} onRetry={onRetry} /> : <LessonReader lesson={selectedLesson} onProgress={onProgress} />}
      </main>

      <LessonToc lesson={selectedLesson} onProgress={onProgress} activeSection={activeSection} />
    </section>
  );
}

export function ResourceCard({ resource }) {
  return (
    <article className="resource-card">
      <header className="card-header">
        <div className="source-line">
          <span className="source-badge">{resource.resource_type}</span>
          <span className="category">{resource.source}</span>
          <span className="time"><Clock size={14} />{minutes(resource.estimated_minutes)}</span>
        </div>
        <Difficulty value={resource.difficulty} />
      </header>
      <h3>{resource.title}</h3>
      <p>{resource.summary}</p>
      <div className="route-line">
        <Layers3 size={15} />
        <span>{resource.track_title || '未归入路线'} / {resource.node_title || resource.node_slug}</span>
      </div>
      <div className="tag-row">{(resource.topics || []).slice(0, 4).map((topic) => <Tag key={topic}>{topic}</Tag>)}</div>
      <OpenLink href={resource.url}>打开资源</OpenLink>
    </article>
  );
}

function updateFilter(onFiltersChange, key, value) {
  onFiltersChange((current) => ({ ...current, [key]: value }));
}

export function ResourcesPage({ resources, tracks, lessons, filters, onFiltersChange }) {
  const nodes = lessons.map((lesson) => ({
    slug: lesson.node_slug,
    title: lesson.node_title,
    trackSlug: lesson.track_slug
  }));
  const visibleNodes = filters.trackSlug === '全部' ? nodes : nodes.filter((node) => node.trackSlug === filters.trackSlug);
  return (
    <>
      <div className="filter-matrix">
        <SectionHeading eyebrow="资源筛选" title="按路线、节点、类型和学习成本缩小范围" description={`${resources.length} 个资源匹配当前条件`} />
        <div className="filter-group">
          <span>路线</span>
          <div className="filter-row">
            <button className={filters.trackSlug === '全部' ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'trackSlug', '全部')}>全部</button>
            {tracks.map((track) => (
              <button key={track.slug} className={filters.trackSlug === track.slug ? 'topic-tab active' : 'topic-tab'} onClick={() => onFiltersChange((current) => ({ ...current, trackSlug: track.slug, nodeSlug: '全部' }))}>
                {track.title}
              </button>
            ))}
          </div>
        </div>
        <div className="filter-group">
          <span>节点</span>
          <div className="filter-row">
            <button className={filters.nodeSlug === '全部' ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'nodeSlug', '全部')}>全部</button>
            {visibleNodes.map((node) => (
              <button key={node.slug} className={filters.nodeSlug === node.slug ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'nodeSlug', node.slug)}>
                {node.title}
              </button>
            ))}
          </div>
        </div>
        <div className="filter-group compact-filter-grid">
          <span>类型 / 难度 / 耗时</span>
          <div className="filter-row">
            {RESOURCE_TYPES.map((type) => (
              <button key={type} className={filters.resourceType === type ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'resourceType', type)}>
                {type}
              </button>
            ))}
            {DIFFICULTY_FILTERS.map(([value, label]) => (
              <button key={value} className={filters.difficulty === value ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'difficulty', value)}>
                {label}
              </button>
            ))}
            {TIME_FILTERS.map(([value, label]) => (
              <button key={value} className={filters.maxMinutes === value ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'maxMinutes', value)}>
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>
      <section className="resource-matrix">
        {resources.length === 0 ? <EmptyState icon={Archive} title="暂无资源" description="换个关键词或资源类型看看。" /> : resources.map((resource) => (
          <ResourceCard key={resource.external_id} resource={resource} />
        ))}
      </section>
    </>
  );
}

function InboxCard({ item, onSignal, onClassify }) {
  const action = item.action_card || {};
  const signal = item.user_signal || {};
  return (
    <article className={`inbox-card ${signal.read ? 'is-read' : ''}`}>
      <header className="card-header">
        <div className="source-line">
          <span className="source-badge">{item.source}</span>
          {item.raw_category && <span className="category">{item.raw_category}</span>}
          <span className="time"><Clock size={14} />{formatDate(item.published_at)}</span>
        </div>
        <span className={action.status === 'pending' ? 'pending' : 'confidence'}>
          {action.quality_label || '待判断'} · {action.status === 'pending' ? '待归类' : `${Math.round((action.confidence || 0) * 100)}%`}
        </span>
      </header>
      <h3>{action.headline || item.title}</h3>
      <p>{item.title}</p>
      <div className="action-box">
        <strong>{item.track_title || '未归入路线'} / {item.node_title || '待选择节点'}</strong>
        <span>推荐动作: {action.recommended_action || '阅读'}</span>
        <span>{action.why_relevant || '等待分类后生成学习动作。'}</span>
        <span>{action.next_action || '先打开原文快速判断是否值得收藏。'}</span>
      </div>
      <div className="tag-row">
        <Tag tone="teal">{action.action_type || 'read'}</Tag>
        <Difficulty value={action.difficulty} />
        <Tag tone="blue">{minutes(action.estimated_minutes)}</Tag>
        {(item.topics || []).slice(0, 3).map((topic) => <Tag key={topic}>{topic}</Tag>)}
      </div>
      <footer className="card-actions">
        <IconButton active={signal.favorite} title="收藏" onClick={() => onSignal(item.id, { favorite: !signal.favorite })}><Star size={18} /></IconButton>
        <IconButton active={signal.read} title="已读" onClick={() => onSignal(item.id, { read: !signal.read })}><Check size={18} /></IconButton>
        <IconButton title="重新归类" onClick={() => onClassify(item.id)}><RefreshCw size={17} /></IconButton>
        <IconButton title="不感兴趣" onClick={() => onSignal(item.id, { ignored: true })}><X size={18} /></IconButton>
        <OpenLink href={item.url}>原文</OpenLink>
      </footer>
    </article>
  );
}

export function InboxPage({ inbox, filters, onFiltersChange, onSignal, onClassify, onBatchClassify, onIgnoreRead }) {
  const qualityCounts = inbox.reduce((acc, item) => {
    const label = item.action_card?.quality_label || '待判断';
    acc[label] = (acc[label] || 0) + 1;
    return acc;
  }, {});
  return (
    <section className="triage-layout">
      <aside className="triage-panel">
        <SectionHeading eyebrow="Triage" title="情报筛选" description="默认只看高价值和待判断；工具动态和噪声按需展开。" />
        <div className="filter-group">
          <span>质量分层</span>
          <div className="filter-row vertical">
            {INBOX_QUALITY_FILTERS.map((quality) => (
              <button key={quality} className={filters.quality === quality ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'quality', quality)}>
                {quality} {qualityCounts[quality] ? `(${qualityCounts[quality]})` : ''}
              </button>
            ))}
          </div>
        </div>
        <div className="filter-group">
          <span>快速视图</span>
          <div className="filter-row vertical">
            <button className={filters.favoriteOnly ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'favoriteOnly', !filters.favoriteOnly)}>只看收藏</button>
            <button className={filters.unreadOnly ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'unreadOnly', !filters.unreadOnly)}>只看未读</button>
            <button className={filters.pendingOnly ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'pendingOnly', !filters.pendingOnly)}>只看待判断</button>
            <button className={filters.includeNoise ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'includeNoise', !filters.includeNoise)}>包含噪声</button>
          </div>
        </div>
        <div className="triage-actions">
          <button className="secondary-button" onClick={onBatchClassify}>
            <RefreshCw size={17} />
            批量归类
          </button>
          <button className="secondary-button" onClick={onIgnoreRead}>
            <X size={17} />
            忽略已读
          </button>
        </div>
      </aside>
      <section className="triage-feed">
        {inbox.length === 0 ? <EmptyState icon={Inbox} title="暂无情报动作卡" description="抓取 linux.do 或归类新条目后会出现在这里。" /> : inbox.map((item) => (
          <InboxCard key={item.id} item={item} onSignal={onSignal} onClassify={onClassify} />
        ))}
      </section>
      <aside className="triage-panel triage-context">
        <SectionHeading eyebrow="下一步" title="处理规则" description="收藏高价值，工具动态转任务，闲聊噪声直接忽略。" />
        <div className="goal-list">
          <div><Check size={17} /><span>先处理高价值学习线索和待判断内容。</span></div>
          <div><Check size={17} /><span>工具动态只保留能转成本地实验的部分。</span></div>
          <div><Check size={17} /><span>读完但不收藏的内容可以批量忽略。</span></div>
        </div>
      </aside>
    </section>
  );
}

function TaskCard({ task, onProgress, onTaskStatus }) {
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
        <button className="secondary-button" onClick={() => onProgress(task.node_slug, { status: 'blocked' })}>卡住</button>
      </footer>
    </article>
  );
}

export function TasksPage({ tasks, tracks, filters, onFiltersChange, onProgress, onTaskStatus }) {
  return (
    <>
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
      <section className="task-list">
        {tasks.length === 0 ? <EmptyState icon={Target} title="暂无实战任务" description="换个状态筛选，或先查看学习路线。" /> : tasks.map((task) => (
          <TaskCard key={task.id} task={task} onProgress={onProgress} onTaskStatus={onTaskStatus} />
        ))}
      </section>
    </>
  );
}

function ProgressRow({ item, onProgress, onOpenLesson }) {
  const status = item.status || 'not_started';
  return (
    <article className="progress-row">
      <div className="progress-main">
        <span className="eyebrow">{item.track_title} / {item.phase}</span>
        <h3>{item.node_title}</h3>
        <div className="meta-row">
          <span>{item.resource_count} 资源</span>
          <span>{item.done_task_count || 0}/{item.task_count} 任务</span>
          <span>掌握度 {Math.round((item.mastery_score || 0) * 100)}%</span>
        </div>
        <ProgressBar value={item.mastery_score || 0} />
        <p className="progress-suggestion">{item.blocked_reason || item.next_suggestion}</p>
      </div>
      <div className="node-actions">
        <StatusPill status={status} labels={STATUS_LABELS} />
        <IconButton title="打开学堂" onClick={() => onOpenLesson(item.node_slug)}><FileText size={17} /></IconButton>
        <IconButton title="进行中" onClick={() => onProgress(item.node_slug, { status: 'active' })}><Play size={17} /></IconButton>
        <IconButton title="完成" onClick={() => onProgress(item.node_slug, { status: 'done', mastery_score: 1 })}><Check size={17} /></IconButton>
      </div>
    </article>
  );
}

export function ProgressPage({ progress, onProgress, onOpenLesson }) {
  const done = progress.filter((item) => item.status === 'done').length;
  const active = progress.filter((item) => item.status === 'active').length;
  const blocked = progress.filter((item) => item.status === 'blocked').length;
  return (
    <section className="progress-workbench">
      <div className="progress-insights">
        <article className="command-card"><span>完成节点</span><strong>{done}</strong></article>
        <article className="command-card"><span>进行中</span><strong>{active}</strong></article>
        <article className="command-card"><span>卡住</span><strong>{blocked}</strong></article>
      </div>
      <section className="progress-list">
        {progress.length === 0 ? <EmptyState icon={BarChart3} title="暂无进度" /> : progress.map((item) => (
          <ProgressRow key={item.node_slug} item={item} onProgress={onProgress} onOpenLesson={onOpenLesson} />
        ))}
      </section>
    </section>
  );
}

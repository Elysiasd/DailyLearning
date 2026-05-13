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
  Inbox,
  Layers3,
  ListChecks,
  RefreshCw,
  Star,
  Target,
  X
} from 'lucide-react';
import {
  LESSON_SECTIONS,
  DIFFICULTY_FILTERS,
  INBOX_QUALITY_FILTERS,
  INBOX_TOPIC_FILTERS,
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
  SectionHeading,
  StatusPill,
  Tag
} from './ui.jsx';

function scrollToLessonSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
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
        <SectionHeading eyebrow={lesson?.track_title || node?.track_title || '学习焦点'} title="短讲义" description={lesson?.headline || '暂无讲义内容，先进入学堂选择一个知识点。'} />
        <div className="brief-list">
          {(lesson?.key_points || []).slice(0, 2).map((point) => <p key={point}>{point}</p>)}
          {lesson?.example && <p><strong>最小例子：</strong>{lesson.example}</p>}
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

      <article className="study-card play-radar-card">
        <SectionHeading eyebrow="玩法雷达" title="AI 新玩法与 Token 效率" action={<button className="text-button" onClick={() => onNavigate('inbox')}>查看全部</button>} />
        <div className="mini-list quiet play-radar-list">
          {playRadar.map((item) => {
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

      <article className="study-card">
        <SectionHeading eyebrow="精选资源" title="只打开两个" action={<button className="text-button" onClick={() => onNavigate('resources')}>资源库</button>} />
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

      <article className="study-card">
        <SectionHeading eyebrow="情报" title="最多处理三条" action={<button className="text-button" onClick={() => onNavigate('inbox')}>查看情报</button>} />
        <div className="mini-list quiet">
          {(studyToday?.inbox || []).map((item) => (
            <button key={item.id} onClick={() => onNavigate('inbox')}>
              <span>{item.action_card?.headline || item.title}</span>
              <Tag tone={item.action_card?.status === 'pending' ? 'amber' : 'teal'}>{item.action_card?.quality_label || item.source}</Tag>
            </button>
          ))}
          {(studyToday?.inbox || []).length === 0 && <EmptyState icon={Inbox} title="暂无待处理情报" />}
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
    </section>
  );
}

export function TrackCard({ track, active, onOpen }) {
  return (
    <button className={active ? 'track-card active' : 'track-card'} onClick={() => onOpen(track.slug)}>
      <div className="track-top">
        <span>{track.level}</span>
        <strong>{track.node_count || 0} 节点</strong>
      </div>
      <h3>{track.title}</h3>
      <p>{track.description}</p>
      <div className="meta-row">
        <span>{track.resource_count || 0} 资源</span>
        <span>{track.task_count || 0} 任务</span>
      </div>
    </button>
  );
}

function NodeRow({ node, onOpenLesson }) {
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
        <button className="secondary-button" onClick={() => onOpenLesson(node.slug)}>
          <FileText size={17} />
          学 3 分钟
        </button>
      </div>
    </article>
  );
}

export function TracksPage({ tracks, selectedTrack, onOpenTrack, onOpenLesson }) {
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
                <NodeRow key={node.slug} node={node} onOpenLesson={onOpenLesson} />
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

function shortText(value, limit = 180) {
  const text = String(value || '').replace(/\s+/g, ' ').trim();
  if (text.length <= limit) return text;
  return `${text.slice(0, limit - 1).trim()}…`;
}

function LessonReader({ lesson }) {
  if (!lesson) {
    return <EmptyState icon={FileText} title="暂无讲义" description="请选择左侧知识点。" />;
  }
  const resources = uniqueResources([...(lesson.resources || []), ...(lesson.further_reading || [])]);
  const terms = (lesson.key_terms || []).slice(0, 5);
  const steps = (lesson.learn_steps || []).slice(0, 3);
  const firstTask = (lesson.tasks || [])[0];
  return (
    <article className="lesson-reader">
      <header className="lesson-hero" id="overview">
        <div>
          <span className="eyebrow">{lesson.track_title} / {lesson.node_phase}</span>
          <h2>{lesson.node_title}</h2>
          <p>{shortText(lesson.overview, 180)}</p>
        </div>
        <div className="lesson-hero-meta">
          <Difficulty value={lesson.node_difficulty} />
          <Tag tone="teal">{terms.length} 个核心术语</Tag>
          {firstTask && <Tag tone="blue">{minutes(firstTask.estimated_minutes)}</Tag>}
        </div>
      </header>

      <LessonSection id="plain" title="3 分钟理解" tone="prose">
        {paragraphs(lesson.plain_explanation).slice(0, 2).map((text) => <p key={text}>{shortText(text, 220)}</p>)}
      </LessonSection>

      <LessonSection id="terms" title="必须掌握">
        <div className="term-grid">
          {terms.map((term) => {
            const label = typeof term === 'string' ? term : term.term;
            const explanation = typeof term === 'string' ? '' : term.explanation;
            return (
              <div className="term-card" key={label}>
                <strong>{label}</strong>
                {explanation && <span>{shortText(explanation, 96)}</span>}
              </div>
            );
          })}
        </div>
      </LessonSection>

      <LessonSection id="example" title="最小例子" tone="example">
        {paragraphs(lesson.mini_example).slice(0, 1).map((text) => <p key={text}>{shortText(text, 260)}</p>)}
      </LessonSection>

      <LessonSection id="practice" title="今天要做" tone="practice">
        {firstTask ? (
          <div className="lesson-task compact-task">
            <strong>{firstTask.title}</strong>
            <span>{shortText(firstTask.goal, 150)}</span>
            <Tag tone="blue">{minutes(firstTask.estimated_minutes)}</Tag>
          </div>
        ) : (
          paragraphs(lesson.practice_prompt).slice(0, 1).map((text) => <p key={text}>{shortText(text, 220)}</p>)
        )}
      </LessonSection>

      <LessonSection id="resources" title="关联资源">
        <div className="lesson-links">
          {resources.slice(0, 3).map((resource) => (
            <a key={resource.url || resource.external_id || resource.title} href={resource.url} target="_blank" rel="noreferrer">
              <span>{resource.title}</span>
              <ExternalLink size={15} />
            </a>
          ))}
          {resources.length === 0 && <span className="muted-text">暂无关联资源</span>}
        </div>
      </LessonSection>

      <details className="deep-read-panel">
        <summary>展开深读讲义</summary>
        <LessonSection id="model" title="理解模型" tone="prose">
          {paragraphs(lesson.mental_model).map((text) => <p key={text}>{text}</p>)}
        </LessonSection>
        <LessonSection id="pitfalls" title="常见误区">
          <ul>{(lesson.common_misunderstandings || []).map((item) => <li key={item}>{item}</li>)}</ul>
        </LessonSection>
        <LessonSection id="steps" title="推荐学习顺序">
          <ol>{steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </LessonSection>
        <LessonSection id="tasks" title="更多任务">
          <div className="lesson-task-list">
            {(lesson.tasks || []).slice(1, 4).map((task) => (
              <div className="lesson-task" key={task.id}>
                <strong>{task.title}</strong>
                <span>{shortText(task.goal, 140)}</span>
                <Tag tone="blue">{minutes(task.estimated_minutes)}</Tag>
              </div>
            ))}
            {(lesson.tasks || []).length <= 1 && <span className="muted-text">暂无更多任务</span>}
          </div>
        </LessonSection>
      </details>
    </article>
  );
}

function LessonToc({ lesson, activeSection }) {
  if (!lesson) return null;
  const resources = uniqueResources([...(lesson.resources || []), ...(lesson.further_reading || [])]);
  const firstTask = (lesson.tasks || [])[0];
  return (
    <aside className="lesson-toc">
      <section className="toc-card next-card">
        <span className="eyebrow">下一步</span>
        <h3>{lesson.node_title}</h3>
        <div className="toc-actions">
          <button className="secondary-button" onClick={() => scrollToLessonSection('plain')}>读短讲义</button>
          <button className="primary-small" onClick={() => scrollToLessonSection('practice')}>做任务</button>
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
          {firstTask ? (
            <button key={firstTask.id} onClick={() => scrollToLessonSection('practice')}>
              <ListChecks size={15} />
              <span>{firstTask.title}</span>
            </button>
          ) : <span className="muted-text">暂无实战任务</span>}
        </div>
      </section>
    </aside>
  );
}

export function LessonsPage({ tracks, lessons, selectedLesson, selectedLessonTrackSlug, onSelectTrack, onOpenLesson, onRetry, errorMessage }) {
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
        {errorMessage ? <ErrorState message={errorMessage} onRetry={onRetry} /> : <LessonReader lesson={selectedLesson} />}
      </main>

      <LessonToc lesson={selectedLesson} activeSection={activeSection} />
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
          <span>主题</span>
          <div className="filter-row vertical">
            {INBOX_TOPIC_FILTERS.map((topic) => (
              <button key={topic} className={filters.topic === topic ? 'topic-tab active' : 'topic-tab'} onClick={() => updateFilter(onFiltersChange, 'topic', topic)}>
                {topic}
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
          <TaskCard key={task.id} task={task} onTaskStatus={onTaskStatus} />
        ))}
      </section>
    </>
  );
}

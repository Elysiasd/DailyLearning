import React from 'react';
import { createRoot } from 'react-dom/client';
import {
  Archive,
  BarChart3,
  BookMarked,
  BookOpen,
  Check,
  ChevronRight,
  CircleAlert,
  Clock,
  ExternalLink,
  FileText,
  Inbox,
  Layers3,
  ListChecks,
  LoaderCircle,
  Play,
  RefreshCw,
  Search,
  Star,
  Target,
  X
} from 'lucide-react';
import './styles.css';

const NAV = [
  ['tracks', BookOpen, '学习路线'],
  ['lessons', FileText, '学堂'],
  ['resources', Archive, '资源库'],
  ['inbox', Inbox, '情报收件箱'],
  ['tasks', Target, '实战任务'],
  ['progress', BarChart3, '进度']
];

const VIEW_COPY = {
  tracks: ['学习路线', '路线总览'],
  lessons: ['学堂', '文本讲义'],
  resources: ['资源库', '课程 / 仓库 / 论文 / 社区帖'],
  inbox: ['情报收件箱', '每日学习动作'],
  tasks: ['实战任务', '项目练习'],
  progress: ['进度面板', '路线掌握状态']
};

const RESOURCE_TYPES = ['全部', 'course', 'book', 'repo', 'article', 'paper-feed'];
const STATUS_LABELS = {
  not_started: '未开始',
  active: '进行中',
  blocked: '卡住',
  done: '完成'
};

const LESSON_SECTIONS = [
  ['overview', '导学'],
  ['plain', '白话解释'],
  ['terms', '核心术语'],
  ['model', '理解模型'],
  ['example', '最小例子'],
  ['pitfalls', '常见误区'],
  ['steps', '学习顺序'],
  ['practice', '动手练习']
];

function formatDate(value) {
  if (!value) return '未知时间';
  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  }).format(new Date(value));
}

function minutes(value) {
  const total = Number(value || 0);
  if (!total) return '时间未定';
  if (total < 60) return `${total} 分钟`;
  return `${Math.round(total / 60)} 小时`;
}

async function requestJson(url, options) {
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
      throw new Error('没有找到对应内容。若刚更新过代码，请确认 8001 后端服务已重启。');
    }
    throw new Error(detail || '请求失败，请稍后重试。');
  }
  return response.json();
}

function EmptyState({ icon: Icon, title, action }) {
  return (
    <div className="empty-state">
      <Icon size={32} />
      <span>{title}</span>
      {action}
    </div>
  );
}

function ErrorState({ message, onRetry }) {
  return (
    <div className="empty-state error-state">
      <CircleAlert size={32} />
      <span>{message || '加载失败，请稍后重试。'}</span>
      {onRetry && (
        <button className="secondary-button" onClick={onRetry}>
          <RefreshCw size={16} />
          重新加载
        </button>
      )}
    </div>
  );
}

function Tag({ children }) {
  return <span className="tag">{children}</span>;
}

function Difficulty({ value }) {
  return <span className="difficulty">难度 {Number(value || 1)}</span>;
}

function paragraphs(value) {
  return String(value || '')
    .split(/\n+/)
    .map((part) => part.trim())
    .filter(Boolean);
}

function scrollToLessonSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function uniqueResources(resources) {
  const seen = new Set();
  return resources.filter((resource) => {
    const key = resource.url || resource.external_id || resource.title;
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function TrackCard({ track, active, onOpen }) {
  return (
    <button className={active ? 'track-card active' : 'track-card'} onClick={() => onOpen(track.slug)}>
      <div className="track-top">
        <span>{track.level}</span>
        <strong>{Math.round((track.completion || 0) * 100)}%</strong>
      </div>
      <h2>{track.title}</h2>
      <p>{track.description}</p>
      <div className="meter">
        <span style={{ width: `${Math.round((track.completion || 0) * 100)}%` }} />
      </div>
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
      <div>
        <div className="eyebrow">{node.phase}</div>
        <h3>{node.title}</h3>
        <p>{node.summary}</p>
        <div className="tag-row">
          <Difficulty value={node.difficulty} />
          {(node.topics || []).slice(0, 3).map((topic) => (
            <Tag key={topic}>{topic}</Tag>
          ))}
        </div>
      </div>
      <div className="node-actions">
        <span className={`status-pill ${status}`}>{STATUS_LABELS[status] || status}</span>
        <button className="icon-button" title="打开学堂" onClick={() => onOpenLesson(node.slug)}>
          <FileText size={17} />
        </button>
        <button className="icon-button" title="标记进行中" onClick={() => onProgress(node.slug, { status: 'active' })}>
          <Play size={17} />
        </button>
        <button className="icon-button" title="标记完成" onClick={() => onProgress(node.slug, { status: 'done', mastery_score: 1 })}>
          <Check size={17} />
        </button>
      </div>
    </article>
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

function ResourceCard({ resource }) {
  return (
    <article className="resource-card">
      <header className="card-header">
        <div className="source-line">
          <span className="source-badge">{resource.resource_type}</span>
          <span className="category">{resource.source}</span>
          <span className="time">
            <Clock size={14} />
            {minutes(resource.estimated_minutes)}
          </span>
        </div>
        <Difficulty value={resource.difficulty} />
      </header>
      <h2>{resource.title}</h2>
      <p>{resource.summary}</p>
      <div className="route-line">
        <Layers3 size={15} />
        <span>{resource.track_title || '未归入路线'} / {resource.node_title || resource.node_slug}</span>
      </div>
      <div className="tag-row">
        {(resource.topics || []).slice(0, 4).map((topic) => (
          <Tag key={topic}>{topic}</Tag>
        ))}
      </div>
      <a className="open-link" href={resource.url} target="_blank" rel="noreferrer">
        打开资源
        <ExternalLink size={15} />
      </a>
    </article>
  );
}

function LessonReader({ lesson, onProgress }) {
  if (!lesson) {
    return <EmptyState icon={FileText} title="暂无讲义" />;
  }
  const resources = uniqueResources([...(lesson.resources || []), ...(lesson.further_reading || [])]);
  return (
    <article className="lesson-reader">
      <header className="lesson-hero" id="overview">
        <div>
          <span className="eyebrow">{lesson.track_title} / {lesson.node_phase}</span>
          <h1>{lesson.node_title}</h1>
          <p>{lesson.overview}</p>
        </div>
        <div className="lesson-hero-meta">
          <Difficulty value={lesson.node_difficulty} />
          <Tag>{(lesson.key_terms || []).length} 个术语</Tag>
          <Tag>{(lesson.learn_steps || []).length} 步学习</Tag>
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
        {paragraphs(lesson.plain_explanation).map((text) => (
          <p key={text}>{text}</p>
        ))}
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
        {paragraphs(lesson.mental_model).map((text) => (
          <p key={text}>{text}</p>
        ))}
      </LessonSection>

      <LessonSection id="example" title="最小例子" tone="example">
        {paragraphs(lesson.mini_example).map((text) => (
          <p key={text}>{text}</p>
        ))}
      </LessonSection>

      <LessonSection id="pitfalls" title="常见误区">
        <ul>
          {(lesson.common_misunderstandings || []).map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </LessonSection>

      <LessonSection id="steps" title="推荐学习顺序">
        <ol>
          {(lesson.learn_steps || []).map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </LessonSection>

      <LessonSection id="practice" title="动手练习" tone="practice">
        {paragraphs(lesson.practice_prompt).map((text) => (
          <p key={text}>{text}</p>
        ))}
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
                <Tag>{minutes(task.estimated_minutes)}</Tag>
              </div>
            ))}
          </div>
        </LessonSection>
      )}
    </article>
  );
}

function LessonToc({ lesson, onProgress, activeSection }) {
  if (!lesson) {
    return null;
  }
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
            <button
              key={id}
              className={activeSection === id ? 'active' : ''}
              onClick={() => scrollToLessonSection(id)}
            >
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

function LessonWorkspace({
  tracks,
  lessons,
  selectedLesson,
  selectedLessonTrackSlug,
  onSelectTrack,
  onOpenLesson,
  onProgress,
  onRetry,
  errorMessage
}) {
  const [activeSection, setActiveSection] = React.useState('overview');

  React.useEffect(() => {
    if (!selectedLesson) return undefined;
    setActiveSection('overview');
    let observer;
    const frame = window.requestAnimationFrame(() => {
      const nodes = LESSON_SECTIONS
        .map(([id]) => document.getElementById(id))
        .filter(Boolean);
      observer = new IntersectionObserver((entries) => {
        const visibleEntry = entries
          .filter((entry) => entry.isIntersecting)
          .sort((left, right) => left.boundingClientRect.top - right.boundingClientRect.top)[0];
        if (visibleEntry) {
          setActiveSection(visibleEntry.target.id);
        }
      }, {
        rootMargin: '-140px 0px -62% 0px',
        threshold: [0, 0.12, 0.24]
      });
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
          <button className={!selectedLessonTrackSlug ? 'topic-tab active' : 'topic-tab'} onClick={() => onSelectTrack(null)}>
            全部
          </button>
          {tracks.map((track) => (
            <button
              key={track.slug}
              className={selectedLessonTrackSlug === track.slug ? 'topic-tab active' : 'topic-tab'}
              onClick={() => onSelectTrack(track.slug)}
            >
              {track.title}
            </button>
          ))}
        </div>
        <div className="lesson-list">
          {errorMessage ? (
            <ErrorState message={errorMessage} onRetry={onRetry} />
          ) : lessons.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="暂无讲义"
              action={<button className="secondary-button" onClick={onRetry}>重新加载</button>}
            />
          ) : lessons.map((lesson) => (
            <LessonCard
              key={lesson.node_slug}
              lesson={lesson}
              active={selectedLesson?.node_slug === lesson.node_slug}
              onOpen={onOpenLesson}
            />
          ))}
        </div>
      </aside>

      <main className="lesson-reading-shell">
        {errorMessage ? (
          <ErrorState message={errorMessage} onRetry={onRetry} />
        ) : (
          <LessonReader lesson={selectedLesson} onProgress={onProgress} />
        )}
      </main>

      <LessonToc lesson={selectedLesson} onProgress={onProgress} activeSection={activeSection} />
    </section>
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
          <span className="time">
            <Clock size={14} />
            {formatDate(item.published_at)}
          </span>
        </div>
        <span className={action.status === 'pending' ? 'pending' : 'confidence'}>
          {action.status === 'pending' ? '待智能归类' : `${Math.round((action.confidence || 0) * 100)}%`}
        </span>
      </header>
      <h2>{action.headline || item.title}</h2>
      <p>{item.title}</p>
      <div className="action-box">
        <strong>{item.track_title || '未归入路线'} / {item.node_title || '待选择节点'}</strong>
        <span>{action.why_relevant || '等待分类后生成学习动作。'}</span>
        <span>{action.next_action || '先打开原文快速判断是否值得收藏。'}</span>
      </div>
      <div className="tag-row">
        <Tag>{action.action_type || 'read'}</Tag>
        <Difficulty value={action.difficulty} />
        <Tag>{minutes(action.estimated_minutes)}</Tag>
        {(item.topics || []).slice(0, 3).map((topic) => (
          <Tag key={topic}>{topic}</Tag>
        ))}
      </div>
      <footer className="card-actions">
        <button
          className={signal.favorite ? 'icon-button active' : 'icon-button'}
          title="收藏"
          onClick={() => onSignal(item.id, { favorite: !signal.favorite })}
        >
          <Star size={18} />
        </button>
        <button
          className={signal.read ? 'icon-button active' : 'icon-button'}
          title="已读"
          onClick={() => onSignal(item.id, { read: !signal.read })}
        >
          <Check size={18} />
        </button>
        <button className="icon-button" title="重新归类" onClick={() => onClassify(item.id)}>
          <RefreshCw size={17} />
        </button>
        <button className="icon-button" title="不感兴趣" onClick={() => onSignal(item.id, { ignored: true })}>
          <X size={18} />
        </button>
        <a className="open-link" href={item.url} target="_blank" rel="noreferrer">
          原文
          <ExternalLink size={15} />
        </a>
      </footer>
    </article>
  );
}

function TaskCard({ task, onProgress }) {
  return (
    <article className="task-card">
      <header className="card-header">
        <div className="source-line">
          <span className="source-badge">{task.track_title}</span>
          <span className="category">{task.node_title}</span>
        </div>
        <Difficulty value={task.difficulty} />
      </header>
      <h2>{task.title}</h2>
      <p>{task.goal}</p>
      <ol>
        {(task.steps || []).map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      <div className="deliverable">
        <strong>交付物</strong>
        <span>{task.deliverable}</span>
      </div>
      <footer className="card-actions">
        <Tag>{minutes(task.estimated_minutes)}</Tag>
        <button className="secondary-button" onClick={() => onProgress(task.node_slug, { status: 'active' })}>
          开始节点
        </button>
        <button className="primary-small" onClick={() => onProgress(task.node_slug, { status: 'done', mastery_score: 1 })}>
          完成节点
        </button>
      </footer>
    </article>
  );
}

function ProgressRow({ item, onProgress }) {
  const status = item.status || 'not_started';
  return (
    <article className="progress-row">
      <div>
        <span className="eyebrow">{item.track_title} / {item.phase}</span>
        <h3>{item.node_title}</h3>
        <div className="meta-row">
          <span>{item.resource_count} 资源</span>
          <span>{item.task_count} 任务</span>
          <span>掌握度 {Math.round((item.mastery_score || 0) * 100)}%</span>
        </div>
      </div>
      <div className="node-actions">
        <span className={`status-pill ${status}`}>{STATUS_LABELS[status] || status}</span>
        <button className="icon-button" title="进行中" onClick={() => onProgress(item.node_slug, { status: 'active' })}>
          <Play size={17} />
        </button>
        <button className="icon-button" title="完成" onClick={() => onProgress(item.node_slug, { status: 'done', mastery_score: 1 })}>
          <Check size={17} />
        </button>
      </div>
    </article>
  );
}

function App() {
  const [view, setView] = React.useState('tracks');
  const [config, setConfig] = React.useState(null);
  const [tracks, setTracks] = React.useState([]);
  const [selectedTrackSlug, setSelectedTrackSlug] = React.useState(null);
  const [selectedTrack, setSelectedTrack] = React.useState(null);
  const [lessons, setLessons] = React.useState([]);
  const [selectedLessonTrackSlug, setSelectedLessonTrackSlug] = React.useState(null);
  const [selectedLessonSlug, setSelectedLessonSlug] = React.useState(null);
  const [selectedLesson, setSelectedLesson] = React.useState(null);
  const [resources, setResources] = React.useState([]);
  const [tasks, setTasks] = React.useState([]);
  const [inbox, setInbox] = React.useState([]);
  const [progress, setProgress] = React.useState([]);
  const [query, setQuery] = React.useState('');
  const [resourceType, setResourceType] = React.useState('全部');
  const [loading, setLoading] = React.useState(false);
  const [message, setMessage] = React.useState('');
  const [lessonError, setLessonError] = React.useState('');

  const loadTrackList = React.useCallback(async () => {
    const data = await requestJson('/api/tracks');
    setTracks(data.tracks);
    setSelectedTrackSlug((current) => current || data.tracks[0]?.slug || null);
  }, []);

  const loadTrackDetail = React.useCallback(async (slug) => {
    if (!slug) {
      setSelectedTrack(null);
      return;
    }
    const detail = await requestJson(`/api/tracks/${slug}`);
    setSelectedTrack(detail);
  }, []);

  const loadLessonList = React.useCallback(async (trackSlug) => {
    const params = new URLSearchParams({ limit: '200' });
    if (query.trim()) params.set('q', query.trim());
    if (trackSlug) params.set('track_slug', trackSlug);
    const data = await requestJson(`/api/lessons?${params}`);
    setLessonError('');
    setLessons(data.lessons);
    if (data.lessons.length === 0) {
      setSelectedLesson(null);
    }
    setSelectedLessonSlug((current) =>
      data.lessons.some((lesson) => lesson.node_slug === current)
        ? current
        : data.lessons[0]?.node_slug || null
    );
  }, [query]);

  const loadLessonDetail = React.useCallback(async (slug) => {
    if (!slug) {
      setSelectedLesson(null);
      return;
    }
    const detail = await requestJson(`/api/lessons/${slug}`);
    setLessonError('');
    setSelectedLesson(detail);
  }, []);

  const loadResources = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '120' });
    if (query.trim()) params.set('q', query.trim());
    if (resourceType !== '全部') params.set('resource_type', resourceType);
    const data = await requestJson(`/api/resources?${params}`);
    setResources(data.resources);
  }, [query, resourceType]);

  const loadInbox = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '60' });
    if (query.trim()) params.set('q', query.trim());
    const data = await requestJson(`/api/inbox?${params}`);
    setInbox(data.items);
  }, [query]);

  const loadTasks = React.useCallback(async () => {
    const data = await requestJson('/api/tasks?limit=120');
    setTasks(data.tasks);
  }, []);

  const loadProgress = React.useCallback(async () => {
    const data = await requestJson('/api/progress');
    setProgress(data.items);
  }, []);

  React.useEffect(() => {
    requestJson('/api/config').then(setConfig).catch(() => setConfig(null));
    loadTrackList().catch((error) => setMessage(error.message));
    loadInbox().catch(() => {});
    loadTasks().catch(() => {});
    loadProgress().catch(() => {});
    loadResources().catch(() => {});
    loadLessonList().catch(() => {});
  }, []);

  React.useEffect(() => {
    if (view !== 'tracks' || !selectedTrackSlug) return;
    loadTrackDetail(selectedTrackSlug).catch((error) => setMessage(error.message));
  }, [view, selectedTrackSlug, loadTrackDetail]);

  React.useEffect(() => {
    if (view !== 'lessons') return;
    if (!selectedLessonSlug && lessons.length > 0) {
      setSelectedLessonSlug(lessons[0].node_slug);
    }
    if (selectedLessonSlug) {
      loadLessonDetail(selectedLessonSlug).catch((error) => setLessonError(error.message));
    }
  }, [view, selectedLessonSlug, lessons, loadLessonDetail]);

  React.useEffect(() => {
    if (view === 'tracks') {
      setLoading(true);
      loadTrackList()
        .catch((error) => setMessage(error.message))
        .finally(() => setLoading(false));
    }
    if (view === 'lessons') {
      setLoading(true);
      loadLessonList(selectedLessonTrackSlug)
        .catch((error) => setLessonError(error.message))
        .finally(() => setLoading(false));
    }
    if (view === 'resources') {
      setLoading(true);
      loadResources()
        .catch((error) => setMessage(error.message))
        .finally(() => setLoading(false));
    }
    if (view === 'inbox') {
      setLoading(true);
      loadInbox()
        .catch((error) => setMessage(error.message))
        .finally(() => setLoading(false));
    }
    if (view === 'tasks') {
      setLoading(true);
      loadTasks()
        .catch((error) => setMessage(error.message))
        .finally(() => setLoading(false));
    }
    if (view === 'progress') {
      setLoading(true);
      loadProgress()
        .catch((error) => setMessage(error.message))
        .finally(() => setLoading(false));
    }
  }, [view, query, resourceType, loadTrackList, loadLessonList, loadResources, loadInbox, loadTasks, loadProgress, selectedLessonTrackSlug]);

  async function openTrack(slug) {
    try {
      setSelectedTrackSlug(slug);
      await loadTrackDetail(slug);
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function openLesson(slug) {
    try {
      setSelectedLessonSlug(slug);
      setView('lessons');
      await loadLessonDetail(slug);
    } catch (error) {
      setLessonError(error.message);
    }
  }

  async function selectLessonTrack(slug) {
    setSelectedLessonTrackSlug(slug);
    setSelectedLessonSlug(null);
    try {
      await loadLessonList(slug);
    } catch (error) {
      setLessonError(error.message);
    }
  }

  async function retryLessons() {
    try {
      await loadLessonList(selectedLessonTrackSlug);
      if (selectedLessonSlug) {
        await loadLessonDetail(selectedLessonSlug);
      }
    } catch (error) {
      setLessonError(error.message);
    }
  }

  async function collect() {
    setLoading(true);
    setMessage('');
    try {
      const result = await requestJson('/api/collect?source=linux_do', { method: 'POST' });
      setMessage(`已收录 ${result.saved_count} 条，归类 ${result.classified_count || 0} 条`);
      await loadInbox();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function classifyPending() {
    setLoading(true);
    setMessage('');
    try {
      const result = await requestJson('/api/source-items/classify?limit=100&source=linux.do', { method: 'POST' });
      setMessage(`已归类 ${result.classified_count} 条，LLM ${result.llm_configured ? '可用' : '未配置'}`);
      await loadInbox();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function classifyOne(id) {
    const updated = await requestJson(`/api/source-items/${id}/classify`, { method: 'POST' });
    setInbox((current) => current.map((entry) => (entry.id === id ? updated : entry)));
  }

  async function signal(id, patch) {
    await requestJson(`/api/items/${id}/signal`, {
      method: 'PATCH',
      body: JSON.stringify(patch)
    });
    setInbox((current) =>
      current
        .map((entry) => (entry.id === id ? { ...entry, user_signal: { ...entry.user_signal, ...patch } } : entry))
        .filter((entry) => !entry.user_signal?.ignored)
    );
  }

  async function updateProgress(nodeSlug, patch) {
    await requestJson(`/api/progress/${nodeSlug}`, {
      method: 'PATCH',
      body: JSON.stringify(patch)
    });
    await Promise.all([
      loadTrackList(),
      loadProgress(),
      selectedLessonSlug ? loadLessonDetail(selectedLessonSlug) : Promise.resolve(),
      selectedTrackSlug ? loadTrackDetail(selectedTrackSlug) : Promise.resolve()
    ]);
  }

  const stats = config?.stats || {};
  const [pageTitle, pageSubtitle] = VIEW_COPY[view] || ['AI 学习系统', ''];

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Layers3 size={24} />
          <div>
            <strong>AI 学习系统</strong>
            <span>{config?.daily_time || '09:00'} · {config?.timezone || 'Asia/Shanghai'}</span>
          </div>
        </div>
        <nav>
          {NAV.map(([key, Icon, label]) => (
            <button key={key} className={view === key ? 'nav-button active' : 'nav-button'} onClick={() => setView(key)}>
              <Icon size={18} />
              {label}
            </button>
          ))}
        </nav>
        <div className="sidebar-stats">
          <span>{stats.tracks || tracks.length} 路线</span>
          <span>{stats.lessons || lessons.length} 讲义</span>
          <span>{stats.resources || resources.length} 资源</span>
          <span>{stats.action_cards || inbox.length} 情报卡</span>
        </div>
      </aside>

      <section className="workspace">
        <header className="page-head">
          <div className="page-head-copy">
            <span className="eyebrow">本地 AI 学习系统</span>
            <h1>{pageTitle}</h1>
            <p>{pageSubtitle}</p>
          </div>
          {view === 'lessons' && (
            <div className="page-head-badge">
              <BookMarked size={16} />
              <span>文本学堂</span>
            </div>
          )}
        </header>

        <header className={view === 'lessons' ? 'toolbar lesson-toolbar' : 'toolbar'}>
          <div className="search-box">
            <Search size={18} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={view === 'lessons' ? '搜索知识点、术语和讲义' : view === 'resources' ? '搜索课程、仓库、论文、文章' : view === 'inbox' ? '搜索情报和动作卡' : '搜索当前视图'}
            />
          </div>
          {view === 'lessons' ? (
            <button className="secondary-button" onClick={retryLessons} disabled={loading}>
              {loading ? <LoaderCircle className="spin" size={18} /> : <RefreshCw size={18} />}
              重新加载
            </button>
          ) : (
            <>
              <button className="secondary-button" onClick={classifyPending} disabled={loading}>
                <RefreshCw size={18} />
                归类
              </button>
              <button className="primary-button" onClick={collect} disabled={loading}>
                {loading ? <LoaderCircle className="spin" size={18} /> : <RefreshCw size={18} />}
                抓取
              </button>
            </>
          )}
        </header>

        {message && view !== 'lessons' && <div className="status-line">{message}</div>}

        {view === 'tracks' && (
          <section className="split-layout">
            <div className="track-list">
              {tracks.map((track) => (
                <TrackCard
                  key={track.slug}
                  track={track}
                  active={selectedTrack?.slug === track.slug}
                  onOpen={openTrack}
                />
              ))}
            </div>
            <div className="detail-panel">
              {!selectedTrack ? (
                <EmptyState icon={BookOpen} title="暂无学习路线" />
              ) : (
                <>
                  <header className="section-heading">
                    <span>{selectedTrack.level}</span>
                    <h1>{selectedTrack.title}</h1>
                    <p>{selectedTrack.description}</p>
                  </header>
                  <div className="node-list">
                    {(selectedTrack.nodes || []).map((node) => (
                      <NodeRow key={node.slug} node={node} onProgress={updateProgress} onOpenLesson={openLesson} />
                    ))}
                  </div>
                </>
              )}
            </div>
          </section>
        )}

        {view === 'lessons' && (
          <LessonWorkspace
            tracks={tracks}
            lessons={lessons}
            selectedLesson={selectedLesson}
            selectedLessonTrackSlug={selectedLessonTrackSlug}
            onSelectTrack={selectLessonTrack}
            onOpenLesson={openLesson}
            onProgress={updateProgress}
            onRetry={retryLessons}
            errorMessage={lessonError}
          />
        )}

        {view === 'resources' && (
          <>
            <div className="filter-row">
              {RESOURCE_TYPES.map((type) => (
                <button
                  key={type}
                  className={resourceType === type ? 'topic-tab active' : 'topic-tab'}
                  onClick={() => setResourceType(type)}
                >
                  {type}
                </button>
              ))}
            </div>
            <section className="content-list">
              {resources.length === 0 ? <EmptyState icon={Archive} title="暂无资源" /> : resources.map((resource) => (
                <ResourceCard key={resource.external_id} resource={resource} />
              ))}
            </section>
          </>
        )}

        {view === 'inbox' && (
          <section className="content-list">
            {inbox.length === 0 ? <EmptyState icon={Inbox} title="暂无情报动作卡" /> : inbox.map((item) => (
              <InboxCard key={item.id} item={item} onSignal={signal} onClassify={classifyOne} />
            ))}
          </section>
        )}

        {view === 'tasks' && (
          <section className="content-list">
            {tasks.length === 0 ? <EmptyState icon={Target} title="暂无实战任务" /> : tasks.map((task) => (
              <TaskCard key={task.id} task={task} onProgress={updateProgress} />
            ))}
          </section>
        )}

        {view === 'progress' && (
          <section className="progress-list">
            {progress.length === 0 ? <EmptyState icon={BarChart3} title="暂无进度" /> : progress.map((item) => (
              <ProgressRow key={item.node_slug} item={item} onProgress={updateProgress} />
            ))}
          </section>
        )}
      </section>
    </main>
  );
}

createRoot(document.getElementById('root')).render(<App />);

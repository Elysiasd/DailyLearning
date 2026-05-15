import React from 'react';
import { BookMarked, ChevronRight, ExternalLink, FileText, ListChecks } from 'lucide-react';
import { LESSON_SECTIONS, minutes, paragraphs, uniqueResources } from '../constants';
import { Difficulty, EmptyState, ErrorState, Tag } from '../ui.jsx';

function scrollToLessonSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function shortText(value, limit = 180) {
  const text = String(value || '').replace(/\s+/g, ' ').trim();
  if (text.length <= limit) return text;
  return `${text.slice(0, limit - 1).trim()}...`;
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
          <p>{shortText(lesson.overview, 150)}</p>
        </div>
        <div className="lesson-hero-meta">
          <Difficulty value={lesson.node_difficulty} />
          <Tag tone="teal">{terms.length} 个核心术语</Tag>
          {firstTask && <Tag tone="blue">{minutes(firstTask.estimated_minutes)}</Tag>}
        </div>
      </header>

      <LessonSection id="plain" title="3 分钟理解" tone="prose">
        {paragraphs(lesson.plain_explanation).slice(0, 1).map((text) => <p key={text}>{shortText(text, 180)}</p>)}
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

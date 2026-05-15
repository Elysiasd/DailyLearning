import React from 'react';
import {
  Archive,
  BookOpen,
  FileText,
  Inbox,
  Layers3,
  LayoutDashboard,
  LoaderCircle,
  RefreshCw,
  Search,
  Target
} from 'lucide-react';
import { VIEW_COPY } from './constants';
import { useLearningData } from './hooks/useLearningData';
import {
  DashboardPage,
  InboxPage,
  LessonsPage,
  ResourcesPage,
  TasksPage,
  TracksPage
} from './pages/index.js';
import { ErrorState } from './ui.jsx';

const NAV = [
  ['dashboard', LayoutDashboard, '每日学习台'],
  ['tracks', BookOpen, '学习路线'],
  ['lessons', FileText, '学堂'],
  ['resources', Archive, '资源库'],
  ['inbox', Inbox, '情报'],
  ['tasks', Target, '任务']
];

const VIEW_TO_PATH = {
  dashboard: '/',
  tracks: '/tracks',
  lessons: '/lessons',
  resources: '/resources',
  inbox: '/inbox',
  tasks: '/tasks'
};

const PATH_TO_VIEW = Object.fromEntries(Object.entries(VIEW_TO_PATH).map(([view, path]) => [path, view]));

function viewFromPath(pathname) {
  return PATH_TO_VIEW[pathname] || 'dashboard';
}

function searchPlaceholder(view) {
  if (view === 'lessons') return '搜索知识点、术语和讲义';
  if (view === 'resources') return '搜索课程、仓库、论文、文章';
  if (view === 'inbox') return '搜索情报和动作卡';
  if (view === 'tasks') return '搜索任务和交付物';
  return '搜索当前视图';
}

export default function App() {
  const [view, setView] = React.useState(() => viewFromPath(window.location.pathname));

  function navigateView(nextView) {
    setView(nextView);
    const nextPath = VIEW_TO_PATH[nextView] || '/';
    if (window.location.pathname !== nextPath) {
      window.history.pushState({}, '', nextPath);
    }
  }

  React.useEffect(() => {
    const handlePopState = () => setView(viewFromPath(window.location.pathname));
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const { state, actions } = useLearningData(view, navigateView);
  const {
    config,
    dashboard,
    studyToday,
    tracks,
    selectedTrack,
    lessons,
    selectedLessonTrackSlug,
    selectedLesson,
    resources,
    tasks,
    inbox,
    currentQuery,
    resourceFilters,
    inboxFilters,
    taskFilters,
    loading,
    message,
    pageError,
    lessonError
  } = state;
  const {
    updatePageQuery,
    setResourceFilters,
    setInboxFilters,
    setTaskFilters,
    runWithLoading,
    refreshCurrent,
    openTrack,
    openLesson,
    selectLessonTrack,
    retryLessons,
    collect,
    classifyPending,
    classifyOne,
    signal,
    updateTask,
    classifyVisibleInbox,
    ignoreReadInbox
  } = actions;

  const stats = dashboard?.stats || {};
  const [pageTitle, pageSubtitle] = VIEW_COPY[view] || ['AI 学习系统', ''];
  const showGlobalActions = view === 'dashboard' || view === 'inbox';

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Layers3 size={24} />
          <div>
            <strong>Daily Learning</strong>
            <span>{config?.daily_time || '09:00'} · {config?.timezone || 'Asia/Shanghai'}</span>
          </div>
        </div>
        <nav className="main-nav">
          {NAV.map(([key, Icon, label]) => (
            <button key={key} className={view === key ? 'nav-button active' : 'nav-button'} onClick={() => navigateView(key)}>
              <Icon size={18} />
              {label}
            </button>
          ))}
        </nav>
        <div className="sidebar-stats">
          <span><strong>{stats.tracks || tracks.length}</strong>路线</span>
          <span><strong>{stats.lessons || lessons.length}</strong>讲义</span>
          <span><strong>{stats.resources || resources.length}</strong>资源</span>
          <span><strong>{stats.action_cards || inbox.length}</strong>情报</span>
        </div>
      </aside>

      <section className="workspace">
        <header className="page-head">
          <div className="page-head-copy">
            <span className="eyebrow">Local AI Learning OS</span>
            <h1>{pageTitle}</h1>
            <p>{pageSubtitle}</p>
          </div>
          <div className="page-head-badge">
            {loading ? <LoaderCircle className="spin" size={16} /> : <Layers3 size={16} />}
            <span>{loading ? '同步中' : '本地运行'}</span>
          </div>
        </header>

        <header className={view === 'lessons' ? 'toolbar lesson-toolbar' : 'toolbar'}>
          <div className="search-box">
            <Search size={18} />
            <input
              value={currentQuery}
              onChange={(event) => updatePageQuery(event.target.value)}
              placeholder={searchPlaceholder(view)}
            />
          </div>
          {view === 'lessons' ? (
            <button className="secondary-button" onClick={retryLessons} disabled={loading}>
              {loading ? <LoaderCircle className="spin" size={18} /> : <RefreshCw size={18} />}
              重新加载
            </button>
          ) : showGlobalActions ? (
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
          ) : (
            <button className="secondary-button" onClick={() => runWithLoading(refreshCurrent)} disabled={loading}>
              <RefreshCw size={18} />
              同步
            </button>
          )}
        </header>

        {message && <div className="status-line">{message}</div>}
        {pageError && view !== 'lessons' && <ErrorState message={pageError} onRetry={() => runWithLoading(refreshCurrent)} />}

        {!pageError && view === 'dashboard' && (
          <DashboardPage studyToday={studyToday} dashboard={dashboard} onNavigate={navigateView} onOpenLesson={openLesson} onTaskStatus={updateTask} onCollect={collect} onClassify={classifyPending} loading={loading} />
        )}
        {!pageError && view === 'tracks' && (
          <TracksPage tracks={tracks} selectedTrack={selectedTrack} onOpenTrack={openTrack} onOpenLesson={openLesson} />
        )}
        {view === 'lessons' && (
          <LessonsPage tracks={tracks} lessons={lessons} selectedLesson={selectedLesson} selectedLessonTrackSlug={selectedLessonTrackSlug} onSelectTrack={selectLessonTrack} onOpenLesson={openLesson} onRetry={retryLessons} errorMessage={lessonError} />
        )}
        {!pageError && view === 'resources' && (
          <ResourcesPage resources={resources} tracks={tracks} lessons={lessons} filters={resourceFilters} onFiltersChange={setResourceFilters} />
        )}
        {!pageError && view === 'inbox' && (
          <InboxPage inbox={inbox} filters={inboxFilters} onFiltersChange={setInboxFilters} onSignal={signal} onClassify={classifyOne} onBatchClassify={classifyVisibleInbox} onIgnoreRead={ignoreReadInbox} />
        )}
        {!pageError && view === 'tasks' && (
          <TasksPage tasks={tasks} tracks={tracks} filters={taskFilters} onFiltersChange={setTaskFilters} onTaskStatus={updateTask} />
        )}
      </section>
    </main>
  );
}

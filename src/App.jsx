import React from 'react';
import {
  Archive,
  BarChart3,
  BookOpen,
  FileText,
  Flag,
  Inbox,
  Layers3,
  LayoutDashboard,
  LoaderCircle,
  RefreshCw,
  Search,
  Target
} from 'lucide-react';
import { requestJson } from './api';
import { VIEW_COPY } from './constants';
import {
  DashboardPage,
  GoalPage,
  InboxPage,
  LessonsPage,
  ProgressPage,
  ResourcesPage,
  TasksPage,
  TracksPage
} from './pages.jsx';
import { ErrorState } from './ui.jsx';

const NAV = [
  ['dashboard', LayoutDashboard, '总览'],
  ['goal', Flag, 'Goal'],
  ['tracks', BookOpen, '学习路线'],
  ['lessons', FileText, '学堂'],
  ['resources', Archive, '资源库'],
  ['inbox', Inbox, '情报收件箱'],
  ['tasks', Target, '实战任务'],
  ['progress', BarChart3, '进度']
];

const VIEW_TO_PATH = {
  dashboard: '/',
  goal: '/goal',
  tracks: '/tracks',
  lessons: '/lessons',
  resources: '/resources',
  inbox: '/inbox',
  tasks: '/tasks',
  progress: '/progress'
};

const PATH_TO_VIEW = Object.fromEntries(Object.entries(VIEW_TO_PATH).map(([view, path]) => [path, view]));

function viewFromPath(pathname) {
  return PATH_TO_VIEW[pathname] || 'dashboard';
}

function useDebouncedValue(value, delay = 260) {
  const [debounced, setDebounced] = React.useState(value);
  React.useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delay);
    return () => window.clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}

export default function App() {
  const [view, setView] = React.useState(() => viewFromPath(window.location.pathname));
  const [config, setConfig] = React.useState(null);
  const [dashboard, setDashboard] = React.useState(null);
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
  const [pageQueries, setPageQueries] = React.useState({});
  const currentQuery = pageQueries[view] || '';
  const debouncedQuery = useDebouncedValue(currentQuery);
  const [resourceFilters, setResourceFilters] = React.useState({
    resourceType: '全部',
    trackSlug: '全部',
    nodeSlug: '全部',
    difficulty: '全部',
    maxMinutes: '全部'
  });
  const [inboxFilters, setInboxFilters] = React.useState({
    quality: '默认',
    favoriteOnly: false,
    unreadOnly: false,
    pendingOnly: false,
    includeNoise: false
  });
  const [taskFilters, setTaskFilters] = React.useState({
    status: '全部',
    trackSlug: '全部'
  });
  const [loading, setLoading] = React.useState(false);
  const [message, setMessage] = React.useState('');
  const [pageError, setPageError] = React.useState('');
  const [lessonError, setLessonError] = React.useState('');

  React.useEffect(() => {
    const handlePopState = () => setView(viewFromPath(window.location.pathname));
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  function navigateView(nextView) {
    setView(nextView);
    const nextPath = VIEW_TO_PATH[nextView] || '/';
    if (window.location.pathname !== nextPath) {
      window.history.pushState({}, '', nextPath);
    }
  }

  const loadDashboard = React.useCallback(async () => {
    const data = await requestJson('/api/dashboard');
    setDashboard(data);
  }, []);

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
    if (debouncedQuery.trim()) params.set('q', debouncedQuery.trim());
    if (trackSlug) params.set('track_slug', trackSlug);
    const data = await requestJson(`/api/lessons?${params}`);
    setLessonError('');
    setLessons(data.lessons);
    if (data.lessons.length === 0) setSelectedLesson(null);
    setSelectedLessonSlug((current) =>
      data.lessons.some((lesson) => lesson.node_slug === current)
        ? current
        : data.lessons[0]?.node_slug || null
    );
  }, [debouncedQuery]);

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
    const params = new URLSearchParams({ limit: '160' });
    if (debouncedQuery.trim()) params.set('q', debouncedQuery.trim());
    if (resourceFilters.resourceType !== '全部') params.set('resource_type', resourceFilters.resourceType);
    if (resourceFilters.trackSlug !== '全部') params.set('track_slug', resourceFilters.trackSlug);
    if (resourceFilters.nodeSlug !== '全部') params.set('node_slug', resourceFilters.nodeSlug);
    if (resourceFilters.difficulty !== '全部') params.set('difficulty', resourceFilters.difficulty);
    if (resourceFilters.maxMinutes !== '全部') params.set('max_minutes', resourceFilters.maxMinutes);
    const data = await requestJson(`/api/resources?${params}`);
    setResources(data.resources);
  }, [debouncedQuery, resourceFilters]);

  const loadInbox = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '80' });
    if (debouncedQuery.trim()) params.set('q', debouncedQuery.trim());
    if (inboxFilters.quality !== '默认') params.set('quality', inboxFilters.quality);
    if (inboxFilters.favoriteOnly) params.set('favorite', 'true');
    if (inboxFilters.unreadOnly) params.set('read', 'false');
    if (inboxFilters.pendingOnly) params.set('only_pending', 'true');
    if (inboxFilters.includeNoise) params.set('include_noise', 'true');
    const data = await requestJson(`/api/inbox?${params}`);
    setInbox(data.items);
  }, [debouncedQuery, inboxFilters]);

  const loadTasks = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '160' });
    if (taskFilters.status !== '全部') params.set('status', taskFilters.status);
    if (taskFilters.trackSlug !== '全部') params.set('track_slug', taskFilters.trackSlug);
    const data = await requestJson(`/api/tasks?${params}`);
    setTasks(data.tasks);
  }, [taskFilters]);

  const loadProgress = React.useCallback(async () => {
    const data = await requestJson('/api/progress');
    setProgress(data.items);
  }, []);

  const refreshCommon = React.useCallback(async () => {
    await Promise.all([
      loadDashboard().catch(() => {}),
      loadTrackList().catch(() => {}),
      loadProgress().catch(() => {})
    ]);
  }, [loadDashboard, loadTrackList, loadProgress]);

  React.useEffect(() => {
    requestJson('/api/config').then(setConfig).catch(() => setConfig(null));
    refreshCommon().catch((error) => setPageError(error.message));
    loadResources().catch(() => {});
    loadInbox().catch(() => {});
    loadTasks().catch(() => {});
    loadLessonList().catch(() => {});
  }, []);

  React.useEffect(() => {
    if (selectedTrackSlug) {
      loadTrackDetail(selectedTrackSlug).catch((error) => setPageError(error.message));
    }
  }, [selectedTrackSlug, loadTrackDetail]);

  React.useEffect(() => {
    if (view !== 'lessons') return;
    if (!selectedLessonSlug && lessons.length > 0) {
      setSelectedLessonSlug(lessons[0].node_slug);
      return;
    }
    if (selectedLessonSlug) {
      loadLessonDetail(selectedLessonSlug).catch((error) => setLessonError(error.message));
    }
  }, [view, selectedLessonSlug, lessons, loadLessonDetail]);

  React.useEffect(() => {
    setPageError('');
    if (view === 'dashboard') {
      runWithLoading(loadDashboard);
    }
    if (view === 'tracks') {
      runWithLoading(loadTrackList);
    }
    if (view === 'lessons') {
      runWithLoading(() => loadLessonList(selectedLessonTrackSlug), setLessonError);
    }
    if (view === 'resources') {
      runWithLoading(loadResources);
    }
    if (view === 'inbox') {
      runWithLoading(loadInbox);
    }
    if (view === 'tasks') {
      runWithLoading(loadTasks);
    }
    if (view === 'progress') {
      runWithLoading(loadProgress);
    }
  }, [view, debouncedQuery, resourceFilters, inboxFilters, taskFilters, selectedLessonTrackSlug, loadDashboard, loadTrackList, loadLessonList, loadResources, loadInbox, loadTasks, loadProgress]);

  async function runWithLoading(loader, errorSetter = setPageError) {
    setLoading(true);
    try {
      await loader();
    } catch (error) {
      errorSetter(error.message);
    } finally {
      setLoading(false);
    }
  }

  function updatePageQuery(value) {
    setPageQueries((current) => ({ ...current, [view]: value }));
  }

  function showMessage(text) {
    setMessage(text);
    window.clearTimeout(showMessage.timer);
    showMessage.timer = window.setTimeout(() => setMessage(''), 3200);
  }

  async function openTrack(slug) {
    setSelectedTrackSlug(slug);
    try {
      await loadTrackDetail(slug);
    } catch (error) {
      setPageError(error.message);
    }
  }

  async function openLesson(slug) {
    setSelectedLessonSlug(slug);
    navigateView('lessons');
    try {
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
      if (selectedLessonSlug) await loadLessonDetail(selectedLessonSlug);
    } catch (error) {
      setLessonError(error.message);
    }
  }

  async function collect() {
    setLoading(true);
    setMessage('');
    try {
      const result = await requestJson('/api/collect?source=linux_do', { method: 'POST' });
      showMessage(`已收录 ${result.saved_count} 条，归类 ${result.classified_count || 0} 条`);
      await Promise.all([loadInbox(), loadDashboard()]);
    } catch (error) {
      showMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function classifyPending() {
    setLoading(true);
    setMessage('');
    try {
      const result = await requestJson('/api/source-items/classify?limit=100&source=linux.do', { method: 'POST' });
      showMessage(`已归类 ${result.classified_count} 条，LLM ${result.llm_configured ? '可用' : '未配置'}`);
      await Promise.all([loadInbox(), loadDashboard()]);
    } catch (error) {
      showMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function classifyOne(id) {
    const updated = await requestJson(`/api/source-items/${id}/classify`, { method: 'POST' });
    setInbox((current) => current.map((entry) => (entry.id === id ? updated : entry)));
    await loadDashboard().catch(() => {});
    showMessage('已重新归类这条情报');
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
    await loadDashboard().catch(() => {});
    showMessage(patch.ignored ? '已忽略这条情报' : '状态已更新');
  }

  async function updateProgress(nodeSlug, patch) {
    await requestJson(`/api/progress/${nodeSlug}`, {
      method: 'PATCH',
      body: JSON.stringify(patch)
    });
    await Promise.all([
      loadDashboard(),
      loadTrackList(),
      loadProgress(),
      loadTasks(),
      selectedLessonSlug ? loadLessonDetail(selectedLessonSlug) : Promise.resolve(),
      selectedTrackSlug ? loadTrackDetail(selectedTrackSlug) : Promise.resolve()
    ]);
    showMessage('学习进度已更新');
  }

  async function updateTask(taskId, status) {
    const updated = await requestJson(`/api/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
    setTasks((current) => current.map((task) => (task.id === taskId ? updated : task)));
    await Promise.all([loadDashboard(), loadProgress(), loadTasks()]);
    showMessage(status === 'done' ? '任务已完成' : '任务状态已更新');
  }

  async function classifyVisibleInbox() {
    setLoading(true);
    try {
      const ids = inbox.filter((item) => item.action_card?.status === 'pending').map((item) => item.id);
      for (const id of ids) {
        await requestJson(`/api/source-items/${id}/classify`, { method: 'POST' });
      }
      await Promise.all([loadInbox(), loadDashboard()]);
      showMessage(ids.length ? `已批量归类 ${ids.length} 条` : '当前没有待归类情报');
    } catch (error) {
      showMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function ignoreReadInbox() {
    const ids = inbox.filter((item) => item.user_signal?.read && !item.user_signal?.favorite).map((item) => item.id);
    for (const id of ids) {
      await requestJson(`/api/items/${id}/signal`, {
        method: 'PATCH',
        body: JSON.stringify({ ignored: true })
      });
    }
    await Promise.all([loadInbox(), loadDashboard()]);
    showMessage(ids.length ? `已忽略 ${ids.length} 条已读情报` : '没有可忽略的已读情报');
  }

  const stats = dashboard?.stats || {};
  const [pageTitle, pageSubtitle] = VIEW_COPY[view] || ['AI 学习系统', ''];
  const showGlobalActions = view === 'dashboard' || view === 'inbox';

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Layers3 size={24} />
          <div>
            <strong>Frontier OS</strong>
            <span>LOCAL NODE · {config?.daily_time || '09:00'} · {config?.timezone || 'Asia/Shanghai'}</span>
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
          <span><strong>{stats.action_cards || inbox.length}</strong>情报卡</span>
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
              placeholder={view === 'lessons' ? '搜索知识点、术语和讲义' : view === 'resources' ? '搜索课程、仓库、论文、文章' : view === 'inbox' ? '搜索情报和动作卡' : '搜索当前视图'}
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
            <button className="secondary-button" onClick={() => runWithLoading(loadDashboard)} disabled={loading}>
              <RefreshCw size={18} />
              同步总览
            </button>
          )}
        </header>

        {message && <div className="status-line">{message}</div>}
        {pageError && view !== 'lessons' && <ErrorState message={pageError} onRetry={() => runWithLoading(loadDashboard)} />}

        {!pageError && view === 'dashboard' && (
          <DashboardPage dashboard={dashboard} onNavigate={navigateView} onOpenLesson={openLesson} onProgress={updateProgress} onCollect={collect} onClassify={classifyPending} loading={loading} />
        )}
        {!pageError && view === 'goal' && (
          <GoalPage onNavigate={navigateView} />
        )}
        {!pageError && view === 'tracks' && (
          <TracksPage tracks={tracks} selectedTrack={selectedTrack} onOpenTrack={openTrack} onProgress={updateProgress} onOpenLesson={openLesson} />
        )}
        {view === 'lessons' && (
          <LessonsPage tracks={tracks} lessons={lessons} selectedLesson={selectedLesson} selectedLessonTrackSlug={selectedLessonTrackSlug} onSelectTrack={selectLessonTrack} onOpenLesson={openLesson} onProgress={updateProgress} onRetry={retryLessons} errorMessage={lessonError} />
        )}
        {!pageError && view === 'resources' && (
          <ResourcesPage resources={resources} tracks={tracks} lessons={lessons} filters={resourceFilters} onFiltersChange={setResourceFilters} />
        )}
        {!pageError && view === 'inbox' && (
          <InboxPage inbox={inbox} filters={inboxFilters} onFiltersChange={setInboxFilters} onSignal={signal} onClassify={classifyOne} onBatchClassify={classifyVisibleInbox} onIgnoreRead={ignoreReadInbox} />
        )}
        {!pageError && view === 'tasks' && (
          <TasksPage tasks={tasks} tracks={tracks} filters={taskFilters} onFiltersChange={setTaskFilters} onProgress={updateProgress} onTaskStatus={updateTask} />
        )}
        {!pageError && view === 'progress' && (
          <ProgressPage progress={progress} onProgress={updateProgress} onOpenLesson={openLesson} />
        )}
      </section>
    </main>
  );
}

import React from 'react';
import { requestJson } from '../api';
import { useDebouncedValue } from './useDebouncedValue';

const DEFAULT_RESOURCE_FILTERS = {
  resourceType: '全部',
  trackSlug: '全部',
  nodeSlug: '全部',
  difficulty: '全部',
  maxMinutes: '全部'
};

const DEFAULT_INBOX_FILTERS = {
  quality: '默认',
  topic: '全部',
  favoriteOnly: false,
  unreadOnly: false,
  pendingOnly: false,
  includeNoise: false
};

const DEFAULT_TASK_FILTERS = {
  status: '全部',
  trackSlug: '全部'
};

export function useLearningData(view, navigateView) {
  const [config, setConfig] = React.useState(null);
  const [dashboard, setDashboard] = React.useState(null);
  const [studyToday, setStudyToday] = React.useState(null);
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
  const [pageQueries, setPageQueries] = React.useState({});
  const [resourceFilters, setResourceFilters] = React.useState(DEFAULT_RESOURCE_FILTERS);
  const [inboxFilters, setInboxFilters] = React.useState(DEFAULT_INBOX_FILTERS);
  const [taskFilters, setTaskFilters] = React.useState(DEFAULT_TASK_FILTERS);
  const [loading, setLoading] = React.useState(false);
  const [message, setMessage] = React.useState('');
  const [pageError, setPageError] = React.useState('');
  const [lessonError, setLessonError] = React.useState('');
  const messageTimer = React.useRef(null);

  const currentQuery = pageQueries[view] || '';
  const debouncedQuery = useDebouncedValue(currentQuery);

  const loadDashboard = React.useCallback(async () => {
    const data = await requestJson('/api/dashboard');
    setDashboard(data);
  }, []);

  const loadStudyToday = React.useCallback(async () => {
    const data = await requestJson('/api/study/today');
    setStudyToday(data);
  }, []);

  const loadTrackList = React.useCallback(async () => {
    const data = await requestJson('/api/tracks');
    setTracks(data.tracks || []);
    setSelectedTrackSlug((current) => current || data.tracks?.[0]?.slug || null);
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
    const nextLessons = data.lessons || [];
    setLessonError('');
    setLessons(nextLessons);
    if (nextLessons.length === 0) setSelectedLesson(null);
    setSelectedLessonSlug((current) =>
      nextLessons.some((lesson) => lesson.node_slug === current)
        ? current
        : nextLessons[0]?.node_slug || null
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
    setResources(data.resources || []);
  }, [debouncedQuery, resourceFilters]);

  const loadInbox = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '80' });
    if (debouncedQuery.trim()) params.set('q', debouncedQuery.trim());
    if (inboxFilters.quality !== '默认') params.set('quality', inboxFilters.quality);
    if (inboxFilters.topic !== '全部') params.set('topic', inboxFilters.topic);
    if (inboxFilters.favoriteOnly) params.set('favorite', 'true');
    if (inboxFilters.unreadOnly) params.set('read', 'false');
    if (inboxFilters.pendingOnly) params.set('only_pending', 'true');
    if (inboxFilters.includeNoise) params.set('include_noise', 'true');
    const data = await requestJson(`/api/inbox?${params}`);
    setInbox(data.items || []);
  }, [debouncedQuery, inboxFilters]);

  const loadTasks = React.useCallback(async () => {
    const params = new URLSearchParams({ limit: '160' });
    if (taskFilters.status !== '全部') params.set('status', taskFilters.status);
    if (taskFilters.trackSlug !== '全部') params.set('track_slug', taskFilters.trackSlug);
    const data = await requestJson(`/api/tasks?${params}`);
    setTasks(data.tasks || []);
  }, [taskFilters]);

  const runWithLoading = React.useCallback(async (loader, errorSetter = setPageError) => {
    setLoading(true);
    try {
      await loader();
    } catch (error) {
      errorSetter(error.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const showMessage = React.useCallback((text) => {
    setMessage(text);
    if (messageTimer.current) window.clearTimeout(messageTimer.current);
    messageTimer.current = window.setTimeout(() => setMessage(''), 3200);
  }, []);

  const refreshCommon = React.useCallback(async () => {
    await Promise.all([
      loadDashboard().catch(() => {}),
      loadStudyToday().catch(() => {}),
      loadTrackList().catch(() => {})
    ]);
  }, [loadDashboard, loadStudyToday, loadTrackList]);

  const refreshCurrent = React.useCallback(async () => {
    if (view === 'dashboard') await Promise.all([loadDashboard(), loadStudyToday()]);
    if (view === 'tracks') await loadTrackList();
    if (view === 'lessons') await loadLessonList(selectedLessonTrackSlug);
    if (view === 'resources') await loadResources();
    if (view === 'inbox') await loadInbox();
    if (view === 'tasks') await loadTasks();
  }, [
    view,
    selectedLessonTrackSlug,
    loadDashboard,
    loadStudyToday,
    loadTrackList,
    loadLessonList,
    loadResources,
    loadInbox,
    loadTasks
  ]);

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
    runWithLoading(refreshCurrent, view === 'lessons' ? setLessonError : setPageError);
  }, [view, debouncedQuery, resourceFilters, inboxFilters, taskFilters, selectedLessonTrackSlug]);

  React.useEffect(() => {
    return () => {
      if (messageTimer.current) window.clearTimeout(messageTimer.current);
    };
  }, []);

  function updatePageQuery(value) {
    setPageQueries((current) => ({ ...current, [view]: value }));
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
      const result = await requestJson('/api/collect?source=all', { method: 'POST' });
      showMessage(`已收录 ${result.saved_count} 条，归类 ${result.classified_count || 0} 条`);
      await Promise.all([loadInbox(), loadDashboard(), loadStudyToday()]);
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
      const result = await requestJson('/api/source-items/classify?limit=100', { method: 'POST' });
      showMessage(`已归类 ${result.classified_count} 条，LLM ${result.llm_configured ? '可用' : '未配置'}`);
      await Promise.all([loadInbox(), loadDashboard(), loadStudyToday()]);
    } catch (error) {
      showMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function classifyOne(id) {
    const updated = await requestJson(`/api/source-items/${id}/classify`, { method: 'POST' });
    setInbox((current) => current.map((entry) => (entry.id === id ? updated : entry)));
    await Promise.all([loadDashboard().catch(() => {}), loadStudyToday().catch(() => {})]);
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
    await Promise.all([loadDashboard().catch(() => {}), loadStudyToday().catch(() => {})]);
    showMessage(patch.ignored ? '已忽略这条情报' : '状态已更新');
  }

  async function updateTask(taskId, status) {
    const updated = await requestJson(`/api/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
    setTasks((current) => current.map((task) => (task.id === taskId ? updated : task)));
    await Promise.all([loadDashboard(), loadStudyToday(), loadTasks()]);
    showMessage(status === 'done' ? '任务已完成' : '任务状态已更新');
  }

  async function classifyVisibleInbox() {
    setLoading(true);
    try {
      const ids = inbox.filter((item) => item.action_card?.status === 'pending').map((item) => item.id);
      for (const id of ids) {
        await requestJson(`/api/source-items/${id}/classify`, { method: 'POST' });
      }
      await Promise.all([loadInbox(), loadDashboard(), loadStudyToday()]);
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
    await Promise.all([loadInbox(), loadDashboard(), loadStudyToday()]);
    showMessage(ids.length ? `已忽略 ${ids.length} 条已读情报` : '没有可忽略的已读情报');
  }

  return {
    state: {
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
    },
    actions: {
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
    }
  };
}

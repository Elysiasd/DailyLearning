import { Check, Clock, Inbox, RefreshCw, Star, X } from 'lucide-react';
import {
  INBOX_QUALITY_FILTERS,
  INBOX_TOPIC_FILTERS,
  formatDate,
  minutes
} from '../constants';
import { Difficulty, EmptyState, IconButton, OpenLink, SectionHeading, Tag } from '../ui.jsx';

function updateFilter(onFiltersChange, key, value) {
  onFiltersChange((current) => ({ ...current, [key]: value }));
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
  const selected = inbox[0];

  return (
    <section className="triage-layout">
      <aside className="triage-panel">
        <SectionHeading eyebrow="Triage" title="情报筛选" description="只保留能转成学习动作的内容。" />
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
        {selected ? (
          <>
            <SectionHeading eyebrow="当前选择" title="把情报变成实验" description={selected.action_card?.next_action || '先判断这条线索是否值得转任务。'} />
            <div className="goal-list">
              <div><Check size={17} /><span>映射节点：{selected.node_title || '待选择节点'}</span></div>
              <div><Check size={17} /><span>推荐动作：{selected.action_card?.recommended_action || '阅读'}</span></div>
              <div><Check size={17} /><span>实验方向：{selected.action_card?.why_relevant || '提取一个可复现的小实验。'}</span></div>
            </div>
            <OpenLink href={selected.url}>打开原文</OpenLink>
          </>
        ) : (
          <SectionHeading eyebrow="下一步" title="处理规则" description="收藏高价值，工具动态转任务，闲聊噪声直接忽略。" />
        )}
      </aside>
    </section>
  );
}

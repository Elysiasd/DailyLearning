import { Archive, Clock, Layers3 } from 'lucide-react';
import {
  DIFFICULTY_FILTERS,
  RESOURCE_TYPES,
  TIME_FILTERS,
  minutes
} from '../constants';
import { Difficulty, EmptyState, OpenLink, SectionHeading, Tag } from '../ui.jsx';

function updateFilter(onFiltersChange, key, value) {
  onFiltersChange((current) => ({ ...current, [key]: value }));
}

function ResourceCard({ resource }) {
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

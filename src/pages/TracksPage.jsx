import { BookOpen, FileText } from 'lucide-react';
import { Difficulty, EmptyState, SectionHeading, Tag } from '../ui.jsx';

function TrackCard({ track, active, onOpen }) {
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

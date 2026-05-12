import React from 'react';
import {
  AlertTriangle,
  Check,
  CircleAlert,
  ExternalLink,
  LoaderCircle,
  RefreshCw
} from 'lucide-react';

export function Tag({ children, tone = 'blue' }) {
  return <span className={`tag ${tone}`}>{children}</span>;
}

export function Difficulty({ value }) {
  return <span className="difficulty">难度 {Number(value || 1)}</span>;
}

export function StatusPill({ status, labels }) {
  return <span className={`status-pill ${status || 'not_started'}`}>{labels[status] || labels.not_started}</span>;
}

export function IconButton({ active, title, onClick, children }) {
  return (
    <button className={active ? 'icon-button active' : 'icon-button'} title={title} onClick={onClick}>
      {children}
    </button>
  );
}

export function EmptyState({ icon: Icon = AlertTriangle, title, description, action }) {
  return (
    <div className="empty-state">
      <Icon size={32} />
      <strong>{title}</strong>
      {description && <span>{description}</span>}
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="empty-state error-state">
      <CircleAlert size={32} />
      <strong>加载失败</strong>
      <span>{message || '请求失败，请稍后重试。'}</span>
      {onRetry && (
        <button className="secondary-button" onClick={onRetry}>
          <RefreshCw size={16} />
          重新加载
        </button>
      )}
    </div>
  );
}

export function LoadingState({ label = '正在加载' }) {
  return (
    <div className="empty-state loading-state">
      <LoaderCircle className="spin" size={30} />
      <strong>{label}</strong>
    </div>
  );
}

export function SectionHeading({ eyebrow, title, description, action }) {
  return (
    <header className="section-heading">
      <div>
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action}
    </header>
  );
}

export function OpenLink({ href, children = '打开' }) {
  if (!href) return null;
  return (
    <a className="open-link" href={href} target="_blank" rel="noreferrer">
      {children}
      <ExternalLink size={15} />
    </a>
  );
}

export function ProgressBar({ value }) {
  const percent = Math.max(0, Math.min(100, Math.round(Number(value || 0) * 100)));
  return (
    <div className="meter" aria-label={`完成度 ${percent}%`}>
      <span style={{ width: `${percent}%` }} />
    </div>
  );
}

export function ActionButton({ kind = 'secondary', onClick, disabled, children }) {
  return (
    <button className={kind === 'primary' ? 'primary-button' : kind === 'small' ? 'primary-small' : 'secondary-button'} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}

export function DoneIcon() {
  return <Check size={17} />;
}

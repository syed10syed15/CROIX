import React from 'react';
export function Skeleton({className=''}){return <div className={`skeleton ${className}`} aria-hidden="true"/>}
export function MetricSkeleton(){return <div className="metric-card glass-panel"><Skeleton className="skeleton-xs"/><Skeleton className="skeleton-lg"/><Skeleton className="skeleton-sm"/></div>}

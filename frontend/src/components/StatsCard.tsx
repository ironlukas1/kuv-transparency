import React from 'react';

interface Props {
  label: string;
  value: number;
  color?: string;
}

export const StatsCard: React.FC<Props> = ({ label, value }) => {
  return (
    <div className="p-6 bg-brand-black-light border border-brand-black-border rounded-xl shadow-sm hover:shadow-md transition-all">
      <div className="text-4xl font-bold text-brand-cream mb-2">{value.toLocaleString()}</div>
      <div className="text-xs font-medium text-brand-cream-dark uppercase tracking-wider">{label}</div>
    </div>
  );
};
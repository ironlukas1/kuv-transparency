import React from 'react';
import { RedFlagBrief, RedFlagListItem } from '../api/client';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  flag: RedFlagBrief | RedFlagListItem;
}

export const RedFlagCard: React.FC<Props> = ({ flag }) => {
  const { t } = useI18n();

  const colors = {
    high: "bg-red-900/30 border-red-800 text-red-300",
    medium: "bg-amber-900/30 border-amber-800 text-amber-300",
    low: "bg-brand-teal/10 border-brand-teal/30 text-brand-teal",
  };
  const colorClass = colors[flag.severity as keyof typeof colors] || colors.low;
  
  const flagTypeLabels: Record<string, string> = {
    section_6a_exemption: t('flag.section6aExemption'),
    kuv_many_companies: t('flag.kuvManyCompanies'),
    frequent_kuv_changes: t('flag.frequentKuvChanges'),
  };

  const severityLabels: Record<string, string> = {
    high: t('flag.severity.high'),
    medium: t('flag.severity.medium'),
    low: t('flag.severity.low'),
  };

  const detailKeyLabels: Record<string, string> = {
    document_count: t('flag.documentCount'),
    kuv_change_count: t('flag.kuvChangeCount'),
    company_count: t('flag.companyCount'),
    person_name: t('flag.personName'),
    matched_patterns: t('flag.matchedPatterns'),
    confidence_score: t('flag.confidenceScore'),
  };
  
  const listItemFlag = flag as Partial<RedFlagListItem>;
  
  return (
    <div className={`p-4 rounded-xl border ${colorClass} mb-3 relative overflow-hidden`}>
      <div className="flex justify-between items-start mb-2">
        <h4 className="font-semibold text-lg">{flagTypeLabels[flag.flag_type] || flag.flag_type.replace(/_/g, ' ')}</h4>
        <span className="px-2 py-1 bg-brand-black/60 rounded-full text-xs font-semibold border border-current/20">
          {severityLabels[flag.severity] || flag.severity}
        </span>
      </div>
      
      {listItemFlag.company_name && (
        <div className="text-sm mb-2 border-b border-current/20 pb-2">
          {t('flag.company')}: <span className="font-semibold">{listItemFlag.company_name}</span>
        </div>
      )}
      
      <div className="text-sm mt-2">
        <ul className="list-disc pl-4 space-y-1">
          {Object.entries(flag.details).map(([key, value]) => (
            <li key={key} className="marker:text-current">
              <span className="font-semibold opacity-75">{detailKeyLabels[key] || key.replace(/_/g, ' ')}:</span> {String(value)}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
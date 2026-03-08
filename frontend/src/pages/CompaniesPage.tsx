import React, { useEffect, useState } from 'react';
import { fetchStats, StatsResponse } from '../api/client';
import { useI18n } from '../i18n/I18nContext';
import { StatsCard } from '../components/StatsCard';
import { CompanyTable } from '../components/CompanyTable';

export const CompaniesPage: React.FC = () => {
  const { t } = useI18n();
  const [stats, setStats] = useState<StatsResponse | null>(null);

  useEffect(() => {
    const loadStats = async () => {
      try {
        const data = await fetchStats();
        setStats(data);
      } catch (err) {
        console.error('Failed to load stats', err);
      }
    };
    loadStats();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center mb-6 border-l-4 border-brand-teal pl-4">
        <h1 
          className="text-3xl font-bold text-brand-cream"
        >
          {t('companies.title')}
        </h1>
      </div>

      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatsCard label={t('stats.totalCompanies')} value={stats.total_companies} />
          <StatsCard label={t('stats.section6a')} value={stats.management_substitute_count} />
          <StatsCard label={t('stats.realOwners')} value={stats.real_owner_count} />
          <StatsCard label={t('stats.redFlags')} value={stats.total_red_flags} />
        </div>
      )}

      <CompanyTable />
    </div>
  );
};
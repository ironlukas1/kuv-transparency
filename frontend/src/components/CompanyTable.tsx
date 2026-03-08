import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchCompanies, PaginatedCompanies } from '../api/client';
import { useI18n } from '../i18n/I18nContext';
import { KuvBadge } from './KuvBadge';
import { ArrowDownUp } from 'lucide-react';

export const CompanyTable: React.FC = () => {
  const { t } = useI18n();
  const navigate = useNavigate();
  
  const [data, setData] = useState<PaginatedCompanies | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [kuvType, setKuvType] = useState('');
  const [hasRedFlag, setHasRedFlag] = useState(false);
  const [sortOrder, setSortOrder] = useState<'desc' | 'asc'>('desc');

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await fetchCompanies({
          page,
          page_size: 20,
          search: search || undefined,
          kuv_type: kuvType || undefined,
          has_red_flag: hasRedFlag || undefined,
          sort_order: sortOrder,
        });
        setData(result);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error fetching companies');
      } finally {
        setLoading(false);
      }
    };

    const timer = setTimeout(() => {
      loadData();
    }, 300);

    return () => clearTimeout(timer);
  }, [page, search, kuvType, hasRedFlag, sortOrder]);

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  const handleKuvTypeChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setKuvType(e.target.value);
    setPage(1);
  };

  const handleRedFlagChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setHasRedFlag(e.target.checked);
    setPage(1);
  };

  return (
    <div className="bg-brand-black-light border border-brand-black-border rounded-xl overflow-hidden shadow-sm">
      <div className="p-4 border-b border-brand-black-border bg-brand-black-lighter flex flex-col md:flex-row gap-4 justify-between items-start md:items-center">
        <div className="flex-1 w-full md:max-w-md">
          <input
            type="text"
            placeholder={t('companies.search')}
            value={search}
            onChange={handleSearchChange}
            className="w-full px-3 py-2 border border-brand-black-border bg-brand-black text-brand-cream placeholder:text-brand-cream-dark/50 rounded-lg shadow-sm focus:outline-none focus:border-brand-teal focus:ring-1 focus:ring-brand-teal text-sm"
          />
        </div>
        
        <div className="flex gap-4 items-center w-full md:w-auto">
          <select 
            value={kuvType} 
            onChange={handleKuvTypeChange}
            className="px-3 py-2 border border-brand-black-border bg-brand-black text-brand-cream rounded-lg shadow-sm focus:outline-none focus:border-brand-teal focus:ring-1 focus:ring-brand-teal text-sm"
          >
            <option value="">{t('companies.allKuvTypes')}</option>
            <option value="management_substitute">{t('kuv.managementSubstitute')}</option>
            <option value="real_owner">{t('kuv.realOwner')}</option>
            <option value="unknown">{t('kuv.unknown')}</option>
          </select>
          
          <label className="flex items-center gap-2 text-sm font-medium text-brand-cream-dark hover:text-brand-cream cursor-pointer transition-colors">
            <input 
              type="checkbox" 
              checked={hasRedFlag}
              onChange={handleRedFlagChange}
              className="rounded border-brand-black-border text-brand-teal focus:ring-brand-teal bg-brand-black"
            />
            {t('companies.redFlagsOnly')}
          </label>

          <button
            onClick={() => { setSortOrder(prev => prev === 'desc' ? 'asc' : 'desc'); setPage(1); }}
            className="inline-flex items-center gap-1.5 px-3 py-2 border border-brand-black-border rounded-lg text-sm font-medium bg-brand-black-light text-brand-cream-dark hover:bg-brand-black-lighter transition-colors"
          >
            <ArrowDownUp className="w-4 h-4" />
            {sortOrder === 'desc' ? t('companies.sortNewest') : t('companies.sortOldest')}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-brand-black-lighter text-brand-cream-dark text-xs uppercase tracking-wider border-b border-brand-black-border">
              <th className="px-6 py-3 font-semibold">{t('table.name')}</th>
              <th className="px-6 py-3 font-semibold">{t('table.ico')}</th>
              <th className="px-6 py-3 font-semibold">{t('table.legalForm')}</th>
              <th className="px-6 py-3 font-semibold">{t('table.kuvEntries')}</th>
              <th className="px-6 py-3 font-semibold text-center">{t('table.redFlags')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-brand-black-border bg-brand-black-light">
            {loading && !data ? (
              <tr>
                <td colSpan={5} className="px-6 py-8 text-center text-brand-teal animate-pulse">{t('loading')}</td>
              </tr>
            ) : error ? (
              <tr>
                <td colSpan={5} className="px-6 py-8 text-center text-red-400">{error}</td>
              </tr>
            ) : data?.items.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-6 py-8 text-center text-brand-cream-dark">{t('companies.noResults')}</td>
              </tr>
            ) : (
              data?.items.map((company) => (
                <tr 
                  key={company.id} 
                  onClick={() => navigate(`/companies/${company.id}`)}
                  className="hover:bg-brand-teal/10 cursor-pointer transition-colors group"
                >
                  <td className="px-6 py-4 text-sm font-semibold text-brand-cream">{company.name}</td>
                  <td className="px-6 py-4 text-sm text-brand-cream-dark font-mono">{company.ico}</td>
                  <td className="px-6 py-4 text-sm text-brand-cream-dark">{company.legal_form || t('table.noLegalForm')}</td>
                  <td className="px-6 py-4">
                    <div className="flex flex-wrap gap-1">
                      {(() => {
                        const typeSet = new Set<string>();
                        return company.kuv_entries.filter((entry) => {
                          const typeKey = entry.kuv_type;
                          if (typeSet.has(typeKey)) return false;
                          typeSet.add(typeKey);
                          return true;
                        }).map((entry) => (
                          <KuvBadge
                            key={entry.kuv_type}
                            kuvType={entry.kuv_type}
                            resolvedStatus={entry.kuv_type === 'unknown' ? 'compliant' : undefined}
                          />
                        ));
                      })()}
                      {company.kuv_entries.length === 0 && <span className="text-sm text-brand-cream-dark">-</span>}
                    </div>
                  </td>
                  <td className="px-6 py-4 text-center">
                    {company.red_flag_count > 0 ? (
                      <span className="inline-flex items-center justify-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-900/50 text-red-400">
                        {company.red_flag_count}
                      </span>
                    ) : (
                      <span className="inline-flex items-center justify-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-brand-teal/20 text-brand-teal">
                        0
                      </span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {data && data.total > 0 && (
        <div className="px-6 py-4 border-t border-brand-black-border bg-brand-black-lighter flex items-center justify-between">
          <div className="text-sm text-brand-cream-dark">
            {t('companies.showing')} <span className="font-semibold text-brand-cream">{(data.page - 1) * data.page_size + 1}</span> {t('companies.to')} <span className="font-semibold text-brand-cream">{Math.min(data.page * data.page_size, data.total)}</span> {t('companies.of')} <span className="font-semibold text-brand-teal">{data.total}</span> {t('companies.results')}
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1 border border-brand-black-border rounded-lg text-sm font-medium bg-brand-black-light text-brand-cream-dark hover:bg-brand-black-lighter disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              {t('companies.previous')}
            </button>
            <button
              onClick={() => setPage(p => p + 1)}
              disabled={page * data.page_size >= data.total}
              className="px-3 py-1 border border-brand-black-border rounded-lg text-sm font-medium bg-brand-black-light text-brand-cream-dark hover:bg-brand-black-lighter disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              {t('companies.next')}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
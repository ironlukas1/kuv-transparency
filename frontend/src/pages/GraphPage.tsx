import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { GraphView } from '../components/GraphView';
import { useI18n } from '../i18n/I18nContext';
import { ArrowLeft } from 'lucide-react';

export const GraphPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t } = useI18n();

  if (!id) return <div className="text-red-400 font-semibold">Invalid ID</div>;

  return (
    <div className="space-y-4 h-[calc(100vh-8rem)] flex flex-col">
      <div className="flex items-center justify-between shrink-0">
        <div className="flex items-center gap-4">
          <Link to={`/companies/${id}`} className="inline-flex items-center text-sm font-medium text-brand-teal hover:text-brand-teal-light transition-colors">
            <ArrowLeft className="w-4 h-4 mr-1" />
            {t('detail.backToCompanies')}
          </Link>
          <h1 className="text-xl font-bold text-brand-cream border-l-4 border-brand-teal pl-4">{t('graph.title')}</h1>
        </div>
      </div>

      <div className="flex-grow w-full rounded-xl border border-brand-black-border overflow-hidden bg-brand-black-light relative shadow-sm">
        <GraphView companyId={parseInt(id, 10)} />
      </div>
    </div>
  );
};
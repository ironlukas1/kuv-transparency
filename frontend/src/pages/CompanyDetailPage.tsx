import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { fetchCompanyDetail, CompanyDetail } from '../api/client';
import { useI18n } from '../i18n/I18nContext';
import { KuvBadge } from '../components/KuvBadge';
import { RedFlagCard } from '../components/RedFlagCard';
import { ArrowLeft, Network, FileText } from 'lucide-react';

export const CompanyDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t } = useI18n();
  const [company, setCompany] = useState<CompanyDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadCompany = async () => {
      if (!id) return;
      try {
        setLoading(true);
        const data = await fetchCompanyDetail(parseInt(id, 10));
        setCompany(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error fetching company details');
      } finally {
        setLoading(false);
      }
    };
    loadCompany();
  }, [id]);

  if (loading) return <div className="p-8 text-center text-brand-teal animate-pulse">{t('loading')}</div>;
  if (error || !company) return <div className="p-8 text-center text-red-400">{error || 'Not found'}</div>;

  const hasDocuments = company.documents.length > 0;
  const hasParsedDocs = company.documents.some(d => d.parsed_at != null);

  function getResolvedStatus(kuvType: string): "compliant" | "error" | "unclassified" | undefined {
    if (kuvType !== "unknown") return undefined;
    if (!hasDocuments) return "compliant";
    if (hasParsedDocs) return "compliant";
    return "error";
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div>
        <Link to="/" className="inline-flex items-center text-sm font-medium text-brand-teal hover:text-brand-teal-light mb-4 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-1" />
          {t('detail.backToCompanies')}
        </Link>
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-l-4 border-brand-teal pl-4">
          <div>
            <h1 
              className="text-3xl font-bold text-brand-cream"
            >
              {company.name}
            </h1>
            <div className="text-brand-cream-dark mt-1 flex gap-4 text-sm">
              <span className="font-mono">{t('table.ico')}: {company.ico}</span>
              {company.legal_form && <span>{company.legal_form}</span>}
            </div>
            <div className="flex gap-4 mt-3">
              <a href={`https://rpvs.gov.sk/rpvs/Partner/Partner/Detail/${company.cislo_vlozky}`} target="_blank" rel="noopener noreferrer" className="text-brand-teal hover:text-brand-teal-light hover:underline text-sm transition-colors">
                {t('detail.viewOnRpvs')}
              </a>
              <a href={`https://finstat.sk/${company.ico}`} target="_blank" rel="noopener noreferrer" className="text-brand-teal hover:text-brand-teal-light hover:underline text-sm transition-colors">
                {t('detail.viewOnFinstat')}
              </a>
            </div>
          </div>
          <Link
            to={`/graph/${company.id}`}
            className="inline-flex items-center gap-2 px-6 py-2 bg-brand-teal text-brand-black rounded-lg font-semibold hover:bg-brand-teal-light transition-colors shadow-sm"
          >
            <Network className="w-4 h-4" />
            {t('detail.viewGraph')}
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <section className="bg-brand-black-light border border-brand-black-border rounded-xl overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-brand-black-border bg-brand-black-lighter">
              <h2 className="text-lg font-semibold text-brand-cream">{t('detail.kuvEntries')}</h2>
            </div>
            <div className="p-6">
              {company.kuv_entries.length > 0 ? (
                <>
                  <ul className="space-y-3">
                    {(() => {
                      const seen = new Map<string, typeof company.kuv_entries[0]>();
                      for (const entry of company.kuv_entries) {
                        const key = entry.person
                          ? `${entry.person.first_name} ${entry.person.last_name}`.toLowerCase().trim()
                          : `entry-${entry.id}`;
                        if (!seen.has(key)) {
                          seen.set(key, entry);
                        }
                      }
                      const dedupedEntries = Array.from(seen.values());

                      const formatPersonName = (person: typeof company.kuv_entries[0]['person']) => {
                        if (!person) return t('detail.unknownPerson');
                        const parts: string[] = [];
                        if (person.title_prefix) parts.push(person.title_prefix);
                        parts.push(person.first_name);
                        parts.push(person.last_name);
                        if (person.title_suffix) parts.push(`, ${person.title_suffix}`);
                        return parts.join(' ');
                      };

                      return dedupedEntries.map(entry => (
                        <li key={entry.id} className="flex items-center justify-between border-b border-brand-black-border pb-3 last:border-0 last:pb-0">
                          <div className="flex items-center gap-2 font-semibold text-brand-cream text-lg">
                            {formatPersonName(entry.person)}
                            {entry.source_document_id != null && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-brand-teal/20 text-brand-teal">
                                <FileText className="w-3 h-3" />
                                {t('detail.documentBadge')}
                              </span>
                            )}
                          </div>
                          <KuvBadge kuvType={entry.kuv_type} resolvedStatus={getResolvedStatus(entry.kuv_type)} />
                        </li>
                      ));
                    })()}
                  </ul>
                  {!company.kuv_entries.some(e => e.source_document_id != null) && (
                    <p className="text-amber-400 text-sm mt-3">{t('detail.noDocumentOwner')}</p>
                  )}
                </>
              ) : (
                <p className="text-brand-cream-dark text-sm">{t('detail.noKuvEntries')}</p>
              )}
            </div>
          </section>

          <section className="bg-brand-black-light border border-brand-black-border rounded-xl overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-brand-black-border bg-brand-black-lighter">
              <h2 className="text-lg font-semibold text-brand-cream">{t('detail.documents')}</h2>
            </div>
            <div className="p-0 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-brand-black-lighter text-brand-cream-dark border-b border-brand-black-border uppercase tracking-wider text-xs">
                  <tr>
                    <th className="px-6 py-3 font-semibold">{t('detail.rpvsLink')}</th>
                    <th className="px-6 py-3 font-semibold">{t('detail.parsingStatus')}</th>
                    <th className="px-6 py-3 font-semibold">{t('detail.validFrom')}</th>
                    <th className="px-6 py-3 font-semibold">{t('detail.validTo')}</th>
                    <th className="px-6 py-3 font-semibold">{t('detail.detectedType')}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-black-border">
                  {company.documents.length > 0 ? (
                    company.documents.map(doc => (
                      <tr key={doc.id} className="hover:bg-brand-teal/10 transition-colors group">
                        <td className="px-6 py-3">
                          <a href={`https://rpvs.gov.sk/rpvs/Partner/Partner/Dokument/${doc.rpvs_doc_id}`} target="_blank" rel="noopener noreferrer" className="text-brand-teal hover:text-brand-teal-light hover:underline transition-colors font-mono">
                            {doc.rpvs_doc_id}
                          </a>
                        </td>
                        <td className="px-6 py-3">
                          {doc.parsed_at ? (
                            <span className="text-green-400 font-medium">{t('detail.parsed')}</span>
                          ) : (
                            <span className="text-brand-cream-dark/40">{t('detail.notParsed')}</span>
                          )}
                        </td>
                        <td className="px-6 py-3 text-brand-cream">{doc.valid_from || '-'}</td>
                        <td className="px-6 py-3 text-brand-cream">{doc.valid_to || t('detail.present')}</td>
                        <td className="px-6 py-3 uppercase font-semibold text-xs">
                          {doc.kuv_type_detected === 'management_substitute' ? <span className="text-red-400">{t('kuv.managementSubstitute')}</span> : 
                           doc.kuv_type_detected === 'real_owner' ? <span className="text-green-400">{t('kuv.realOwner')}</span> : 
                           doc.kuv_type_detected === 'unknown' ? <span className="text-amber-400">{t('kuv.unknown')}</span> : '-'}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={5} className="px-6 py-4 text-center text-brand-cream-dark">{t('detail.noDocuments')}</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <div className="space-y-6">
          <section className="bg-brand-black-light border border-brand-black-border rounded-xl overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-brand-black-border bg-brand-black-lighter flex justify-between items-center">
              <h2 className="text-lg font-semibold text-brand-cream">{t('detail.redFlags')}</h2>
              <span className="bg-red-900/50 text-red-400 text-xs font-semibold px-2 py-1 rounded-full">
                {company.red_flags.length}
              </span>
            </div>
            <div className="p-4">
              {company.red_flags.length > 0 ? (
                company.red_flags.map(flag => (
                  <RedFlagCard key={flag.id} flag={flag} />
                ))
              ) : (
                <p className="text-brand-cream-dark text-sm text-center py-4">{t('detail.noRedFlags')}</p>
              )}
            </div>
          </section>
          
          <section className="bg-brand-black-light border border-brand-black-border rounded-xl overflow-hidden shadow-sm">
            <div className="p-6">
              <h3 className="text-sm font-semibold text-brand-cream uppercase tracking-wider mb-3 border-b border-brand-black-border pb-2">{t('detail.companyInfo')}</h3>
              <dl className="space-y-4 text-sm">
                <div>
                  <dt className="text-brand-cream-dark mb-1 uppercase text-xs">{t('detail.address')}</dt>
                  <dd className="font-semibold text-brand-cream">
                    {[company.address_street, company.address_city, company.address_zip].filter(Boolean).join(', ') || t('detail.notAvailable')}
                  </dd>
                </div>
                {company.registration_date && (
                  <div>
                    <dt className="text-brand-cream-dark mb-1 uppercase text-xs">{t('detail.registrationDate')}</dt>
                    <dd className="font-semibold text-brand-cream">{company.registration_date}</dd>
                  </div>
                )}
                {company.deletion_date ? (
                  <div>
                    <dt className="text-brand-cream-dark mb-1 uppercase text-xs">{t('detail.deletionDate')}</dt>
                    <dd className="font-semibold text-red-400">{company.deletion_date}</dd>
                  </div>
                ) : company.registration_date ? (
                  <div>
                    <dt className="text-brand-cream-dark mb-1 uppercase text-xs">{t('detail.deletionDate')}</dt>
                    <dd className="font-semibold text-brand-teal">{t('detail.active')}</dd>
                  </div>
                ) : null}
                <div>
                  <dt className="text-brand-cream-dark mb-1 uppercase text-xs">{t('detail.detectedKuvType')}</dt>
                  <dd className="font-semibold">
                    {company.kuv_entries.some(e => e.kuv_type === 'management_substitute') ? (
                      <span className="text-red-400">{t('kuv.managementSubstitute')}</span>
                    ) : (
                      <span className="text-green-400">{t('kuv.realOwner')}</span>
                    )}
                  </dd>
                </div>
              </dl>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};

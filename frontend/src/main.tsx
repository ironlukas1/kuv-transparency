import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { I18nProvider, useI18n } from './i18n/I18nContext';
import { LanguageToggle } from './components/LanguageToggle';
import { CompaniesPage } from './pages/CompaniesPage';
import { CompanyDetailPage } from './pages/CompanyDetailPage';
import { GraphPage } from './pages/GraphPage';
import { ThemeProvider } from './components/ThemeContext';
import { ThemeToggle } from './components/ThemeToggle';
import './index.css';
import { ShieldCheck } from 'lucide-react';

const AppShell = () => {
  const { t } = useI18n();

  return (
    <div className="min-h-screen bg-brand-black text-brand-cream flex flex-col">
      <header className="bg-brand-black-lighter border-b border-brand-black-border sticky top-0 z-50 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-8">
              <Link to="/" className="text-xl font-bold text-brand-teal hover:text-brand-teal-light transition-colors flex items-center gap-2">
                <ShieldCheck className="w-6 h-6 text-brand-teal" />
                {t('nav.title')}
              </Link>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <LanguageToggle />
            </div>
          </div>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full flex-grow">
        <Routes>
          <Route path="/" element={<CompaniesPage />} />
          <Route path="/companies/:id" element={<CompanyDetailPage />} />
          <Route path="/graph/:id" element={<GraphPage />} />
        </Routes>
      </main>
      <footer className="bg-brand-black-lighter border-t border-brand-black-border py-6 mt-auto">
        <div className="max-w-7xl mx-auto px-4 text-center text-sm text-brand-cream-dark">
          Transparency International Slovakia - Hackathon Project
        </div>
      </footer>
    </div>
  );
};

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeProvider>
      <I18nProvider>
        <BrowserRouter>
          <AppShell />
        </BrowserRouter>
      </I18nProvider>
    </ThemeProvider>
  </React.StrictMode>
);

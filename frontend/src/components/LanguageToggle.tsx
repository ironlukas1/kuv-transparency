import React from 'react';
import { useI18n } from '../i18n/I18nContext';

export const LanguageToggle: React.FC = () => {
  const { language, toggleLanguage } = useI18n();
  
  return (
    <button 
      data-testid="language-toggle" 
      onClick={toggleLanguage}
      className="px-3 py-1.5 bg-brand-black-light border border-brand-black-border text-brand-cream-dark hover:bg-brand-black-lighter hover:border-brand-cream-dark/30 rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
    >
      <span className={language === 'sk' ? 'font-bold text-brand-teal' : ''}>SK</span>
      <span className="text-brand-black-border">|</span>
      <span className={language === 'en' ? 'font-bold text-brand-teal' : ''}>EN</span>
    </button>
  );
};
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { LanguageToggle } from '../components/LanguageToggle';
import { I18nProvider } from '../i18n/I18nContext';

describe('LanguageToggle', () => {
  it('toggles language', () => {
    render(<I18nProvider><LanguageToggle /></I18nProvider>);
    const toggle = screen.getByTestId('language-toggle');
    expect(toggle).toBeInTheDocument();
    
    // Initially SK is active
    expect(screen.getByText('SK')).toHaveClass('font-bold');
    
    fireEvent.click(toggle);
    
    // After click, EN is active
    expect(screen.getByText('EN')).toHaveClass('font-bold');
  });
});
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { KuvBadge } from '../components/KuvBadge';
import { I18nProvider } from '../i18n/I18nContext';

describe('KuvBadge', () => {
  it('renders management_substitute badge', () => {
    render(<I18nProvider><KuvBadge kuvType="management_substitute" /></I18nProvider>);
    const badge = screen.getByText(/Vrcholový manažment/i);
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveClass('kuv-badge--management_substitute');
    expect(badge).toHaveClass('bg-red-100');
  });

  it('renders real_owner badge', () => {
    render(<I18nProvider><KuvBadge kuvType="real_owner" /></I18nProvider>);
    const badge = screen.getByText(/Skutočný vlastník/i);
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveClass('kuv-badge--real_owner');
    expect(badge).toHaveClass('bg-green-100');
  });

  it('renders unknown badge', () => {
    render(<I18nProvider><KuvBadge kuvType="unknown" /></I18nProvider>);
    const badge = screen.getByText(/Neznámy/i);
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveClass('kuv-badge--unknown');
    expect(badge).toHaveClass('bg-gray-100');
  });
});
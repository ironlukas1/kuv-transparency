import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { CompanyTable } from '../components/CompanyTable';
import { I18nProvider } from '../i18n/I18nContext';
import { BrowserRouter } from 'react-router-dom';
import * as client from '../api/client';

vi.mock('../api/client', () => ({
  fetchCompanies: vi.fn(),
}));

const mockData = {
  items: [
    {
      id: 1,
      ico: '12345678',
      name: 'Test Company',
      legal_form: 's.r.o.',
      cislo_vlozky: '123/B',
      kuv_entries: [{ id: 1, kuv_type: 'real_owner', confidence_score: 1, person: { id: 1, first_name: 'John', last_name: 'Doe' } }],
      red_flag_count: 0
    }
  ],
  total: 1,
  page: 1,
  page_size: 20
};

describe('CompanyTable', () => {
  beforeEach(() => {
    vi.mocked(client.fetchCompanies).mockResolvedValue(mockData as any);
  });

  it('renders company data after fetching', async () => {
    render(
      <I18nProvider>
        <BrowserRouter>
          <CompanyTable />
        </BrowserRouter>
      </I18nProvider>
    );

    expect(screen.getByText(/Načítava sa/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('Test Company')).toBeInTheDocument();
    });
    
    expect(screen.getByText('12345678')).toBeInTheDocument();
    expect(client.fetchCompanies).toHaveBeenCalled();
  });
});
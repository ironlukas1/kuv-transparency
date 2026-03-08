import React from 'react';
import { Moon, Sun } from 'lucide-react';
import { useTheme } from './ThemeContext';

export const ThemeToggle: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  return (
    <button
      onClick={toggleTheme}
      className="p-2 rounded-lg text-brand-cream-dark hover:text-brand-cream hover:bg-brand-black-lighter transition-colors"
      title={theme === 'dark' ? 'Toggle Visual Filter (Light)' : 'Toggle Visual Filter (Dark)'}
    >
      {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
    </button>
  );
};

import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';

type Theme = 'light' | 'dark';
const storageKey = 'dlcv.workspace.theme';
const ThemeContext = createContext<{ theme: Theme; changeTheme: (value: Theme) => void } | null>(null);

function readTheme(): Theme {
  try { return window.localStorage.getItem(storageKey) === 'dark' ? 'dark' : 'light'; }
  catch { return 'light'; }
}

export function WorkspaceThemeProvider({ children }: { children: ReactNode }) {
  const [theme, changeTheme] = useState<Theme>(readTheme);
  useEffect(() => {
    try { window.localStorage.setItem(storageKey, theme); } catch { /* Storage is optional. */ }
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, changeTheme }}>
      <div className="workspace-theme" data-workspace-theme={theme}>{children}</div>
    </ThemeContext.Provider>
  );
}

export function useWorkspaceTheme() {
  const context = useContext(ThemeContext);
  if (!context) throw new Error('WorkspaceThemeProvider is missing');
  return context;
}

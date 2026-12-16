import type { ReactNode } from 'react';
import { BrandMark } from '../common/BrandMark';

export function AuthFrame({ children }: { children: ReactNode }) {
  return (
    <div className="auth-shell min-h-screen lg:grid lg:grid-cols-[minmax(340px,0.9fr)_minmax(460px,1.1fr)]">
      <aside className="auth-story relative hidden min-h-screen flex-col justify-between overflow-hidden border-r p-10 lg:flex xl:p-14">
        <div className="relative z-10 flex items-center gap-3">
          <BrandMark className="auth-brand-mark h-10 w-10 rounded-xl p-1.5" />
          <span className="auth-brand-name">DataLeakGuard</span>
        </div>
        <div className="auth-story-content relative z-10 max-w-lg">
          <p className="auth-story-kicker">Data &amp; Model Security</p>
          <h2 className="mt-4 text-4xl font-semibold leading-tight tracking-[-0.04em] text-white xl:text-5xl">
            Security evidence, organized around your work.
          </h2>
          <p className="auth-story-copy mt-5">
            Review dataset findings and model verification workflows in one focused workspace.
          </p>
        </div>
        <div className="auth-art" aria-hidden="true">
          <span className="auth-art-line auth-art-line-one" />
          <span className="auth-art-line auth-art-line-two" />
          <span className="auth-art-node auth-art-node-one" />
          <span className="auth-art-node auth-art-node-two" />
          <span className="auth-art-node auth-art-node-three" />
        </div>
        <p className="relative z-10 text-xs text-slate-400">DataLeakGuard-CV</p>
      </aside>
      <main className="auth-form-side flex min-h-screen flex-col items-center justify-center px-5 py-8 sm:px-10">
        <div className="mb-7 flex items-center gap-2.5 lg:hidden">
          <BrandMark className="auth-mobile-mark h-9 w-9 rounded-lg p-1" />
          <span className="text-base font-semibold tracking-tight text-slate-900">DataLeakGuard</span>
        </div>
        {children}
      </main>
    </div>
  );
}

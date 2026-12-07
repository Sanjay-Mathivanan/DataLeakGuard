import type { SVGProps } from 'react';

export function BrandMark(props: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 40 40" fill="none" aria-hidden="true" {...props}>
      <rect x="5.5" y="5.5" width="29" height="29" rx="9" stroke="currentColor" strokeWidth="1.8" />
      <path d="M13 15h13M13 20h9M13 25h6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      <circle cx="27" cy="26" r="5.2" fill="currentColor" />
      <path d="m24.9 26 1.4 1.4 2.8-3" stroke="#101525" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

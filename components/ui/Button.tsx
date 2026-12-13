'use client';

import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'navy' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
}

export function Button({
  variant = 'primary',
  size = 'md',
  className = '',
  children,
  ...props
}: ButtonProps) {
  const base =
    'inline-flex items-center justify-center gap-2 font-medium rounded-lg transition-colors cursor-pointer select-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0B65C2] focus-visible:ring-offset-1 disabled:opacity-50 disabled:cursor-not-allowed active:scale-[0.99]';

  const variants: Record<string, string> = {
    primary: 'bg-[#0B65C2] text-white hover:bg-[#0A58A8]',
    navy: 'bg-[#0B1A33] text-white hover:bg-[#16294A]',
    outline: 'bg-white text-[#0F172A] border border-[#E2E8F0] hover:bg-slate-50',
    danger: 'bg-[#C81E1E] text-white hover:bg-[#A61717]',
    ghost: 'bg-transparent text-[#64748B] hover:bg-slate-100 hover:text-[#0F172A]',
  };

  const sizes: Record<string, string> = {
    sm: 'h-8 px-3 text-[13px]',
    md: 'h-10 px-4 text-[14px]',
    lg: 'h-11 px-5 text-[15px]',
  };

  return (
    <button
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

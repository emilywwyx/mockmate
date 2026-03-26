import { forwardRef, InputHTMLAttributes } from 'react';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className = '', ...props }, ref) => {
    return (
      <input
        ref={ref}
        className={`w-full h-11 px-3 bg-input-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-ring/20 ${className}`}
        {...props}
      />
    );
  }
);

Input.displayName = 'Input';
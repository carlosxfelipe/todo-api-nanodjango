import { CheckIcon } from '@/components/icons';
import { cn } from '@/lib/utils';

interface CheckboxProps {
    checked: boolean;
    onCheckedChange: (checked: boolean) => void;
    disabled?: boolean;
    'aria-label'?: string;
    className?: string;
}

export function Checkbox({
    checked,
    onCheckedChange,
    disabled = false,
    'aria-label': ariaLabel,
    className,
}: CheckboxProps) {
    return (
        <button
            type="button"
            role="checkbox"
            aria-checked={checked}
            aria-label={ariaLabel}
            disabled={disabled}
            onClick={() => onCheckedChange(!checked)}
            className={cn(
                'inline-flex size-4 shrink-0 cursor-pointer items-center justify-center rounded-[4px] border shadow-xs transition-all outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50',
                checked
                    ? 'border-primary bg-primary text-primary-foreground'
                    : 'border-input bg-background dark:bg-input/30',
                className,
            )}
        >
            {checked && <CheckIcon className="size-3 stroke-[2.5]" />}
        </button>
    );
}

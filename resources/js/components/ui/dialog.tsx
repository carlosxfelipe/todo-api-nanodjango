import { type ReactNode, useEffect } from 'react';

import { XIcon } from '@/components/icons';
import { Button } from '@/components/ui/button';

interface DialogProps {
    open: boolean;
    onClose: () => void;
    title: string;
    description?: string;
    children: ReactNode;
}

export function Dialog({ open, onClose, title, description, children }: DialogProps) {
    useEffect(() => {
        if (!open) return;

        const handleKeyDown = (event: KeyboardEvent) => {
            if (event.key === 'Escape') {
                onClose();
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [open, onClose]);

    if (!open) return null;

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-[1px]"
            role="dialog"
            aria-modal="true"
            aria-labelledby="dialog-title"
            onClick={(event) => {
                if (event.target === event.currentTarget) {
                    onClose();
                }
            }}
        >
            <div className="relative w-full max-w-md rounded-xl border bg-background p-6 text-foreground shadow-lg">
                <div className="flex items-start justify-between gap-4">
                    <div className="flex flex-col gap-1.5">
                        <h3 id="dialog-title" className="text-lg font-semibold leading-none tracking-tight">
                            {title}
                        </h3>
                        {description && <p className="text-sm text-muted-foreground">{description}</p>}
                    </div>
                    <Button variant="ghost" size="icon" className="size-7" onClick={onClose} aria-label="Fechar">
                        <XIcon className="size-4" />
                    </Button>
                </div>

                <div className="mt-4">{children}</div>
            </div>
        </div>
    );
}

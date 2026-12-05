import '../css/app.css';
import { createInertiaApp } from '@inertiajs/react';

void createInertiaApp({
    resolve: (name) => {
        const pages = import.meta.glob('./pages/**/*.tsx', { eager: true });
        return pages[`./pages/${name}.tsx`] as Parameters<typeof createInertiaApp>[0] extends {
            resolve?: (name: string) => infer R;
        }
            ? R
            : never;
    },
    http: {
        xsrfCookieName: 'csrftoken',
        xsrfHeaderName: 'X-CSRFToken',
    },
    progress: {
        color: '#0C4B33',
    },
});

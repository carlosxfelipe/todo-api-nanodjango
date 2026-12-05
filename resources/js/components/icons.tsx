import type { SVGProps } from 'react';

type IconProps = SVGProps<SVGSVGElement>;

function IconBase({ children, ...props }: IconProps) {
    return (
        <svg
            xmlns="http://www.w3.org/2000/svg"
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            {...props}
        >
            {children}
        </svg>
    );
}

export function BookOpenIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M12 7v14" />
            <path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z" />
        </IconBase>
    );
}

export function CheckIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M20 6 9 17l-5-5" />
        </IconBase>
    );
}

export function ChevronDownIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="m6 9 6 6 6-6" />
        </IconBase>
    );
}

export function ListTodoIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <rect x="3" y="5" width="6" height="6" rx="1" />
            <path d="m3 17 2 2 4-4" />
            <path d="M13 6h8" />
            <path d="M13 12h8" />
            <path d="M13 18h8" />
        </IconBase>
    );
}

export function MoonIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
        </IconBase>
    );
}

export function MonitorIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <rect width="20" height="14" x="2" y="3" rx="2" />
            <line x1="8" x2="16" y1="21" y2="21" />
            <line x1="12" x2="12" y1="17" y2="21" />
        </IconBase>
    );
}

export function PencilIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z" />
            <path d="m15 5 4 4" />
        </IconBase>
    );
}

export function PlusIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M5 12h14" />
            <path d="M12 5v14" />
        </IconBase>
    );
}

export function SearchIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <circle cx="11" cy="11" r="8" />
            <path d="m21 21-4.3-4.3" />
        </IconBase>
    );
}

export function SunIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2" />
            <path d="M12 20v2" />
            <path d="m4.93 4.93 1.41 1.41" />
            <path d="m17.66 17.66 1.41 1.41" />
            <path d="M2 12h2" />
            <path d="M20 12h2" />
            <path d="m6.34 17.66-1.41 1.41" />
            <path d="m19.07 4.93-1.41 1.41" />
        </IconBase>
    );
}

export function Trash2Icon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M3 6h18" />
            <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" />
            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
            <line x1="10" x2="10" y1="11" y2="17" />
            <line x1="14" x2="14" y1="11" y2="17" />
        </IconBase>
    );
}

export function XIcon(props: IconProps) {
    return (
        <IconBase {...props}>
            <path d="M18 6 6 18" />
            <path d="m6 6 12 12" />
        </IconBase>
    );
}

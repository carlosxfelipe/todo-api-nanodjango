import { Head, router, useForm, usePage } from '@inertiajs/react';
import { type FormEvent, useEffect, useMemo, useState } from 'react';

import {
    BookOpenIcon,
    ListTodoIcon,
    MonitorIcon,
    MoonIcon,
    PencilIcon,
    PlusIcon,
    SearchIcon,
    SunIcon,
    Trash2Icon,
    XIcon,
} from '@/components/icons';
import { Badge } from '@/components/ui/badge';
import { Button, buttonVariants } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { Dialog } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { cn } from '@/lib/utils';
import type { Priority, Todo } from '@/types/todo';

interface TodosPageProps {
    todos: Todo[];
}

interface FlashMessageEntry {
    level?: string;
    message?: string;
}

type StatusFilter = 'all' | 'pending' | 'completed';
type PriorityFilter = 'all' | Priority;
type ThemeMode = 'light' | 'dark' | 'system';

const THEME_OPTIONS: Array<{ value: ThemeMode; label: string; icon: typeof SunIcon }> = [
    { value: 'light', label: 'Claro', icon: SunIcon },
    { value: 'dark', label: 'Escuro', icon: MoonIcon },
    { value: 'system', label: 'Sistema', icon: MonitorIcon },
];

const PRIORITY_LABELS: Record<Priority, string> = {
    low: 'Baixa',
    normal: 'Normal',
    high: 'Alta',
};

export default function Index({ todos }: TodosPageProps) {
    const flash = usePage().flash as {
        toast?: unknown;
        messages?: FlashMessageEntry[];
    };
    const flashMessage =
        typeof flash.toast === 'string'
            ? flash.toast
            : Array.isArray(flash.messages) && flash.messages.length > 0
              ? (flash.messages[flash.messages.length - 1]?.message ?? null)
              : null;

    const [theme, setTheme] = useState<ThemeMode>(() => {
        if (typeof window === 'undefined') return 'system';
        const stored = window.localStorage.getItem('theme');
        return stored === 'light' || stored === 'dark' || stored === 'system' ? stored : 'system';
    });
    const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
    const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>('all');
    const [search, setSearch] = useState('');
    const [pendingId, setPendingId] = useState<number | null>(null);
    const [editingTodo, setEditingTodo] = useState<Todo | null>(null);
    const [visibleToast, setVisibleToast] = useState<string | null>(null);

    const createForm = useForm<{ title: string; priority: Priority }>({
        title: '',
        priority: 'normal',
    });

    const editForm = useForm<{
        title: string;
        priority: Priority;
        done: boolean;
    }>({
        title: '',
        priority: 'normal',
        done: false,
    });

    useEffect(() => {
        const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
        const applyTheme = () => {
            const isDark = theme === 'dark' || (theme === 'system' && mediaQuery.matches);
            document.documentElement.classList.toggle('dark', isDark);
        };

        applyTheme();
        window.localStorage.setItem('theme', theme);

        if (theme !== 'system') return;
        mediaQuery.addEventListener('change', applyTheme);
        return () => mediaQuery.removeEventListener('change', applyTheme);
    }, [theme]);

    useEffect(() => {
        if (!flashMessage) return;
        setVisibleToast(flashMessage);
        const timer = window.setTimeout(() => setVisibleToast(null), 3200);
        return () => window.clearTimeout(timer);
    }, [flash, flashMessage]);

    const stats = useMemo(() => {
        const completed = todos.filter((todo) => todo.done).length;
        const highPriority = todos.filter((todo) => todo.priority === 'high' && !todo.done).length;
        return {
            total: todos.length,
            completed,
            pending: todos.length - completed,
            highPriority,
        };
    }, [todos]);

    const filteredTodos = useMemo(() => {
        const needle = search.trim().toLowerCase();
        return todos.filter((todo) => {
            if (statusFilter === 'pending' && todo.done) return false;
            if (statusFilter === 'completed' && !todo.done) return false;
            if (priorityFilter !== 'all' && todo.priority !== priorityFilter) return false;
            if (needle && !todo.title.toLowerCase().includes(needle)) return false;
            return true;
        });
    }, [todos, statusFilter, priorityFilter, search]);

    const handleCreate = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        createForm.post('/web/todos', {
            preserveScroll: true,
            onSuccess: () => createForm.reset('title'),
        });
    };

    const handleToggleDone = (todo: Todo) => {
        setPendingId(todo.id);
        router.patch(
            `/web/todos/${todo.id}`,
            { done: !todo.done },
            {
                preserveScroll: true,
                onFinish: () => setPendingId(null),
            },
        );
    };

    const openEditDialog = (todo: Todo) => {
        editForm.clearErrors();
        editForm.setData({
            title: todo.title,
            priority: todo.priority,
            done: todo.done,
        });
        setEditingTodo(todo);
    };

    const handleUpdate = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (!editingTodo) return;

        editForm.patch(`/web/todos/${editingTodo.id}`, {
            preserveScroll: true,
            onSuccess: () => setEditingTodo(null),
        });
    };

    const handleDelete = (todo: Todo) => {
        setPendingId(todo.id);
        router.delete(`/web/todos/${todo.id}`, {
            preserveScroll: true,
            onFinish: () => setPendingId(null),
        });
    };

    return (
        <>
            <Head title="Todo App" />

            <div className="min-h-screen bg-background text-foreground">
                <header className="sticky top-0 z-30 border-b bg-background/85 backdrop-blur-sm">
                    <div className="mx-auto flex h-14 max-w-4xl items-center justify-between gap-4 px-4 sm:px-6">
                        <div className="flex items-center gap-2.5">
                            <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-xs">
                                <ListTodoIcon className="size-4" />
                            </div>
                            <span className="text-sm font-semibold tracking-tight">Todo App</span>
                            <Badge variant="secondary" className="hidden sm:inline-flex">
                                nanodjango
                            </Badge>
                        </div>

                        <div className="flex items-center gap-2">
                            <a
                                href="/api/v1/docs"
                                target="_blank"
                                rel="noreferrer"
                                className={buttonVariants({ variant: 'outline', size: 'sm' })}
                            >
                                <BookOpenIcon className="size-3.5" />
                                <span>API Docs</span>
                            </a>
                            <div
                                role="radiogroup"
                                aria-label="Tema da interface"
                                className="inline-flex items-center rounded-lg border bg-muted p-0.5"
                            >
                                {THEME_OPTIONS.map(({ value, label, icon: Icon }) => {
                                    const active = theme === value;
                                    return (
                                        <button
                                            key={value}
                                            type="button"
                                            role="radio"
                                            aria-checked={active}
                                            aria-label={`Tema ${label}`}
                                            title={label}
                                            onClick={() => setTheme(value)}
                                            className={cn(
                                                'inline-flex h-7 cursor-pointer items-center gap-1.5 rounded-md px-2 text-xs font-medium transition-all',
                                                active
                                                    ? 'bg-background text-foreground shadow-xs'
                                                    : 'text-muted-foreground hover:text-foreground',
                                            )}
                                        >
                                            <Icon className="size-3.5" />
                                            <span className="hidden sm:inline">{label}</span>
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    </div>
                </header>

                <main className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-8 sm:px-6">
                    <div className="flex flex-col gap-1">
                        <h1 className="text-2xl font-semibold tracking-tight">Tarefas</h1>
                        <p className="text-sm text-muted-foreground">
                            Gerencie suas tarefas com persistência em SQLite e sincronização via Inertia.
                        </p>
                    </div>

                    <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                        <StatCard label="Total" value={stats.total} />
                        <StatCard label="Pendentes" value={stats.pending} />
                        <StatCard label="Concluídas" value={stats.completed} />
                        <StatCard label="Alta prioridade" value={stats.highPriority} />
                    </section>

                    <Card>
                        <CardHeader>
                            <CardTitle>Nova tarefa</CardTitle>
                            <CardDescription>Adicione uma tarefa informando título e prioridade.</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <form onSubmit={handleCreate} className="flex flex-col gap-3 sm:flex-row sm:items-start">
                                <div className="flex grow flex-col gap-1.5">
                                    <Input
                                        name="title"
                                        placeholder="Ex.: Revisar endpoints da API"
                                        value={createForm.data.title}
                                        onChange={(event) => createForm.setData('title', event.target.value)}
                                        aria-invalid={Boolean(createForm.errors.title)}
                                    />
                                    {createForm.errors.title && (
                                        <p className="text-xs text-destructive">{createForm.errors.title}</p>
                                    )}
                                </div>

                                <div className="flex flex-col gap-1.5 sm:w-36">
                                    <Select
                                        name="priority"
                                        aria-label="Prioridade"
                                        value={createForm.data.priority}
                                        onChange={(event) =>
                                            createForm.setData('priority', event.target.value as Priority)
                                        }
                                    >
                                        <option value="low">Baixa</option>
                                        <option value="normal">Normal</option>
                                        <option value="high">Alta</option>
                                    </Select>
                                    {createForm.errors.priority && (
                                        <p className="text-xs text-destructive">{createForm.errors.priority}</p>
                                    )}
                                </div>

                                <Button type="submit" disabled={createForm.processing}>
                                    <PlusIcon className="size-4" />
                                    <span>{createForm.processing ? 'Salvando...' : 'Adicionar'}</span>
                                </Button>
                            </form>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="gap-4 border-b pb-4">
                            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                                <div className="inline-flex w-fit rounded-lg bg-muted p-1">
                                    {(
                                        [
                                            ['all', 'Todas'],
                                            ['pending', 'Pendentes'],
                                            ['completed', 'Concluídas'],
                                        ] as const
                                    ).map(([value, label]) => (
                                        <button
                                            key={value}
                                            type="button"
                                            onClick={() => setStatusFilter(value)}
                                            className={cn(
                                                'cursor-pointer rounded-md px-3 py-1 text-xs font-medium transition-all',
                                                statusFilter === value
                                                    ? 'bg-background text-foreground shadow-xs'
                                                    : 'text-muted-foreground hover:text-foreground',
                                            )}
                                        >
                                            {label}
                                        </button>
                                    ))}
                                </div>

                                <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                                    <div className="relative sm:w-56">
                                        <SearchIcon className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
                                        <Input
                                            type="search"
                                            placeholder="Buscar tarefa..."
                                            value={search}
                                            onChange={(event) => setSearch(event.target.value)}
                                            className="pl-8"
                                        />
                                    </div>

                                    <div className="sm:w-36">
                                        <Select
                                            aria-label="Filtrar por prioridade"
                                            value={priorityFilter}
                                            onChange={(event) =>
                                                setPriorityFilter(event.target.value as PriorityFilter)
                                            }
                                        >
                                            <option value="all">Prioridade: Todas</option>
                                            <option value="low">Baixa</option>
                                            <option value="normal">Normal</option>
                                            <option value="high">Alta</option>
                                        </Select>
                                    </div>
                                </div>
                            </div>
                        </CardHeader>

                        <CardContent className="px-0">
                            {filteredTodos.length === 0 ? (
                                <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
                                    <ListTodoIcon className="size-8 text-muted-foreground/60" />
                                    <p className="text-sm font-medium">Nenhuma tarefa encontrada</p>
                                    <p className="text-xs text-muted-foreground">
                                        {todos.length === 0
                                            ? 'Crie sua primeira tarefa no formulário acima.'
                                            : 'Tente ajustar os filtros ou a busca.'}
                                    </p>
                                </div>
                            ) : (
                                <ul className="divide-y">
                                    {filteredTodos.map((todo) => {
                                        const isBusy = pendingId === todo.id;
                                        return (
                                            <li
                                                key={todo.id}
                                                className="flex items-center justify-between gap-3 px-5 py-3.5 transition-colors hover:bg-muted/40"
                                            >
                                                <div className="flex min-w-0 items-center gap-3">
                                                    <Checkbox
                                                        checked={todo.done}
                                                        disabled={isBusy}
                                                        onCheckedChange={() => handleToggleDone(todo)}
                                                        aria-label={`Marcar "${todo.title}" como ${
                                                            todo.done ? 'pendente' : 'concluída'
                                                        }`}
                                                    />
                                                    <div className="flex min-w-0 flex-col gap-0.5">
                                                        <span
                                                            className={cn(
                                                                'truncate text-sm font-medium',
                                                                todo.done && 'text-muted-foreground line-through',
                                                            )}
                                                        >
                                                            {todo.title}
                                                        </span>
                                                        <span className="text-xs text-muted-foreground">
                                                            #{todo.id}
                                                        </span>
                                                    </div>
                                                </div>

                                                <div className="flex shrink-0 items-center gap-2">
                                                    <Badge variant={todo.priority}>
                                                        {PRIORITY_LABELS[todo.priority]}
                                                    </Badge>
                                                    <Button
                                                        variant="ghost"
                                                        size="icon"
                                                        className="size-8"
                                                        disabled={isBusy}
                                                        onClick={() => openEditDialog(todo)}
                                                        aria-label={`Editar "${todo.title}"`}
                                                    >
                                                        <PencilIcon className="size-3.5" />
                                                    </Button>
                                                    <Button
                                                        variant="ghost"
                                                        size="icon"
                                                        className="size-8 text-muted-foreground hover:text-destructive"
                                                        disabled={isBusy}
                                                        onClick={() => handleDelete(todo)}
                                                        aria-label={`Excluir "${todo.title}"`}
                                                    >
                                                        <Trash2Icon className="size-3.5" />
                                                    </Button>
                                                </div>
                                            </li>
                                        );
                                    })}
                                </ul>
                            )}
                        </CardContent>
                    </Card>
                </main>
            </div>

            <Dialog
                open={editingTodo !== null}
                onClose={() => setEditingTodo(null)}
                title="Editar tarefa"
                description="Atualize o título, a prioridade ou o status de conclusão."
            >
                <form onSubmit={handleUpdate} className="flex flex-col gap-4">
                    <div className="flex flex-col gap-1.5">
                        <label htmlFor="edit-title" className="text-sm font-medium">
                            Título
                        </label>
                        <Input
                            id="edit-title"
                            value={editForm.data.title}
                            onChange={(event) => editForm.setData('title', event.target.value)}
                            aria-invalid={Boolean(editForm.errors.title)}
                        />
                        {editForm.errors.title && <p className="text-xs text-destructive">{editForm.errors.title}</p>}
                    </div>

                    <div className="flex flex-col gap-1.5">
                        <label htmlFor="edit-priority" className="text-sm font-medium">
                            Prioridade
                        </label>
                        <Select
                            id="edit-priority"
                            value={editForm.data.priority}
                            onChange={(event) => editForm.setData('priority', event.target.value as Priority)}
                        >
                            <option value="low">Baixa</option>
                            <option value="normal">Normal</option>
                            <option value="high">Alta</option>
                        </Select>
                    </div>

                    <label className="flex cursor-pointer items-center gap-2.5 text-sm">
                        <Checkbox
                            checked={editForm.data.done}
                            onCheckedChange={(checked) => editForm.setData('done', checked)}
                            aria-label="Tarefa concluída"
                        />
                        <span>Marcar como concluída</span>
                    </label>

                    <div className="flex justify-end gap-2 pt-2">
                        <Button variant="outline" onClick={() => setEditingTodo(null)}>
                            Cancelar
                        </Button>
                        <Button type="submit" disabled={editForm.processing}>
                            {editForm.processing ? 'Salvando...' : 'Salvar alterações'}
                        </Button>
                    </div>
                </form>
            </Dialog>

            {visibleToast && (
                <div
                    role="status"
                    className="fixed right-4 bottom-4 z-50 flex items-center gap-3 rounded-lg border bg-card px-4 py-3 text-sm font-medium text-card-foreground shadow-lg"
                >
                    <span>{visibleToast}</span>
                    <button
                        type="button"
                        onClick={() => setVisibleToast(null)}
                        className="cursor-pointer text-muted-foreground hover:text-foreground"
                        aria-label="Fechar notificação"
                    >
                        <XIcon className="size-3.5" />
                    </button>
                </div>
            )}
        </>
    );
}

function StatCard({ label, value }: { label: string; value: number }) {
    return (
        <div className="rounded-xl border bg-card px-4 py-3.5 text-card-foreground shadow-xs">
            <p className="text-xs font-medium text-muted-foreground">{label}</p>
            <p className="mt-1 text-2xl font-semibold tracking-tight">{value}</p>
        </div>
    );
}

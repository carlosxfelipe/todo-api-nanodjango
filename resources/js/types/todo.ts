export type Priority = 'low' | 'normal' | 'high';

export interface Todo {
    id: number;
    title: string;
    priority: Priority;
    done: boolean;
}

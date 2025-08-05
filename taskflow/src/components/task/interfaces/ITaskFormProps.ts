export interface ITaskFormProps {
  task?: {
    id: string;
    title: string;
    description?: string;
    priority: string;
    dueDate?: Date;
    projectId?: string;
    tagIds: string[];
  };
  userId: string;
  onSubmit: (data: TaskFormData) => void | Promise<void>;
  onCancel: () => void;
  isSubmitting?: boolean;
}

export interface TaskFormData {
  title: string;
  description?: string;
  priority: string;
  dueDate?: string;
  projectId?: string;
  tagIds: string[];
}
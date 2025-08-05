import React from 'react';
import { Modal } from '../common/Modal';
import { TaskForm } from './TaskForm';
import { ITaskFormProps } from './interfaces/ITaskFormProps';
import { useCreateTask } from '@/presentation/hooks/useTaskQueries';

interface TaskFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  task?: ITaskFormProps['task'];
  userId: string;
}

export const TaskFormModal: React.FC<TaskFormModalProps> = ({
  isOpen,
  onClose,
  task,
  userId,
}) => {
  const createTask = useCreateTask();

  const handleSubmit = async (formData: any) => {
    try {
      if (task) {
        // TODO: Implement update functionality when we have the UpdateTaskUseCase
        console.log('Update task:', { taskId: task.id, ...formData });
      } else {
        await createTask.mutateAsync({
          ...formData,
          userId,
        });
      }
      onClose();
    } catch (error) {
      console.error('Failed to save task:', error);
      throw error; // Re-throw to let the form handle it
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={task ? 'Edit Task' : 'Create New Task'}
      size="lg"
    >
      <TaskForm
        task={task}
        userId={userId}
        onSubmit={handleSubmit}
        onCancel={onClose}
        isSubmitting={createTask.isPending}
      />
    </Modal>
  );
};
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { TaskCard } from '@/components/task/TaskCard';
import { Task, TaskStatus, TaskPriority } from '@/types/task';

// Mock the hooks
jest.mock('@/lib/hooks/useTasks', () => ({
  useUpdateTask: () => ({
    mutate: jest.fn(),
    isPending: false,
  }),
  useDeleteTask: () => ({
    mutate: jest.fn(),
    isPending: false,
  }),
}));

jest.mock('@/lib/stores/taskStore', () => ({
  useTaskStore: () => ({
    setSelectedTask: jest.fn(),
  }),
}));

const mockTask: Task = {
  id: 'task-1',
  title: 'Test Task',
  description: 'Test Description',
  status: TaskStatus.TODO,
  priority: TaskPriority.MEDIUM,
  userId: 'user-1',
  createdAt: new Date('2024-01-01'),
  updatedAt: new Date('2024-01-01'),
};

const renderWithQueryClient = (component: React.ReactElement) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      {component}
    </QueryClientProvider>
  );
};

describe('TaskCard', () => {
  it('renders task information correctly', () => {
    renderWithQueryClient(<TaskCard task={mockTask} userId="user-1" />);

    expect(screen.getByText('Test Task')).toBeInTheDocument();
    expect(screen.getByText('Test Description')).toBeInTheDocument();
    expect(screen.getByText('TODO')).toBeInTheDocument();
    expect(screen.getByText('medium')).toBeInTheDocument();
  });

  it('shows overdue styling for past due date', () => {
    const overdueTask: Task = {
      ...mockTask,
      dueDate: new Date('2023-01-01'), // Past date
    };

    renderWithQueryClient(<TaskCard task={overdueTask} userId="user-1" />);

    const cardElement = screen.getByText('Test Task').closest('div');
    expect(cardElement).toHaveClass('ring-2', 'ring-red-300');
  });

  it('displays due date when present', () => {
    const taskWithDueDate: Task = {
      ...mockTask,
      dueDate: new Date('2024-12-31'),
    };

    renderWithQueryClient(<TaskCard task={taskWithDueDate} userId="user-1" />);

    expect(screen.getByText(/Due:/)).toBeInTheDocument();
  });

  it('renders status change buttons', () => {
    renderWithQueryClient(<TaskCard task={mockTask} userId="user-1" />);

    expect(screen.getByText('TODO')).toBeInTheDocument();
    expect(screen.getByText('IN PROGRESS')).toBeInTheDocument();
    expect(screen.getByText('REVIEW')).toBeInTheDocument();
    expect(screen.getByText('DONE')).toBeInTheDocument();
  });

  it('applies correct priority styling', () => {
    const highPriorityTask: Task = {
      ...mockTask,
      priority: TaskPriority.HIGH,
    };

    renderWithQueryClient(<TaskCard task={highPriorityTask} userId="user-1" />);

    const cardElement = screen.getByText('Test Task').closest('div');
    expect(cardElement).toHaveClass('border-orange-200', 'bg-orange-50');
  });

  it('truncates long descriptions', () => {
    const longDescriptionTask: Task = {
      ...mockTask,
      description: 'a'.repeat(500),
    };

    renderWithQueryClient(<TaskCard task={longDescriptionTask} userId="user-1" />);

    const descriptionElement = screen.getByText(/a{10,}/);
    expect(descriptionElement).toHaveClass('line-clamp-3');
  });
});
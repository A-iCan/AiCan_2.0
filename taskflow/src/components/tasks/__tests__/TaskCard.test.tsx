import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import { TaskCard } from '../TaskCard';
import { Task, TaskStatus, TaskPriority } from '@/types/task';

describe('TaskCard', () => {
  const mockTask: Task = {
    id: '1',
    title: 'Test Task',
    description: 'Test Description',
    status: TaskStatus.TODO,
    priority: TaskPriority.MEDIUM,
    userId: 'user1',
    createdAt: new Date(),
    updatedAt: new Date(),
    tags: [
      { id: 'tag1', name: 'Frontend', color: '#3B82F6' },
      { id: 'tag2', name: 'React', color: '#10B981' },
    ],
  };

  const mockHandlers = {
    onStatusChange: jest.fn(),
    onEdit: jest.fn(),
    onDelete: jest.fn(),
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should render task information correctly', () => {
    render(<TaskCard task={mockTask} {...mockHandlers} />);

    expect(screen.getByText('Test Task')).toBeInTheDocument();
    expect(screen.getByText('Test Description')).toBeInTheDocument();
    expect(screen.getByText('TODO')).toBeInTheDocument();
    expect(screen.getByText('Frontend')).toBeInTheDocument();
    expect(screen.getByText('React')).toBeInTheDocument();
  });

  it('should display correct priority styling', () => {
    const urgentTask = { ...mockTask, priority: TaskPriority.URGENT };
    const { container } = render(
      <TaskCard task={urgentTask} {...mockHandlers} />
    );

    const card = container.firstChild;
    expect(card).toHaveClass('border-red-500', 'bg-red-50');
  });

  it('should display due date information', () => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const taskWithDueDate = { ...mockTask, dueDate: tomorrow };

    render(<TaskCard task={taskWithDueDate} {...mockHandlers} />);

    expect(screen.getByText('Due tomorrow')).toBeInTheDocument();
  });

  it('should display overdue information', () => {
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const overdueTask = { ...mockTask, dueDate: yesterday };

    render(<TaskCard task={overdueTask} {...mockHandlers} />);

    expect(screen.getByText('1 days overdue')).toBeInTheDocument();
  });

  it('should call onEdit when edit button is clicked', () => {
    render(<TaskCard task={mockTask} {...mockHandlers} />);

    const editButton = screen.getByLabelText('Edit task');
    fireEvent.click(editButton);

    expect(mockHandlers.onEdit).toHaveBeenCalledWith('1');
  });

  it('should call onDelete when delete button is clicked', () => {
    render(<TaskCard task={mockTask} {...mockHandlers} />);

    const deleteButton = screen.getByLabelText('Delete task');
    fireEvent.click(deleteButton);

    expect(mockHandlers.onDelete).toHaveBeenCalledWith('1');
  });

  it('should call onStatusChange when status is changed', () => {
    render(<TaskCard task={mockTask} {...mockHandlers} />);

    const statusSelect = screen.getByRole('combobox');
    fireEvent.change(statusSelect, {
      target: { value: TaskStatus.IN_PROGRESS },
    });

    expect(mockHandlers.onStatusChange).toHaveBeenCalledWith(
      '1',
      TaskStatus.IN_PROGRESS
    );
  });

  it('should display correct status badge styling', () => {
    const inProgressTask = { ...mockTask, status: TaskStatus.IN_PROGRESS };
    render(<TaskCard task={inProgressTask} {...mockHandlers} />);

    const statusBadge = screen.getByText('IN PROGRESS');
    expect(statusBadge).toHaveClass('bg-blue-100', 'text-blue-800');
  });

  it('should render without description', () => {
    const taskWithoutDescription = { ...mockTask, description: undefined };
    render(<TaskCard task={taskWithoutDescription} {...mockHandlers} />);

    expect(screen.queryByText('Test Description')).not.toBeInTheDocument();
  });

  it('should render without tags', () => {
    const taskWithoutTags = { ...mockTask, tags: undefined };
    render(<TaskCard task={taskWithoutTags} {...mockHandlers} />);

    expect(screen.queryByText('Frontend')).not.toBeInTheDocument();
    expect(screen.queryByText('React')).not.toBeInTheDocument();
  });
});
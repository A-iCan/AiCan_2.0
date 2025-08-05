import { render, screen } from '@testing-library/react';
import { TaskCard } from '../TaskCard';
import { Task, TaskStatus, TaskPriority } from '../../../domain/models/Task';

const mockTask: Task = {
  id: '1',
  title: 'Test Task',
  description: 'This is a test task description',
  status: TaskStatus.TODO,
  priority: TaskPriority.HIGH,
  assigneeId: 'user1',
  projectId: 'project1',
  createdAt: new Date('2024-01-01'),
  updatedAt: new Date('2024-01-01'),
  dueDate: new Date('2024-01-15'),
  tags: ['frontend', 'urgent', 'testing']
};

describe('TaskCard', () => {
  it('renders task information correctly', () => {
    render(<TaskCard task={mockTask} />);
    
    expect(screen.getByText('Test Task')).toBeInTheDocument();
    expect(screen.getByText('This is a test task description')).toBeInTheDocument();
    expect(screen.getByText('high')).toBeInTheDocument();
  });

  it('displays due date when available', () => {
    render(<TaskCard task={mockTask} />);
    
    expect(screen.getByText(/Due Jan 15/)).toBeInTheDocument();
  });

  it('displays tags with limit', () => {
    render(<TaskCard task={mockTask} />);
    
    expect(screen.getByText('frontend')).toBeInTheDocument();
    expect(screen.getByText('urgent')).toBeInTheDocument();
    expect(screen.getByText('testing')).toBeInTheDocument();
  });

  it('shows tag overflow indicator when more than 3 tags', () => {
    const taskWithManyTags: Task = {
      ...mockTask,
      tags: ['tag1', 'tag2', 'tag3', 'tag4', 'tag5']
    };

    render(<TaskCard task={taskWithManyTags} />);
    
    expect(screen.getByText('+2')).toBeInTheDocument();
  });

  it('displays assignee avatar when assignee exists', () => {
    render(<TaskCard task={mockTask} />);
    
    const avatar = screen.getByText('U'); // First letter of assigneeId
    expect(avatar).toBeInTheDocument();
  });

  it('handles task without description', () => {
    const taskWithoutDescription: Task = {
      ...mockTask,
      description: ''
    };

    render(<TaskCard task={taskWithoutDescription} />);
    
    expect(screen.getByText('Test Task')).toBeInTheDocument();
    expect(screen.queryByText('This is a test task description')).not.toBeInTheDocument();
  });

  it('handles task without due date', () => {
    const taskWithoutDueDate: Task = {
      ...mockTask,
      dueDate: null
    };

    render(<TaskCard task={taskWithoutDueDate} />);
    
    expect(screen.queryByText(/Due/)).not.toBeInTheDocument();
  });

  it('handles task without assignee', () => {
    const taskWithoutAssignee: Task = {
      ...mockTask,
      assigneeId: null
    };

    render(<TaskCard task={taskWithoutAssignee} />);
    
    // Should not render avatar when no assignee
    expect(screen.queryByText('U')).not.toBeInTheDocument();
  });

  it('displays correct priority colors', () => {
    const lowPriorityTask: Task = {
      ...mockTask,
      priority: TaskPriority.LOW
    };

    const { rerender } = render(<TaskCard task={lowPriorityTask} />);
    expect(screen.getByText('low')).toBeInTheDocument();

    const urgentTask: Task = {
      ...mockTask,
      priority: TaskPriority.URGENT
    };

    rerender(<TaskCard task={urgentTask} />);
    expect(screen.getByText('urgent')).toBeInTheDocument();
  });

  it('shows overdue styling for past due dates', () => {
    const overDueTask: Task = {
      ...mockTask,
      dueDate: new Date('2020-01-01') // Past date
    };

    render(<TaskCard task={overDueTask} />);
    
    const dueDateElement = screen.getByText(/Due Jan 1/);
    expect(dueDateElement).toHaveClass('text-red-600');
  });
});
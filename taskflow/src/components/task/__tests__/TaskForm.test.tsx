import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { TaskForm } from '../TaskForm';
import { ITaskFormProps } from '../interfaces/ITaskFormProps';

describe('TaskForm', () => {
  const defaultProps: ITaskFormProps = {
    userId: 'user123',
    onSubmit: jest.fn(),
    onCancel: jest.fn(),
    isSubmitting: false,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should render form fields correctly', () => {
    render(<TaskForm {...defaultProps} />);

    expect(screen.getByLabelText(/title/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/description/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/priority/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/due date/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /create task/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
  });

  it('should populate form with task data when editing', () => {
    const task = {
      id: 'task1',
      title: 'Test Task',
      description: 'Test Description',
      priority: 'HIGH',
      dueDate: new Date('2024-12-31'),
      projectId: 'project1',
      tagIds: ['tag1', 'tag2'],
    };

    render(<TaskForm {...defaultProps} task={task} />);

    expect(screen.getByDisplayValue('Test Task')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Test Description')).toBeInTheDocument();
    expect(screen.getByDisplayValue('HIGH')).toBeInTheDocument();
    expect(screen.getByDisplayValue('2024-12-31')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /update task/i })).toBeInTheDocument();
  });

  it('should show validation error for empty title', async () => {
    render(<TaskForm {...defaultProps} />);

    const submitButton = screen.getByRole('button', { name: /create task/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(screen.getByText(/title is required/i)).toBeInTheDocument();
    });

    expect(defaultProps.onSubmit).not.toHaveBeenCalled();
  });

  it('should call onSubmit with form data when valid', async () => {
    render(<TaskForm {...defaultProps} />);

    const titleInput = screen.getByLabelText(/title/i);
    const descriptionInput = screen.getByLabelText(/description/i);
    const prioritySelect = screen.getByLabelText(/priority/i);
    const dueDateInput = screen.getByLabelText(/due date/i);

    fireEvent.change(titleInput, { target: { value: 'New Task' } });
    fireEvent.change(descriptionInput, { target: { value: 'Task description' } });
    fireEvent.change(prioritySelect, { target: { value: 'HIGH' } });
    fireEvent.change(dueDateInput, { target: { value: '2024-12-31' } });

    const submitButton = screen.getByRole('button', { name: /create task/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(defaultProps.onSubmit).toHaveBeenCalledWith({
        title: 'New Task',
        description: 'Task description',
        priority: 'HIGH',
        dueDate: '2024-12-31',
        projectId: '',
        tagIds: [],
      });
    });
  });

  it('should trim whitespace from title and description', async () => {
    render(<TaskForm {...defaultProps} />);

    const titleInput = screen.getByLabelText(/title/i);
    const descriptionInput = screen.getByLabelText(/description/i);

    fireEvent.change(titleInput, { target: { value: '  Trimmed Title  ' } });
    fireEvent.change(descriptionInput, { target: { value: '  Trimmed Description  ' } });

    const submitButton = screen.getByRole('button', { name: /create task/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(defaultProps.onSubmit).toHaveBeenCalledWith({
        title: 'Trimmed Title',
        description: 'Trimmed Description',
        priority: 'MEDIUM',
        dueDate: '',
        projectId: '',
        tagIds: [],
      });
    });
  });

  it('should call onCancel when cancel button is clicked', () => {
    render(<TaskForm {...defaultProps} />);

    const cancelButton = screen.getByRole('button', { name: /cancel/i });
    fireEvent.click(cancelButton);

    expect(defaultProps.onCancel).toHaveBeenCalled();
  });

  it('should disable form when submitting', () => {
    render(<TaskForm {...defaultProps} isSubmitting={true} />);

    const titleInput = screen.getByLabelText(/title/i);
    const submitButton = screen.getByRole('button', { name: /saving/i });
    const cancelButton = screen.getByRole('button', { name: /cancel/i });

    expect(titleInput).toBeDisabled();
    expect(submitButton).toBeDisabled();
    expect(cancelButton).toBeDisabled();
  });

  it('should validate due date format', async () => {
    render(<TaskForm {...defaultProps} />);

    const titleInput = screen.getByLabelText(/title/i);
    const dueDateInput = screen.getByLabelText(/due date/i);

    fireEvent.change(titleInput, { target: { value: 'Valid Title' } });
    fireEvent.change(dueDateInput, { target: { value: 'invalid-date' } });

    const submitButton = screen.getByRole('button', { name: /create task/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(screen.getByText(/invalid date format/i)).toBeInTheDocument();
    });

    expect(defaultProps.onSubmit).not.toHaveBeenCalled();
  });

  it('should clear errors when user starts typing', async () => {
    render(<TaskForm {...defaultProps} />);

    // Trigger validation error
    const submitButton = screen.getByRole('button', { name: /create task/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(screen.getByText(/title is required/i)).toBeInTheDocument();
    });

    // Start typing to clear error
    const titleInput = screen.getByLabelText(/title/i);
    fireEvent.change(titleInput, { target: { value: 'New Title' } });

    await waitFor(() => {
      expect(screen.queryByText(/title is required/i)).not.toBeInTheDocument();
    });
  });
});
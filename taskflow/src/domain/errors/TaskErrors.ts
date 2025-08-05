import { DomainError } from './DomainError';

export class TaskNotFoundError extends DomainError {
  constructor(taskId: string) {
    super(`Task with id ${taskId} not found`);
  }
}

export class InvalidTaskStateTransitionError extends DomainError {
  constructor(currentState: string, targetState: string) {
    super(`Cannot transition task from ${currentState} to ${targetState}`);
  }
}

export class TaskValidationError extends DomainError {
  constructor(message: string) {
    super(message);
  }
}

export class UnauthorizedTaskAccessError extends DomainError {
  constructor(taskId: string, userId: string) {
    super(`User ${userId} is not authorized to access task ${taskId}`);
  }
}
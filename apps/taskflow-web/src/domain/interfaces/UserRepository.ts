import { User, CreateUserRequest, UpdateUserRequest, UserRole } from '../models/User';

export interface UserRepository {
  findById(id: string): Promise<User | null>;
  findByEmail(email: string): Promise<User | null>;
  findAll(): Promise<User[]>;
  findByRole(role: UserRole): Promise<User[]>;
  findActiveUsers(): Promise<User[]>;
  create(request: CreateUserRequest): Promise<User>;
  update(request: UpdateUserRequest): Promise<User>;
  delete(id: string): Promise<void>;
  deactivate(id: string): Promise<void>;
  activate(id: string): Promise<void>;
}
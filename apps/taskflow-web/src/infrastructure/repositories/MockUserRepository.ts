import { User, CreateUserRequest, UpdateUserRequest, UserRole } from '../../domain/models/User';
import { UserRepository } from '../../domain/interfaces/UserRepository';

export class MockUserRepository implements UserRepository {
  private users: User[] = [
    {
      id: 'user1',
      email: 'john.doe@taskflow.com',
      name: 'John Doe',
      avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=john',
      role: UserRole.PROJECT_MANAGER,
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-01'),
      isActive: true
    },
    {
      id: 'user2',
      email: 'jane.smith@taskflow.com',
      name: 'Jane Smith',
      avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=jane',
      role: UserRole.DEVELOPER,
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-01'),
      isActive: true
    },
    {
      id: 'user3',
      email: 'bob.wilson@taskflow.com',
      name: 'Bob Wilson',
      avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=bob',
      role: UserRole.DEVELOPER,
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-01'),
      isActive: true
    }
  ];

  async findById(id: string): Promise<User | null> {
    return this.users.find(user => user.id === id) || null;
  }

  async findByEmail(email: string): Promise<User | null> {
    return this.users.find(user => user.email === email) || null;
  }

  async findAll(): Promise<User[]> {
    return [...this.users];
  }

  async findByRole(role: UserRole): Promise<User[]> {
    return this.users.filter(user => user.role === role);
  }

  async findActiveUsers(): Promise<User[]> {
    return this.users.filter(user => user.isActive);
  }

  async create(request: CreateUserRequest): Promise<User> {
    const existingUser = await this.findByEmail(request.email);
    if (existingUser) {
      throw new Error(`User with email ${request.email} already exists`);
    }

    const newUser: User = {
      id: Math.random().toString(36).substr(2, 9),
      email: request.email,
      name: request.name,
      avatar: request.avatar || null,
      role: request.role,
      createdAt: new Date(),
      updatedAt: new Date(),
      isActive: true
    };

    this.users.push(newUser);
    return newUser;
  }

  async update(request: UpdateUserRequest): Promise<User> {
    const userIndex = this.users.findIndex(user => user.id === request.id);
    if (userIndex === -1) {
      throw new Error(`User with id ${request.id} not found`);
    }

    const existingUser = this.users[userIndex]!;
    const updatedUser: User = {
      ...existingUser,
      name: request.name ?? existingUser.name,
      avatar: request.avatar ?? existingUser.avatar,
      role: request.role ?? existingUser.role,
      isActive: request.isActive ?? existingUser.isActive,
      updatedAt: new Date()
    };

    this.users[userIndex] = updatedUser;
    return updatedUser;
  }

  async delete(id: string): Promise<void> {
    const userIndex = this.users.findIndex(user => user.id === id);
    if (userIndex === -1) {
      throw new Error(`User with id ${id} not found`);
    }
    this.users.splice(userIndex, 1);
  }

  async deactivate(id: string): Promise<void> {
    await this.update({ id, isActive: false });
  }

  async activate(id: string): Promise<void> {
    await this.update({ id, isActive: true });
  }
}
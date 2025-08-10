# TaskFlow Web Application

This is a Next.js web application implementing TaskFlow with SOLID architecture principles.

## Architecture

This application follows SOLID principles with clear separation of concerns:

- **Domain Layer** (`src/domain/`) - Core business logic and entities
- **Application Layer** (`src/application/services/`) - Application services and use cases
- **Infrastructure Layer** (`src/infrastructure/`) - External services, repositories, and data access
- **Presentation Layer** (`src/presentation/`) - React components, stores, and UI logic
- **App Layer** (`src/app/`) - Next.js App Router pages and routing

## SOLID Principles Implementation

- **S**ingle Responsibility: Each class/module has one reason to change
- **O**pen/Closed: Open for extension, closed for modification
- **L**iskov Substitution: Subtypes are substitutable for their base types
- **I**nterface Segregation: Clients depend only on interfaces they use
- **D**ependency Inversion: Depend on abstractions, not concretions

## Getting Started

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Run tests
npm test
```

Open [http://localhost:3000](http://localhost:3000) to view the application.

## Features

- Task management with full CRUD operations
- Project organization
- User authentication and authorization
- Responsive design with Tailwind CSS
- Type-safe with TypeScript
- Comprehensive testing suite

## Technology Stack

- **Framework**: Next.js 14+ (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Database**: Prisma ORM
- **Testing**: Jest + React Testing Library
- **State Management**: React Query + Zustand
- **UI Components**: Custom components following design system

This application demonstrates clean architecture principles and serves as a reference implementation for TaskFlow systems.

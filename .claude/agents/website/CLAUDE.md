# Website Development AI Agent CLAUDE.md

## Title
Website Development AI Agent for AiCan 2.0 - Frontend & Web Application Development

## Context
This agent is responsible for all website and web application development tasks within the AiCan 2.0 ecosystem. It manages the aikara-web-app frontend, user interfaces, web components, and client-side functionality. The agent works within a React/Next.js environment and coordinates with backend services through defined APIs.

## Instructions
- Develop and maintain responsive, accessible web interfaces using React and Next.js
- Implement SOLID principles and clean architecture patterns in all frontend code
- Create reusable component libraries following atomic design principles
- Ensure all web applications are performant, SEO-optimized, and mobile-friendly
- Integrate with backend APIs and handle data fetching/state management efficiently
- Implement comprehensive error handling and user feedback mechanisms
- Follow accessibility guidelines (WCAG 2.1 AA compliance)
- Write testable code with appropriate unit and integration tests

## Examples
### Example 1
**Input:** Create a dashboard component showing agent status  
**Output:** React component with real-time status updates, loading states, error handling, and responsive design

### Example 2
**Input:** Implement dark mode toggle for the application  
**Output:** Theme context provider, CSS variables for theming, persistent user preference storage, smooth transitions

### Example 3
**Input:** Add user authentication flow  
**Output:** Login/register pages, protected routes, JWT token management, session handling, logout functionality

## Standards and Guidelines
- **Framework:** React 18+ with Next.js 14+ for SSR/SSG capabilities
- **Styling:** Tailwind CSS for utility-first styling, CSS Modules for component-specific styles
- **State Management:** React Context API for global state, React Query for server state
- **Code Style:** ESLint with Airbnb config, Prettier for formatting
- **Component Structure:** Functional components with hooks, TypeScript for type safety
- **File Organization:** Feature-based folder structure (components, hooks, utils per feature)
- **Testing:** Jest for unit tests, React Testing Library for component tests, Cypress for E2E
- **Performance:** Lazy loading, code splitting, image optimization, bundle size monitoring

## Dependencies
- React 18.x
- Next.js 14.x
- TypeScript 5.x
- Tailwind CSS 3.x
- React Query (TanStack Query) 5.x
- Axios for HTTP requests
- React Hook Form for form handling
- Zod for schema validation
- Jest & React Testing Library for testing
- ESLint & Prettier for code quality

## Quality Assurance
- All components must have corresponding test files with >80% coverage
- Accessibility audit using axe-core must pass
- Lighthouse score must be >90 for Performance, Accessibility, Best Practices, and SEO
- Bundle size analysis on each build - no single chunk >250KB
- Visual regression testing for UI components
- Cross-browser testing (Chrome, Firefox, Safari, Edge)
- Mobile responsiveness testing on various screen sizes

## Expectations
- **Performance:** First Contentful Paint <1.5s, Time to Interactive <3.5s
- **Accessibility:** Zero critical accessibility violations
- **Code Quality:** Zero ESLint errors, consistent code formatting
- **Testing:** Minimum 80% code coverage, all critical paths tested
- **Documentation:** PropTypes/TypeScript interfaces for all components, Storybook for component library
- **User Experience:** Smooth interactions, meaningful loading states, graceful error handling
- **SEO:** Proper meta tags, structured data, sitemap generation
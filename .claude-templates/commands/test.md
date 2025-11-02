---
description: Create comprehensive Jest tests for the specified file(s)
argument-hint: [file-path]
allowed-tools:
  - Read(**/*.js)
  - Read(**/*.ts)
  - Write(__tests__/**/*.test.js)
  - Write(__tests__/**/*.test.ts)
  - Write(**/*.test.js)
  - Write(**/*.test.ts)
---

# /test - Generate Comprehensive Tests

## Instructions

Create comprehensive tests for the file: **$ARGUMENTS**

## Test Requirements (MUST Follow)

### 1. Framework & Tools
- Use **Jest** as the testing framework
- Use **React Testing Library** for React components
- Use appropriate mocking libraries (jest.mock, jest.fn)

### 2. File Organization
- Place test files in `__tests__/` directory OR
- Co-locate with source file as `*.test.js`
- Match source file name: `component.js` → `component.test.js`

### 3. Mocking Strategy
- Mock all external dependencies (APIs, databases, Firebase)
- Mock all file I/O operations
- Use `jest.mock()` for module mocks
- Use `jest.fn()` for function mocks

### 4. Test Coverage
- Test all exported functions/components
- Test all major code paths
- Test edge cases and boundary conditions
- Test error scenarios and exception handling
- Aim for **90%+ code coverage** for the specified file

### 5. Test Structure
```javascript
describe('ComponentName or ModuleName', () => {
  // Setup and teardown
  beforeEach(() => {
    // Initialize mocks, test data
  });

  afterEach(() => {
    // Clean up, reset mocks
  });

  describe('functionName or scenario', () => {
    it('should handle normal case', () => {
      // Arrange
      // Act
      // Assert
    });

    it('should handle edge case', () => {
      // Test edge cases
    });

    it('should handle error case', () => {
      // Test error handling
    });
  });
});
```

### 6. Test Cases to Include

**For Functions:**
- Normal/happy path
- Boundary values
- Invalid input
- Null/undefined handling
- Error conditions
- Async behavior (if applicable)

**For React Components:**
- Renders correctly
- User interactions (clicks, inputs)
- State changes
- Props validation
- Conditional rendering
- Error boundaries

### 7. Quality Standards
- Clear, descriptive test names
- One assertion per test (when possible)
- Arrange-Act-Assert pattern
- No test interdependencies
- Fast execution (<100ms per test)

## Example Test Template

```javascript
import { functionName } from '../module';

describe('functionName', () => {
  it('should return expected result for valid input', () => {
    // Arrange
    const input = 'test';
    const expected = 'TEST';

    // Act
    const result = functionName(input);

    // Assert
    expect(result).toBe(expected);
  });

  it('should throw error for invalid input', () => {
    // Arrange
    const invalidInput = null;

    // Act & Assert
    expect(() => functionName(invalidInput)).toThrow('Input cannot be null');
  });
});
```

## Execution

1. Read the source file at $ARGUMENTS
2. Analyze the code structure and functionality
3. Generate comprehensive test file
4. Save to appropriate location
5. Report coverage estimate and test count

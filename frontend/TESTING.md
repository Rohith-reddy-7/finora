# Frontend Testing Guide

Testing setup and examples for Finora React frontend.

## Installation

The following testing dependencies are already in `package.json`:

```json
{
  "devDependencies": {
    "@testing-library/react": "^14.0.0",
    "@testing-library/jest-dom": "^6.1.5",
    "@testing-library/user-event": "^14.5.1",
    "@vitest/ui": "^1.0.0",
    "vitest": "^1.0.0"
  }
}
```

## Running Tests

```bash
# Run all tests
npm test

# Run tests in watch mode
npm test -- --watch

# Run with coverage
npm test -- --coverage

# Run specific test file
npm test -- LoginPage.test.tsx
```

## Test Structure

### Example: Component Test

Create `src/components/Button.test.tsx`:

```typescript
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Button from './Button';

describe('Button', () => {
  it('renders button with text', () => {
    render(<Button>Click me</Button>);
    const button = screen.getByRole('button', { name: /click me/i });
    expect(button).toBeInTheDocument();
  });

  it('calls onClick when clicked', async () => {
    const user = userEvent.setup();
    const handleClick = vi.fn();
    
    render(<Button onClick={handleClick}>Click</Button>);
    const button = screen.getByRole('button');
    
    await user.click(button);
    expect(handleClick).toHaveBeenCalledOnce();
  });

  it('can be disabled', () => {
    render(<Button disabled>Disabled</Button>);
    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });
});
```

### Example: Page Test

Create `src/pages/LoginPage.test.tsx`:

```typescript
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter } from 'react-router-dom';
import LoginPage from './LoginPage';
import * as api from '../api';

vi.mock('../api');

describe('LoginPage', () => {
  const renderLogin = () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );
  };

  it('renders login form', () => {
    renderLogin();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('submits form with email and password', async () => {
    const user = userEvent.setup();
    const mockLogin = vi.fn().mockResolvedValue({ token: 'abc123' });
    vi.mocked(api.authAPI.login).mockImplementation(mockLogin);

    renderLogin();
    
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'password123');
    await user.click(screen.getByRole('button', { name: /login/i }));

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('test@example.com', 'password123');
    });
  });

  it('shows error message on login failure', async () => {
    const user = userEvent.setup();
    vi.mocked(api.authAPI.login).mockRejectedValue(new Error('Invalid credentials'));

    renderLogin();
    
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'wrong');
    await user.click(screen.getByRole('button', { name: /login/i }));

    await waitFor(() => {
      expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument();
    });
  });
});
```

### Example: Store Test

Create `src/store.test.ts`:

```typescript
import { useAuthStore, useExpenseStore } from './store';
import { renderHook, act } from '@testing-library/react';

describe('useAuthStore', () => {
  beforeEach(() => {
    const store = useAuthStore.getState();
    store.logout();
  });

  it('initializes with logged out state', () => {
    const store = useAuthStore.getState();
    expect(store.isLoggedIn).toBe(false);
    expect(store.token).toBeNull();
  });

  it('logs in user', () => {
    const { result } = renderHook(() => useAuthStore());
    
    act(() => {
      result.current.login(
        { email: 'test@example.com', id: '1' },
        'token123'
      );
    });

    expect(result.current.isLoggedIn).toBe(true);
    expect(result.current.token).toBe('token123');
    expect(result.current.user?.email).toBe('test@example.com');
  });

  it('logs out user', () => {
    const { result } = renderHook(() => useAuthStore());
    
    act(() => {
      result.current.login(
        { email: 'test@example.com', id: '1' },
        'token123'
      );
    });

    act(() => {
      result.current.logout();
    });

    expect(result.current.isLoggedIn).toBe(false);
    expect(result.current.token).toBeNull();
  });
});

describe('useExpenseStore', () => {
  it('manages expenses', () => {
    const { result } = renderHook(() => useExpenseStore());
    
    const expense = {
      id: '1',
      amount: 100,
      category: 'Food',
      description: 'Lunch',
      date: '2024-01-01',
    };

    act(() => {
      result.current.addExpense(expense);
    });

    expect(result.current.expenses).toHaveLength(1);
    expect(result.current.expenses[0]).toEqual(expense);

    act(() => {
      result.current.removeExpense('1');
    });

    expect(result.current.expenses).toHaveLength(0);
  });
});
```

### Example: API Test

Create `src/api.test.ts`:

```typescript
import { describe, it, expect, beforeEach, vi } from 'vitest';
import axios from 'axios';
import * as api from './api';

vi.mock('axios');
const mockedAxios = vi.mocked(axios);

describe('API module', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('authAPI', () => {
    it('registers user', async () => {
      mockedAxios.post.mockResolvedValue({
        data: { token: 'abc123' },
      });

      const result = await api.authAPI.register('test@example.com', 'password123');
      
      expect(mockedAxios.post).toHaveBeenCalledWith('/auth/register', {
        email: 'test@example.com',
        password: 'password123',
      });
    });

    it('logs in user', async () => {
      mockedAxios.post.mockResolvedValue({
        data: { token: 'abc123', user: { email: 'test@example.com' } },
      });

      const result = await api.authAPI.login('test@example.com', 'password123');
      
      expect(mockedAxios.post).toHaveBeenCalledWith('/auth/login', {
        email: 'test@example.com',
        password: 'password123',
      });
    });
  });

  describe('expensesAPI', () => {
    it('creates expense', async () => {
      const expense = {
        amount: 50,
        category: 'Food',
        date: new Date(),
        description: 'Groceries',
      };

      mockedAxios.post.mockResolvedValue({ data: { id: '1', ...expense } });

      await api.expensesAPI.create(expense);
      
      expect(mockedAxios.post).toHaveBeenCalledWith('/expenses/', expense);
    });

    it('gets expenses', async () => {
      const expenses = [
        { id: '1', amount: 50, category: 'Food' },
        { id: '2', amount: 100, category: 'Transport' },
      ];

      mockedAxios.get.mockResolvedValue({ data: expenses });

      const result = await api.expensesAPI.get();
      
      expect(mockedAxios.get).toHaveBeenCalledWith('/expenses/');
      expect(result.data).toEqual(expenses);
    });

    it('deletes expense', async () => {
      mockedAxios.delete.mockResolvedValue({ data: { success: true } });

      await api.expensesAPI.delete('1');
      
      expect(mockedAxios.delete).toHaveBeenCalledWith('/expenses/1');
    });
  });
});
```

## Testing Best Practices

### 1. Test Behavior, Not Implementation
```typescript
// Good - test what user sees
it('shows error message when login fails', async () => {
  // User tries to login
  // User sees error message
});

// Avoid - testing implementation details
it('calls setState with error', () => {
  // Testing internal state
});
```

### 2. Use Meaningful Test Names
```typescript
// Good
it('displays loading spinner while fetching expenses', () => {});

// Avoid
it('loads data', () => {});
```

### 3. Arrange-Act-Assert Pattern
```typescript
it('deletes expense when delete button clicked', async () => {
  // Arrange
  const user = userEvent.setup();
  const handleDelete = vi.fn();
  render(<ExpenseItem id="1" onDelete={handleDelete} />);

  // Act
  await user.click(screen.getByRole('button', { name: /delete/i }));

  // Assert
  expect(handleDelete).toHaveBeenCalledWith('1');
});
```

### 4. Mock External Dependencies
```typescript
// Mock API calls
vi.mock('../api');

// Mock browser modules
vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
}));
```

### 5. Test User Interactions
```typescript
const user = userEvent.setup();
await user.type(input, 'text');
await user.click(button);
```

### 6. Use Semantic Queries
```typescript
// Good - semantically meaningful
screen.getByRole('button', { name: /submit/i })
screen.getByLabelText(/password/i)

// Avoid - implementation detail
screen.getByTestId('password-input')
```

## Coverage Goals

Target these coverage percentages:

- **Statements**: 80%+
- **Branches**: 75%+
- **Functions**: 80%+
- **Lines**: 80%+

View coverage:
```bash
npm test -- --coverage
```

## Debugging Tests

### Print Debugging
```typescript
import { screen } from '@testing-library/react';

it('renders correctly', () => {
  render(<MyComponent />);
  screen.debug(); // Prints entire DOM
  screen.logTestingPlaygroundURL(); // Shows in Testing Playground
});
```

### VS Code Debugging
Add to `.vscode/launch.json`:
```json
{
  "type": "node",
  "request": "launch",
  "name": "Vitest",
  "runtimeExecutable": "npm",
  "runtimeArgs": ["run", "test:debug"],
  "console": "integratedTerminal",
  "internalConsoleOptions": "neverOpen"
}
```

### Testing Playground
```typescript
screen.logTestingPlaygroundURL();
```
Click the URL to see interactive test queries.

## Common Issues

### Issue: State Not Updating
```typescript
// Use act() to wrap state updates
act(() => {
  result.current.setState(newValue);
});
```

### Issue: Async Timeouts
```typescript
// Use waitFor for async operations
await waitFor(() => {
  expect(screen.getByText('Loaded')).toBeInTheDocument();
});
```

### Issue: Router Errors
```typescript
// Wrap components that need routing
render(
  <BrowserRouter>
    <MyComponent />
  </BrowserRouter>
);
```

### Issue: localStorage Not Persisting
```typescript
// Mock localStorage
const store = {};
const mockLocalStorage = {
  getItem: (key) => store[key] || null,
  setItem: (key, value) => { store[key] = value; },
};
global.localStorage = mockLocalStorage as any;
```

## Resources

- [Testing Library Docs](https://testing-library.com)
- [Vitest Documentation](https://vitest.dev)
- [React Testing Patterns](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library)
- [Testing Best Practices](https://testingjavascript.com)

## Running Tests Before Deployment

```bash
npm run type-check    # Type validation
npm test -- --run     # Run all tests once
npm run build         # Production build
```

All tests should pass before deploying!

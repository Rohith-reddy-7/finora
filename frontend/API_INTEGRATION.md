# API Integration Guide

Complete guide to the Finora API client and integration patterns.

## Overview

The frontend uses Axios to communicate with the FastAPI backend located at `http://localhost:8000`.

### API Module Structure

The `src/api.ts` file exports 5 API modules:
- `authAPI` - User authentication
- `expensesAPI` - Expense management
- `dashboardAPI` - Dashboard data
- `intelligenceAPI` - AI features
- `profileAPI` - User settings

## Authentication

### How Authentication Works

1. User logs in with email/password
2. Backend returns JWT token
3. Token stored in localStorage
4. Axios intercepts all requests and injects token in header
5. 401 responses automatically redirect to /login

### Login Flow

```typescript
import { authAPI } from '../api';
import { useAuthStore } from '../store';

async function handleLogin(email: string, password: string) {
  try {
    const response = await authAPI.login(email, password);
    const { token, user } = response.data;
    
    // Store in Zustand
    useAuthStore.getState().login(user, token);
    
    // Token automatically injected by interceptor
    navigate('/');
  } catch (error) {
    setError('Invalid credentials');
  }
}
```

### Token Injection

The API client automatically injects JWT token:

```typescript
// In api.ts
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});
```

All requests automatically include token in header:
```
Authorization: Bearer <token>
```

## API Modules

### authAPI

```typescript
// Register new user
authAPI.register(email: string, password: string)
// Response: { token: string, user: User }

// Login user
authAPI.login(email: string, password: string)
// Response: { token: string, user: User }
```

**Example:**
```typescript
const response = await authAPI.register('user@example.com', 'password123');
const { token, user } = response.data;
```

### expensesAPI

```typescript
// Create new expense
expensesAPI.create(expense: CreateExpense)
// Response: { id, ...expense }

// Get all expenses
expensesAPI.get()
// Response: Expense[]

// Delete expense
expensesAPI.delete(id: string)
// Response: { success: boolean }
```

**Example:**
```typescript
const expense = {
  amount: 50.00,
  category: 'Food',
  date: '2024-01-15',
  description: 'Groceries'
};

const created = await expensesAPI.create(expense);
console.log(created.data.id); // New expense ID

const all = await expensesAPI.get();
console.log(all.data); // Array of expenses

await expensesAPI.delete(created.data.id);
```

### dashboardAPI

```typescript
// Get dashboard overview
dashboardAPI.get()
// Response: {
//   total_spent: number,
//   monthly_income: number,
//   budget_remaining: number,
//   categories: { [key: string]: number },
//   trend: number
// }
```

**Example:**
```typescript
const dashboard = await dashboardAPI.get();
console.log(dashboard.data.total_spent);
console.log(dashboard.data.categories);
```

### intelligenceAPI

```typescript
// Get spending anomalies
intelligenceAPI.getAnomalies()
// Response: Anomaly[]

// Get risk analysis
intelligenceAPI.getRiskAnalysis()
// Response: {
//   risk_score: number,
//   factors: RiskFactor[]
// }

// Get AI insights
intelligenceAPI.getInsights()
// Response: {
//   summary: string,
//   patterns: Pattern[]
// }

// Record user correction
intelligenceAPI.recordCorrection(data: Correction)
// Response: { success: boolean }
```

**Example:**
```typescript
const anomalies = await intelligenceAPI.getAnomalies();
anomalies.data.forEach(anomaly => {
  console.log(anomaly.type); // 'spike', 'outlier', etc
  console.log(anomaly.severity); // 'high', 'medium', 'low'
});

const risk = await intelligenceAPI.getRiskAnalysis();
console.log(risk.data.risk_score); // 0-100

const insights = await intelligenceAPI.getInsights();
console.log(insights.data.summary);
console.log(insights.data.patterns);

// Record feedback
await intelligenceAPI.recordCorrection({
  expense_id: '123',
  correct_category: 'Food'
});
```

### profileAPI

```typescript
// Get user profile
profileAPI.getProfile()
// Response: {
//   email: string,
//   monthly_income: number,
//   monthly_budget: number,
//   currency: string
// }

// Set monthly income
profileAPI.setIncome(income: number)
// Response: { success: boolean }

// Set monthly budget
profileAPI.setBudget(budget: number)
// Response: { success: boolean }
```

**Example:**
```typescript
const profile = await profileAPI.getProfile();
console.log(profile.data.email);

await profileAPI.setIncome(5000);
await profileAPI.setBudget(4000);
```

## Error Handling

### HTTP Error Handling

```typescript
try {
  const response = await expensesAPI.create(expense);
} catch (error) {
  if (axios.isAxiosError(error)) {
    // Check status code
    if (error.response?.status === 401) {
      // Unauthorized - will redirect to login
    } else if (error.response?.status === 400) {
      // Bad request - validation error
      console.log(error.response.data.detail);
    } else {
      // Other error
      console.log(error.message);
    }
  }
}
```

### Automatic 401 Handling

When backend returns 401:
```typescript
// Automatically triggered by interceptor
if (error.response?.status === 401) {
  localStorage.removeItem('auth_token');
  window.location.href = '/login';
}
```

## Adding New API Endpoints

### Step 1: Add to api.ts

```typescript
const newAPI = {
  getReport: (filter?: string) => 
    api.get('/new/report', { params: { filter } }),
  
  submitFeedback: (feedback: Feedback) =>
    api.post('/new/feedback', feedback),
  
  updateSetting: (key: string, value: any) =>
    api.put('/new/settings', { key, value }),
};
```

### Step 2: Use in Component

```typescript
import { newAPI } from '../api';

function MyComponent() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const response = await newAPI.getReport('monthly');
        setData(response.data);
      } catch (err) {
        setError('Failed to load report');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) return <div>Loading...</div>;
  if (error) return <div className="text-red-500">{error}</div>;
  
  return <div>{/* Display data */}</div>;
}
```

## Data Types

### Common Types

```typescript
interface User {
  id: string;
  email: string;
}

interface Expense {
  id: string;
  user_id: string;
  amount: number;
  category: string;
  date: string;
  description: string;
  ai_suggested_category?: string;
  ai_confidence?: number;
}

interface Anomaly {
  id: string;
  type: 'spike' | 'outlier' | 'duplicate' | 'breach' | 'frequency';
  severity: 'high' | 'medium' | 'low';
  description: string;
  amount?: number;
  created_at: string;
}

interface RiskFactor {
  name: string;
  value: number;
  contribution: number;
  level: 'low' | 'medium' | 'high';
  description: string;
}

interface Pattern {
  description: string;
  frequency: number;
  confidence: number;
}
```

## Request/Response Examples

### Creating an Expense

**Request:**
```
POST /expenses/
Authorization: Bearer <token>

{
  "amount": 50.00,
  "category": "Food",
  "date": "2024-01-15",
  "description": "Groceries"
}
```

**Response:**
```json
{
  "id": "expense_123",
  "amount": 50.00,
  "category": "Food",
  "date": "2024-01-15",
  "description": "Groceries",
  "ai_suggested_category": "Groceries",
  "ai_confidence": 0.95
}
```

### Getting Dashboard

**Request:**
```
GET /dashboard/
Authorization: Bearer <token>
```

**Response:**
```json
{
  "total_spent": 1500.00,
  "monthly_income": 5000,
  "budget_remaining": 1000,
  "categories": {
    "Food": 300,
    "Transport": 200,
    "Utilities": 500
  },
  "trend": 5.2
}
```

### Getting Anomalies

**Request:**
```
GET /intelligence/anomalies
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": "anom_1",
    "type": "spike",
    "severity": "high",
    "description": "Unusual spending spike in Food",
    "amount": 250,
    "created_at": "2024-01-15T10:30:00"
  }
]
```

## Rate Limiting

The API does not have rate limiting in development. In production:
- 100 requests/minute per user
- 429 response when limit exceeded

Handle 429 errors:
```typescript
if (error.response?.status === 429) {
  setError('Too many requests. Please wait a moment.');
  // Retry after delay
  setTimeout(retry, 5000);
}
```

## Offline Handling

```typescript
import { useState, useEffect } from 'react';

function useOnline() {
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  return isOnline;
}

function MyComponent() {
  const isOnline = useOnline();

  if (!isOnline) {
    return <div>You are offline. Please check your connection.</div>;
  }

  return <div>{/* normal content */}</div>;
}
```

## Caching

Implement simple caching with Zustand:

```typescript
interface CacheEntry<T> {
  data: T;
  timestamp: number;
  ttl: number; // milliseconds
}

export const useCacheStore = create<{
  cache: Map<string, CacheEntry<any>>;
  get: (key: string) => any | null;
  set: (key: string, data: any, ttl?: number) => void;
}>((set, get) => ({
  cache: new Map(),
  
  get: (key) => {
    const entry = get().cache.get(key);
    if (!entry) return null;
    
    if (Date.now() - entry.timestamp > entry.ttl) {
      get().cache.delete(key);
      return null;
    }
    
    return entry.data;
  },
  
  set: (key, data, ttl = 5 * 60 * 1000) => {
    const cache = new Map(get().cache);
    cache.set(key, { data, timestamp: Date.now(), ttl });
    set({ cache });
  },
}));
```

Usage:
```typescript
const cachedData = useCacheStore(state => state.get('expenses'));
if (cachedData) {
  setExpenses(cachedData);
} else {
  const response = await expensesAPI.get();
  useCacheStore.setState(state => state.set('expenses', response.data));
}
```

## Testing API Calls

Mock the API in tests:

```typescript
import { vi } from 'vitest';
import * as api from '../api';

vi.mock('../api');

describe('Component with API', () => {
  it('fetches data on mount', async () => {
    const mockData = [
      { id: '1', amount: 100 },
      { id: '2', amount: 200 },
    ];
    
    vi.mocked(api.expensesAPI.get).mockResolvedValue({
      data: mockData,
    });

    render(<ExpensesPage />);

    await waitFor(() => {
      expect(screen.getByText('100')).toBeInTheDocument();
    });
  });
});
```

## Pagination

For endpoints that return lists:

```typescript
const [page, setPage] = useState(1);
const [pageSize, setPageSize] = useState(10);

const response = await expensesAPI.get({
  params: {
    page,
    page_size: pageSize,
  },
});

// Response includes pagination info
const { data, total, pages } = response.data;
```

## Best Practices

1. **Always use try-catch** for API calls
2. **Show loading states** while fetching
3. **Handle errors gracefully** with user messages
4. **Cache when appropriate** to reduce requests
5. **Validate data** before sending
6. **Use TypeScript** for type safety
7. **Mock API in tests** rather than hitting real server
8. **Log important operations** for debugging
9. **Retry failed requests** with exponential backoff
10. **Keep token fresh** and refresh when needed

## Troubleshooting

### 401 Unauthorized
- Token expired or invalid
- Check localStorage for auth_token
- Login again to refresh token
- Check API server is running

### 404 Not Found
- Endpoint doesn't exist
- Check URL in api.ts
- Verify backend route is implemented
- Check backend API documentation

### CORS Errors
- API server not running
- Check http://localhost:8000 is accessible
- Verify proxy in vite.config.ts points to backend
- Clear browser cache

### Network Errors
- Internet connection lost
- API server unavailable
- Browser console shows full error
- Check backend logs for server errors

## Resources

- [Axios Documentation](https://axios-http.com)
- [API Documentation](../API_DOCUMENTATION.md)
- [Development Guide](./DEVELOPMENT.md)
- [Backend Routes](../app/routes)

## Next Steps

1. Review existing API calls in pages
2. Understand authentication flow
3. Add new endpoints following patterns
4. Test API integration thoroughly
5. Monitor network requests in DevTools

Happy coding! 🚀

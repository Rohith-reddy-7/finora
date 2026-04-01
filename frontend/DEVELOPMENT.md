# Frontend Development Guide

Complete guide for developing the Finora React frontend.

## Quick Start

### 1. Prerequisites
- Node.js 16+ (check with `node --version`)
- npm 8+ (check with `npm --version`)
- FastAPI backend running on http://localhost:8000

### 2. Installation
```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at http://localhost:3000

### 3. Initial Setup
1. Visit http://localhost:3000
2. Click "Sign up" on login page
3. Create account with email and password
4. Login with credentials
5. Dashboard will load with welcome state

## Project Structure

```
frontend/
├── src/
│   ├── pages/              # Page-level components
│   │   ├── LoginPage.tsx   # Authentication page
│   │   ├── RegisterPage.tsx # Sign up page
│   │   ├── DashboardPage.tsx # Main overview
│   │   ├── ExpensesPage.tsx  # Expense management
│   │   ├── InsightsPage.tsx  # AI insights
│   │   └── ProfilePage.tsx   # Settings
│   ├── components/         # Reusable components
│   │   ├── Navbar.tsx      # Navigation header
│   │   └── ProtectedRoute.tsx # Auth wrapper
│   ├── api.ts              # API service layer
│   ├── store.ts            # Zustand state management
│   ├── App.tsx             # Router setup
│   ├── main.tsx            # React mount point
│   └── index.css           # Tailwind CSS
├── index.html              # HTML entry point
├── package.json            # Dependencies
├── tsconfig.json           # TypeScript config
├── tailwind.config.js      # Tailwind theme
├── vite.config.ts          # Vite configuration
└── postcss.config.js       # CSS processing
```

## Development Workflow

### Starting Development Server
```bash
npm run dev
```
- Starts Vite dev server on http://localhost:3000
- Enables hot module replacement (HMR)
- Auto-proxy API calls to http://localhost:8000
- Shows errors in browser

### Building for Production
```bash
npm run build
```
- Optimizes and bundles code
- Output in `dist/` folder
- Ready for deployment

### Type Checking
```bash
npm run type-check
```
- Validates TypeScript types
- Finds potential bugs
- No code generation

## Architecture

### API Layer (`src/api.ts`)

Axios instance with 5 module groups:

```typescript
// Authentication
authAPI.register(email, password)
authAPI.login(email, password)

// Expenses
expensesAPI.create(expense)
expensesAPI.get()
expensesAPI.delete(id)

// Dashboard
dashboardAPI.get()

// Intelligence
intelligenceAPI.getAnomalies()
intelligenceAPI.getRiskAnalysis()
intelligenceAPI.getInsights()
intelligenceAPI.recordCorrection(data)

// Profile
profileAPI.getProfile()
profileAPI.setIncome(income)
profileAPI.setBudget(budget)
```

**Features:**
- Auto JWT token injection from localStorage
- 401 redirects to /login
- Error handling and logging
- Request/response interception

### State Management (`src/store.ts`)

Two Zustand stores:

```typescript
// Auth store
useAuthStore = {
  user: { email, id }
  token: string
  isLoggedIn: boolean
  login(user, token)
  logout()
  setUser(user)
}

// Expense store
useExpenseStore = {
  expenses: Expense[]
  setExpenses(expenses)
  addExpense(expense)
  removeExpense(id)
}
```

**Persistence:**
- Auth state saved to localStorage
- Survives page refreshes
- Auto-loaded on app start

### Routing (`src/App.tsx`)

```
/login             → LoginPage (public)
/register          → RegisterPage (public)
/                  → DashboardPage (protected)
/expenses          → ExpensesPage (protected)
/insights          → InsightsPage (protected)
/profile           → ProfilePage (protected)
```

Protected routes redirect to /login if not authenticated.

### Styling (Tailwind CSS)

Uses utility-first approach with custom finora theme:

```typescript
// Colors
finora-50: #f8f8ff
finora-900: #001a4d
```

Pre-built components in `src/index.css`:
```css
.btn           /* Base button */
.btn-primary   /* Primary button */
.btn-secondary /* Secondary button */
.card          /* Card container */
.input         /* Form input */
.label         /* Form label */
.badge         /* Badge indicator */
```

## Adding New Features

### Adding a New Page

1. Create component in `src/pages/NewPage.tsx`:
```typescript
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';

export default function NewPage() {
  const navigate = useNavigate();
  
  return (
    <>
      <Navbar />
      <div className="max-w-4xl mx-auto p-6">
        {/* Page content */}
      </div>
    </>
  );
}
```

2. Add route in `src/App.tsx`:
```typescript
import NewPage from './pages/NewPage';

<Route element={<ProtectedRoute />}>
  <Route path="/new" element={<NewPage />} />
</Route>
```

3. Add link in `src/components/Navbar.tsx`:
```typescript
<Link to="/new">New Page</Link>
```

### Adding API Endpoints

1. Add function to `src/api.ts`:
```typescript
const newAPI = {
  fetchData: () => api.get('/new/endpoint'),
  submitData: (data) => api.post('/new/endpoint', data),
};
```

2. Use in component:
```typescript
import { newAPI } from '../api';

useEffect(() => {
  newAPI.fetchData().then(data => {
    // Handle data
  });
}, []);
```

### Adding a Component

1. Create in `src/components/MyComponent.tsx`:
```typescript
interface Props {
  title: string;
  onAction?: () => void;
}

export default function MyComponent({ title, onAction }: Props) {
  return <div>{title}</div>;
}
```

2. Use in pages:
```typescript
import MyComponent from '../components/MyComponent';

<MyComponent title="Test" onAction={() => {}} />
```

## Best Practices

### 1. Type Safety
- Always define types for props
- Use TypeScript strictly
- Avoid `any` type

```typescript
// Good
interface Props {
  name: string;
  age: number;
}

// Avoid
function MyComponent(props: any) {}
```

### 2. Component Structure
```typescript
// Imports
import { useState, useEffect } from 'react';

// Types
interface Props {
  title: string;
}

// Component
export default function MyComponent({ title }: Props) {
  const [state, setState] = useState(null);
  
  useEffect(() => {
    // Side effects
  }, []);
  
  return <div>{title}</div>;
}
```

### 3. Error Handling
```typescript
const [error, setError] = useState<string | null>(null);

try {
  const data = await apiCall();
  setData(data);
} catch (err) {
  setError('Failed to load data');
}

{error && <div className="text-red-500">{error}</div>}
```

### 4. Loading States
```typescript
const [loading, setLoading] = useState(false);

{loading && <div>Loading...</div>}
{!loading && data && <div>{/* content */}</div>}
```

### 5. Responsive Design
```typescript
// Mobile-first with Tailwind
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
  {/* Items */}
</div>
```

## Testing

### Running Tests
```bash
npm run test
```

### Test Structure
```typescript
// MyComponent.test.tsx
import { render, screen } from '@testing-library/react';
import MyComponent from './MyComponent';

describe('MyComponent', () => {
  it('renders title', () => {
    render(<MyComponent title="Test" />);
    expect(screen.getByText('Test')).toBeInTheDocument();
  });
});
```

## Debugging

### Browser DevTools
1. Open DevTools (F12)
2. Check Console tab for errors
3. Network tab shows API requests
4. React tab shows component tree

### React DevTools Extension
- Install from Chrome Web Store
- Inspect component props and state
- Track render performance

### Zustand DevTools
- Inspect store state
- Time-travel debugging
- Action history

## Performance Tips

### 1. Code Splitting
Routes are automatically code-split by Vite.

### 2. Lazy Loading
```typescript
const ExpensesPage = lazy(() => import('./pages/ExpensesPage'));

<Suspense fallback={<Spinner />}>
  <ExpensesPage />
</Suspense>
```

### 3. Memoization
```typescript
import { memo, useMemo } from 'react';

// Prevent unnecessary re-renders
const MyComponent = memo(function MyComponent(props) {
  return <div>{props.data}</div>;
});

// Memoize expensive computations
const value = useMemo(() => expensiveCalculation(data), [data]);
```

### 4. Efficient Updates
```typescript
// Bad - re-fetches on every render
useEffect(() => {
  fetchData();
}, []);

// Good - dependency array ensures it runs once
useEffect(() => {
  fetchData();
}, [id]);
```

## Environment Variables

Create `.env.local`:
```
VITE_API_URL=http://localhost:8000
VITE_APP_NAME=Finora
```

Access in code:
```typescript
const apiUrl = import.meta.env.VITE_API_URL;
```

## Deployment

### Vercel
```bash
npm install -g vercel
vercel
```

### Netlify
```bash
npm run build
# Deploy dist/ folder to Netlify
```

### Docker
```dockerfile
FROM node:18-alpine AS build
WORKDIR /app
COPY . .
RUN npm install && npm run build

FROM node:18-alpine
RUN npm install -g serve
COPY --from=build /app/dist /app/dist
CMD ["serve", "-s", "dist"]
```

## Troubleshooting

### Port Already in Use
```bash
# Kill process on port 3000
npx kill-port 3000
npm run dev
```

### API Connection Fails
- Check backend is running: `http://localhost:8000`
- Check browser console for CORS errors
- Verify token in localStorage

### TypeScript Errors
```bash
npm run type-check
# Fix errors shown
```

### Build Errors
```bash
rm -rf node_modules
npm install
npm run build
```

## Resources

- [React Documentation](https://react.dev)
- [TypeScript Handbook](https://www.typescriptlang.org/docs)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [Vite Guide](https://vitejs.dev/guide)
- [Axios Documentation](https://axios-http.com)
- [Zustand Guide](https://github.com/pmndrs/zustand)

## Getting Help

- Check error messages in browser console
- Review API responses in Network tab
- Read type definitions for API functions
- Check existing pages for implementation patterns
- Review backend API documentation at `/docs`

## Next Steps

1. Understand data flow from API → Store → UI
2. Add new features by following component patterns
3. Test changes locally before deployment
4. Deploy to production when ready

Good luck building! 🚀

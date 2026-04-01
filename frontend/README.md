# Finora Frontend

Modern React-based web UI for Finora AI-Powered Financial Intelligence Platform.

## Features

- ✅ Beautiful, responsive design with Tailwind CSS
- ✅ Real-time API integration with FastAPI backend
- ✅ User authentication (login/register)
- ✅ Dashboard with financial metrics
- ✅ Expense tracking and management
- ✅ AI insights and anomaly detection
- ✅ Profile settings for income and budget
- ✅ Risk analysis visualization
- ✅ Mobile-friendly interface

## Tech Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Vite** - Build tool
- **React Router** - Navigation
- **Axios** - HTTP client
- **Zustand** - State management
- **Lucide** - Icons
- **Recharts** - Charts (optional)

## Installation

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Environment Variables
The frontend automatically connects to `http://localhost:8000` where the FastAPI backend runs.

### 3. Start Development Server
```bash
npm run dev
```

Server runs on `http://localhost:3000`

## Available Scripts

### Development
```bash
npm run dev           # Start dev server with hot reload
```

### Production
```bash
npm run build         # Build for production
npm run preview       # Preview production build
```

### Code Quality
```bash
npm run lint          # Run ESLint
npm run type-check    # Check TypeScript types
```

## Project Structure

```
frontend/
├── src/
│   ├── pages/           # Page components
│   │   ├── LoginPage.tsx
│   │   ├── RegisterPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── ExpensesPage.tsx
│   │   ├── InsightsPage.tsx
│   │   └── ProfilePage.tsx
│   ├── components/      # Reusable components
│   │   ├── Navbar.tsx
│   │   └── ProtectedRoute.tsx
│   ├── api.ts          # API service layer
│   ├── store.ts        # Zustand store
│   ├── App.tsx         # Main app component
│   ├── main.tsx        # Entry point
│   └── index.css       # Tailwind CSS
├── package.json
├── vite.config.ts
├── tailwind.config.js
├── tsconfig.json
└── index.html
```

## API Integration

The frontend connects to the following API endpoints:

### Authentication
- `POST /auth/register` - Create new account
- `POST /auth/login` - Login user

### Expenses
- `POST /expenses/` - Create expense
- `GET /expenses/` - List expenses
- `DELETE /expenses/{id}` - Delete expense

### Dashboard
- `GET /dashboard/` - Get dashboard data

### Intelligence
- `GET /intelligence/anomalies` - Get spending anomalies
- `GET /intelligence/risk/analysis` - Get risk analysis
- `GET /intelligence/learning/insights` - Get AI insights
- `POST /intelligence/feedback/correction` - Record correction

### Profile
- `GET /intelligence/profile` - Get profile
- `PUT /intelligence/profile/income` - Set income
- `PUT /intelligence/profile/budget` - Set budget

## Pages

### Login (`/login`)
User authentication with email and password.

### Register (`/register`)
Create new Finora account.

### Dashboard (`/`)
Overview of financial metrics:
- Total spent
- Monthly income
- Budget remaining
- Financial health score
- Category breakdown
- Risk factors

### Expenses (`/expenses`)
Manage all expenses:
- Add new expense
- View all expenses
- Delete expenses
- AI categorization suggestions

### Insights (`/insights`)
AI-powered analysis:
- Spending anomalies
- Learned patterns
- Smart recommendations

### Profile (`/profile`)
Account settings:
- View account info
- Set monthly income
- Set monthly budget
- Currency preference

## Styling

### Tailwind CSS
All components use Tailwind utility classes for styling.

### Custom Components
Pre-built component classes in `src/index.css`:
- `.btn` - Button base style
- `.btn-primary` - Primary button
- `.card` - Card container
- `.input` - Input field
- `.label` - Form label
- `.badge` - Badge component

## State Management

### Zustand Stores

#### `useAuthStore`
```typescript
{
  user: User | null
  token: string | null
  isLoggedIn: boolean
  login(user, token): void
  logout(): void
  setUser(user): void
}
```

#### `useExpenseStore`
```typescript
{
  expenses: Expense[]
  setExpenses(expenses): void
  addExpense(expense): void
  removeExpense(id): void
}
```

## Error Handling

- API errors automatically handled
- 401 Unauthorized redirects to login
- User-friendly error messages
- Loading states for async operations

## Performance

- Code splitting enabled
- Lazy loading for routes
- Optimized production build
- Minification and tree-shaking

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Development Tips

### Hot Module Replacement
Changes automatically reload without losing state.

### TypeScript
Full type safety throughout. Run `npm run type-check` to validate.

### API Testing
Use the included Swagger UI at `http://localhost:8000/docs` to test APIs.

### Debugging
- Use React DevTools browser extension
- Check Network tab for API calls
- Use Redux/Zustand DevTools

## Building for Production

```bash
npm run build          # Creates dist/ folder
npm run preview        # Test production build locally
```

Deploy the `dist/` folder to your hosting provider.

## Troubleshooting

### API Connection Issues
- Ensure FastAPI backend is running on `http://localhost:8000`
- Check browser console for CORS errors
- Verify token is stored in localStorage

### Build Errors
- Clear `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Clear cache: `npm run build -- --force`

### Styling Issues
- Ensure Tailwind CSS is properly imported in `src/index.css`
- Check `tailwind.config.js` for proper content paths

## Contributing

1. Create feature branch: `git checkout -b feature/name`
2. Follow code style (Prettier + ESLint)
3. Add tests for new features
4. Create pull request

## License

MIT - Same as Finora backend

## Support

For issues and questions:
- GitHub Issues: [finora/frontend/issues](https://github.com/finora/frontend/issues)
- Email: support@finora.com
- Documentation: See [API_DOCUMENTATION.md](../API_DOCUMENTATION.md)

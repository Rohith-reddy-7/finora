import { create } from 'zustand'

interface User {
  id: number
  email: string
  monthly_income: number
  monthly_budget: number
  preferred_currency: string
}

interface AuthStore {
  user: User | null
  token: string | null
  isLoggedIn: boolean
  login: (user: User, token: string) => void
  logout: () => void
  setUser: (user: User) => void
}

export const useAuthStore = create<AuthStore>((set) => ({
  user: localStorage.getItem('user') ? JSON.parse(localStorage.getItem('user')!) : null,
  token: localStorage.getItem('token'),
  isLoggedIn: !!localStorage.getItem('token'),
  
  login: (user, token) => {
    localStorage.setItem('user', JSON.stringify(user))
    localStorage.setItem('token', token)
    set({ user, token, isLoggedIn: true })
  },
  
  logout: () => {
    localStorage.removeItem('user')
    localStorage.removeItem('token')
    set({ user: null, token: null, isLoggedIn: false })
  },
  
  setUser: (user) => {
    localStorage.setItem('user', JSON.stringify(user))
    set({ user })
  }
}))

interface Expense {
  id: number
  amount: number
  category: string
  description: string
  date: string
  ai_suggested_category?: string
  ai_confidence?: number
}

interface ExpenseStore {
  expenses: Expense[]
  setExpenses: (expenses: Expense[]) => void
  addExpense: (expense: Expense) => void
  removeExpense: (id: number) => void
}

export const useExpenseStore = create<ExpenseStore>((set) => ({
  expenses: [],
  
  setExpenses: (expenses) => set({ expenses }),
  
  addExpense: (expense) =>
    set((state) => ({ expenses: [expense, ...state.expenses] })),
  
  removeExpense: (id) =>
    set((state) => ({
      expenses: state.expenses.filter((e) => e.id !== id)
    }))
}))

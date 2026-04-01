import { useEffect, useState } from 'react'
import { Plus, Trash2, CheckCircle } from 'lucide-react'
import { expensesAPI } from '../api'
import { useExpenseStore } from '../store'

interface Expense {
  id: number
  amount: number
  category: string
  description: string
  date: string
  ai_suggested_category?: string
  ai_confidence?: number
}

export default function ExpensesPage() {
  const [expenses, setExpenses] = useState<Expense[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [formData, setFormData] = useState({
    amount: '',
    category: 'Food & Dining',
    description: '',
    date: new Date().toISOString().split('T')[0]
  })
  const [error, setError] = useState('')
  const [loadError, setLoadError] = useState('')

  const categories = [
    'Food & Dining',
    'Transport',
    'Entertainment',
    'Utilities',
    'Healthcare',
    'Shopping',
    'PersonalCare',
    'Education',
    'Housing',
    'Savings',
    'Investment',
    'Uncategorized'
  ]

  useEffect(() => {
    loadExpenses()
  }, [])

  const loadExpenses = async () => {
    setLoading(true)
    setLoadError('')
    try {
      console.log('📡 Loading expenses from API...')
      const response = await expensesAPI.get()
      console.log('✅ Expenses loaded:', response.data)
      setExpenses(response.data || [])
    } catch (error: any) {
      console.error('❌ Failed to load expenses:', error)
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to load expenses'
      console.error('Error details:', {
        status: error.response?.status,
        data: error.response?.data,
        message: error.message
      })
      setLoadError(errorMsg)
      setExpenses([])
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!formData.amount || parseFloat(formData.amount) <= 0) {
      setError('Amount must be greater than 0')
      return
    }

    try {
      console.log('Submitting expense:', formData)
      // Send date as null to use backend default (today)
      const payload = {
        amount: parseFloat(formData.amount),
        category: formData.category,
        description: formData.description || '',
        date: null,  // Always use backend's default date (today)
        type: 'expense'
      }
      console.log('📤 Payload being sent:', JSON.stringify(payload, null, 2))
      const response = await expensesAPI.create(payload)
      console.log('✅ Expense created successfully:', response.data)
      setFormData({
        amount: '',
        category: 'Food & Dining',
        description: '',
        date: new Date().toISOString().split('T')[0]
      })
      setShowForm(false)
      setError('')
      await loadExpenses()
    } catch (err: any) {
      console.error('❌ Error creating expense:', err)
      console.error('Response data:', err.response?.data)
      console.error('Response status:', err.response?.status)
      
      // Log full detail to see what validation failed
      if (err.response?.data?.detail) {
        console.error('📋 Full detail array:', JSON.stringify(err.response.data.detail, null, 2))
      }
      
      // Handle Pydantic validation errors (array of error objects)
      let errorMsg = 'Failed to add expense'
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail
        if (Array.isArray(detail)) {
          // Validation error array
          errorMsg = detail.map((e: any) => {
            if (typeof e === 'string') return e
            if (e.msg) return `${e.loc?.[1] || 'Field'}: ${e.msg}`
            return JSON.stringify(e)
          }).join('; ')
        } else if (typeof detail === 'string') {
          // Simple string error
          errorMsg = detail
        } else {
          // Object error
          errorMsg = JSON.stringify(detail)
        }
      } else {
        errorMsg = err.message || 'Failed to add expense'
      }
      
      setError(errorMsg)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure?')) return

    try {
      console.log('Deleting expense:', id)
      await expensesAPI.delete(id)
      console.log('Expense deleted successfully')
      await loadExpenses()
    } catch (error: any) {
      console.error('Failed to delete expense:', error)
      alert('Failed to delete expense: ' + (error.response?.data?.detail || error.message))
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Expenses</h1>
          <p className="text-gray-500 mt-2">Track and manage your spending</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="btn-primary flex items-center space-x-2"
        >
          <Plus size={20} />
          <span>Add Expense</span>
        </button>
      </div>

      {/* Load Error */}
      {loadError && (
        <div className="mb-8 p-4 bg-red-100 border-2 border-red-500 rounded-lg text-red-800 font-bold">
          <p className="mb-3 text-lg">🔴 ERROR: {loadError}</p>
          <button
            onClick={() => {
              setLoadError('')
              loadExpenses()
            }}
            className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 font-bold"
          >
            🔄 Retry Loading
          </button>
        </div>
      )}

      {/* Add Expense Form */}
      {showForm && (
        <div className="card mb-8">
          <h2 className="text-xl font-bold text-gray-900 mb-6">Add New Expense</h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Amount */}
              <div>
                <label className="label">Amount (₹)</label>
                <input
                  type="number"
                  step="0.01"
                  value={formData.amount}
                  onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                  className="input"
                  placeholder="0.00"
                  required
                />
              </div>

              {/* Date */}
              <div>
                <label className="label">Date</label>
                <input
                  type="date"
                  value={formData.date}
                  onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                  className="input"
                  required
                />
              </div>
            </div>

            {/* Category */}
            <div>
              <label className="label">Category</label>
              <select
                value={formData.category}
                onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                className="input"
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            {/* Description */}
            <div>
              <label className="label">Description</label>
              <input
                type="text"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="What did you buy?"
                className="input"
              />
            </div>

            {/* Error */}
            {error && (
              <div className="bg-red-50 border-2 border-red-500 rounded-lg p-4 text-red-700 text-sm mb-4">
                <p className="font-bold mb-2">❌ Error: {error}</p>
                <button
                  onClick={() => setError('')}
                  className="text-xs bg-red-600 text-white px-2 py-1 rounded hover:bg-red-700"
                >
                  Dismiss
                </button>
              </div>
            )}

            {/* Buttons */}
            <div className="flex space-x-3">
              <button type="submit" className="btn-primary flex-1">
                Add Expense
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="btn-secondary flex-1"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Expenses List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin w-8 h-8 border-4 border-finora-600 border-t-transparent rounded-full"></div>
        </div>
      ) : expenses.length === 0 ? (
        <div className="card text-center py-12">
          <p className="text-gray-500">No expenses yet. Add one to get started!</p>
        </div>
      ) : (
        <div className="space-y-3">
          {expenses.map((expense) => (
            <div key={expense.id} className="card flex items-center justify-between">
              <div className="flex items-center space-x-4 flex-1">
                <div>
                  <p className="font-semibold text-gray-900">{expense.description || expense.category}</p>
                  <div className="flex items-center space-x-2 mt-1">
                    <span className="badge badge-info">{expense.category}</span>
                    <span className="text-xs text-gray-500">{expense.date}</span>
                    {expense.ai_suggested_category && (
                      <span className="text-xs text-gray-500 flex items-center space-x-1">
                        <CheckCircle size={14} />
                        <span>AI: {expense.ai_suggested_category}</span>
                      </span>
                    )}
                  </div>
                </div>
              </div>
              <div className="flex items-center space-x-4">
                <p className="text-xl font-bold text-gray-900">₹{expense.amount}</p>
                <button
                  onClick={() => handleDelete(expense.id)}
                  className="text-red-600 hover:text-red-700 transition"
                >
                  <Trash2 size={20} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

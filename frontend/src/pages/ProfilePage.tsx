import { useEffect, useState } from 'react'
import { User, DollarSign, Target } from 'lucide-react'
import { profileAPI } from '../api'
import { useAuthStore } from '../store'

export default function ProfilePage() {
  const user = useAuthStore((state) => state.user)
  const setUser = useAuthStore((state) => state.setUser)
  const [income, setIncome] = useState(user?.monthly_income || 0)
  const [budget, setBudget] = useState(user?.monthly_budget || 0)
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState('')
  const [error, setError] = useState('')

  const handleSaveIncome = async () => {
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      await profileAPI.setIncome(parseFloat(income.toString()))
      if (user) {
        setUser({ ...user, monthly_income: parseFloat(income.toString()) })
      }
      setSuccess('Income updated successfully!')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update income')
    } finally {
      setLoading(false)
    }
  }

  const handleSaveBudget = async () => {
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      await profileAPI.setBudget(parseFloat(budget.toString()))
      if (user) {
        setUser({ ...user, monthly_budget: parseFloat(budget.toString()) })
      }
      setSuccess('Budget updated successfully!')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update budget')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Profile Settings</h1>
        <p className="text-gray-500 mt-2">Manage your account and preferences</p>
      </div>

      {/* Success Message */}
      {success && (
        <div className="mb-6 bg-green-50 border border-green-200 rounded-lg p-4 text-green-700">
          {success}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
          {error}
        </div>
      )}

      {/* Account Info */}
      <div className="card mb-8">
        <div className="flex items-start space-x-3 mb-6">
          <User className="w-6 h-6 text-finora-600 flex-shrink-0 mt-1" />
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900">Account Information</h2>
            <p className="text-gray-600 text-sm mt-1">View your account details</p>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <label className="label">Email Address</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="input bg-gray-50 cursor-not-allowed"
            />
            <p className="text-xs text-gray-500 mt-1">Email cannot be changed</p>
          </div>

          <div>
            <label className="label">Currency Preference</label>
            <input
              type="text"
              value={user?.preferred_currency || 'INR'}
              disabled
              className="input bg-gray-50 cursor-not-allowed"
            />
          </div>
        </div>
      </div>

      {/* Monthly Income */}
      <div className="card mb-8">
        <div className="flex items-start space-x-3 mb-6">
          <DollarSign className="w-6 h-6 text-green-600 flex-shrink-0 mt-1" />
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900">Monthly Income</h2>
            <p className="text-gray-600 text-sm mt-1">Set your monthly income for better analysis</p>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <input
            type="number"
            value={income}
            onChange={(e) => setIncome(parseFloat(e.target.value) || 0)}
            placeholder="Enter amount"
            className="input flex-1"
          />
          <button
            onClick={handleSaveIncome}
            disabled={loading}
            className="btn-primary disabled:opacity-50"
          >
            {loading ? 'Saving...' : 'Save'}
          </button>
        </div>
        {income > 0 && (
          <p className="text-sm text-gray-500 mt-3">
            Monthly income: <span className="font-semibold text-gray-900">₹{income.toLocaleString()}</span>
          </p>
        )}
      </div>

      {/* Monthly Budget */}
      <div className="card">
        <div className="flex items-start space-x-3 mb-6">
          <Target className="w-6 h-6 text-finora-600 flex-shrink-0 mt-1" />
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900">Monthly Budget</h2>
            <p className="text-gray-600 text-sm mt-1">Set your spending target</p>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <input
            type="number"
            value={budget}
            onChange={(e) => setBudget(parseFloat(e.target.value) || 0)}
            placeholder="Enter amount"
            className="input flex-1"
          />
          <button
            onClick={handleSaveBudget}
            disabled={loading}
            className="btn-primary disabled:opacity-50"
          >
            {loading ? 'Saving...' : 'Save'}
          </button>
        </div>
        {budget > 0 && (
          <div className="mt-3 space-y-2">
            <p className="text-sm text-gray-500">
              Monthly budget: <span className="font-semibold text-gray-900">₹{budget.toLocaleString()}</span>
            </p>
            {income > 0 && (
              <p className="text-sm text-gray-500">
                Budget as % of income: <span className="font-semibold text-gray-900">
                  {((budget / income) * 100).toFixed(1)}%
                </span>
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

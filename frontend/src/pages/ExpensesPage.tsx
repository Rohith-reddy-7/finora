import { useEffect, useState } from 'react'
import { Plus, Upload, Lightbulb, X, DollarSign, TrendingUp, AlertCircle, Edit2, Save } from 'lucide-react'
import { expensesAPI, profileAPI, uploadAPI } from '../api'
import AIAssistant from '../components/AIAssistant'

interface Expense {
  id: number
  amount: number
  category: string
  description: string
  date: string
  type?: string
  ai_suggested_category?: string
  ai_confidence?: number
}

interface UserProfile {
  id: number
  email: string
  monthly_income: number
  monthly_budget: number
  currency: string
}

const CATEGORIES = [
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
  'Salary',
  'Bonus',
  'Other Income',
  'Uncategorized'
]

// Safe number formatter to handle invalid/corrupted amounts
const formatAmount = (amount: any): string => {
  try {
    const num = typeof amount === 'string' ? parseFloat(amount) : amount
    if (!Number.isFinite(num)) return '0'
    if (num < 0) return '0' // Reject negative base amounts
    return Math.abs(num).toLocaleString('en-IN', { maximumFractionDigits: 2 })
  } catch {
    return '0'
  }
}

export default function ExpensesPage() {
  const [expenses, setExpenses] = useState<Expense[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  
  // Profile states
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [showProfileForm, setShowProfileForm] = useState(false)
  const [incomeInput, setIncomeInput] = useState('0')
  const [budgetInput, setBudgetInput] = useState('0')
  const [profileSaving, setProfileSaving] = useState(false)
  const [profileError, setProfileError] = useState('')
  const [profileSuccess, setProfileSuccess] = useState('')
  
  // Form states
  const [amount, setAmount] = useState('')
  const [category, setCategory] = useState('Food & Dining')
  const [description, setDescription] = useState('')
  const [transactionType, setTransactionType] = useState('expense')
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')
  
  // UI states
  const [showForm, setShowForm] = useState(false)
  const [showUpload, setShowUpload] = useState(false)
  const [showAI, setShowAI] = useState(false)
  const [aiMessage, setAiMessage] = useState('')
  const [uploadPreview, setUploadPreview] = useState<string | null>(null)
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadType, setUploadType] = useState<'statement' | 'receipt' | 'pdf' | 'phonepe'>('statement')
  
  // Edit transaction states
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editCategory, setEditCategory] = useState('')
  const [isUpdating, setIsUpdating] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    setLoadError('')
    try {
      console.log('📦 Loading all data...')
      const results = await Promise.allSettled([loadExpenses(), loadProfile()])
      
      let expensesError = null
      
      results.forEach((result, idx) => {
        if (result.status === 'rejected') {
          const errorMsg = result.reason?.response?.data?.detail || result.reason?.message || 'Unknown error'
          if (idx === 0) {
            // Expenses error is critical
            expensesError = errorMsg
            console.error('Failed to load expenses:', errorMsg)
          } else {
            // Profile error is non-critical (already logged in loadProfile)
            console.error('Failed to load profile:', errorMsg)
          }
        }
      })
      
      // Show error only if expenses failed (critical)
      if (expensesError) {
        setLoadError(`Failed to load expenses: ${expensesError}`)
        setExpenses([])
      }
    } catch (error: any) {
      console.error('Fatal error loading data:', error)
      setLoadError('Failed to load data. Please refresh the page.')
      setExpenses([])
    } finally {
      setLoading(false)
    }
  }

  const loadProfile = async () => {
    try {
      console.log('Loading user profile...')
      const response = await profileAPI.getProfile()
      console.log('Profile loaded:', response.data)
      if (response.data) {
        setProfile(response.data)
        setIncomeInput((response.data.monthly_income || 0).toString())
        setBudgetInput((response.data.monthly_budget || 0).toString())
      } else {
        console.warn('Empty profile response')
        setProfile(null)
        setIncomeInput('0')
        setBudgetInput('0')
      }
    } catch (error: any) {
      console.warn('Failed to load profile (non-fatal):', error.response?.data?.detail || error.message)
      // Set default values if profile loading fails
      setProfile(null)
      setIncomeInput('0')
      setBudgetInput('0')
      // Don't set error state, profile is optional for basic functionality
    }
  }

  const loadExpenses = async () => {
    try {
      console.log('📡 Loading expenses from API...')
      const response = await expensesAPI.get()
      if (response && response.data) {
        console.log('✅ Expenses loaded:', response.data.length, 'items')
        setExpenses(Array.isArray(response.data) ? response.data : [])
        setLoadError('')  // Clear any previous errors
      } else {
        console.warn('Empty expenses response')
        setExpenses([])
      }
    } catch (error: any) {
      console.error('❌ Failed to load expenses:', error.response?.status, error.response?.data?.detail || error.message)
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to load expenses'
      setLoadError(errorMsg)
      setExpenses([])
      throw error  // Re-throw for loadData to handle
    }
  }

  const handleSaveProfile = async () => {
    setProfileError('')
    setProfileSuccess('')
    setProfileSaving(true)
    
    try {
      const income = parseFloat(incomeInput) || 0
      const budget = parseFloat(budgetInput) || 0
      
      if (income < 0 || budget < 0) {
        setProfileError('Income and budget must be non-negative')
        setProfileSaving(false)
        return
      }
      
      console.log('💾 Saving profile:', { income, budget })
      
      const results = await Promise.allSettled([
        profileAPI.setIncome(income),
        profileAPI.setBudget(budget)
      ])
      
      let hasError = false
      let errorMsg = ''
      
      results.forEach((result, idx) => {
        const fieldName = idx === 0 ? 'income' : 'budget'
        if (result.status === 'rejected') {
          const reason = result.reason
          const errorDetail = reason?.response?.data?.detail || reason?.message || 'Unknown error'
          console.error(`Failed to save ${fieldName}:`, errorDetail)
          errorMsg = `Failed to save ${fieldName}: ${errorDetail}`
          hasError = true
        } else if (result.status === 'fulfilled') {
          console.log(`✅ ${fieldName} saved successfully:`, result.value.data)
        }
      })
      
      if (hasError) {
        setProfileError(errorMsg || 'Some fields failed to save. Please try again.')
        setProfileSaving(false)
        return
      }
      
      // Update local profile state
      setProfile(prev => prev ? { ...prev, monthly_income: income, monthly_budget: budget } : null)
      
      // Reload profile to verify changes from backend
      await loadProfile()
      
      setProfileSuccess('✅ Income and budget updated successfully!')
      setShowProfileForm(false)
      
      setTimeout(() => setProfileSuccess(''), 3000)
    } catch (error: any) {
      const msg = error.response?.data?.detail || error.message || 'Failed to save profile'
      setProfileError(`Error: ${msg}`)
      console.error('Profile save error:', error)
    } finally {
      setProfileSaving(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitError('')

    if (!amount || parseFloat(amount) <= 0) {
      setSubmitError('Amount must be greater than 0')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        amount: parseFloat(amount),
        category: transactionType === 'income' ? (category || 'Other Income') : category,
        description: description || `${transactionType.charAt(0).toUpperCase() + transactionType.slice(1)} entry`,
        date: null,
        type: transactionType
      }
      
      console.log('📤 Submitting transaction:', payload)
      const response = await expensesAPI.create(payload)
      console.log('✅ Transaction created:', response.data)
      
      // Reset form
      setAmount('')
      setCategory('Food & Dining')
      setDescription('')
      setTransactionType('expense')
      setShowForm(false)
      setSubmitError('')
      setProfileSuccess(`✅ ${transactionType === 'income' ? 'Income' : 'Expense'} added successfully!`)
      
      setTimeout(() => setProfileSuccess(''), 3000)
      await loadExpenses()
    } catch (err: any) {
      console.error('❌ Error creating transaction:', err)
      const errorMsg = err.response?.data?.detail || err.message || `Failed to add ${transactionType}`
      setSubmitError(errorMsg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this transaction?')) return

    try {
      await expensesAPI.delete(id)
      await loadExpenses()
    } catch (error: any) {
      alert('Failed to delete: ' + (error.response?.data?.detail || error.message))
    }
  }

  const handleUpdateCategory = async (id: number, newCategory: string) => {
    if (!newCategory.trim()) return
    
    setIsUpdating(true)
    try {
      // Use the uploadAPI confirmCategory method
      await uploadAPI.confirmCategory(id, newCategory)
      setEditingId(null)
      setEditCategory('')
      await loadExpenses()
    } catch (error: any) {
      console.error('❌ Error updating category:', error)
      let errorMsg = 'Failed to update category'
      
      if (error.response?.data?.detail) {
        errorMsg = typeof error.response.data.detail === 'string' 
          ? error.response.data.detail 
          : JSON.stringify(error.response.data.detail)
      } else if (error.message) {
        errorMsg = error.message
      }
      
      alert(errorMsg)
    } finally {
      setIsUpdating(false)
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    
    if (uploadType === 'pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      alert('Please select a PDF file')
      return
    }
    
    setUploadFile(file)
    
    // Preview for images
    if (file.type.startsWith('image/')) {
      const reader = new FileReader()
      reader.onload = (event) => {
        setUploadPreview(event.target?.result as string)
      }
      reader.readAsDataURL(file)
    } else {
      setUploadPreview(`📄 ${file.name} (${(file.size / 1024 / 1024).toFixed(2)}MB)`)
    }
  }

  const handleUpload = async () => {
    if (!uploadFile) return
    
    setSubmitting(true)
    setProfileError('')
    const uploadStartTime = Date.now()
    
    try {
      console.log(`📤 Uploading ${uploadType}:`, uploadFile.name)
      setProfileSuccess('⏳ Processing file... This may take a few moments')
      
      let response
      if (uploadType === 'statement') {
        response = await uploadAPI.uploadStatement(uploadFile)
      } else if (uploadType === 'phonepe') {
        response = await uploadAPI.uploadPhonePe(uploadFile)
      } else if (uploadType === 'pdf') {
        response = await uploadAPI.uploadPDF(uploadFile, undefined, category)
      } else {
        response = await uploadAPI.uploadReceipt(uploadFile, undefined, category)
      }
      
      const processingTime = ((Date.now() - uploadStartTime) / 1000).toFixed(2)
      console.log(`✅ Upload successful in ${processingTime}s:`, response.data)
      setShowUpload(false)
      setUploadFile(null)
      setUploadPreview(null)
      
      const message = response.data.next_action || response.data.message || `Successfully processed ${uploadType}!`
      setProfileSuccess(`✅ ${message} (Processed in ${processingTime}s)`)
      setTimeout(() => setProfileSuccess(''), 5000)
      
      await loadExpenses()
    } catch (error: any) {
      const processingTime = ((Date.now() - uploadStartTime) / 1000).toFixed(2)
      console.error(`❌ Upload failed (${processingTime}s):`, error)
      const errorMsg = error.response?.data?.detail || error.message || 'Upload failed'
      const timeoutMsg = processingTime > 60 ? ' (Timeout - file may be too large or network too slow)' : ''
      setProfileError(`Upload failed: ${errorMsg}${timeoutMsg}`)
    } finally {
      setSubmitting(false)
    }
  }

  const totalExpenses = expenses
    .filter(e => e.type === 'expense' || !e.type)
    .reduce((sum, e) => sum + e.amount, 0)
  const totalIncome = expenses
    .filter(e => e.type === 'income')
    .reduce((sum, e) => sum + e.amount, 0)
  const balance = totalIncome - totalExpenses

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 p-4 sm:p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl sm:text-4xl font-bold text-slate-900">Financial Dashboard</h1>
            <p className="text-slate-600 mt-2">Track income and expenses intelligently</p>
          </div>
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={() => {
                setShowUpload(true)
                setUploadType('statement')
              }}
              className="flex items-center gap-2 px-4 sm:px-6 py-2 sm:py-3 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-semibold transition text-sm sm:text-base"
            >
              <Upload size={18} />
              Upload
            </button>
            <button
              onClick={() => {
                setTransactionType('income')
                setCategory('Salary')
                setShowForm(true)
              }}
              className="flex items-center gap-2 px-4 sm:px-6 py-2 sm:py-3 bg-green-600 hover:bg-green-700 text-white rounded-lg font-semibold transition text-sm sm:text-base"
            >
              <Plus size={18} />
              Income
            </button>
            <button
              onClick={() => {
                setTransactionType('expense')
                setCategory('Food & Dining')
                setShowForm(true)
              }}
              className="flex items-center gap-2 px-4 sm:px-6 py-2 sm:py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition text-sm sm:text-base"
            >
              <Plus size={18} />
              Expense
            </button>
          </div>
        </div>

        {/* Profile Info Card */}
        <div className="mb-8 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl shadow-lg text-white p-6">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
            <div>
              <p className="text-blue-100 text-sm mb-1">Monthly Income</p>
              <p className="text-2xl sm:text-3xl font-bold">₹{formatAmount(profile?.monthly_income)}</p>
            </div>
            <div>
              <p className="text-blue-100 text-sm mb-1">Budget</p>
              <p className="text-2xl sm:text-3xl font-bold">₹{formatAmount(profile?.monthly_budget)}</p>
            </div>
            <div>
              <p className="text-blue-100 text-sm mb-1">Net Balance</p>
              <p className={`text-2xl sm:text-3xl font-bold ${balance >= 0 ? 'text-green-300' : 'text-red-300'}`}>
                ₹{balance.toLocaleString()}
              </p>
            </div>
          </div>
          <button
            onClick={() => setShowProfileForm(true)}
            className="mt-4 px-4 py-2 bg-white/20 hover:bg-white/30 rounded-lg text-sm font-semibold transition"
          >
            Edit Income & Budget →
          </button>
        </div>

        {/* Profile Form Modal */}
        {showProfileForm && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl p-8 max-w-md w-full shadow-2xl">
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-2xl font-bold text-slate-900">Update Financial Profile</h3>
                <button
                  onClick={() => setShowProfileForm(false)}
                  className="text-slate-500 hover:text-slate-700"
                >
                  <X size={24} />
                </button>
              </div>

              {profileError && (
                <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
                  {profileError}
                </div>
              )}

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-semibold text-slate-700 mb-2">Monthly Income (₹)</label>
                  <input
                    type="number"
                    value={incomeInput}
                    onChange={(e) => setIncomeInput(e.target.value)}
                    placeholder="Enter your monthly income"
                    max="5000000"
                    min="0"
                    className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
                  />
                  <p className="text-xs text-slate-500 mt-1">Maximum: ₹50,00,000</p>
                </div>
                <div>
                  <label className="block text-sm font-semibold text-slate-700 mb-2">Monthly Budget (₹)</label>
                  <input
                    type="number"
                    value={budgetInput}
                    onChange={(e) => setBudgetInput(e.target.value)}
                    placeholder="Enter your monthly budget"
                    max="5000000"
                    min="0"
                    className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <p className="text-xs text-slate-500 mt-1">Maximum: ₹50,00,000</p>
                </div>
              </div>

              <div className="flex gap-3 mt-6">
                <button
                  onClick={() => setShowProfileForm(false)}
                  className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-slate-700 font-semibold hover:bg-slate-100 transition"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveProfile}
                  disabled={profileSaving}
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50 transition"
                >
                  {profileSaving ? 'Saving...' : 'Save'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Messages */}
        {profileSuccess && (
          <div className="mb-4 p-4 bg-green-50 border border-green-200 rounded-lg text-green-700">
            ✅ {profileSuccess}
          </div>
        )}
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
              🔄 Retry
            </button>
          </div>
        )}

        {/* Upload Modal */}
        {showUpload && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl p-8 max-w-md w-full shadow-2xl">
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-2xl font-bold text-slate-900">Upload Document</h3>
                <button
                  onClick={() => {
                    setShowUpload(false)
                    setUploadFile(null)
                    setUploadPreview(null)
                    setProfileError('')
                  }}
                  className="text-slate-500 hover:text-slate-700"
                >
                  <X size={24} />
                </button>
              </div>

              {profileError && (
                <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
                  {profileError}
                </div>
              )}

              <div className="mb-4">
                <label className="block text-sm font-semibold text-slate-700 mb-2">Document Type</label>
                <div className="flex gap-2 flex-wrap">
                  {(['statement', 'receipt', 'pdf', 'phonepe'] as const).map(type => (
                    <button
                      key={type}
                      onClick={() => {
                        setUploadType(type)
                        setUploadFile(null)
                        setUploadPreview(null)
                      }}
                      className={`flex-1 min-w-[100px] px-3 py-2 rounded text-sm font-semibold transition ${
                        uploadType === type
                          ? 'bg-blue-600 text-white'
                          : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                      }`}
                    >
                      {type === 'phonepe' ? '📱 PhonePe' : type.charAt(0).toUpperCase() + type.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {uploadPreview ? (
                <div className="space-y-4">
                  <div className="max-h-64 overflow-auto">
                    {uploadPreview.startsWith('📄') ? (
                      <div className="p-4 bg-slate-100 rounded text-center text-slate-700">{uploadPreview}</div>
                    ) : (
                      <img src={uploadPreview} alt="Preview" className="w-full rounded-lg max-h-64 object-cover" />
                    )}
                  </div>
                  <div className="flex gap-3">
                    <button
                      onClick={() => {
                        setUploadFile(null)
                        setUploadPreview(null)
                      }}
                      className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-slate-700 font-semibold hover:bg-slate-100"
                    >
                      Change File
                    </button>
                    <button
                      onClick={handleUpload}
                      disabled={submitting}
                      className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50"
                    >
                      {submitting ? 'Uploading...' : 'Upload'}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center cursor-pointer hover:border-blue-500 transition"
                  onClick={() => document.getElementById('file-upload-input')?.click()}>
                  <Upload size={40} className="mx-auto text-slate-400 mb-3" />
                  <p className="text-slate-600 font-medium">Click to select file</p>
                  <p className="text-sm text-slate-500 mt-1">or drag and drop</p>
                  <input
                    id="file-upload-input"
                    type="file"
                    accept={uploadType === 'pdf' || uploadType === 'phonepe' ? '.pdf' : uploadType === 'statement' ? '.csv' : 'image/*'}
                    onChange={handleFileSelect}
                    className="hidden"
                  />
                </div>
              )}
            </div>
          </div>
        )}

        {/* Add Transaction Form */}
        {showForm && (
          <div className="bg-white rounded-xl shadow-lg p-6 sm:p-8 mb-8 border border-slate-200">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-semibold text-slate-900">
                Add {transactionType === 'income' ? 'Income' : 'Expense'}
              </h2>
              <button
                onClick={() => setShowForm(false)}
                className="text-slate-500 hover:text-slate-700"
              >
                <X size={24} />
              </button>
            </div>

            {submitError && (
              <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                ❌ {submitError}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-semibold text-slate-700 mb-2">Amount (₹)</label>
                  <input
                    type="number"
                    placeholder="0.00"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    step="0.01"
                    className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-semibold text-slate-700 mb-2">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {CATEGORIES.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Description</label>
                <textarea
                  placeholder="Add details..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                  rows={3}
                />
              </div>

              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="flex-1 px-6 py-3 border border-slate-300 rounded-lg text-slate-700 font-semibold hover:bg-slate-100 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting || !amount}
                  className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50 transition"
                >
                  {submitting ? 'Adding...' : 'Add'}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div className="flex items-center justify-center py-16">
            <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600"></div>
          </div>
        )}

        {/* Transactions List */}
        {!loading && expenses.length === 0 ? (
          <div className="bg-white rounded-xl shadow-lg p-12 text-center border border-slate-200">
            <p className="text-xl text-slate-600 mb-6">No transactions yet. Let's start tracking! 🚀</p>
            <button
              onClick={() => {
                setTransactionType('expense')
                setShowForm(true)
              }}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition"
            >
              Add Your First Transaction
            </button>
          </div>
        ) : (
          <div className="grid gap-4">
            <h2 className="text-2xl font-bold text-slate-900 mb-4">Recent Transactions</h2>
            {expenses.map((expense) => (
              <div
                key={expense.id}
                className={`rounded-lg shadow p-4 sm:p-6 border flex items-center justify-between transition hover:shadow-lg ${
                  (expense.type === 'income') ? 'bg-green-50 border-green-200' : 'bg-white border-slate-200'
                }`}
              >
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2 flex-wrap">
                    {editingId === expense.id ? (
                      <div className="flex items-center gap-2">
                        <select
                          value={editCategory}
                          onChange={(e) => setEditCategory(e.target.value)}
                          className="px-3 py-1 rounded-full text-sm font-semibold border border-gray-300"
                        >
                          <option value="">Select category...</option>
                          {CATEGORIES.map(cat => (
                            <option key={cat} value={cat}>{cat}</option>
                          ))}
                        </select>
                      </div>
                    ) : (
                      <span className={`px-3 py-1 rounded-full text-sm font-semibold cursor-pointer hover:shadow-md transition ${
                        (expense.type === 'income')
                          ? 'bg-green-100 text-green-800'
                          : 'bg-blue-100 text-blue-800'
                      }`}>
                        {expense.category}
                      </span>
                    )}
                    <span className="text-xs text-slate-500">
                      {new Date(expense.date).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="text-slate-700 text-sm sm:text-base">{expense.description}</p>
                </div>
                <div className="flex items-center gap-2 sm:gap-4 ml-4 flex-shrink-0">
                  <p className={`text-xl sm:text-2xl font-bold ${
                    (expense.type === 'income') ? 'text-green-600' : 'text-slate-900'
                  }`}>
                    {(expense.type === 'income') ? '+' : '-'}₹{expense.amount.toFixed(2)}
                  </p>
                  {editingId === expense.id ? (
                    <>
                      <button
                        onClick={() => handleUpdateCategory(expense.id, editCategory)}
                        disabled={isUpdating}
                        className="px-3 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition text-xs sm:text-sm font-semibold disabled:opacity-50"
                      >
                        <Save size={16} className="inline mr-1" /> Save
                      </button>
                      <button
                        onClick={() => {
                          setEditingId(null)
                          setEditCategory('')
                        }}
                        className="px-3 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600 transition text-xs sm:text-sm font-semibold"
                      >
                        Cancel
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        onClick={() => {
                          setEditingId(expense.id)
                          setEditCategory(expense.category)
                        }}
                        className="px-3 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition text-xs sm:text-sm font-semibold"
                      >
                        <Edit2 size={16} className="inline mr-1" /> Edit
                      </button>
                      <button
                        onClick={() => handleDelete(expense.id)}
                        className="px-3 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition text-xs sm:text-sm font-semibold"
                      >
                        Delete
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* AI Assistant Floating Widget */}
        <AIAssistant onSuggestTransaction={(data) => {
          if (data) {
            setAmount(data.amount.toString())
            setCategory(data.category)
            setDescription(data.description)
            setTransactionType(data.type)
            setShowForm(true)
          }
        }} />
      </div>
    </div>
  )
}

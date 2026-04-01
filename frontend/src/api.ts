import axios from 'axios'

// Determine if we're in dev or production
const isDev = import.meta.env.DEV
const API_BASE_URL = isDev ? 'http://localhost:8000/api' : '/api'

console.log('🔧 API Configuration:', { isDev, API_BASE_URL })

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: false,
  timeout: 30000, // 30 seconds for normal requests
})

// Create a separate instance for uploads with longer timeout
export const uploadApi = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
  withCredentials: false,
  timeout: 300000, // 5 minutes for upload requests
})

// Add token to all requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
    console.log('🔐 Token attached to request:', config.url)
  }
  return config
})

// Add token to upload requests
uploadApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle errors globally for upload API
uploadApi.interceptors.response.use(
  (response) => {
    console.log('✅ Upload Response:', response.status, response.config.url)
    return response
  },
  (error) => {
    console.error('❌ Upload Error:', error.response?.status, error.config?.url, error.response?.data)
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Handle errors globally
api.interceptors.response.use(
  (response) => {
    console.log('✅ API Response:', response.status, response.config.url)
    return response
  },
  (error) => {
    console.error('❌ API Error:', error.response?.status, error.config?.url, error.response?.data)
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  register: (email: string, password: string) =>
    api.post('/auth/register', { email, password }),
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
  googleAuth: (code: string) =>
    api.post('/auth/google', { code }),
}

export const expensesAPI = {
  create: (data: any) => {
    console.log('📤 Creating expense/income:', data)
    return api.post('/expenses/', data)
  },
  get: (skip?: number, limit?: number) => {
    console.log('📥 Getting expenses')
    return api.get('/expenses/', { params: { skip, limit } })
  },
  delete: (id: number) => {
    console.log('🗑️ Deleting expense:', id)
    return api.delete(`/expenses/${id}`)
  },
}

export const dashboardAPI = {
  get: () => {
    console.log('📊 Getting dashboard')
    return api.get('/dashboard/')
  },
}

export const intelligenceAPI = {
  getAnomalies: () =>
    api.get('/intelligence/anomalies'),
  getRiskAnalysis: () =>
    api.get('/intelligence/risk/analysis'),
  recordCorrection: (data: any) =>
    api.post('/intelligence/feedback/correction', data),
  getInsights: () =>
    api.get('/intelligence/learning/insights'),
}

export const profileAPI = {
  getProfile: () => {
    console.log('👤 Getting profile')
    return api.get('/intelligence/profile')
  },
  setIncome: (amount: number) => {
    console.log('💰 Setting income:', amount)
    return api.put('/intelligence/profile/income', { monthly_income: amount })
  },
  setBudget: (amount: number) => {
    console.log('💵 Setting budget:', amount)
    return api.put('/intelligence/profile/budget', { monthly_budget: amount })
  },
}

export const uploadAPI = {
  uploadStatement: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    console.log('📄 Uploading statement:', file.name)
    return uploadApi.post('/upload/statement', formData)
  },
  uploadReceipt: (file: File, amount?: number, category?: string, description?: string) => {
    const formData = new FormData()
    formData.append('file', file)
    if (amount) formData.append('amount', amount.toString())
    if (category) formData.append('category', category)
    if (description) formData.append('description', description)
    console.log('🧾 Uploading receipt:', file.name)
    return uploadApi.post('/upload/receipt', formData)
  },
  uploadPDF: (file: File, amount?: number, category?: string, description?: string) => {
    const formData = new FormData()
    formData.append('file', file)
    if (amount) formData.append('amount', amount.toString())
    if (category) formData.append('category', category)
    if (description) formData.append('description', description)
    console.log('📑 Uploading PDF:', file.name)
    return uploadApi.post('/upload/pdf', formData)
  },
  uploadPhonePe: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    console.log('📱 Uploading PhonePe Statement:', file.name)
    return uploadApi.post('/upload/pdf/phonepe', formData)
  },
  getUncategorized: () => {
    console.log('📋 Fetching uncategorized transactions')
    return api.get('/upload/uncategorized')
  },
  getUncategorizedCount: () => {
    console.log('📊 Getting uncategorized count')
    return api.get('/upload/uncategorized/count')
  },
  confirmCategory: (transactionId: number, category: string) => {
    console.log(`📌 Confirming category for transaction ${transactionId}`)
    return api.post(`/upload/confirm-category/${transactionId}`, { category })
  }
}

export const assistantAPI = {
  sendMessage: (message: string) => {
    console.log('💬 Sending message to assistant')
    return api.post('/assistant/chat', { message })
  },
  getQuickActions: () => {
    console.log('⚡ Fetching quick actions')
    return api.get('/assistant/quick-actions')
  },
  getNotifications: () => {
    console.log('🔔 Checking notifications')
    return api.get('/assistant/notifications')
  },
  getConversationHistory: (limit: number = 50) => {
    console.log('📜 Fetching conversation history')
    return api.get(`/assistant/conversation-history?limit=${limit}`)
  },
  clearConversation: () => {
    console.log('🧹 Clearing conversation')
    return api.delete('/assistant/conversation-history')
  },
  executeAction: (actionType: string, actionData: Record<string, any>) => {
    console.log(`🎯 Executing action: ${actionType}`)
    return api.post(`/assistant/action/${actionType}`, actionData)
  },
  testIntentDetection: (message: string) => {
    console.log('🧪 Testing intent detection')
    return api.post('/assistant/intent-test', { message })
  },
  checkHealth: () => {
    console.log('🏥 Checking assistant health')
    return api.get('/assistant/health')
  }
}

export default api


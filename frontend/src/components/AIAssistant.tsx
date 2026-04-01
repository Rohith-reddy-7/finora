import { useState, useRef, useEffect } from 'react'
import { MessageCircle, Send, X, Minimize2, Maximize2, Loader, Check, Edit2 } from 'lucide-react'
import { intelligenceAPI, expensesAPI, uploadAPI, assistantAPI } from '../api'

interface Message {
  id: string
  type: 'user' | 'assistant'
  text: string | React.ReactNode
  timestamp: Date
  isLoading?: boolean
}

interface Transaction {
  id: number
  description: string
  amount: number
  type: 'income' | 'expense'
  category: string
  date: string
  isCategorized?: boolean
}

interface AIAssistantProps {
  onSuggestTransaction?: (data: {
    amount: number
    category: string
    description: string
    type: 'expense' | 'income'
  }) => void
}

const EXPENSE_CATEGORIES = [
  'Food & Dining',
  'Transport',
  'Shopping',
  'Entertainment',
  'Utilities',
  'Health',
  'Education',
  'Groceries',
  'Rent',
  'Fuel',
  'Insurance',
  'Subscriptions',
  'Personal Care',
  'Transfer',
  'Other'
]

const INCOME_CATEGORIES = ['Salary', 'Freelance', 'Business', 'Investment', 'Other']

export default function AIAssistant({ onSuggestTransaction }: AIAssistantProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [isMinimized, setIsMinimized] = useState(false)
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'assistant',
      text: `Hi! I'm Finora's AI Assistant. I can help you:\n\n💰 Confirm & Categorize Transactions from PhonePe imports\n📊 Analyze your spending patterns\n📈 Provide personalized financial advice\n💡 Answer questions about your expenses\n\nLet's get started! I can help you review and confirm your recent transactions. What would you like to do?`,
      timestamp: new Date()
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [uncategorizedTransactions, setUncategorizedTransactions] = useState<Transaction[]>([])
  const [currentTxnIndex, setCurrentTxnIndex] = useState(0)
  const [editingCategory, setEditingCategory] = useState('')
  const [isReviewingUncategorized, setIsReviewingUncategorized] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    // Check for uncategorized transactions when assistant opens
    if (isOpen && messages.length === 1) {
      checkAndNotifyUncategorized()
    }
  }, [isOpen])

  const checkAndNotifyUncategorized = async () => {
    try {
      const uncategorized = await loadUncategorizedTransactions()
      if (uncategorized && uncategorized.length > 0) {
        const notifyMsg: Message = {
          id: Date.now().toString(),
          type: 'assistant',
          text: `⚠️ Attention! You have ${uncategorized.length} transaction(s) waiting for categorization.\n\nSay "review" or "categorize" to get started, or type "analyze" for spending insights.`,
          timestamp: new Date()
        }
        setMessages(prev => [...prev, notifyMsg])
      }
    } catch (error) {
      console.error('Error checking uncategorized transactions:', error)
    }
  }

  const loadUncategorizedTransactions = async () => {
    try {
      const response = await uploadAPI.getUncategorized()
      setUncategorizedTransactions(response.data?.transactions || [])
      return response.data?.transactions || []
    } catch (error) {
      console.error('Error loading uncategorized transactions:', error)
      return []
    }
  }

  const confirmTransactionCategory = async (transactionId: number, category: string) => {
    try {
      const response = await uploadAPI.confirmCategory(transactionId, category)
      return response.data
    } catch (error) {
      console.error('Error confirming category:', error)
      return null
    }
  }

  const loadRecentTransactions = async () => {
    try {
      const response = await expensesAPI.get(0, 10)
      const recentTxns = response.data?.slice(-10) || []
      setTransactions(recentTxns)
      
      if (recentTxns.length > 0) {
        // Ask about first transaction
        const txn = recentTxns[0]
        const txnType = txn.type === 'income' ? 'received' : 'paid'
        const fromTo = txn.type === 'income' ? 'from' : 'to'
        
        const assistantMsg: Message = {
          id: Date.now().toString(),
          type: 'assistant',
          text: `Great! I found ${recentTxns.length} recent transactions.\n\nLet's confirm them one by one. Here's the first one:\n\n${txn.type === 'income' ? '✅ INCOME RECEIVED' : '💸 EXPENSE PAID'}\nMerchant: ${txn.description}\nAmount: ₹${txn.amount}\nDate: ${txn.date}\nCurrent Category: ${txn.category || 'Not set'}\n\nIs this correct? Please select or type the correct category:`,
          timestamp: new Date()
        }
        setMessages(prev => [...prev, assistantMsg])
        setCurrentTxnIndex(0)
        setEditingCategory(txn.category || '')
      }
    } catch (error) {
      console.error('Error loading transactions:', error)
    }
  }

  const startUncategorizedReview = async () => {
    const uncategorized = await loadUncategorizedTransactions()
    
    if (uncategorized && uncategorized.length > 0) {
      setUncategorizedTransactions(uncategorized)
      setCurrentTxnIndex(0)
      setIsReviewingUncategorized(true)
      
      const txn = uncategorized[0]
      
      const assistantMsg: Message = {
        id: Date.now().toString(),
        type: 'assistant',
        text: `📋 I found ${uncategorized.length} transactions that need categorization!\n\nLet's review them together. Here's the first one:\n\n💸 ${txn.type === 'income' ? 'INCOME' : 'EXPENSE'}\nDescription: ${txn.description}\nAmount: ₹${txn.amount}\nDate: ${txn.date}\n\n🎯 Please select a category to categorize this transaction:`,
        timestamp: new Date()
      }
      setMessages(prev => [...prev, assistantMsg])
      setEditingCategory('')
    } else {
      const msg: Message = {
        id: Date.now().toString(),
        type: 'assistant',
        text: '✅ Great news! All your transactions are already categorized. Would you like to analyze your spending or add new transactions?',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, msg])
    }
  }

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return

    const userMsg: Message = {
      id: Date.now().toString(),
      type: 'user',
      text: input,
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMsg])
    const userInput = input
    setInput('')
    setIsLoading(true)

    try {
      const lowerInput = userInput.toLowerCase()
      const currentTxnList = isReviewingUncategorized ? uncategorizedTransactions : transactions

      // Check if user is confirming category for current transaction
      if (currentTxnList.length > 0 && currentTxnIndex < currentTxnList.length) {
        const currentTxn = currentTxnList[currentTxnIndex]
        
        // Check if input is a category
        const matchedCategory = EXPENSE_CATEGORIES.find(cat => 
          lowerInput.includes(cat.toLowerCase())
        ) || INCOME_CATEGORIES.find(cat => 
          lowerInput.includes(cat.toLowerCase())
        )

        if (matchedCategory || editingCategory) {
          const categoryToUse = matchedCategory || editingCategory
          
          // Send confirmation to backend
          await confirmTransactionCategory(currentTxn.id, categoryToUse)
          
          // Refresh uncategorized transactions after confirmation
          const updatedUncategorized = await loadUncategorizedTransactions()
          
          const assistantMsg: Message = {
            id: Date.now().toString(),
            type: 'assistant',
            text: `✅ Updated "${currentTxn.description}" → ${categoryToUse}\n\n${currentTxnIndex + 1}/${currentTxnList.length} transactions reviewed.`,
            timestamp: new Date()
          }
          setMessages(prev => [...prev, assistantMsg])
          setEditingCategory('')

          // Move to next transaction
          if (currentTxnIndex + 1 < currentTxnList.length) {
            const nextTxn = currentTxnList[currentTxnIndex + 1]
            const nextMsg: Message = {
              id: (Date.now() + 1).toString(),
              type: 'assistant',
              text: `Next transaction (${currentTxnIndex + 2}/${currentTxnList.length}):\n\n💸 ${nextTxn.type === 'income' ? 'INCOME' : 'EXPENSE'}\nDescription: ${nextTxn.description}\nAmount: ₹${nextTxn.amount}\nDate: ${nextTxn.date}\n\n🎯 Select a category:`,
              timestamp: new Date()
            }
            setMessages(prev => [...prev, nextMsg])
            setCurrentTxnIndex(currentTxnIndex + 1)
          } else {
            // Load updated uncategorized transactions after finishing
            const updatedUncategorized = await loadUncategorizedTransactions()
            
            const completeMsg: Message = {
              id: (Date.now() + 2).toString(),
              type: 'assistant',
              text: `🎉 Perfect! All ${currentTxnList.length} transactions have been categorized successfully!\n\n${
                updatedUncategorized.length > 0 
                  ? `You still have ${updatedUncategorized.length} uncategorized transactions remaining. Say "review" to continue.`
                  : 'All your transactions are now organized. Ask me anything about your finances!'
              }`,
              timestamp: new Date()
            }
            setMessages(prev => [...prev, completeMsg])
            setIsReviewingUncategorized(false)
          }
          setIsLoading(false)
          return
        }
      }

      // Check for special review/categorize request
      if (lowerInput.includes('review') || lowerInput.includes('categorize') || lowerInput.includes('uncategorized')) {
        await startUncategorizedReview()
        setIsLoading(false)
        return
      }

      // Load fresh transaction data for context
      try {
        await loadRecentTransactions()
      } catch (e) {
        // Continue even if loading fails
      }

      // Handle general queries by calling the assistant API
      console.log('🤖 Sending message to assistant:', userInput)
      let responseData: any = {}
      try {
        const chatResponse = await assistantAPI.sendMessage(userInput)
        console.log('📩 Assistant response received:', chatResponse)
        responseData = chatResponse.data || {}
        
        if (!responseData.message) {
          console.error('❌ No message in response:', responseData)
          throw new Error('Assistant returned empty response')
        }
      } catch (apiError: any) {
        console.error('❌ API Error:', apiError)
        const errorText = apiError.response?.data?.detail || apiError.message || 'Unable to reach AI assistant service'
        throw new Error(errorText)
      }
      
      // Build comprehensive financial response
      let responseText = responseData.message || ""
      
      // Add transaction analysis context
      if (Array.isArray(transactions) && transactions.length > 0) {
        const expenses = transactions.filter(t => t.type === 'expense')
        const incomes = transactions.filter(t => t.type === 'income')
        
        const totalSpent = expenses.reduce((sum, t) => sum + Number(t.amount), 0)
        const totalIncome = incomes.reduce((sum, t) => sum + Number(t.amount), 0)
        const avgTransaction = expenses.length > 0 ? (totalSpent / expenses.length).toFixed(2) : 0
        
        responseText += `\n\n💰 Your Transaction Analysis:`
        responseText += `\n• Total Expenses: ₹${totalSpent.toFixed(0)}`
        responseText += `\n• Total Income: ₹${totalIncome.toFixed(0)}`
        if (Number(avgTransaction) > 0) responseText += `\n• Average Transaction: ₹${avgTransaction}`
        responseText += `\n• Total Transactions: ${transactions.length}`
        
        // Category breakdown for expenses only
        if (expenses.length > 0) {
          const categoryBreakdown: Record<string, number> = {}
          expenses.forEach(t => {
            const cat = t.category || 'Other'
            categoryBreakdown[cat] = (categoryBreakdown[cat] || 0) + Number(t.amount)
          })
          
          const topCategories = Object.entries(categoryBreakdown)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 3)
          
          if (topCategories.length > 0) {
            responseText += `\n\nTop Spending Categories:`
            topCategories.forEach(([cat, amount]) => {
              const percent = ((amount / totalSpent) * 100).toFixed(1)
              responseText += `\n• ${cat}: ₹${amount.toFixed(0)} (${percent}%)`
            })
          }
        }
      }
      
      // Add behavioral notes if available
      if (responseData.behavioral_notes && typeof responseData.behavioral_notes === 'string' && responseData.behavioral_notes.length > 0) {
        responseText += `\n\n👤 Your Spending Profile: ${responseData.behavioral_notes}`
      }
      
      // Add insights if available
      if (Array.isArray(responseData.insights) && responseData.insights.length > 0) {
        responseText += '\n\n📊 Key Financial Insights:'
        responseData.insights.forEach((insight: any) => {
          if (insight && typeof insight === 'object') {
            const title = insight.title || insight.name || 'Insight'
            responseText += `\n• ${title}`
            if (insight.description) responseText += `\n  ${insight.description}`
            if (insight.severity) responseText += ` [${insight.severity}]`
          }
        })
      }
      
      // Add predictions if available
      if (responseData.predictions && typeof responseData.predictions === 'object' && Object.keys(responseData.predictions).length > 0) {
        const pred = responseData.predictions
        responseText += '\n\n📈 Financial Forecast:'
        if (pred.projected_eom_spending) responseText += `\n• Projected month-end spending: ₹${Number(pred.projected_eom_spending).toFixed(0)}`
        if (pred.daily_average) responseText += `\n• Daily average spending: ₹${Number(pred.daily_average).toFixed(2)}`
        if (pred.trend) responseText += `\n• Spending trend: ${pred.trend}`
        if (pred.overspending_risk) responseText += `\n• Overspending risk: ${pred.overspending_risk}`
      }
      
      // Add detailed financial advice
      if (Array.isArray(responseData.recommendations) && responseData.recommendations.length > 0) {
        responseText += '\n\n💡 Personal Financial Advice:'
        responseData.recommendations.forEach((rec: any, idx: number) => {
          if (rec && typeof rec === 'object') {
            const title = rec.title || rec.name || `Recommendation ${idx + 1}`
            responseText += `\n\n${idx + 1}. ${title}`
            if (rec.description) responseText += `\n   ${rec.description}`
            if (rec.monthly_savings || rec.yearly_savings) {
              responseText += `\n   💰 Potential Savings:`
              if (rec.monthly_savings) responseText += `\n      • Monthly: ₹${Number(rec.monthly_savings).toFixed(0)}`
              if (rec.yearly_savings) responseText += `\n      • Yearly: ₹${Number(rec.yearly_savings).toFixed(0)}`
            }
            if (rec.difficulty) {
              responseText += `\n   Difficulty Level: ${rec.difficulty}`
            }
            if (Array.isArray(rec.steps) && rec.steps.length > 0) {
              responseText += '\n   Action Steps:'
              rec.steps.forEach((step: string, stepIdx: number) => {
                if (step) responseText += `\n      ${stepIdx + 1}) ${step}`
              })
            }
          }
        })
      }
      
      // Add priority actions
      if (Array.isArray(responseData.suggested_actions) && responseData.suggested_actions.length > 0) {
        responseText += '\n\n🎯 Most Important Actions (Priority):'
        responseData.suggested_actions.forEach((action: string) => {
          if (action && typeof action === 'string') {
            responseText += `\n• ${action}`
          }
        })
      }
      
      // Add confidence score
      if (typeof responseData.confidence === 'number' && responseData.confidence >= 0) {
        const confidence = (responseData.confidence * 100).toFixed(0)
        responseText += `\n\n✓ Analysis Confidence: ${confidence}%`
      }
      
      // Add closing message
      responseText += `\n\n---\nHave any questions about your finances? I'm here to help! 💳`
      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        text: responseText,
        timestamp: new Date()
      }
      console.log('✅ Adding assistant message:', typeof assistantMsg.text === 'string' ? assistantMsg.text.substring(0, 100) : 'message added')
      setMessages(prev => [...prev, assistantMsg])
    } catch (error) {
      console.error('Chat error:', error)
      const errorMsg: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        text: `⚠️ Error: ${error instanceof Error ? error.message : 'Failed to get response'}. Please try again.`,
        timestamp: new Date()
      }
      console.log('❌ Adding error message:', errorMsg.text)
      setMessages(prev => [...prev, errorMsg])
    } finally {
      setIsLoading(false)
    }
  }

  const handleQuickAction = (action: string) => {
    const actions: Record<string, string> = {
      'review': "Review my transactions",
      'analyze': "Analyze my spending",
      'budget': "Budget help",
      'categories': "Show me categories"
    }
    setInput(actions[action] || '')
  }

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-full p-4 shadow-lg hover:shadow-xl transition-all transform hover:scale-110 z-40"
        title="Open AI Assistant"
      >
        <MessageCircle size={24} />
      </button>
    )
  }

  return (
    <div className={`fixed bottom-6 right-6 bg-white rounded-2xl shadow-2xl border border-slate-200 transition-all transform ${
      isMinimized ? 'w-80 h-16' : 'w-96 h-[600px] sm:w-96'
    } flex flex-col z-50`}>
      {/* Header */}
      <div className="bg-gradient-to-r from-purple-600 to-blue-600 text-white p-4 rounded-t-2xl flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageCircle size={20} />
          <h3 className="font-bold text-sm">Finora AI Assistant</h3>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setIsMinimized(!isMinimized)}
            className="hover:bg-white/20 p-1 rounded transition"
          >
            {isMinimized ? <Maximize2 size={18} /> : <Minimize2 size={18} />}
          </button>
          <button onClick={() => setIsOpen(false)} className="hover:bg-white/20 p-1 rounded transition">
            <X size={18} />
          </button>
        </div>
      </div>

      {!isMinimized && (
        <>
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3 bg-slate-50 text-sm">
            {messages.map(msg => (
              <div key={msg.id} className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-xs px-3 py-2 rounded-lg ${
                    msg.type === 'user'
                      ? 'bg-blue-600 text-white rounded-br-none'
                      : 'bg-white border border-slate-200 text-slate-900 rounded-bl-none'
                  }`}
                >
                  <p className="whitespace-pre-wrap">{msg.text}</p>
                  <span className={`text-xs mt-1 block ${
                    msg.type === 'user' ? 'text-blue-100' : 'text-slate-400'
                  }`}>
                    {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white border border-slate-200 rounded-lg rounded-bl-none px-3 py-2 flex items-center gap-2">
                  <Loader size={14} className="animate-spin" />
                  <span>Processing...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick Actions */}
          {messages.length <= 1 && (
            <div className="grid grid-cols-2 gap-2 px-3 py-2 bg-slate-100 border-t border-slate-200">
              <button
                onClick={() => handleQuickAction('review')}
                className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition"
              >
                Review Txns
              </button>
              <button
                onClick={() => handleQuickAction('analyze')}
                className="text-xs px-2 py-1 bg-purple-100 text-purple-700 rounded hover:bg-purple-200 transition"
              >
                Analyze
              </button>
              <button
                onClick={() => handleQuickAction('categories')}
                className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded hover:bg-green-200 transition"
              >
                Categories
              </button>
              <button
                onClick={() => handleQuickAction('budget')}
                className="text-xs px-2 py-1 bg-orange-100 text-orange-700 rounded hover:bg-orange-200 transition"
              >
                Budget
              </button>
            </div>
          )}

          {/* Category Selector for Current Transaction */}
          {transactions.length > 0 && currentTxnIndex < transactions.length && (
            <div className="px-3 py-2 bg-blue-50 border-t border-blue-200 max-h-24 overflow-y-auto">
              <p className="text-xs font-semibold text-blue-900 mb-2">Select or type category:</p>
              <div className="flex flex-wrap gap-1">
                {(transactions[currentTxnIndex].type === 'income' ? INCOME_CATEGORIES : EXPENSE_CATEGORIES).map(cat => (
                  <button
                    key={cat}
                    onClick={() => {
                      setEditingCategory(cat)
                      setInput(cat)
                    }}
                    className={`text-xs px-2 py-1 rounded transition ${
                      editingCategory === cat
                        ? 'bg-blue-600 text-white'
                        : 'bg-white border border-blue-300 text-blue-700 hover:bg-blue-100'
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Input */}
          <div className="p-3 border-t border-slate-200 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && !isLoading && sendMessage()}
              placeholder={transactions.length > 0 && currentTxnIndex < transactions.length ? "Pick a category..." : "Ask me anything..."}
              disabled={isLoading}
              className="flex-1 px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 text-sm disabled:bg-slate-50"
            />
            <button
              onClick={sendMessage}
              disabled={!input.trim() || isLoading}
              className="bg-purple-600 hover:bg-purple-700 text-white px-3 py-2 rounded-lg disabled:opacity-50 transition"
              title="Send"
            >
              <Send size={16} />
            </button>
          </div>
        </>
      )}
    </div>
  )
}

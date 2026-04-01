import React, { useState, useRef, useEffect } from 'react'
import { useAuthStore } from '../store'
import { assistantAPI } from '../api'
import { 
  Sparkles, TrendingUp, AlertCircle, Lightbulb, Copy, Share2, 
  Clock, Check, CheckCircle, ChevronDown, ChevronUp, Minimize2, X
} from 'lucide-react'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  data?: any
  timestamp: Date
  liked?: boolean
  helpful?: boolean
  responseTime?: number
}

export default function FinancialAssistant() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [isOpen, setIsOpen] = useState(false)
  const [activeTab, setActiveTab] = useState<'chat' | 'insights'>('chat')
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [showAllExamples, setShowAllExamples] = useState(false)
  const [copied, setCopied] = useState<string | null>(null)
  const [startTime, setStartTime] = useState<number>(0)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const { token } = useAuthStore()

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSendMessage = async (e: React.FormEvent, preset?: string) => {
    e.preventDefault()
    const text = preset || input
    if (!text.trim() || loading || !token) return

    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date()
    }

    setMessages(p => [...p, userMsg])
    if (!preset) setInput('')
    setLoading(true)
    setStartTime(Date.now())

    try {
      const response = await assistantAPI.sendMessage(text)
      const responseTime = Date.now() - startTime
      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.data?.message || 'Unable to generate response',
        data: response.data,
        timestamp: new Date(),
        responseTime: responseTime
      }
      setMessages(p => [...p, assistantMsg])
    } catch (error) {
      const errorMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: '❌ Error. Please try again.',
        timestamp: new Date()
      }
      setMessages(p => [...p, errorMsg])
    } finally {
      setLoading(false)
    }
  }

  const toggleLike = (id: string) => {
    setMessages(p => p.map(m => m.id === id ? { ...m, liked: !m.liked } : m))
  }

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text)
    setCopied(id)
    setTimeout(() => setCopied(null), 2000)
  }

  const getDynamicSuggestions = () => {
    if (messages.length === 0) {
      return [
        { icon: '💰', text: 'What\'s my spending status?' },
        { icon: '❓', text: 'Ask me anything' },
        { icon: '🎯', text: 'Budget optimization tips' },
      ]
    }
    
    // Show follow-up suggestions based on last message
    return [
      { icon: '🔍', text: 'Tell me more' },
      { icon: '💡', text: 'Give me suggestions' },
      { icon: '📝', text: 'Summary please' },
    ]
  }

  const getResponseQuality = (confidence?: number): { label: string; color: string; icon: any } => {
    if (!confidence) return { label: 'Processing', color: 'gray', icon: Clock }
    if (confidence > 0.85) return { label: 'Excellent', color: 'green', icon: CheckCircle }
    if (confidence > 0.7) return { label: 'Good', color: 'blue', icon: Check }
    if (confidence > 0.5) return { label: 'Fair', color: 'yellow', icon: AlertCircle }
    return { label: 'Low', color: 'red', icon: AlertCircle }
  }

  const getInsightPriority = (insight: any): 'high' | 'medium' | 'low' => {
    if (insight.confidence > 0.8 || insight.type === 'anomaly') return 'high'
    if (insight.confidence > 0.6) return 'medium'
    return 'low'
  }

  if (!token) return null

  const presets = [
    { icon: '💰', text: 'What\'s my spending status?' },
    { icon: '�', text: 'Where did my money go?' },
    { icon: '💵', text: 'How much have I spent?' },
    { icon: '⚠️', text: 'Am I overspending?' },
    { icon: '📊', text: 'Show spending by category' },
    { icon: '💡', text: 'How can I save money?' },
    { icon: '📈', text: 'What\'s my spending trend?' },
    { icon: '🔮', text: 'What will I spend by month end?' },
    { icon: '🛡️', text: 'What are my financial risks?' },
    { icon: '🔍', text: 'Are there any unusual spending patterns?' }
  ]

  return (
    <div className="fixed bottom-20 right-4 w-full max-w-md bg-white rounded-2xl shadow-2xl border border-gray-200 overflow-hidden z-50 transition-all duration-300"
         style={{ height: isOpen ? '700px' : 'auto', visibility: 'visible' }}>
      
      {/* Header with Controls */}
      <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3 flex-1 cursor-pointer hover:opacity-90 transition" onClick={() => setIsOpen(!isOpen)}>
            <div className="w-10 h-10 bg-white/20 rounded-lg flex items-center justify-center text-lg animate-pulse">🤖</div>
            <div>
              <h3 className="font-bold text-lg">Finora AI</h3>
              <p className="text-xs text-purple-100">Financial Intelligence</p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <span className="inline-flex items-center justify-center px-2 py-1 bg-white/20 rounded-full text-xs font-bold">
                {messages.length}
              </span>
            )}
            
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="p-1.5 hover:bg-white/20 rounded transition"
              title={isOpen ? 'Minimize' : 'Expand'}>
              {isOpen ? <ChevronDown className="w-5 h-5" /> : <ChevronUp className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {isOpen && (
        <>
          {/* Tabs */}
          <div className="flex border-b border-gray-200 bg-gray-50">
            <button
              onClick={() => setActiveTab('chat')}
              className={`flex-1 py-3 font-semibold transition text-sm ${
                activeTab === 'chat'
                  ? 'text-indigo-600 border-b-2 border-indigo-600 bg-white'
                  : 'text-gray-600 hover:text-gray-800'
              }`}>
              💬 Chat
            </button>
            <button
              onClick={() => setActiveTab('insights')}
              className={`flex-1 py-3 font-semibold transition text-sm ${
                activeTab === 'insights'
                  ? 'text-indigo-600 border-b-2 border-indigo-600 bg-white'
                  : 'text-gray-600 hover:text-gray-800'
              }`}>
              📊 Insights
            </button>
          </div>

          {/* Content */}
          {activeTab === 'chat' ? (
            <>
              {/* Messages */}
              <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gradient-to-b from-gray-50 to-white"
                   style={{ height: '450px' }}>
                
                {messages.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-center animate-fadeIn">
                    <div className="text-6xl mb-4 animate-bounce">💼</div>
                    <h3 className="text-lg font-bold text-gray-800 mb-2">Welcome to Finora AI</h3>
                    <p className="text-sm text-gray-500 mb-6 max-w-xs">
                      Your personal AI assistant. Ask about finances, get advice, or chat about anything!
                    </p>
                    
                    {/* Quick Tips */}
                    <div className="w-full mb-4 px-2">
                      <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg p-3 border border-blue-200">
                        <p className="text-xs font-bold text-blue-900 mb-2">💡 Pro Tips:</p>
                        <ul className="text-xs text-blue-800 space-y-1 text-left">
                          <li>✓ Ask about your finances</li>
                          <li>✓ Get general advice or info</li>
                          <li>✓ Natural conversation supported</li>
                        </ul>
                      </div>
                    </div>

                    <div className="space-y-3 text-left w-full px-2">
                      <p className="text-xs font-semibold text-gray-600 px-2">📝 Example questions you can ask:</p>
                      <div className="grid grid-cols-1 gap-2 max-h-48 overflow-y-auto">
                        {presets.map((preset, i) => (
                          <button
                            key={i}
                            onClick={(e) => handleSendMessage(e as any, preset.text)}
                            className="text-left px-3 py-2 text-xs bg-white hover:bg-indigo-50 border border-gray-200 hover:border-indigo-400 rounded-lg transition transform hover:scale-105 text-gray-700 hover:text-indigo-600 font-medium shadow-sm hover:shadow-md">
                            <span className="text-sm mr-2">{preset.icon}</span>{preset.text}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <>
                    {messages.map((msg, idx) => {
                      const quality = msg.role === 'assistant' ? getResponseQuality(msg.data?.confidence) : null
                      return (
                        <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-slideIn`}>
                          <div className={`max-w-xs px-4 py-3 rounded-xl transition-all hover:shadow-md ${
                            msg.role === 'user'
                              ? 'bg-gradient-to-br from-indigo-600 to-purple-600 text-white rounded-br-none shadow-md'
                              : 'bg-gray-100 text-gray-900 rounded-bl-none border border-gray-300 shadow-sm'
                          }`}>
                            <div className="text-sm leading-relaxed">{msg.content}</div>
                            
                            {msg.data && msg.role === 'assistant' && (
                              <div className="mt-3 space-y-2 border-t border-current border-opacity-20 pt-2">
                                {msg.data.insights?.length > 0 && (
                                  <div className="bg-opacity-20 bg-blue-500 p-2 rounded flex items-start gap-2">
                                    <TrendingUp className="w-4 h-4 flex-shrink-0 mt-0.5" />
                                    <span className="text-xs font-semibold">{msg.data.insights.length} insights</span>
                                  </div>
                                )}
                                {msg.data.recommendations?.length > 0 && (
                                  <div className="bg-opacity-20 bg-orange-500 p-2 rounded flex items-start gap-2">
                                    <Lightbulb className="w-4 h-4 flex-shrink-0 mt-0.5" />
                                    <span className="text-xs font-semibold">{msg.data.recommendations.length} actions</span>
                                  </div>
                                )}
                                {msg.data.confidence && (
                                  <div className="text-opacity-80 flex items-center gap-2 text-xs bg-opacity-10 bg-green-500 px-2 py-1 rounded">
                                    {quality && <quality.icon className="w-3 h-3" />}
                                    <span>{quality?.label}</span>
                                  </div>
                                )}
                              </div>
                            )}
                            
                            <div className="flex items-center justify-between mt-2 text-xs opacity-60">
                              <span>{msg.timestamp.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}</span>
                              {msg.responseTime && msg.role === 'assistant' && (
                                <span className="flex items-center gap-1">
                                  <Clock className="w-3 h-3" />
                                  {(msg.responseTime / 1000).toFixed(1)}s
                                </span>
                              )}
                            </div>
                          </div>

                          {msg.role === 'assistant' && (
                            <div className="ml-2 mt-1 flex gap-1 opacity-0 hover:opacity-100 transition-opacity group">
                              <button
                                onClick={() => toggleLike(msg.id)}
                                className="text-lg hover:scale-110 transition transform"
                                title="Mark as helpful">
                                {msg.liked ? '❤️' : '🤍'}
                              </button>
                              <button
                                onClick={() => copyToClipboard(msg.content, msg.id)}
                                className="text-lg hover:scale-110 transition transform"
                                title="Copy">
                                {copied === msg.id ? '✓' : <Copy className="w-4 h-4" />}
                              </button>
                              <button
                                onClick={() => alert('Share feature coming soon!')}
                                className="text-lg hover:scale-110 transition transform"
                                title="Share">
                                <Share2 className="w-4 h-4" />
                              </button>
                            </div>
                          )}
                        </div>
                      )
                    })}

                    {loading && (
                      <div className="flex justify-start animate-slideIn">
                        <div className="bg-gray-100 px-4 py-3 rounded-xl rounded-bl-none border border-gray-300 shadow-sm">
                          <div className="flex gap-1.5">
                            <div className="w-2 h-2 bg-indigo-600 rounded-full animate-bounce"></div>
                            <div className="w-2 h-2 bg-indigo-600 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                            <div className="w-2 h-2 bg-indigo-600 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                          </div>
                        </div>
                      </div>
                    )}

                    <div ref={messagesEndRef} />
                  </>
                )}
              </div>

              {/* Suggestions Bar */}
              {messages.length > 0 && !loading && (
                <div>
                  {/* All Preset Examples - Collapsible (appears ABOVE suggestions) */}
                  {showAllExamples && (
                    <div className="px-4 py-3 border-t border-gray-200 bg-white overflow-y-auto" style={{ maxHeight: '200px' }}>
                      <p className="text-xs font-bold text-gray-600 mb-3">💡 All available questions:</p>
                      <div className="grid grid-cols-1 gap-2">
                        {presets.map((preset, i) => (
                          <button
                            key={i}
                            onClick={(e) => {
                              handleSendMessage(e as any, preset.text)
                              setShowAllExamples(false)
                            }}
                            className="text-left px-3 py-1.5 text-xs bg-gradient-to-r from-indigo-50 to-purple-50 hover:from-indigo-100 hover:to-purple-100 border border-indigo-200 hover:border-indigo-400 rounded transition text-gray-700 hover:text-indigo-600 font-medium whitespace-normal">
                            <span className="text-sm">{preset.icon}</span> {preset.text}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Follow-up Suggestions */}
                  <div className="px-4 py-2 border-t border-gray-200 bg-gray-50 flex gap-2 overflow-x-auto">
                    {getDynamicSuggestions().map((s, i) => (
                      <button
                        key={i}
                        onClick={(e) => {
                          handleSendMessage(e as any, s.text)
                          setShowSuggestions(false)
                        }}
                        className="flex-shrink-0 px-3 py-1.5 text-xs bg-white hover:bg-indigo-50 border border-gray-300 hover:border-indigo-400 rounded-full transition text-gray-600 hover:text-indigo-600 font-medium whitespace-nowrap hover:shadow-sm">
                        {s.icon} {s.text}
                      </button>
                    ))}
                    <button
                      onClick={() => setShowAllExamples(!showAllExamples)}
                      className="flex-shrink-0 px-3 py-1.5 text-xs bg-indigo-100 hover:bg-indigo-200 border border-indigo-300 rounded-full transition text-indigo-700 hover:text-indigo-900 font-medium whitespace-nowrap hover:shadow-sm">
                      {showAllExamples ? '▲ Hide' : '▼ View Examples'}
                    </button>
                  </div>
                </div>
              )}

              {/* Input with Enhanced Styling */}
              <form onSubmit={handleSendMessage} className="border-t border-gray-200 p-3 bg-white flex gap-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask me anything..."
                  disabled={loading}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:border-transparent disabled:bg-gray-100 text-sm transition-all"
                />
                <button
                  type="submit"
                  disabled={loading || !input.trim()}
                  className="bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:from-gray-300 disabled:to-gray-300 text-white px-4 py-2 rounded-lg transition font-medium hover:shadow-lg transform hover:scale-105 disabled:transform-none">
                  {loading ? '⏳' : '✈️'}
                </button>
              </form>
            </>
          ) : (
            /* Insights Tab - Enhanced */
            <div className="p-4 overflow-y-auto" style={{ height: '500px' }}>
              {messages.filter(m => m.role === 'assistant' && m.data).length === 0 ? (
                <div className="h-full flex items-center justify-center text-center text-gray-500 animate-fadeIn">
                  <div>
                    <p className="text-5xl mb-4">📊</p>
                    <p className="text-sm font-medium">Chat first to see insights</p>
                    <p className="text-xs text-gray-400 mt-2">Ask questions to generate personalized insights</p>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  {messages.filter(m => m.role === 'assistant' && m.data).map((msg) => (
                    <div key={msg.id} className="bg-gradient-to-br from-indigo-50 to-purple-50 border border-indigo-200 rounded-lg p-4 hover:shadow-md transition transform hover:scale-102">
                      <div className="flex items-center justify-between mb-3">
                        <p className="text-xs font-semibold text-indigo-700 bg-indigo-100 px-2 py-1 rounded-full">
                          {msg.timestamp.toLocaleTimeString()}
                        </p>
                        {msg.data.confidence && (
                          <div className="flex items-center gap-1">
                            <span className={`text-xs font-bold ${msg.data.confidence > 0.8 ? 'text-green-600' : msg.data.confidence > 0.5 ? 'text-yellow-600' : 'text-orange-600'}`}>
                              {(msg.data.confidence * 100).toFixed(0)}%
                            </span>
                            <Sparkles className="w-3 h-3 text-indigo-600" />
                          </div>
                        )}
                      </div>
                      
                      {msg.data.insights?.length > 0 && (
                        <div className="mb-3">
                          <div className="flex items-center gap-2 mb-2">
                            <TrendingUp className="w-4 h-4 text-indigo-600" />
                            <p className="text-xs font-bold text-gray-700">Key Insights</p>
                          </div>
                          <div className="space-y-1">
                            {msg.data.insights.slice(0, 3).map((insight: any, i: number) => (
                              <div key={i} className="text-xs text-gray-600 ml-6 p-2 bg-white rounded border-l-2 border-indigo-300">
                                <span className="font-semibold text-indigo-700">{insight.title}</span>
                                {insight.description && <p className="text-gray-500 mt-0.5">{insight.description}</p>}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                      
                      {msg.data.recommendations?.length > 0 && (
                        <div className="mb-3">
                          <div className="flex items-center gap-2 mb-2">
                            <Lightbulb className="w-4 h-4 text-orange-600" />
                            <p className="text-xs font-bold text-gray-700">Recommendations</p>
                          </div>
                          <div className="space-y-1">
                            {msg.data.recommendations.slice(0, 2).map((rec: any, i: number) => (
                              <div key={i} className="text-xs text-gray-600 ml-6 p-2 bg-white rounded border-l-2 border-orange-300">
                                <span className="font-semibold text-orange-700">{rec.title}</span>
                                {rec.monthly_savings && <p className="text-green-600 font-bold mt-0.5">Save ₹{Math.round(rec.monthly_savings)}/month</p>}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {msg.data.confidence && (
                        <div className="pt-3 border-t border-indigo-200">
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-600">Confidence:</span>
                            <div className="flex-1 bg-gray-300 rounded-full h-2">
                              <div
                                className="bg-gradient-to-r from-indigo-600 to-purple-600 h-2 rounded-full transition-all duration-500"
                                style={{ width: `${msg.data.confidence * 100}%` }}
                              />
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  )
}

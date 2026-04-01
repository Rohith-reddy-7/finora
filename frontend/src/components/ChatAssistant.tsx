import React, { useState, useRef, useEffect } from 'react'
import { useAuthStore } from '../store'
import { assistantAPI } from '../api'

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  data?: any
}

interface AssistantData {
  intent?: string
  confidence?: number
  entities?: any
  insights?: string[]
  recommendations?: string[]
  suggestions?: string[]
  anomalies?: any[]
  sentiment?: 'positive' | 'neutral' | 'concerning'
  financial_health?: 'excellent' | 'good' | 'fair' | 'poor'
}

const QUICK_ACTIONS = [
  { icon: '💰', label: 'Spending', prompt: 'How am I spending this month?' },
  { icon: '📊', label: 'Insights', prompt: 'Give me insights about my finances' },
  { icon: '🎯', label: 'Budget', prompt: 'Give me personalized budget tips' },
  { icon: '📈', label: 'Predict', prompt: 'What are my financial predictions?' },
  { icon: '⚠️', label: 'Anomalies', prompt: 'Are there any unusual transactions?' },
  { icon: '🎓', label: 'Learning', prompt: 'Teach me about financial planning' }
]

export default function ChatAssistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [isOpen, setIsOpen] = useState(false)
  const [isListening, setIsListening] = useState(false)
  const [conversationHistory, setConversationHistory] = useState<string[]>([])
  const [notification, setNotification] = useState<{ type: string; message: string } | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const { token } = useAuthStore()

  // Initialize speech recognition if available
  const SpeechRecognition = window.SpeechRecognition || (window as any).webkitSpeechRecognition
  const recognitionRef = useRef<any>(null)

  if (SpeechRecognition && !recognitionRef.current) {
    recognitionRef.current = new SpeechRecognition()
    recognitionRef.current.continuous = false
    recognitionRef.current.onstart = () => setIsListening(true)
    recognitionRef.current.onend = () => setIsListening(false)
    recognitionRef.current.onresult = (event: any) => {
      const transcript = Array.from(event.results)
        .map((result: any) => result[0].transcript)
        .join('')
      setInput(transcript)
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, loading])

  const handleSendMessage = async (e: React.FormEvent, messageText?: string) => {
    e.preventDefault()
    const textToSend = messageText || input
    if (!textToSend.trim() || loading || !token) return

    // Add to conversation history
    setConversationHistory(prev => [...prev, textToSend])

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: textToSend,
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    if (!messageText) setInput('')
    setLoading(true)

    try {
      const response = await assistantAPI.sendMessage(textToSend)
      const content = response.data?.message || 'No response'
      const data: AssistantData = response.data

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content,
        timestamp: new Date(),
        data
      }

      setMessages(prev => [...prev, assistantMessage])

      // Show notification for important findings
      if (data.sentiment === 'concerning') {
        showNotification('warning', '⚠️ Concerning financial trend detected!')
      } else if (data.recommendations && data.recommendations.length > 0) {
        showNotification('info', '💡 New recommendations available')
      }

      // Text-to-speech for response
      if ('speechSynthesis' in window) {
        const utterance = new SpeechSynthesisUtterance(content)
        utterance.rate = 0.9
        window.speechSynthesis.speak(utterance)
      }
    } catch (error) {
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: '❌ Error communicating with assistant. Please try again.',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
      showNotification('error', 'Failed to process your message')
    } finally {
      setLoading(false)
    }
  }

  const showNotification = (type: string, message: string) => {
    setNotification({ type, message })
    setTimeout(() => setNotification(null), 4000)
  }

  const toggleListening = () => {
    if (recognitionRef.current) {
      if (isListening) {
        recognitionRef.current.stop()
      } else {
        recognitionRef.current.start()
      }
    }
  }

  const handleQuickAction = (prompt: string) => {
    const form = { preventDefault: () => {} } as any
    handleSendMessage(form, prompt)
  }

  // Sentiment color mapping
  const getSentimentColor = (sentiment?: string) => {
    switch (sentiment) {
      case 'positive':
        return 'bg-green-50 border-green-200'
      case 'concerning':
        return 'bg-red-50 border-red-200'
      default:
        return 'bg-blue-50 border-blue-200'
    }
  }

  // Financial health emoji
  const getHealthEmoji = (health?: string) => {
    switch (health) {
      case 'excellent':
        return '🌟'
      case 'good':
        return '👍'
      case 'fair':
        return '⚠️'
      case 'poor':
        return '🚨'
      default:
        return '📊'
    }
  }

  if (!token) return null

  return (
    <div className="fixed bottom-4 right-4 w-96 flex flex-col bg-white rounded-xl shadow-2xl border border-gray-200 z-50 overflow-hidden" 
         style={{ height: isOpen ? '650px' : 'auto' }}>
      {/* Notification */}
      {notification && (
        <div className={`px-4 py-2 text-sm font-medium text-white animate-slide-in ${
          notification.type === 'error' ? 'bg-red-500' :
          notification.type === 'warning' ? 'bg-yellow-500' :
          'bg-green-500'
        }`}>
          {notification.message}
        </div>
      )}

      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white px-4 py-3 flex justify-between items-center cursor-pointer hover:shadow-lg transition"
           onClick={() => setIsOpen(!isOpen)}>
        <div className="flex items-center gap-3">
          <span className="text-2xl animate-pulse">🤖</span>
          <div>
            <h3 className="font-bold text-sm">Finora Assistant</h3>
            <p className="text-xs text-blue-100">AI Financial Companion</p>
          </div>
        </div>
        <span className="text-lg">{isOpen ? '−' : '_'}</span>
      </div>

      {isOpen && (
        <>
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 bg-gradient-to-b from-gray-50 to-white space-y-3">
            {messages.length === 0 && (
              <div className="text-center text-gray-600 py-8 space-y-4">
                <p className="text-4xl animate-bounce">👋</p>
                <p className="text-sm font-semibold">Welcome to Finora!</p>
                <p className="text-xs text-gray-500">Your intelligent financial companion</p>
                
                <div className="grid grid-cols-2 gap-2 mt-4">
                  {QUICK_ACTIONS.map((action, i) => (
                    <button
                      key={i}
                      onClick={() => handleQuickAction(action.prompt)}
                      className="p-3 bg-gradient-to-br from-blue-50 to-purple-50 hover:from-blue-100 hover:to-purple-100 rounded-lg transition transform hover:scale-105 flex flex-col items-center gap-1 border border-blue-200 hover:border-blue-400"
                    >
                      <span className="text-2xl">{action.icon}</span>
                      <span className="text-xs font-semibold text-gray-700">{action.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg) => (
              <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}>
                {msg.role === 'assistant' ? (
                  <div className="max-w-xs space-y-2">
                    {/* Main Message */}
                    <div className={`px-4 py-3 rounded-lg border ${getSentimentColor(msg.data?.sentiment)} text-gray-900`}>
                      <p className="text-sm break-words font-medium">{msg.content}</p>
                      <p className="text-xs opacity-60 mt-1">{msg.timestamp.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}</p>
                    </div>

                    {/* Sentiment & Financial Health Card */}
                    {(msg.data?.sentiment || msg.data?.financial_health) && (
                      <div className="bg-white border border-gray-200 rounded-lg p-3 space-y-2">
                        {msg.data?.sentiment && (
                          <div className="flex items-center gap-2 text-xs">
                            <span>📈 Sentiment:</span>
                            <span className={`px-2 py-1 rounded-full font-semibold ${
                              msg.data.sentiment === 'concerning' ? 'bg-red-100 text-red-700' :
                              msg.data.sentiment === 'positive' ? 'bg-green-100 text-green-700' :
                              'bg-blue-100 text-blue-700'
                            }`}>
                              {msg.data.sentiment.charAt(0).toUpperCase() + msg.data.sentiment.slice(1)}
                            </span>
                          </div>
                        )}
                        {msg.data?.financial_health && (
                          <div className="flex items-center gap-2 text-xs">
                            <span>{getHealthEmoji(msg.data.financial_health)} Health:</span>
                            <span className={`px-2 py-1 rounded-full font-semibold ${
                              msg.data.financial_health === 'excellent' ? 'bg-green-100 text-green-700' :
                              msg.data.financial_health === 'good' ? 'bg-blue-100 text-blue-700' :
                              msg.data.financial_health === 'fair' ? 'bg-yellow-100 text-yellow-700' :
                              'bg-red-100 text-red-700'
                            }`}>
                              {msg.data.financial_health.charAt(0).toUpperCase() + msg.data.financial_health.slice(1)}
                            </span>
                          </div>
                        )}
                        {msg.data?.confidence && (
                          <div className="text-xs text-gray-600">
                            🎯 Confidence: {(msg.data.confidence * 100).toFixed(0)}%
                          </div>
                        )}
                      </div>
                    )}

                    {/* Insights Card */}
                    {msg.data?.insights && msg.data.insights.length > 0 && (
                      <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                        <p className="text-xs font-bold text-blue-900 mb-2 flex items-center gap-1">
                          📊 Insights ({msg.data.insights.length})
                        </p>
                        <div className="space-y-1">
                          {msg.data.insights.slice(0, 3).map((insight: string, i: number) => (
                            <p key={i} className="text-xs text-blue-800 leading-relaxed">• {insight}</p>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Recommendations Card */}
                    {msg.data?.recommendations && msg.data.recommendations.length > 0 && (
                      <div className="bg-green-50 border border-green-200 rounded-lg p-3">
                        <p className="text-xs font-bold text-green-900 mb-2 flex items-center gap-1">
                          💡 Recommendations ({msg.data.recommendations.length})
                        </p>
                        <div className="space-y-1">
                          {msg.data.recommendations.slice(0, 3).map((rec: string, i: number) => (
                            <button
                              key={i}
                              onClick={() => handleQuickAction(rec)}
                              className="w-full text-left text-xs text-green-800 hover:bg-green-100 p-1 rounded transition"
                            >
                              ✓ {rec}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Anomalies Card */}
                    {msg.data?.anomalies && msg.data.anomalies.length > 0 && (
                      <div className="bg-orange-50 border border-orange-200 rounded-lg p-3">
                        <p className="text-xs font-bold text-orange-900 mb-2 flex items-center gap-1">
                          ⚠️ Anomalies Detected ({msg.data.anomalies.length})
                        </p>
                        <div className="space-y-1">
                          {msg.data.anomalies.slice(0, 2).map((anom: any, i: number) => (
                            <p key={i} className="text-xs text-orange-800">
                              • {typeof anom === 'string' ? anom : anom.description || 'Unusual transaction detected'}
                            </p>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Follow-up Suggestions */}
                    {msg.data?.suggestions && msg.data.suggestions.length > 0 && (
                      <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
                        <p className="text-xs font-bold text-purple-900 mb-2">💬 You can also ask:</p>
                        <div className="space-y-1 flex flex-wrap gap-1">
                          {msg.data.suggestions.slice(0, 2).map((sugg: string, i: number) => (
                            <button
                              key={i}
                              onClick={() => handleQuickAction(sugg)}
                              className="text-xs bg-white border border-purple-300 text-purple-700 px-2 py-1 rounded hover:bg-purple-100 transition"
                            >
                              {sugg}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="max-w-xs px-4 py-2 rounded-lg bg-blue-600 text-white rounded-br-none">
                    <p className="text-sm break-words font-medium">{msg.content}</p>
                    <p className="text-xs opacity-70 mt-1">{msg.timestamp.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}</p>
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex justify-start animate-fade-in">
                <div className="bg-blue-50 border border-blue-200 px-4 py-3 rounded-lg rounded-bl-none">
                  <div className="flex items-center gap-2">
                    <div className="flex gap-1">
                      <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                      <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                    </div>
                    <span className="text-xs text-blue-600 font-medium ml-2">Analyzing...</span>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <form onSubmit={handleSendMessage} className="border-t border-gray-200 p-3 bg-white space-y-2">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask anything about your finances..."
                disabled={loading}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-600 disabled:bg-gray-100 text-sm"
              />
              <button
                type="button"
                onClick={toggleListening}
                className={`px-3 py-2 rounded-lg transition text-sm font-medium ${
                  isListening
                    ? 'bg-red-600 hover:bg-red-700 text-white'
                    : 'bg-gray-200 hover:bg-gray-300 text-gray-700'
                }`}
                title={isListening ? 'Stop listening' : 'Start voice input'}
              >
                {isListening ? '🎤' : '🎙️'}
              </button>
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white px-4 py-2 rounded-lg transition text-sm font-medium"
              >
                {loading ? '...' : '→'}
              </button>
            </div>
            {SpeechRecognition && (
              <p className="text-xs text-gray-500 text-center">💡 Click the mic icon to use voice input</p>
            )}
          </form>
        </>
      )}

      <style>{`
        @keyframes fade-in {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes slide-in {
          from { transform: translateX(100%); }
          to { transform: translateX(0); }
        }
        .animate-fade-in {
          animation: fade-in 0.3s ease-out;
        }
        .animate-slide-in {
          animation: slide-in 0.3s ease-out;
        }
      `}</style>
    </div>
  )
}

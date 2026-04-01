import React, { useState, useEffect, useRef } from 'react';
import {
  Send,
  Menu,
  X,
  AlertCircle,
  CheckCircle,
  MessageCircle,
  Lightbulb,
  TrendingUp,
  BarChart3,
} from 'lucide-react';
import { assistantAPI } from '../api';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

interface QuickAction {
  id: string;
  label: string;
  description: string;
  action: string;
  priority?: 'high' | 'normal';
}

interface AssistantResponse {
  message: string;
  intent: string;
  confidence: number;
  action_type: string;
  data: Record<string, any>;
  suggestions: any[];
  alerts: any[];
  requires_action: boolean;
}

export default function AssistantPanel() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [quickActions, setQuickActions] = useState<QuickAction[]>([]);
  const [notifications, setNotifications] = useState<any>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load quick actions on mount
  useEffect(() => {
    loadQuickActions();
    checkNotifications();
    loadConversationHistory();
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadQuickActions = async () => {
    try {
      const response = await assistantAPI.getQuickActions();
      setQuickActions(response.data.actions || []);
    } catch (error) {
      console.error('Error loading quick actions:', error);
    }
  };

  const checkNotifications = async () => {
    try {
      const response = await assistantAPI.getNotifications();
      if (response.data.has_notifications) {
        setNotifications(response.data.notification);
      }
    } catch (error) {
      console.error('Error checking notifications:', error);
    }
  };

  const loadConversationHistory = async () => {
    try {
      const response = await assistantAPI.getConversationHistory(20);
      if (response.data.messages) {
        setMessages(response.data.messages as Message[]);
      }
    } catch (error) {
      console.error('Error loading history:', error);
    }
  };

  const sendMessage = async (text: string = inputValue) => {
    if (!text.trim()) return;

    // Add user message
    const userMessage: Message = {
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await assistantAPI.sendMessage(text);

      if (response.data.response) {
        const assistantMessage: Message = {
          role: 'assistant',
          content: response.data.response.message,
          timestamp: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMessage]);

        // Update quick actions based on response
        if (response.data.response.suggestions) {
          // Convert suggestions to quick actions
          await loadQuickActions();
        }
      }
    } catch (error: any) {
      console.error('Error sending message:', error);
      const errorMessage = error.response?.data?.detail || 'Sorry, I encountered an error. Please try again.';
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: errorMessage,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickAction = (action: QuickAction) => {
    sendMessage(action.action);
  };

  // Toggle button (floating)
  if (!isOpen) {
    return (
      <div className="fixed bottom-6 right-6 z-50">
        {notifications && (
          <div
            className="mb-3 bg-red-900/30 border border-red-500/50 rounded-lg p-3 w-80 cursor-pointer hover:bg-red-900/40 transition"
            onClick={() => {
              setIsOpen(true);
              // Focus the panel so notification is visible
            }}
          >
            <div className="flex items-start gap-2">
              <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-red-300 text-sm font-semibold">
                  {notifications.message}
                </p>
                <p className="text-red-200 text-xs mt-1">Click to view details</p>
              </div>
            </div>
          </div>
        )}

        <button
          onClick={() => setIsOpen(true)}
          className="w-16 h-16 rounded-full bg-gradient-to-br from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white shadow-lg hover:shadow-2xl transition-all flex items-center justify-center"
        >
          <MessageCircle className="w-7 h-7" />
        </button>
      </div>
    );
  }

  // Chat panel (open)
  return (
    <div className="fixed bottom-6 right-6 z-50 w-96 h-[600px] bg-slate-900 border border-blue-500/30 rounded-lg shadow-2xl flex flex-col backdrop-blur-md">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-blue-500/20">
        <div className="flex items-center gap-2">
          <Lightbulb className="w-5 h-5 text-yellow-400" />
          <h3 className="font-bold text-white">Finora Assistant</h3>
          <span className="text-xs bg-green-900/50 text-green-300 px-2 py-1 rounded">
            Online
          </span>
        </div>
        <button
          onClick={() => setIsOpen(false)}
          className="p-1 hover:bg-slate-800 rounded transition"
        >
          <X className="w-5 h-5 text-gray-400" />
        </button>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center">
            <MessageCircle className="w-12 h-12 text-blue-400 mb-2 opacity-50" />
            <p className="text-gray-400 text-sm mb-6">
              Hi! I'm your financial assistant. How can I help today?
            </p>

            {/* Quick Actions Grid */}
            <div className="w-full space-y-2">
              {quickActions.slice(0, 3).map((action) => (
                <button
                  key={action.id}
                  onClick={() => handleQuickAction(action)}
                  className={`w-full text-left p-3 rounded-lg transition ${
                    action.priority === 'high'
                      ? 'bg-orange-900/30 border border-orange-500/50 hover:bg-orange-900/40'
                      : 'bg-slate-800/50 border border-blue-500/20 hover:bg-slate-800'
                  }`}
                >
                  <p className="text-sm font-semibold text-white">{action.label}</p>
                  <p className="text-xs text-gray-400 mt-1">{action.description}</p>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-xs px-4 py-3 rounded-lg ${
                    msg.role === 'user'
                      ? 'bg-blue-600 text-white rounded-br-none'
                      : 'bg-slate-800 text-gray-100 rounded-bl-none border border-blue-500/30'
                  }`}
                >
                  {/* Render markdown-like formatting */}
                  <div className="text-sm whitespace-pre-wrap break-words">
                    {msg.content.split('\n').map((line, i) => {
                      // Bold text
                      const boldMatch = line.match(/\*\*(.*?)\*\*/g);
                      if (boldMatch) {
                        let formattedLine = line;
                        boldMatch.forEach(match => {
                          const text = match.replace(/\*\*/g, '');
                          formattedLine = formattedLine.replace(match, text);
                        });
                        return (
                          <div key={i} className={boldMatch.length > 0 ? 'font-bold mt-1' : ''}>
                            {formattedLine}
                          </div>
                        );
                      }
                      // Italic text
                      if (line.includes('*')) {
                        return <div key={i} className="italic opacity-90">{line.replace(/\*/g, '')}</div>;
                      }
                      // Progress bars
                      if (line.includes('█')) {
                        return (
                          <div key={i} className="font-mono text-xs my-1 bg-slate-700/50 p-1 rounded">
                            {line}
                          </div>
                        );
                      }
                      return <div key={i}>{line}</div>;
                    })}
                  </div>
                  <p className="text-xs opacity-60 mt-2">
                    {new Date(msg.timestamp).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-slate-800 text-gray-100 px-4 py-2 rounded-lg border border-blue-500/30">
                  <p className="text-sm">✨ Thinking...</p>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input Area */}
      <div className="p-4 border-t border-blue-500/20 space-y-3">
        {/* Quick Actions Horizontal */}
        {messages.length > 0 && (
          <div className="flex gap-2 overflow-x-auto pb-2">
            {quickActions.slice(0, 3).map((action) => (
              <button
                key={action.id}
                onClick={() => handleQuickAction(action)}
                className="flex-shrink-0 text-xs bg-slate-800 hover:bg-slate-700 text-gray-300 px-3 py-1 rounded-full border border-blue-500/20 transition whitespace-nowrap"
              >
                {action.label}
              </button>
            ))}
          </div>
        )}

        {/* Input Field */}
        <div className="flex gap-2">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
              }
            }}
            placeholder="Ask me anything..."
            className="flex-1 bg-slate-800 border border-blue-500/30 rounded-lg px-3 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500/60 text-sm"
            disabled={isLoading}
          />
          <button
            onClick={() => sendMessage()}
            disabled={isLoading || !inputValue.trim()}
            className="bg-blue-600 hover:bg-blue-700 disabled:bg-slate-700 text-white px-3 py-2 rounded-lg transition flex items-center justify-center"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-gray-500 text-center">
          💡 Shift+Enter for multiline • Available 24/7
        </p>
      </div>
    </div>
  );
}

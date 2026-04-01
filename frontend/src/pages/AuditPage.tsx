import { useEffect, useState } from 'react'
import { useAuthStore } from '../store'
import api from '../api'

interface LoginLog {
  id: number
  client_ip: string
  user_agent: string
  created_at: string
}

interface ActivityLog {
  id: number
  event_type: string
  method: string
  endpoint: string
  status_code: number
  client_ip: string
  response_time_ms: number
  created_at: string
  description: string
}

export default function AuditPage() {
  const user = useAuthStore((state) => state.user)
  const [logins, setLogins] = useState<LoginLog[]>([])
  const [activity, setActivity] = useState<ActivityLog[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [activeTab, setActiveTab] = useState<'logins' | 'activity'>('logins')

  useEffect(() => {
    loadAuditData()
  }, [])

  const loadAuditData = async () => {
    setLoading(true)
    setError('')
    try {
      const [loginsRes, activityRes] = await Promise.all([
        api.get('/admin/audit/my-logins'),
        api.get('/admin/audit/my-activity')
      ])
      setLogins(loginsRes.data.logins || [])
      setActivity(activityRes.data.logs || [])
    } catch (err: any) {
      console.error('Failed to load audit data:', err)
      setError(err.response?.data?.detail || 'Failed to load audit data')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Security & Audit</h1>
        <p className="text-gray-500 mt-2">View your login history and account activity</p>
      </div>

      {error && (
        <div className="card mb-8 bg-red-50 border border-red-200">
          <p className="text-red-800">{error}</p>
          <button
            onClick={loadAuditData}
            className="mt-2 text-red-700 underline text-sm"
          >
            Retry
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex space-x-4 mb-6 border-b border-gray-200">
        <button
          onClick={() => setActiveTab('logins')}
          className={`px-4 py-2 font-medium border-b-2 transition ${
            activeTab === 'logins'
              ? 'border-finora-600 text-finora-600'
              : 'border-transparent text-gray-600 hover:text-gray-900'
          }`}
        >
          Login History ({logins.length})
        </button>
        <button
          onClick={() => setActiveTab('activity')}
          className={`px-4 py-2 font-medium border-b-2 transition ${
            activeTab === 'activity'
              ? 'border-finora-600 text-finora-600'
              : 'border-transparent text-gray-600 hover:text-gray-900'
          }`}
        >
          Activity Log ({activity.length})
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin w-8 h-8 border-4 border-finora-600 border-t-transparent rounded-full"></div>
        </div>
      ) : activeTab === 'logins' ? (
        <div className="space-y-3">
          {logins.length === 0 ? (
            <div className="card text-center py-12">
              <p className="text-gray-500">No login history available</p>
            </div>
          ) : (
            logins.map((login) => (
              <div key={login.id} className="card">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      <span className="inline-block px-3 py-1 bg-green-100 text-green-800 rounded-full text-sm font-medium">
                        ✓ Successful Login
                      </span>
                      <span className="text-sm text-gray-500">
                        {new Date(login.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="mt-3 space-y-1">
                      <p className="text-sm text-gray-600">
                        <strong>IP Address:</strong> {login.client_ip || 'Unknown'}
                      </p>
                      <p className="text-sm text-gray-600">
                        <strong>Device:</strong> {login.user_agent ? login.user_agent.substring(0, 50) + '...' : 'Unknown'}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {activity.length === 0 ? (
            <div className="card text-center py-12">
              <p className="text-gray-500">No activity log available</p>
            </div>
          ) : (
            activity.map((log) => (
              <div key={log.id} className="card">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
                        log.status_code >= 200 && log.status_code < 300
                          ? 'bg-green-100 text-green-800'
                          : log.status_code >= 400
                          ? 'bg-red-100 text-red-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {log.method} {log.status_code}
                      </span>
                      <span className="text-sm text-gray-500">
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="mt-3 space-y-1">
                      <p className="text-sm font-medium text-gray-900">{log.endpoint}</p>
                      <p className="text-sm text-gray-600">
                        <strong>Type:</strong> {log.event_type}
                      </p>
                      <p className="text-sm text-gray-600">
                        <strong>IP:</strong> {log.client_ip || 'Unknown'}
                      </p>
                      {log.response_time_ms && (
                        <p className="text-sm text-gray-600">
                          <strong>Response Time:</strong> {log.response_time_ms.toFixed(2)}ms
                        </p>
                      )}
                      {log.description && (
                        <p className="text-sm text-gray-600">
                          <strong>Details:</strong> {log.description}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}

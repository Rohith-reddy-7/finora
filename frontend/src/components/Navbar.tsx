import { Link, useNavigate } from 'react-router-dom'
import { LogOut, Home, TrendingUp, BarChart3, User } from 'lucide-react'
import { useAuthStore } from '../store'

export default function Navbar() {
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <nav className="bg-white shadow-sm border-b border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-finora-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold">F</span>
            </div>
            <span className="text-xl font-bold text-finora-600">Finora</span>
          </Link>

          {/* Navigation Links */}
          <div className="hidden md:flex space-x-6">
            <Link to="/" className="flex items-center space-x-1 text-gray-600 hover:text-finora-600 transition">
              <Home size={18} />
              <span>Dashboard</span>
            </Link>
            <Link to="/expenses" className="flex items-center space-x-1 text-gray-600 hover:text-finora-600 transition">
              <TrendingUp size={18} />
              <span>Expenses</span>
            </Link>
            <Link to="/insights" className="flex items-center space-x-1 text-gray-600 hover:text-finora-600 transition">
              <BarChart3 size={18} />
              <span>Insights</span>
            </Link>
          </div>

          {/* User Menu */}
          <div className="flex items-center space-x-4">
            <Link to="/profile" className="flex items-center space-x-1 text-gray-600 hover:text-finora-600 transition">
              <User size={18} />
              <span className="hidden sm:inline text-sm">{user?.email}</span>
            </Link>
            <button
              onClick={handleLogout}
              className="flex items-center space-x-1 text-red-600 hover:text-red-700 transition"
            >
              <LogOut size={18} />
              <span className="hidden sm:inline text-sm">Logout</span>
            </button>
          </div>
        </div>
      </div>
    </nav>
  )
}

import { useEffect, useState } from 'react'
import { TrendingUp, AlertCircle, Wallet, Target, TrendingDown, Zap, ChevronDown, ChevronUp, Sliders } from 'lucide-react'
import { dashboardAPI, intelligenceAPI } from '../api'
import { useAuthStore } from '../store'

interface DashboardData {
  total_spent: number
  total_budget: number
  monthly_income: number
  risk_score: number
  category_breakdown: Record<string, number>
  trend: number
  forecast?: {
    projected_end_of_month: number
    daily_average: number
    high_spending_probability: number
    anomaly_probability: number
  }
}

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user)
  const [data, setData] = useState<DashboardData | null>(null)
  const [riskAnalysis, setRiskAnalysis] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [expandedFactors, setExpandedFactors] = useState<Set<string>>(new Set())
  const [spendingAdjustment, setSpendingAdjustment] = useState(0)
  const [budgetAdjustment, setBudgetAdjustment] = useState(0)
  const [showWhatIf, setShowWhatIf] = useState(false)
  const [timePeriod, setTimePeriod] = useState<'current' | 'previous'>('current')

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const [dashRes, riskRes] = await Promise.all([
          dashboardAPI.get(),
          intelligenceAPI.getRiskAnalysis()
        ])
        setData(dashRes.data)
        setRiskAnalysis(riskRes.data)
      } catch (error) {
        console.error('Failed to load dashboard:', error)
      } finally {
        setLoading(false)
      }
    }

    loadDashboard()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin w-12 h-12 border-4 border-finora-600 border-t-transparent rounded-full"></div>
      </div>
    )
  }

  const getRiskColor = (score: number) => {
    if (score < 25) return 'text-green-600'
    if (score < 40) return 'text-blue-600'
    if (score < 60) return 'text-yellow-600'
    if (score < 75) return 'text-orange-600'
    return 'text-red-600'
  }

  const getRiskBg = (score: number) => {
    if (score < 25) return 'bg-green-50 border-green-200'
    if (score < 40) return 'bg-blue-50 border-blue-200'
    if (score < 60) return 'bg-yellow-50 border-yellow-200'
    if (score < 75) return 'bg-orange-50 border-orange-200'
    return 'bg-red-50 border-red-200'
  }

  const toggleFactor = (factor: string) => {
    const newSet = new Set(expandedFactors)
    if (newSet.has(factor)) {
      newSet.delete(factor)
    } else {
      newSet.add(factor)
    }
    setExpandedFactors(newSet)
  }

  // Calculate what-if scenario
  const calculateWhatIf = () => {
    if (!data) return null

    const now = new Date()
    const currentDay = now.getDate()
    const daysInMonth = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate()
    const daysSpent = Math.ceil(currentDay / daysInMonth)
    const daysRemaining = Math.max(0, daysInMonth - currentDay)
    
    const dailyAverage = data.forecast?.daily_average || (data.total_spent / daysSpent)
    const newDailyWithAdjustment = Math.max(0, dailyAverage + spendingAdjustment)
    const newProjectedEnd = data.total_spent + (newDailyWithAdjustment * daysRemaining)
    
    const adjustedBudget = data.total_budget + budgetAdjustment
    const projectedOverBudget = Math.max(0, newProjectedEnd - adjustedBudget)
    const newRiskPercent = Math.min(100, (projectedOverBudget / adjustedBudget) * 100)
    
    // Calculate recommended cuts to reach different risk levels
    const currentOverBudget = Math.max(0, data.total_spent + (dailyAverage * daysRemaining) - data.total_budget)
    const daysSpentTotal = daysSpent + daysRemaining
    
    // For 75% risk (slight overspend): need to reduce total overage by 25%
    const cutFor75 = Math.max(0, currentOverBudget * 0.25 / daysRemaining)
    // For 50% risk (moderate): need to reduce total overage by 50%
    const cutFor50 = Math.max(0, currentOverBudget * 0.5 / daysRemaining)
    // For 25% risk (good): need to reduce total overage by 75%
    const cutFor25 = Math.max(0, currentOverBudget * 0.75 / daysRemaining)
    // For 0% risk (break-even): need to eliminate all overage
    const cutForZero = Math.max(0, currentOverBudget / daysRemaining)

    return {
      dailyAverage,
      newDailyWithAdjustment,
      newProjectedEnd,
      adjustedBudget,
      projectedOverBudget,
      newRiskPercent,
      daysRemaining,
      recommendations: {
        cutFor75,
        cutFor50,
        cutFor25,
        cutForZero
      }
    }
  }

  const whatIfData = calculateWhatIf()

  return (
    <div className="min-h-screen bg-gradient-to-br from-finora-50 via-white to-blue-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Header */}
        <div className="mb-12">
          <h1 className="text-4xl font-bold bg-gradient-to-r from-finora-600 to-blue-600 bg-clip-text text-transparent">
            Welcome back, {user?.email}!
          </h1>
          <p className="text-gray-600 mt-2 text-lg">Here's your financial overview</p>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {/* Total Spent */}
          <div className="group card bg-white hover:shadow-xl transition-all duration-300 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-500 text-sm font-medium">Total Spent</p>
                <p className="text-4xl font-bold text-gray-900 mt-3">
                  ₹{data?.total_spent?.toLocaleString() || 0}
                </p>
                <p className="text-xs text-gray-400 mt-2">This month</p>
              </div>
              <div className="p-3 bg-finora-50 rounded-lg group-hover:bg-finora-100 transition-colors">
                <Wallet className="w-10 h-10 text-finora-600" />
              </div>
            </div>
          </div>

          {/* Monthly Income */}
          <div className="group card bg-white hover:shadow-xl transition-all duration-300 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-500 text-sm font-medium">Monthly Income</p>
                <p className="text-4xl font-bold text-green-600 mt-3">
                  ₹{user?.monthly_income?.toLocaleString() || 0}
                </p>
                <p className="text-xs text-gray-400 mt-2">Your income</p>
              </div>
              <div className="p-3 bg-green-50 rounded-lg group-hover:bg-green-100 transition-colors">
                <TrendingUp className="w-10 h-10 text-green-600" />
              </div>
            </div>
          </div>

          {/* Budget Left */}
          <div className="group card bg-white hover:shadow-xl transition-all duration-300 border border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-500 text-sm font-medium">Budget Left</p>
                <p className="text-4xl font-bold text-finora-600 mt-3">
                  ₹{Math.max(0, (user?.monthly_budget || 0) - (data?.total_spent || 0)).toLocaleString()}
                </p>
                <p className="text-xs text-gray-400 mt-2">Remaining</p>
              </div>
              <div className="p-3 bg-finora-50 rounded-lg group-hover:bg-finora-100 transition-colors">
                <Target className="w-10 h-10 text-finora-600" />
              </div>
            </div>
          </div>

          {/* Health Score */}
          <div className={`group card bg-gradient-to-br border-2 ${getRiskBg(riskAnalysis?.risk_score || 0)} hover:shadow-xl transition-all duration-300`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm font-medium">Financial Health</p>
                <p className={`text-4xl font-bold mt-3 ${getRiskColor(riskAnalysis?.risk_score || 0)}`}>
                  {riskAnalysis?.risk_score || 0}/100
                </p>
                <p className="text-xs text-gray-500 mt-2">Overall score</p>
              </div>
              <div className="p-3 bg-white/50 rounded-lg group-hover:bg-white/70 transition-colors">
                <AlertCircle className={`w-10 h-10 ${getRiskColor(riskAnalysis?.risk_score || 0)}`} />
              </div>
            </div>
          </div>
        </div>

      {/* Category Breakdown */}
      {data?.category_breakdown && (
        <div className="card bg-white rounded-xl p-7 mb-8 border border-gray-100 hover:shadow-lg transition-shadow">
          <h2 className="text-2xl font-bold text-gray-900 mb-7">📊 Spending by Category</h2>
          <div className="space-y-5">
            {Object.entries(data.category_breakdown)
              .sort(([, a], [, b]) => (b as number) - (a as number))
              .map(([category, amount], idx) => {
                const colors = ['bg-finora-600', 'bg-blue-600', 'bg-purple-600', 'bg-pink-600', 'bg-orange-600', 'bg-green-600', 'bg-cyan-600'];
                const color = colors[idx % colors.length];
                const percentage = ((amount as number) / (data.total_spent || 1)) * 100;
                
                return (
                  <div key={category}>
                    <div className="flex justify-between items-center mb-2">
                      <p className="font-semibold text-gray-800">{category}</p>
                      <div className="flex items-center gap-2">
                        <p className="text-gray-900 font-bold text-sm">₹{(amount as number).toLocaleString()}</p>
                        <span className="text-xs text-gray-500 font-medium">{percentage.toFixed(1)}%</span>
                      </div>
                    </div>
                    <div className="w-full bg-gray-100 rounded-full h-3 overflow-hidden">
                      <div
                        className={`${color} h-3 rounded-full transition-all duration-500 ease-out`}
                        style={{
                          width: `${percentage}%`
                        }}
                      />
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {/* Risk Factors */}
      {riskAnalysis?.factors && (
        <div className="card bg-white rounded-xl p-7 mb-8 border border-gray-100">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-2xl font-bold text-gray-900">⚠️ Risk Analysis & Forecast</h2>
            <div className="flex gap-2 flex-wrap">
              <button
                onClick={() => setShowWhatIf(!showWhatIf)}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg hover:shadow-lg transition-all duration-200 text-sm font-medium"
              >
                <Sliders className="w-4 h-4" />
                What-If Scenario
              </button>
              <div className="flex gap-1 bg-gray-100 rounded-lg p-1">
                <button
                  onClick={() => setTimePeriod('current')}
                  className={`px-3 py-1 rounded text-sm font-medium transition-all ${
                    timePeriod === 'current' 
                      ? 'bg-white text-finora-600 shadow-md' 
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  Current
                </button>
                <button
                  onClick={() => setTimePeriod('previous')}
                  className={`px-3 py-1 rounded text-sm font-medium transition-all ${
                    timePeriod === 'previous' 
                      ? 'bg-white text-finora-600 shadow-md' 
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  Previous
                </button>
              </div>
            </div>
          </div>

          {/* What-If Scenario Panel */}
          {showWhatIf && whatIfData && (
            <div className="mb-8 bg-gradient-to-br from-purple-50 to-purple-100 border border-purple-200 rounded-xl p-7 shadow-sm">
              <h3 className="font-bold text-lg text-gray-900 mb-6">🎯 What-If Scenario Calculator</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Daily Spending Adjustment */}
                <div className="bg-white rounded-lg p-4">
                  <div className="flex justify-between items-center mb-3">
                    <label className="text-sm font-semibold text-gray-800">Daily Spending Adjustment</label>
                    <span className="text-lg font-bold text-purple-600 bg-purple-50 px-3 py-1 rounded">₹{spendingAdjustment.toFixed(0)}</span>
                  </div>
                  <input
                    type="range"
                    min="-200"
                    max="200"
                    step="10"
                    value={spendingAdjustment}
                    onChange={(e) => setSpendingAdjustment(parseInt(e.target.value))}
                    className="w-full h-3 bg-purple-200 rounded-lg appearance-none cursor-pointer accent-purple-600"
                  />
                  <p className="text-xs text-gray-600 mt-2 font-medium">-₹200 to +₹200</p>
                </div>

                {/* Budget Adjustment */}
                <div className="bg-white rounded-lg p-4">
                  <div className="flex justify-between items-center mb-3">
                    <label className="text-sm font-semibold text-gray-800">Budget Adjustment</label>
                    <span className="text-lg font-bold text-purple-600 bg-purple-50 px-3 py-1 rounded">₹{budgetAdjustment.toFixed(0)}</span>
                  </div>
                  <input
                    type="range"
                    min="-5000"
                    max="5000"
                    step="500"
                    value={budgetAdjustment}
                    onChange={(e) => setBudgetAdjustment(parseInt(e.target.value))}
                    className="w-full h-3 bg-purple-200 rounded-lg appearance-none cursor-pointer accent-purple-600"
                  />
                  <p className="text-xs text-gray-600 mt-2 font-medium">-₹5000 to +₹5000</p>
                </div>
              </div>

              {/* What-If Results */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-6 pt-6 border-t border-purple-200">
                <div className="bg-white rounded-lg p-4">
                  <p className="text-xs font-semibold text-gray-600 uppercase mb-1">Daily With Adjustment</p>
                  <p className="text-2xl font-bold text-purple-600">₹{Math.round(whatIfData.newDailyWithAdjustment).toLocaleString()}</p>
                </div>
                <div className="bg-white rounded-lg p-4">
                  <p className="text-xs font-semibold text-gray-600 uppercase mb-1">New Projected End</p>
                  <p className="text-2xl font-bold text-purple-600">₹{Math.round(whatIfData.newProjectedEnd).toLocaleString()}</p>
                </div>
                <div className="bg-white rounded-lg p-4">
                  <p className="text-xs font-semibold text-gray-600 uppercase mb-1">Adjusted Budget</p>
                  <p className="text-2xl font-bold text-purple-600">₹{Math.round(whatIfData.adjustedBudget).toLocaleString()}</p>
                </div>
                <div className={`rounded-lg p-4 ${whatIfData.projectedOverBudget > 0 ? 'bg-red-50' : 'bg-green-50'}`}>
                  <p className="text-xs font-semibold text-gray-600 uppercase mb-1">Risk Level</p>
                  <p className={`text-2xl font-bold ${whatIfData.newRiskPercent > 50 ? 'text-red-600' : 'text-green-600'}`}>
                    {Math.round(whatIfData.newRiskPercent)}%
                  </p>
                </div>
              </div>

              {/* Recommendations Section */}
              <div className="mt-6 pt-6 border-t border-purple-200">
                <h4 className="font-semibold text-gray-900 mb-4">📊 Daily Spending Cuts Needed</h4>
                <p className="text-sm text-gray-600 mb-4">To reach different risk levels, cut daily spending by:</p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="bg-blue-50 rounded-lg p-3 border border-blue-200">
                    <p className="text-xs font-semibold text-gray-600 uppercase mb-2">For 75% Risk</p>
                    <p className="text-lg font-bold text-blue-600">₹{Math.round(whatIfData.recommendations.cutFor75).toLocaleString()}</p>
                    <p className="text-xs text-gray-500 mt-1">daily</p>
                  </div>
                  <div className="bg-green-50 rounded-lg p-3 border border-green-200">
                    <p className="text-xs font-semibold text-gray-600 uppercase mb-2">For 50% Risk</p>
                    <p className="text-lg font-bold text-green-600">₹{Math.round(whatIfData.recommendations.cutFor50).toLocaleString()}</p>
                    <p className="text-xs text-gray-500 mt-1">daily</p>
                  </div>
                  <div className="bg-cyan-50 rounded-lg p-3 border border-cyan-200">
                    <p className="text-xs font-semibold text-gray-600 uppercase mb-2">For 25% Risk</p>
                    <p className="text-lg font-bold text-cyan-600">₹{Math.round(whatIfData.recommendations.cutFor25).toLocaleString()}</p>
                    <p className="text-xs text-gray-500 mt-1">daily</p>
                  </div>
                  <div className="bg-emerald-50 rounded-lg p-3 border border-emerald-200">
                    <p className="text-xs font-semibold text-gray-600 uppercase mb-2">For 0% Risk</p>
                    <p className="text-lg font-bold text-emerald-600">₹{Math.round(whatIfData.recommendations.cutForZero).toLocaleString()}</p>
                    <p className="text-xs text-gray-500 mt-1">daily</p>
                  </div>
                </div>
                <p className="text-xs text-gray-500 mt-4 italic">💡 Note: Daily Spending adjustments have more impact than budget adjustments when overspending is extreme.</p>
              </div>
              <button
                onClick={() => {
                  setSpendingAdjustment(0)
                  setBudgetAdjustment(0)
                }}
                className="mt-4 w-full px-4 py-2 text-purple-600 text-sm font-medium border border-purple-300 rounded-lg hover:bg-purple-50 transition-colors"
              >
                Reset Adjustments
              </button>
            </div>
          )}
          
          {/* Risk Probability Indicators */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8 mt-8">
            {/* Overspending Risk - Interactive Gauge */}
            <div className="bg-gradient-to-br from-yellow-50 to-yellow-100 border border-yellow-300 rounded-xl p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-center justify-between mb-6">
                <h3 className="font-bold text-gray-900 text-lg">💰 Overspending Risk</h3>
                <div className="p-2 bg-yellow-200/30 rounded-lg">
                  <Zap className="w-5 h-5 text-yellow-600" />
                </div>
              </div>
              
              {/* Gauge Visualization */}
              <div className="flex justify-center mb-6">
                <div className="relative w-36 h-36 rounded-full border-8 border-yellow-300 flex items-center justify-center bg-white shadow-sm">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle
                      cx="50%"
                      cy="50%"
                      r="45%"
                      fill="none"
                      stroke="#eab308"
                      strokeWidth="8"
                      strokeDasharray={`${(riskAnalysis.factors?.overspending?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute text-center">
                    <p className="text-4xl font-bold text-yellow-600">
                      {riskAnalysis.factors?.overspending?.value || (data?.forecast ? Math.round(data.forecast.high_spending_probability * 100) : 0)}%
                    </p>
                    <p className="text-xs text-gray-600 font-medium">Risk</p>
                  </div>
                </div>
              </div>
              
              <p className="text-sm text-gray-700 text-center font-medium">
                {riskAnalysis.factors?.overspending?.explanation || 'Risk of exceeding budget this month'}
              </p>
              <div className="mt-4 flex items-center justify-between text-xs font-semibold text-gray-600">
                <span>Low Risk</span>
                <span>High Risk</span>
              </div>
              <div className="mt-2 w-full bg-gradient-to-r from-green-300 via-yellow-300 to-red-300 rounded-full h-2" />
            </div>

            {/* Anomaly Detection - Interactive Card */}
            <div className="bg-gradient-to-br from-orange-50 to-orange-100 border border-orange-300 rounded-xl p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-center justify-between mb-6">
                <h3 className="font-bold text-gray-900 text-lg">🔍 Unusual Activity</h3>
                <div className="p-2 bg-orange-200/30 rounded-lg">
                  <AlertCircle className="w-5 h-5 text-orange-600" />
                </div>
              </div>
              
              {/* Gauge Visualization */}
              <div className="flex justify-center mb-6">
                <div className="relative w-36 h-36 rounded-full border-8 border-orange-300 flex items-center justify-center bg-white shadow-sm">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle
                      cx="50%"
                      cy="50%"
                      r="45%"
                      fill="none"
                      stroke="#f97316"
                      strokeWidth="8"
                      strokeDasharray={`${(riskAnalysis.factors?.anomaly?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute text-center">
                    <p className="text-4xl font-bold text-orange-600">
                      {riskAnalysis.factors?.anomaly?.value || (data?.forecast ? Math.round(data.forecast.anomaly_probability * 100) : 0)}%
                    </p>
                    <p className="text-xs text-gray-600 font-medium">Risk</p>
                  </div>
                </div>
              </div>

              <p className="text-sm text-gray-700 text-center font-medium">
                {riskAnalysis.factors?.anomaly?.explanation || 'Likelihood of unusual spending detected'}
              </p>
              <div className="mt-4 flex items-center justify-between text-xs font-semibold text-gray-600">
                <span>Low Risk</span>
                <span>High Risk</span>
              </div>
              <div className="mt-2 w-full bg-gradient-to-r from-green-300 via-orange-300 to-red-300 rounded-full h-2" />
            </div>
          </div>

          {/* Month-End Spending Forecast */}
          {data?.forecast && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8 bg-gradient-to-r from-blue-50 to-blue-100 border border-blue-300 rounded-xl p-6 shadow-sm">
              <div className="bg-white rounded-lg p-4">
                <p className="text-sm font-semibold text-gray-600 uppercase tracking-wide">📈 Projected Month-End</p>
                <p className="text-3xl font-bold text-blue-600 mt-2">₹{Math.round(data.forecast.projected_end_of_month).toLocaleString()}</p>
              </div>
              <div className="bg-white rounded-lg p-4">
                <p className="text-sm font-semibold text-gray-600 uppercase tracking-wide">💵 Daily Average</p>
                <p className="text-3xl font-bold text-blue-600 mt-2">₹{Math.round(data.forecast.daily_average).toLocaleString()}</p>
              </div>
              <div className="bg-white rounded-lg p-4">
                <p className="text-sm font-semibold text-gray-600 uppercase tracking-wide">📊 Current Spent</p>
                <p className="text-3xl font-bold text-blue-600 mt-2">₹{data.total_spent.toLocaleString()}</p>
              </div>
            </div>
          )}

          {/* Risk Factors Breakdown - Expandable */}
          <div className="mb-8">
            <h3 className="text-lg font-bold text-gray-900 mb-5">📋 Risk Factors Breakdown</h3>
            <div className="space-y-3">
              {Object.entries(riskAnalysis.factors).map(([factor, details]: [string, any]) => {
                const isExpanded = expandedFactors.has(factor)
                const getRiskColor = (level: string) => {
                  switch(level) {
                    case 'low': return 'bg-green-100 text-green-800 border-green-300';
                    case 'medium': return 'bg-yellow-100 text-yellow-800 border-yellow-300';
                    case 'high': return 'bg-red-100 text-red-800 border-red-300';
                    default: return 'bg-gray-100 text-gray-800 border-gray-300';
                  }
                };
                return (
                  <div key={factor} className="border border-gray-200 rounded-xl overflow-hidden hover:shadow-md transition-all bg-white">
                    <button
                      onClick={() => toggleFactor(factor)}
                      className="w-full px-6 py-4 flex items-center justify-between bg-gradient-to-r from-gray-50 to-gray-50 hover:from-gray-100 hover:to-gray-50 transition-all"
                    >
                      <div className="flex items-center gap-4 flex-1 text-left">
                        <div>
                          <p className="font-bold text-gray-900 capitalize text-base">{factor.replace(/_/g, ' ')}</p>
                          <p className="text-sm text-gray-600 mt-1">{details.explanation}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-bold border ${getRiskColor(details.risk_contribution)}`}>
                          {details.risk_contribution?.toUpperCase()}
                        </span>
                        <div className="text-3xl font-bold text-finora-600 min-w-fit">{details.value || 0}%</div>
                        <div className="ml-2">
                          {isExpanded ? (
                            <ChevronUp className="w-6 h-6 text-gray-600" />
                          ) : (
                            <ChevronDown className="w-6 h-6 text-gray-600" />
                          )}
                        </div>
                      </div>
                    </button>
                    
                    {/* Expanded Details */}
                    {isExpanded && (
                      <div className="px-6 py-5 bg-white border-t border-gray-100">
                        <div className="space-y-4">
                          <div>
                            <p className="text-sm font-bold text-gray-800 mb-2">Risk Contribution Level</p>
                            <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                              <div
                                className={`h-3 rounded-full ${
                                  details.risk_contribution === 'low' ? 'bg-green-500' :
                                  details.risk_contribution === 'medium' ? 'bg-yellow-500' : 'bg-red-500'
                                }`}
                                style={{ width: `${Math.min(100, (details.value || 0) * 1.5)}%` }}
                              />
                            </div>
                          </div>
                          <div className="bg-finora-50 border border-finora-200 rounded-lg p-4">
                            <p className="text-sm text-finora-900 font-medium">
                              <span className="font-bold">Details:</span> {details.explanation}
                            </p>
                          </div>
                          <div className="grid grid-cols-2 gap-3 text-sm">
                            <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
                              <p className="text-gray-600 text-xs font-semibold uppercase tracking-wide">Threshold</p>
                              <p className="font-bold text-gray-900 mt-1">{details.threshold || 'N/A'}</p>
                            </div>
                            <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
                              <p className="text-gray-600 text-xs font-semibold uppercase tracking-wide">Status</p>
                              <p className="font-bold text-gray-900 mt-1">{details.status || 'Active'}</p>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>

          {/* Risk Recommendations */}
          <div className="bg-gradient-to-r from-green-50 to-emerald-50 border border-green-300 rounded-xl p-6 shadow-sm">
            <p className="font-bold text-gray-900 mb-4 text-lg">💡 AI Recommendations</p>
            <ul className="text-sm text-gray-800 space-y-3">
              {riskAnalysis.recommendations ? (
                riskAnalysis.recommendations.map((rec: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-3">
                    <span className="text-green-600 font-bold text-lg flex-shrink-0">✓</span>
                    <span className="text-gray-700 leading-relaxed">{rec}</span>
                  </li>
                ))
              ) : (
                <>
                  <li className="flex items-start gap-3">
                    <span className="text-green-600 font-bold text-lg flex-shrink-0">✓</span>
                    <span className="text-gray-700">Monitor your daily spending to stay within budget</span>
                  </li>
                  <li className="flex items-start gap-3">
                    <span className="text-green-600 font-bold text-lg flex-shrink-0">✓</span>
                    <span className="text-gray-700">Review unexpected category spikes regularly</span>
                  </li>
                  <li className="flex items-start gap-3">
                    <span className="text-green-600 font-bold text-lg flex-shrink-0">✓</span>
                    <span className="text-gray-700">Plan ahead for month-end balance</span>
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>
      )}
      </div>
    </div>
  )
}

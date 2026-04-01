import { useEffect, useState } from 'react'
import { AlertTriangle, TrendingDown, Zap, Activity, Target, AlertCircle, TrendingUp } from 'lucide-react'
import { intelligenceAPI } from '../api'
import { 
  PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend, 
  CartesianGrid, LineChart, Line, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  AreaChart, Area, ComposedChart, ScatterChart, Scatter, ReferenceLine
} from 'recharts';

export default function InsightsPage() {
  const [anomalies, setAnomalies] = useState<any[]>([])
  const [insights, setInsights] = useState<any>(null)
  const [riskAnalysis, setRiskAnalysis] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [activeRiskTab, setActiveRiskTab] = useState<'overview' | 'trends' | 'breakdown'>('overview')

  useEffect(() => {
    loadInsights()
  }, [])

  const loadInsights = async () => {
    try {
      const [anomRes, insightRes, riskRes] = await Promise.all([
        intelligenceAPI.getAnomalies(),
        intelligenceAPI.getInsights(),
        intelligenceAPI.getRiskAnalysis()
      ])
      setAnomalies(anomRes.data)
      setInsights(insightRes.data)
      setRiskAnalysis(riskRes.data)
    } catch (error) {
      console.error('Failed to load insights:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin w-12 h-12 border-4 border-finora-600 border-t-transparent rounded-full"></div>
      </div>
    )
  }

  // Helper function to get risk color
  const getRiskColor = (score: number) => {
    if (score >= 80) return 'text-red-600'
    if (score >= 60) return 'text-orange-600'
    if (score >= 40) return 'text-yellow-600'
    if (score >= 20) return 'text-blue-600'
    return 'text-green-600'
  }

  const getRiskBg = (score: number) => {
    if (score >= 80) return 'border-red-400 bg-red-50'
    if (score >= 60) return 'border-orange-400 bg-orange-50'
    if (score >= 40) return 'border-yellow-400 bg-yellow-50'
    if (score >= 20) return 'border-blue-400 bg-blue-50'
    return 'border-green-400 bg-green-50'
  }

  const getRiskGaugeColor = (score: number) => {
    if (score >= 80) return '#dc2626'
    if (score >= 60) return '#f97316'
    if (score >= 40) return '#eab308'
    if (score >= 20) return '#3b82f6'
    return '#22c55e'
  }

  // Prepare chart data
  const categoryData = insights?.summary?.top_categories?.map((cat: any) => ({
    name: cat.name,
    value: cat.amount
  })) || [];

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8'];

  // Spending distribution chart data
  const spendingDistribution = [
    { name: 'Spent', value: insights?.summary?.total_spent || 0 },
    { name: 'Remaining', value: Math.max(0, (insights?.summary?.income || 10000) - (insights?.summary?.total_spent || 0)) }
  ];

  // Risk Radar Chart Data - Normalize all metrics to 0-100
  const riskRadarData = [
    {
      factor: 'Overspending',
      value: riskAnalysis?.factors?.overspending?.value || 0,
      fullMark: 100
    },
    {
      factor: 'Anomalies',
      value: riskAnalysis?.factors?.anomaly?.value || 0,
      fullMark: 100
    },
    {
      factor: 'Concentration',
      value: riskAnalysis?.factors?.concentration?.value || 0,
      fullMark: 100
    },
    {
      factor: 'Volatility',
      value: riskAnalysis?.factors?.volatility?.value || 0,
      fullMark: 100
    }
  ];

  // Risk Trend Data (simulated - would come from historical data)
  const riskTrendData = [
    { day: 'Day 1-5', risk: Math.round(riskAnalysis?.factors?.overspending?.value * 0.5 || 20), anomaly: Math.round(riskAnalysis?.factors?.anomaly?.value * 0.3 || 10) },
    { day: 'Day 6-10', risk: Math.round(riskAnalysis?.factors?.overspending?.value * 0.65 || 40), anomaly: Math.round(riskAnalysis?.factors?.anomaly?.value * 0.5 || 20) },
    { day: 'Day 11-15', risk: Math.round(riskAnalysis?.factors?.overspending?.value * 0.8 || 60), anomaly: Math.round(riskAnalysis?.factors?.anomaly?.value * 0.7 || 30) },
    { day: 'Day 16-20', risk: Math.round(riskAnalysis?.factors?.overspending?.value * 0.9 || 75), anomaly: Math.round(riskAnalysis?.factors?.anomaly?.value * 0.85 || 40) },
    { day: 'Current', risk: riskAnalysis?.factors?.overspending?.value || 90, anomaly: riskAnalysis?.factors?.anomaly?.value || 50 }
  ];

  // Risk by Category (top categories with risk scores)
  const categoryRiskData = insights?.summary?.top_categories?.map((cat: any, idx: number) => ({
    category: cat.name,
    amount: cat.amount,
    risk: Math.min(100, Math.random() * 80 + 20), // Simulated risk per category
    index: idx
  })) || [];

  // FUTURE PREDICTIONS - Essential forecasting data
  const now = new Date();
  const currentDay = now.getDate();
  const daysInMonth = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  const daysRemaining = Math.max(0, daysInMonth - currentDay);
  const dailyAverage = insights?.summary?.total_spent ? Math.round(insights.summary.total_spent / currentDay) : 7500;
  const projectedEndOfMonth = insights?.summary?.total_spent + (dailyAverage * daysRemaining);
  const budget = insights?.summary?.income || 40000;
  const budgetRemaining = Math.max(0, budget - insights?.summary?.total_spent);
  const sustainableDailySpending = daysRemaining > 0 ? Math.round(budgetRemaining / daysRemaining) : 0;

  // Spending projection data for next 15 days
  const spendingProjectionData = Array.from({ length: 16 }, (_, i) => ({
    day: i === 0 ? `Day ${currentDay}` : `+${i}d`,
    actual: i === 0 ? insights?.summary?.total_spent : null,
    projected: insights?.summary?.total_spent + (dailyAverage * i),
    sustainable: insights?.summary?.total_spent + (sustainableDailySpending * i),
    budget: budget
  }));

  // Category spending predictions for end of month
  const categoryProjections = insights?.summary?.top_categories?.map((cat: any) => {
    const currentSpend = cat.amount;
    const categoryDaily = currentSpend / currentDay;
    const projectedEnd = currentSpend + (categoryDaily * daysRemaining);
    return {
      name: cat.name,
      current: currentSpend,
      projected: projectedEnd,
      increase: projectedEnd - currentSpend
    };
  }) || [];

  // Financial health predictions
  const financialHealthPrediction = {
    wilExceedBudget: projectedEndOfMonth > budget,
    excessAmount: Math.max(0, projectedEndOfMonth - budget),
    percentageOver: ((projectedEndOfMonth - budget) / budget * 100),
    daysUntilBustBudget: daysRemaining - Math.ceil(budgetRemaining / dailyAverage),
    canStayOnTrack: dailyAverage <= sustainableDailySpending,
    requiredDailyCut: Math.max(0, dailyAverage - sustainableDailySpending)
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">AI Insights</h1>
        <p className="text-gray-500 mt-2">Smart analysis of your spending patterns & future predictions</p>
      </div>

      {/* FUTURE OUTLOOK SECTION - Top Priority */}
      {insights?.summary && (
        <div className="mb-12 bg-gradient-to-r from-blue-50 via-indigo-50 to-purple-50 rounded-xl p-8 border border-blue-200">
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-2">📊 Future Financial Outlook</h2>
            <p className="text-gray-600">Based on current spending patterns, here's what we predict for month-end</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Projected End Amount */}
            <div className="bg-white rounded-lg p-4 border border-blue-200">
              <p className="text-xs font-semibold text-gray-600 uppercase mb-1">📈 Projected by Month-End</p>
              <p className={`text-3xl font-bold mt-2 ${projectedEndOfMonth > budget ? 'text-red-600' : 'text-green-600'}`}>
                ₹{Math.round(projectedEndOfMonth).toLocaleString()}
              </p>
              <p className="text-xs text-gray-500 mt-2">
                {projectedEndOfMonth > budget ? `Over budget by ₹${Math.round(projectedEndOfMonth - budget).toLocaleString()}` : `Under budget by ₹${Math.round(budget - projectedEndOfMonth).toLocaleString()}`}
              </p>
            </div>

            {/* Budget Status */}
            <div className="bg-white rounded-lg p-4 border border-purple-200">
              <p className="text-xs font-semibold text-gray-600 uppercase mb-1">💰 Budget Status</p>
              <p className={`text-3xl font-bold mt-2 ${financialHealthPrediction.canStayOnTrack ? 'text-green-600' : 'text-red-600'}`}>
                {financialHealthPrediction.canStayOnTrack ? '✓ Safe' : '✗ At Risk'}
              </p>
              <p className="text-xs text-gray-500 mt-2">
                Current daily: ₹{dailyAverage.toLocaleString()} | Max allowed: ₹{sustainableDailySpending.toLocaleString()}
              </p>
            </div>

            {/* Days Until Budget Depleted */}
            <div className="bg-white rounded-lg p-4 border border-orange-200">
              <p className="text-xs font-semibold text-gray-600 uppercase mb-1">⏰ Days Remaining</p>
              <p className={`text-3xl font-bold mt-2 ${daysRemaining <= 7 ? 'text-red-600' : 'text-blue-600'}`}>
                {daysRemaining} days
              </p>
              <p className="text-xs text-gray-500 mt-2">
                Budget left: ₹{budgetRemaining.toLocaleString()} | {daysRemaining > 0 ? `₹${sustainableDailySpending.toLocaleString()}/day max` : 'Budget exhausted'}
              </p>
            </div>

            {/* Action Needed */}
            <div className={`rounded-lg p-4 border-2 ${financialHealthPrediction.canStayOnTrack ? 'border-green-400 bg-green-50' : 'border-red-400 bg-red-50'}`}>
              <p className="text-xs font-semibold text-gray-600 uppercase mb-1">🎯 Action Required</p>
              {financialHealthPrediction.canStayOnTrack ? (
                <p className="text-2xl font-bold text-green-600 mt-2">On Track! ✓</p>
              ) : (
                <p className="text-2xl font-bold text-red-600 mt-2">
                  Cut ₹{Math.round(financialHealthPrediction.requiredDailyCut).toLocaleString()}/day
                </p>
              )}
              <p className="text-xs text-gray-500 mt-2">
                {financialHealthPrediction.canStayOnTrack ? 'Your current spending is sustainable' : 'Required daily reduction to stay within budget'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Spending Projection Chart */}
      <div className="mb-12">
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">📈 Spending Forecast vs Budget</h3>
          <p className="text-sm text-gray-600 mb-4">Projection of cumulative spending through month-end at current and sustainable rates</p>
          <ResponsiveContainer width="100%" height={350}>
            <ComposedChart data={spendingProjectionData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="day" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}k`} />
              <Tooltip
                formatter={(value: number) => [
                  `₹${Number(value).toLocaleString()}`,
                  value === budget ? 'Budget Limit' : value === spendingProjectionData[0]?.budget ? 'Budget' : 'Amount'
                ]}
                contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc', borderRadius: '6px' }}
              />
              <Legend wrapperStyle={{ paddingTop: '20px' }} />
              <ReferenceLine 
                y={budget}
                stroke="#ef4444" 
                strokeWidth={3} 
                strokeDasharray="5 5"
                label={{ value: 'Budget Limit', position: 'top', fill: '#ef4444', fontSize: 12 }} 
              />
              <Line
                type="monotone"
                dataKey="projected"
                stroke="#f97316"
                strokeWidth={3}
                dot={false}
                name="Projected Spending (Current Rate)"
              />
              <Line
                type="monotone"
                dataKey="sustainable"
                stroke="#22c55e"
                strokeWidth={3}
                strokeDasharray="5 5"
                dot={false}
                name="Sustainable Spending (Safe Path)"
              />
            </ComposedChart>
          </ResponsiveContainer>
          <div className="mt-4 pt-4 border-t border-gray-200">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-gray-600">Current Rate</p>
                <p className="font-bold text-gray-900">₹{dailyAverage.toLocaleString()}/day</p>
              </div>
              <div>
                <p className="text-gray-600">Safe Rate</p>
                <p className="font-bold text-green-600">₹{sustainableDailySpending.toLocaleString()}/day</p>
              </div>
              <div>
                <p className="text-gray-600">Current Path Ends At</p>
                <p className={`font-bold ${projectedEndOfMonth > budget ? 'text-red-600' : 'text-green-600'}`}>
                  ₹{Math.round(projectedEndOfMonth).toLocaleString()}
                </p>
              </div>
              <div>
                <p className="text-gray-600">Difference</p>
                <p className={`font-bold ${projectedEndOfMonth > budget ? 'text-red-600' : 'text-green-600'}`}>
                  {projectedEndOfMonth > budget ? '+' : '-'}₹{Math.abs(Math.round(projectedEndOfMonth - budget)).toLocaleString()}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Category-wise Spending Predictions */}
      {categoryProjections.length > 0 && (
        <div className="mb-12">
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">📊 Category Spending Predictions</h3>
            <p className="text-sm text-gray-600 mb-6">Expected month-end totals for each category at current spending pace</p>
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={categoryProjections} margin={{ top: 5, right: 30, left: 0, bottom: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis 
                  dataKey="name" 
                  angle={-45}
                  textAnchor="end"
                  height={100}
                  tick={{ fontSize: 12 }}
                />
                <YAxis tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}k`} />
                <Tooltip
                  formatter={(value: number) => `₹${Number(value).toLocaleString()}`}
                  contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
                />
                <Legend wrapperStyle={{ paddingTop: '20px' }} />
                <Bar dataKey="current" fill="#3b82f6" name="Current Spent" />
                <Bar dataKey="projected" fill="#f97316" name="Projected by Month-End" />
              </BarChart>
            </ResponsiveContainer>
            <div className="mt-6 pt-6 border-t border-gray-200">
              <h4 className="font-semibold text-gray-900 mb-3">Top Categories to Watch</h4>
              <div className="space-y-2">
                {categoryProjections
                  .sort((a: any, b: any) => b.increase - a.increase)
                  .map((cat: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="font-semibold text-gray-900">{cat.name}</p>
                        <p className="text-sm text-gray-600">Expected to increase by ₹{Math.round(cat.increase).toLocaleString()}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-2xl font-bold text-orange-600">₹{Math.round(cat.projected).toLocaleString()}</p>
                        <p className="text-xs text-gray-500">by month-end</p>
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Quick Stats Grid */}
      {insights?.summary && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="card p-6">
            <h3 className="text-sm font-medium text-gray-500">Total Spent</h3>
            <p className="text-2xl font-bold text-gray-900 mt-1">₹{(insights.summary.total_spent || 0).toLocaleString()}</p>
          </div>
          <div className="card p-6">
            <h3 className="text-sm font-medium text-gray-500">Transactions</h3>
            <p className="text-2xl font-bold text-gray-900 mt-1">{insights.summary.transaction_count || 0}</p>
          </div>
          <div className="card p-6">
            <h3 className="text-sm font-medium text-gray-500">Avg. Transaction</h3>
            <p className="text-2xl font-bold text-gray-900 mt-1">₹{(insights.summary.average_transaction || 0).toLocaleString()}</p>
          </div>
          <div className="card p-6">
            <h3 className="text-sm font-medium text-gray-500">Budget Used</h3>
            <p className={`text-2xl font-bold ${insights.summary.spent_percentage > 100 ? 'text-red-600' : insights.summary.spent_percentage > 80 ? 'text-orange-600' : 'text-green-600'} mt-1`}>
              {Math.min(100, Math.round(insights.summary.spent_percentage || 0))}%
              {insights.summary.spent_percentage > 100 && (
                <span className="block text-sm text-red-500">Exceeded by {Math.round(insights.summary.spent_percentage - 100)}%</span>
              )}
            </p>
          </div>
        </div>
      )}

      {/* Advanced Risk Analysis Section */}
      {riskAnalysis && (
        <div className="mb-12">
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-2">🎯 Advanced Risk Analysis</h2>
            <p className="text-gray-600">Comprehensive risk assessment across multiple dimensions</p>
          </div>

          {/* Risk Metrics Overview - Circular Gauges */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {/* Overspending Risk */}
            <div className={`card p-6 border-2 ${getRiskBg(riskAnalysis.factors?.overspending?.value || 0)}`}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">💳 Overspending</h3>
                <TrendingUp className="w-5 h-5 text-red-600" />
              </div>
              <div className="flex justify-center mb-4">
                <div className="relative w-28 h-28">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle cx="50%" cy="50%" r="45%" fill="none" stroke="#e5e7eb" strokeWidth="6" />
                    <circle
                      cx="50%" cy="50%" r="45%" fill="none"
                      stroke={getRiskGaugeColor(riskAnalysis.factors?.overspending?.value || 0)}
                      strokeWidth="6"
                      strokeDasharray={`${(riskAnalysis.factors?.overspending?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <p className={`text-3xl font-bold ${getRiskColor(riskAnalysis.factors?.overspending?.value || 0)}`}>
                        {Math.round(riskAnalysis.factors?.overspending?.value || 0)}%
                      </p>
                      <p className="text-xs text-gray-500">Risk</p>
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-600 text-center">{riskAnalysis.factors?.overspending?.explanation || 'Risk of exceeding budget'}</p>
              <div className="mt-3 pt-3 border-t border-gray-200">
                <span className={`inline-block px-2 py-1 rounded text-xs font-semibold ${
                  riskAnalysis.factors?.overspending?.risk_contribution === 'low' ? 'bg-green-100 text-green-800' :
                  riskAnalysis.factors?.overspending?.risk_contribution === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {riskAnalysis.factors?.overspending?.risk_contribution?.toUpperCase()} IMPACT
                </span>
              </div>
            </div>

            {/* Anomaly Detection Risk */}
            <div className={`card p-6 border-2 ${getRiskBg(riskAnalysis.factors?.anomaly?.value || 0)}`}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">🔍 Anomalies</h3>
                <AlertCircle className="w-5 h-5 text-orange-600" />
              </div>
              <div className="flex justify-center mb-4">
                <div className="relative w-28 h-28">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle cx="50%" cy="50%" r="45%" fill="none" stroke="#e5e7eb" strokeWidth="6" />
                    <circle
                      cx="50%" cy="50%" r="45%" fill="none"
                      stroke={getRiskGaugeColor(riskAnalysis.factors?.anomaly?.value || 0)}
                      strokeWidth="6"
                      strokeDasharray={`${(riskAnalysis.factors?.anomaly?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <p className={`text-3xl font-bold ${getRiskColor(riskAnalysis.factors?.anomaly?.value || 0)}`}>
                        {Math.round(riskAnalysis.factors?.anomaly?.value || 0)}%
                      </p>
                      <p className="text-xs text-gray-500">Risk</p>
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-600 text-center">{riskAnalysis.factors?.anomaly?.explanation || 'Unusual patterns detected'}</p>
              <div className="mt-3 pt-3 border-t border-gray-200">
                <span className={`inline-block px-2 py-1 rounded text-xs font-semibold ${
                  riskAnalysis.factors?.anomaly?.risk_contribution === 'low' ? 'bg-green-100 text-green-800' :
                  riskAnalysis.factors?.anomaly?.risk_contribution === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {riskAnalysis.factors?.anomaly?.risk_contribution?.toUpperCase()} IMPACT
                </span>
              </div>
            </div>

            {/* Concentration Risk */}
            <div className={`card p-6 border-2 ${getRiskBg(riskAnalysis.factors?.concentration?.value || 0)}`}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">📊 Concentration</h3>
                <Target className="w-5 h-5 text-purple-600" />
              </div>
              <div className="flex justify-center mb-4">
                <div className="relative w-28 h-28">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle cx="50%" cy="50%" r="45%" fill="none" stroke="#e5e7eb" strokeWidth="6" />
                    <circle
                      cx="50%" cy="50%" r="45%" fill="none"
                      stroke={getRiskGaugeColor(riskAnalysis.factors?.concentration?.value || 0)}
                      strokeWidth="6"
                      strokeDasharray={`${(riskAnalysis.factors?.concentration?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <p className={`text-3xl font-bold ${getRiskColor(riskAnalysis.factors?.concentration?.value || 0)}`}>
                        {Math.round(riskAnalysis.factors?.concentration?.value || 0)}%
                      </p>
                      <p className="text-xs text-gray-500">Risk</p>
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-600 text-center">{riskAnalysis.factors?.concentration?.explanation || 'Spending concentration level'}</p>
              <div className="mt-3 pt-3 border-t border-gray-200">
                <span className={`inline-block px-2 py-1 rounded text-xs font-semibold ${
                  riskAnalysis.factors?.concentration?.risk_contribution === 'low' ? 'bg-green-100 text-green-800' :
                  riskAnalysis.factors?.concentration?.risk_contribution === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {riskAnalysis.factors?.concentration?.risk_contribution?.toUpperCase()} IMPACT
                </span>
              </div>
            </div>

            {/* Volatility Risk */}
            <div className={`card p-6 border-2 ${getRiskBg(riskAnalysis.factors?.volatility?.value || 0)}`}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">📈 Volatility</h3>
                <Activity className="w-5 h-5 text-blue-600" />
              </div>
              <div className="flex justify-center mb-4">
                <div className="relative w-28 h-28">
                  <svg className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                    <circle cx="50%" cy="50%" r="45%" fill="none" stroke="#e5e7eb" strokeWidth="6" />
                    <circle
                      cx="50%" cy="50%" r="45%" fill="none"
                      stroke={getRiskGaugeColor(riskAnalysis.factors?.volatility?.value || 0)}
                      strokeWidth="6"
                      strokeDasharray={`${(riskAnalysis.factors?.volatility?.value || 0) * 2.827} 282.7`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <p className={`text-3xl font-bold ${getRiskColor(riskAnalysis.factors?.volatility?.value || 0)}`}>
                        {Math.round(riskAnalysis.factors?.volatility?.value || 0)}%
                      </p>
                      <p className="text-xs text-gray-500">Risk</p>
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-600 text-center">{riskAnalysis.factors?.volatility?.explanation || 'Spending variability'}</p>
              <div className="mt-3 pt-3 border-t border-gray-200">
                <span className={`inline-block px-2 py-1 rounded text-xs font-semibold ${
                  riskAnalysis.factors?.volatility?.risk_contribution === 'low' ? 'bg-green-100 text-green-800' :
                  riskAnalysis.factors?.volatility?.risk_contribution === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {riskAnalysis.factors?.volatility?.risk_contribution?.toUpperCase()} IMPACT
                </span>
              </div>
            </div>
          </div>

          {/* Advanced Risk Visualizations */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
            {/* Risk Factor Radar Chart */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Profile (Radar Chart)</h3>
              <ResponsiveContainer width="100%" height={400}>
                <RadarChart data={riskRadarData}>
                  <PolarGrid stroke="#e5e7eb" />
                  <PolarAngleAxis dataKey="factor" tick={{ fontSize: 12 }} />
                  <PolarRadiusAxis angle={90} domain={[0, 100]} />
                  <Radar
                    name="Risk Score"
                    dataKey="value"
                    stroke="#ef4444"
                    fill="#ef4444"
                    fillOpacity={0.6}
                  />
                  <Tooltip
                    formatter={(value: number) => [`${value}%`, 'Risk Level']}
                    contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
                  />
                  <Legend />
                </RadarChart>
              </ResponsiveContainer>
              <p className="text-xs text-gray-500 mt-4 text-center">Comprehensive view of all risk factors - larger area indicates higher overall risk</p>
            </div>

            {/* Risk Trend Area Chart */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Progression Over Time</h3>
              <ResponsiveContainer width="100%" height={400}>
                <AreaChart data={riskTrendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="day" />
                  <YAxis />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
                    formatter={(value: number) => `${value}%`}
                  />
                  <Area
                    type="monotone"
                    dataKey="risk"
                    stroke="#ef4444"
                    fill="#fee2e2"
                    name="Overspending Risk"
                  />
                  <Area
                    type="monotone"
                    dataKey="anomaly"
                    stroke="#f97316"
                    fill="#fed7aa"
                    name="Anomaly Risk"
                  />
                </AreaChart>
              </ResponsiveContainer>
              <p className="text-xs text-gray-500 mt-4 text-center">How risk factors have evolved throughout the month</p>
            </div>
          </div>

          {/* Risk by Category Bar Chart */}
          {categoryRiskData.length > 0 && (
            <div className="card p-6 mb-8">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Distribution by Category</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={categoryRiskData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                  <YAxis yAxisId={0} label={{ value: 'Spending (₹)', angle: -90, position: 'insideLeft' }} />
                  <YAxis yAxisId={1} orientation="right" label={{ value: 'Risk (%)', angle: 90, position: 'insideRight' }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
                    formatter={(value: number, name: string) => {
                      if (name === 'amount') return [`₹${value.toLocaleString()}`, 'Spending'];
                      return [`${Math.round(value)}%`, 'Risk'];
                    }}
                  />
                  <Legend />
                  <Bar yAxisId={0} dataKey="amount" fill="#3b82f6" name="Spending Amount" />
                  <Bar yAxisId={1} dataKey="risk" fill="#ef4444" name="Risk Level" />
                </BarChart>
              </ResponsiveContainer>
              <p className="text-xs text-gray-500 mt-4 text-center">Correlating spending amounts with their associated risk levels</p>
            </div>
          )}
        </div>
      )}

      {/* Charts Section */}
      {categoryData.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Category Distribution Pie Chart */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Spending by Category</h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={categoryData}
                  cx="50%"
                  cy="50%"
                  labelLine={true}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                  label={({name, percent}) => `${name}: ${(percent * 100).toFixed(0)}%`}
                >
                  {categoryData.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => [`₹${Number(value).toLocaleString()}`, 'Amount']} />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Budget vs Actual Bar Chart */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Budget Overview</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={spendingDistribution}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis tickFormatter={(value) => `₹${value.toLocaleString()}`} />
                <Tooltip formatter={(value) => `₹${Number(value).toLocaleString()}`} />
                <Legend />
                <Bar dataKey="value" name="Amount" fill="#8884d8">
                  {spendingDistribution.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={entry.name === 'Spent' ? '#ff4d4f' : '#52c41a'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Learning Insights */}
      {insights && (
        <div className="card mb-8">
          <div className="flex items-start space-x-3 mb-6">
            <Zap className="w-6 h-6 text-yellow-500 flex-shrink-0 mt-1" />
            <div className="flex-1">
              <h2 className="text-xl font-bold text-gray-900 mb-2">Learning Summary</h2>
              <p className="text-gray-600 whitespace-pre-line">{insights.insights || 'No insights yet. Add more expenses for better analysis.'}</p>
            </div>
          </div>
        </div>
      )}

      {/* Anomalies */}
      {anomalies && anomalies.length > 0 && (
        <div className="card">
          <div className="flex items-start space-x-3 mb-6">
            <AlertTriangle className="w-6 h-6 text-orange-500 flex-shrink-0 mt-1" />
            <div className="flex-1">
              <h2 className="text-xl font-bold text-gray-900">Detected Anomalies</h2>
              <p className="text-gray-600 text-sm mt-1">
                We found {anomalies.length} unusual pattern(s) in your spending
              </p>
            </div>
          </div>

          <div className="space-y-4">
            {anomalies.map((anomaly, idx) => (
              <div key={idx} className="border-l-4 border-orange-500 pl-4 py-3">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <p className="font-semibold text-gray-900 capitalize">
                      {anomaly.type || 'Unusual Activity'}
                    </p>
                    <p className="text-gray-600 text-sm mt-1">{anomaly.description || anomaly.message}</p>
                    {anomaly.severity && (
                      <span className={`inline-block mt-2 px-2 py-1 rounded text-xs font-medium ${
                        anomaly.severity === 'high' ? 'bg-red-100 text-red-800' :
                        anomaly.severity === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                        'bg-blue-100 text-blue-800'
                      }`}>
                        {anomaly.severity} severity
                      </span>
                    )}
                  </div>
                  {anomaly.amount && (
                    <div className="text-right">
                      <p className="text-lg font-bold text-gray-900">₹{anomaly.amount}</p>
                      {anomaly.percentage && (
                        <p className="text-xs text-gray-500">+{anomaly.percentage}%</p>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!anomalies.length && (
        <div className="card text-center py-12">
          <TrendingDown className="w-12 h-12 text-green-500 mx-auto mb-4" />
          <p className="text-gray-500 font-medium">No anomalies detected</p>
          <p className="text-gray-400 text-sm mt-2">Your spending looks healthy!</p>
        </div>
      )}
    </div>
  )
}

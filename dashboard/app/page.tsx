'use client'

import { useState, useEffect } from 'react'
import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  ComposedChart, Area
} from 'recharts'
import { TrendingUp, TrendingDown, DollarSign, Package, Users, ShoppingCart } from 'lucide-react'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

// Colores para gráficos
const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8', '#82ca9d']

interface SalesData {
  periodo: string
  brand_id: string
  num_ventas: number
  monto_total: number
  cantidad_total: number
}

interface ProductData {
  sku: string
  producto_nombre: string
  brand_id: string
  num_ventas: number
  cantidad_total: number
  monto_total: number
}

interface KPI {
  title: string
  value: string
  change: number
  icon: any
  color: string
}

export default function Dashboard() {
  const [salesByMonth, setSalesByMonth] = useState<SalesData[]>([])
  const [topProducts, setTopProducts] = useState<ProductData[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      // Fetch sales by month
      const salesRes = await fetch(`${API_URL}/api/v1/ventas/por-mes?limit=12`)
      const salesData = await salesRes.json()
      setSalesByMonth(salesData)

      // Fetch top products
      const productsRes = await fetch(`${API_URL}/api/v1/top-productos?limit=10`)
      const productsData = await productsRes.json()
      setTopProducts(productsData)

      setLoading(false)
    } catch (error) {
      console.error('Error fetching data:', error)
      setLoading(false)
    }
  }

  // Calculate KPIs
  const calculateKPIs = (): KPI[] => {
    const totalVentas = salesByMonth.reduce((sum, item) => sum + item.num_ventas, 0)
    const totalMonto = salesByMonth.reduce((sum, item) => sum + item.monto_total, 0)
    const avgTicket = totalVentas > 0 ? totalMonto / totalVentas : 0

    return [
      {
        title: 'Ventas Totales',
        value: `$${(totalMonto / 1000000).toFixed(1)}M`,
        change: 12.5,
        icon: DollarSign,
        color: 'text-green-600'
      },
      {
        title: 'Cantidad de Ventas',
        value: totalVentas.toLocaleString(),
        change: 8.2,
        icon: ShoppingCart,
        color: 'text-blue-600'
      },
      {
        title: 'Ticket Promedio',
        value: `$${(avgTicket / 1000).toFixed(0)}K`,
        change: 4.3,
        icon: TrendingUp,
        color: 'text-purple-600'
      },
      {
        title: 'Productos Activos',
        value: topProducts.length.toString(),
        change: -2.1,
        icon: Package,
        color: 'text-orange-600'
      }
    ]
  }

  // Prepare data for brand comparison
  const prepareBrandComparison = () => {
    const brands = [...new Set(salesByMonth.map(item => item.brand_id))]
    const periods = [...new Set(salesByMonth.map(item => item.periodo))].sort()

    return periods.map(periodo => {
      const data: any = { periodo }
      brands.forEach(brand => {
        const item = salesByMonth.find(s => s.periodo === periodo && s.brand_id === brand)
        data[brand] = item ? item.monto_total / 1000000 : 0
      })
      return data
    })
  }

  // Prepare sales trend with forecast
  const prepareSalesTrend = () => {
    const monthlyData = salesByMonth
      .sort((a, b) => a.periodo.localeCompare(b.periodo))
      .map(item => ({
        periodo: item.periodo,
        real: item.monto_total / 1000000,
        proyectado: null as number | null
      }))

    // Simple linear forecast for next 3 months
    if (monthlyData.length >= 3) {
      const lastThree = monthlyData.slice(-3)
      const avgGrowth = (lastThree[2].real - lastThree[0].real) / 2

      for (let i = 1; i <= 3; i++) {
        const lastValue = monthlyData[monthlyData.length - 1].real
        monthlyData.push({
          periodo: `Proyección +${i}`,
          real: null as any,
          proyectado: lastValue + (avgGrowth * i)
        })
      }
    }

    return monthlyData
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Cargando dashboard...</p>
        </div>
      </div>
    )
  }

  const kpis = calculateKPIs()
  const brandComparison = prepareBrandComparison()
  const salesTrend = prepareSalesTrend()

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-gray-900">MISPA 2025</h1>
        <p className="text-gray-600 mt-2">Business Intelligence Dashboard</p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {kpis.map((kpi, index) => (
          <div key={index} className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center justify-between mb-4">
              <div className={`p-3 rounded-lg bg-gray-50 ${kpi.color}`}>
                <kpi.icon className="w-6 h-6" />
              </div>
              <div className={`flex items-center ${kpi.change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {kpi.change >= 0 ? <TrendingUp className="w-4 h-4 mr-1" /> : <TrendingDown className="w-4 h-4 mr-1" />}
                <span className="text-sm font-semibold">{Math.abs(kpi.change)}%</span>
              </div>
            </div>
            <h3 className="text-gray-600 text-sm">{kpi.title}</h3>
            <p className="text-2xl font-bold text-gray-900 mt-1">{kpi.value}</p>
          </div>
        ))}
      </div>

      {/* Main Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Sales Trend with Forecast */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Tendencia y Proyección de Ventas</h2>
          <ResponsiveContainer width="100%" height={300}>
            <ComposedChart data={salesTrend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="periodo" angle={-45} textAnchor="end" height={80} />
              <YAxis label={{ value: 'Millones $', angle: -90, position: 'insideLeft' }} />
              <Tooltip formatter={(value: any) => `$${value.toFixed(2)}M`} />
              <Legend />
              <Area type="monotone" dataKey="real" fill="#8884d8" stroke="#8884d8" name="Ventas Reales" />
              <Line type="monotone" dataKey="proyectado" stroke="#ff7300" strokeDasharray="5 5" strokeWidth={2} name="Proyección" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        {/* Brand Comparison */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Comparación por Marca</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={brandComparison}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="periodo" angle={-45} textAnchor="end" height={80} />
              <YAxis label={{ value: 'Millones $', angle: -90, position: 'insideLeft' }} />
              <Tooltip formatter={(value: any) => `$${value.toFixed(2)}M`} />
              <Legend />
              <Bar dataKey="bluefishing" fill="#0088FE" name="BlueFishing" />
              <Bar dataKey="epicbike" fill="#00C49F" name="EpicBike" />
              <Bar dataKey="unknown" fill="#FFBB28" name="Sin categorizar" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Top Products */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h2 className="text-xl font-bold text-gray-900 mb-4">Top 10 Productos más Vendidos</h2>
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={topProducts} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" />
            <YAxis dataKey="producto_nombre" type="category" width={200} />
            <Tooltip formatter={(value: any) => `$${(value / 1000000).toFixed(2)}M`} />
            <Legend />
            <Bar dataKey="monto_total" fill="#8884d8" name="Monto Total" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Product Performance Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <div className="p-6">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Análisis Detallado de Productos</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Producto</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">SKU</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Marca</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Unidades</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Monto Total</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Precio Promedio</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {topProducts.map((product, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {product.producto_nombre}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {product.sku}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    <span className={`px-2 py-1 rounded-full text-xs font-semibold ${
                      product.brand_id === 'bluefishing' ? 'bg-blue-100 text-blue-800' :
                      product.brand_id === 'epicbike' ? 'bg-green-100 text-green-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {product.brand_id}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 text-right">
                    {product.cantidad_total.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 text-right">
                    ${(product.monto_total / 1000000).toFixed(2)}M
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 text-right">
                    ${(product.monto_total / product.cantidad_total / 1000).toFixed(0)}K
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

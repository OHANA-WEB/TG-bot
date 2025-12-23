import { useEffect, useState } from "react";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Users, Globe, Languages, Activity, FileText, ClipboardList } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COUNTRY_LABELS = {
  ukraine: "🇺🇦 Ukraine",
  india: "🇮🇳 India",
  nigeria: "🇳🇬 Nigeria",
  venezuela: "🇻🇪 Venezuela",
  argentina: "🇦🇷 Argentina",
  kazakhstan: "🇰🇿 Kazakhstan",
  georgia: "🇬🇪 Georgia",
};

const LANGUAGE_LABELS = {
  en: "🇬🇧 English",
  uk: "🇺🇦 Ukrainian",
  ru: "🇷🇺 Russian",
  es: "🇪🇸 Spanish",
};

const CHART_COLORS = ["#0ea5e9", "#f59e0b", "#10b981", "#8b5cf6", "#ef4444", "#06b6d4", "#ec4899"];

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [dailyData, setDailyData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, dailyRes] = await Promise.all([
          axios.get(`${API}/dashboard/stats`),
          axios.get(`${API}/analytics/daily?days=7`),
        ]);
        setStats(statsRes.data);
        setDailyData(dailyRes.data);
      } catch (error) {
        console.error("Failed to fetch dashboard data:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 60000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-sky-500"></div>
      </div>
    );
  }

  const countryData = stats
    ? Object.entries(stats.users_by_country).map(([key, value]) => ({
        name: COUNTRY_LABELS[key] || key,
        value,
      }))
    : [];

  const languageData = stats
    ? Object.entries(stats.users_by_language).map(([key, value]) => ({
        name: LANGUAGE_LABELS[key] || key,
        value,
      }))
    : [];

  return (
    <div className="p-8" data-testid="dashboard-page">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 font-heading">Dashboard</h1>
        <p className="text-slate-500 mt-1">Overview of your HR bot performance</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-6 mb-8">
        <Card className="stat-card card-hover" data-testid="stat-total-users">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Total Users</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {stats?.total_users || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-sky-100 rounded-lg flex items-center justify-center">
                <Users className="text-sky-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card card-hover" data-testid="stat-countries">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Countries</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {Object.keys(stats?.users_by_country || {}).length}
                </p>
              </div>
              <div className="w-12 h-12 bg-emerald-100 rounded-lg flex items-center justify-center">
                <Globe className="text-emerald-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card card-hover" data-testid="stat-languages">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Languages</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {Object.keys(stats?.users_by_language || {}).length}
                </p>
              </div>
              <div className="w-12 h-12 bg-amber-100 rounded-lg flex items-center justify-center">
                <Languages className="text-amber-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card card-hover" data-testid="stat-interactions">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Today's Interactions</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {stats?.interactions_today || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
                <Activity className="text-purple-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card card-hover" data-testid="stat-applications">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Total Applications</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {stats?.total_applications || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-rose-100 rounded-lg flex items-center justify-center">
                <FileText className="text-rose-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card card-hover" data-testid="stat-new-applications">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">New Applications</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {stats?.new_applications || 0}
                </p>
              </div>
              <div className="w-12 h-12 bg-teal-100 rounded-lg flex items-center justify-center">
                <ClipboardList className="text-teal-600" size={24} />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Users by Country */}
        <Card className="chart-container" data-testid="chart-countries">
          <CardHeader>
            <CardTitle className="text-lg font-semibold text-slate-800">
              Users by Country
            </CardTitle>
          </CardHeader>
          <CardContent>
            {countryData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={countryData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, percent }) =>
                      `${name.split(" ")[0]} ${(percent * 100).toFixed(0)}%`
                    }
                    labelLine={false}
                  >
                    {countryData.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={CHART_COLORS[index % CHART_COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "white",
                      border: "1px solid #e2e8f0",
                      borderRadius: "8px",
                    }}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-slate-400">
                No data available
              </div>
            )}
          </CardContent>
        </Card>

        {/* Users by Language */}
        <Card className="chart-container" data-testid="chart-languages">
          <CardHeader>
            <CardTitle className="text-lg font-semibold text-slate-800">
              Users by Language
            </CardTitle>
          </CardHeader>
          <CardContent>
            {languageData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={languageData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fill: "#64748b", fontSize: 12 }} />
                  <YAxis
                    dataKey="name"
                    type="category"
                    width={100}
                    tick={{ fill: "#64748b", fontSize: 12 }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "white",
                      border: "1px solid #e2e8f0",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="value" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-slate-400">
                No data available
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Daily Registrations Chart */}
      <Card className="chart-container mb-8" data-testid="chart-daily">
        <CardHeader>
          <CardTitle className="text-lg font-semibold text-slate-800">
            Daily User Registrations (Last 7 Days)
          </CardTitle>
        </CardHeader>
        <CardContent>
          {dailyData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={dailyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#64748b", fontSize: 12 }}
                  tickFormatter={(value) => {
                    const date = new Date(value);
                    return date.toLocaleDateString("en-US", {
                      month: "short",
                      day: "numeric",
                    });
                  }}
                />
                <YAxis tick={{ fill: "#64748b", fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "white",
                    border: "1px solid #e2e8f0",
                    borderRadius: "8px",
                  }}
                  labelFormatter={(value) => {
                    const date = new Date(value);
                    return date.toLocaleDateString("en-US", {
                      weekday: "long",
                      month: "long",
                      day: "numeric",
                    });
                  }}
                />
                <Bar dataKey="count" fill="#0ea5e9" radius={[4, 4, 0, 0]} name="New Users" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[250px] flex items-center justify-center text-slate-400">
              No data available yet
            </div>
          )}
        </CardContent>
      </Card>

      {/* Recent Users */}
      <Card className="chart-container" data-testid="recent-users">
        <CardHeader>
          <CardTitle className="text-lg font-semibold text-slate-800">
            Recent Users
          </CardTitle>
        </CardHeader>
        <CardContent>
          {stats?.recent_users?.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Username</th>
                    <th>Country</th>
                    <th>Language</th>
                    <th>Joined</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_users.map((user, index) => (
                    <tr key={user.telegram_id || index}>
                      <td className="font-medium text-slate-900">
                        {user.first_name} {user.last_name}
                      </td>
                      <td className="text-slate-500">
                        {user.username ? `@${user.username}` : "-"}
                      </td>
                      <td>
                        {user.country ? (
                          <span className={`badge-country badge-${user.country}`}>
                            {COUNTRY_LABELS[user.country] || user.country}
                          </span>
                        ) : (
                          <span className="text-slate-400">-</span>
                        )}
                      </td>
                      <td>
                        {user.language ? (
                          <span className={`badge-lang badge-${user.language}`}>
                            {LANGUAGE_LABELS[user.language] || user.language}
                          </span>
                        ) : (
                          <span className="text-slate-400">-</span>
                        )}
                      </td>
                      <td className="text-slate-500">
                        {user.created_at
                          ? new Date(user.created_at).toLocaleDateString()
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="py-8 text-center text-slate-400">
              No users yet. Share your bot to get started!
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

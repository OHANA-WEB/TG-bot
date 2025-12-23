import { useEffect, useState } from "react";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import { ChevronLeft, ChevronRight, Download, Filter } from "lucide-react";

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

export default function Users() {
  const [users, setUsers] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [countryFilter, setCountryFilter] = useState("all");
  const [languageFilter, setLanguageFilter] = useState("all");
  const limit = 20;

  useEffect(() => {
    fetchUsers();
  }, [page, countryFilter, languageFilter]);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        skip: String(page * limit),
        limit: String(limit),
      });
      if (countryFilter !== "all") params.append("country", countryFilter);
      if (languageFilter !== "all") params.append("language", languageFilter);

      const [usersRes, countRes] = await Promise.all([
        axios.get(`${API}/users?${params}`),
        axios.get(`${API}/users/count?${params}`),
      ]);

      setUsers(usersRes.data);
      setTotalCount(countRes.data.count);
    } catch (error) {
      console.error("Failed to fetch users:", error);
    } finally {
      setLoading(false);
    }
  };

  const exportUsers = () => {
    const csvContent = [
      ["Telegram ID", "Username", "First Name", "Last Name", "Country", "Language", "Created At"],
      ...users.map((u) => [
        u.telegram_id,
        u.username || "",
        u.first_name || "",
        u.last_name || "",
        u.country || "",
        u.language || "",
        u.created_at || "",
      ]),
    ]
      .map((row) => row.join(","))
      .join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `white-sky-users-${new Date().toISOString().split("T")[0]}.csv`;
    a.click();
  };

  const totalPages = Math.ceil(totalCount / limit);

  return (
    <div className="p-8" data-testid="users-page">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 font-heading">Users</h1>
          <p className="text-slate-500 mt-1">
            Manage and view all bot users ({totalCount} total)
          </p>
        </div>
        <Button
          onClick={exportUsers}
          className="bg-sky-500 hover:bg-sky-600 text-white"
          data-testid="export-btn"
        >
          <Download size={18} className="mr-2" />
          Export CSV
        </Button>
      </div>

      {/* Filters */}
      <Card className="mb-6" data-testid="filters-card">
        <CardContent className="pt-6">
          <div className="flex items-center gap-4 flex-wrap">
            <div className="flex items-center gap-2">
              <Filter size={18} className="text-slate-400" />
              <span className="text-sm font-medium text-slate-700">Filters:</span>
            </div>
            <Select
              value={countryFilter}
              onValueChange={(value) => {
                setCountryFilter(value);
                setPage(0);
              }}
            >
              <SelectTrigger className="w-48" data-testid="country-filter">
                <SelectValue placeholder="All Countries" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Countries</SelectItem>
                {Object.entries(COUNTRY_LABELS).map(([key, label]) => (
                  <SelectItem key={key} value={key}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select
              value={languageFilter}
              onValueChange={(value) => {
                setLanguageFilter(value);
                setPage(0);
              }}
            >
              <SelectTrigger className="w-48" data-testid="language-filter">
                <SelectValue placeholder="All Languages" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Languages</SelectItem>
                {Object.entries(LANGUAGE_LABELS).map(([key, label]) => (
                  <SelectItem key={key} value={key}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {(countryFilter !== "all" || languageFilter !== "all") && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setCountryFilter("all");
                  setLanguageFilter("all");
                  setPage(0);
                }}
                className="text-slate-500"
                data-testid="clear-filters"
              >
                Clear filters
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Users Table */}
      <Card data-testid="users-table-card">
        <CardContent className="p-0">
          {loading ? (
            <div className="p-8 flex items-center justify-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-sky-500"></div>
            </div>
          ) : users.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="users-table" data-testid="users-table">
                <thead>
                  <tr>
                    <th>Telegram ID</th>
                    <th>User</th>
                    <th>Username</th>
                    <th>Country</th>
                    <th>Language</th>
                    <th>Registered</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user, index) => (
                    <tr key={user.telegram_id || index}>
                      <td className="font-mono text-slate-600">{user.telegram_id}</td>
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
                          ? new Date(user.created_at).toLocaleString()
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8 text-center text-slate-400">
              No users found matching your filters
            </div>
          )}
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="mt-6 flex items-center justify-between" data-testid="pagination">
          <p className="text-sm text-slate-500">
            Showing {page * limit + 1} to {Math.min((page + 1) * limit, totalCount)} of{" "}
            {totalCount} users
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page - 1)}
              disabled={page === 0}
              data-testid="prev-page"
            >
              <ChevronLeft size={16} />
              Previous
            </Button>
            <span className="text-sm text-slate-600 px-3">
              Page {page + 1} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page + 1)}
              disabled={page >= totalPages - 1}
              data-testid="next-page"
            >
              Next
              <ChevronRight size={16} />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

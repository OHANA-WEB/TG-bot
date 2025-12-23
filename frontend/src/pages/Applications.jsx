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
import { Badge } from "../components/ui/badge";
import { ChevronLeft, ChevronRight, CheckCircle, Clock, XCircle, Phone, User, MapPin, Calendar } from "lucide-react";
import { toast } from "sonner";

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

const AGE_LABELS = {
  "17_35": "17-35 years",
  "35_plus": "35+ years",
};

const SHIFT_LABELS = {
  day: "🌆 Day: 07:00–16:00",
  night: "🌙 Night: 16:00–00:00",
};

const STATUS_CONFIG = {
  new: { label: "New", color: "bg-amber-100 text-amber-800", icon: Clock },
  contacted: { label: "Contacted", color: "bg-blue-100 text-blue-800", icon: Phone },
  approved: { label: "Approved", color: "bg-emerald-100 text-emerald-800", icon: CheckCircle },
  rejected: { label: "Rejected", color: "bg-rose-100 text-rose-800", icon: XCircle },
};

export default function Applications() {
  const [applications, setApplications] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [statusFilter, setStatusFilter] = useState("all");
  const limit = 20;

  useEffect(() => {
    fetchApplications();
  }, [page, statusFilter]);

  const fetchApplications = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        skip: String(page * limit),
        limit: String(limit),
      });
      if (statusFilter !== "all") params.append("status", statusFilter);

      const [appsRes, countRes] = await Promise.all([
        axios.get(`${API}/applications?${params}`),
        axios.get(`${API}/applications/count?${params}`),
      ]);

      setApplications(appsRes.data);
      setTotalCount(countRes.data.count);
    } catch (error) {
      console.error("Failed to fetch applications:", error);
      toast.error("Failed to load applications");
    } finally {
      setLoading(false);
    }
  };

  const updateStatus = async (telegramId, newStatus) => {
    try {
      await axios.patch(`${API}/applications/${telegramId}/status?status=${newStatus}`);
      toast.success(`Status updated to ${STATUS_CONFIG[newStatus].label}`);
      fetchApplications();
    } catch (error) {
      toast.error("Failed to update status");
    }
  };

  const totalPages = Math.ceil(totalCount / limit);

  return (
    <div className="p-8" data-testid="applications-page">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 font-heading">Applications</h1>
        <p className="text-slate-500 mt-1">
          Manage job applications ({totalCount} total)
        </p>
      </div>

      {/* Filters */}
      <Card className="mb-6" data-testid="filters-card">
        <CardContent className="pt-6">
          <div className="flex items-center gap-4 flex-wrap">
            <span className="text-sm font-medium text-slate-700">Filter by status:</span>
            <Select
              value={statusFilter}
              onValueChange={(value) => {
                setStatusFilter(value);
                setPage(0);
              }}
            >
              <SelectTrigger className="w-48" data-testid="status-filter">
                <SelectValue placeholder="All Statuses" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                {Object.entries(STATUS_CONFIG).map(([key, config]) => (
                  <SelectItem key={key} value={key}>
                    {config.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {statusFilter !== "all" && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setStatusFilter("all");
                  setPage(0);
                }}
                className="text-slate-500"
              >
                Clear filter
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Applications List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-sky-500"></div>
        </div>
      ) : applications.length > 0 ? (
        <div className="grid gap-4">
          {applications.map((app, index) => {
            const StatusIcon = STATUS_CONFIG[app.status]?.icon || Clock;
            const user = app.user || {};
            
            return (
              <Card key={app.telegram_id || index} className="card-hover" data-testid={`application-${app.telegram_id}`}>
                <CardContent className="pt-6">
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    {/* User Info */}
                    <div className="flex items-start gap-4">
                      <div className="w-12 h-12 bg-slate-100 rounded-full flex items-center justify-center">
                        <User className="text-slate-500" size={24} />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="font-semibold text-slate-900">
                            {user.first_name} {user.last_name}
                          </h3>
                          <Badge className={STATUS_CONFIG[app.status]?.color || "bg-slate-100"}>
                            <StatusIcon size={12} className="mr-1" />
                            {STATUS_CONFIG[app.status]?.label || app.status}
                          </Badge>
                        </div>
                        <p className="text-sm text-slate-500">
                          {user.username ? `@${user.username}` : "No username"} • ID: {app.telegram_id}
                        </p>
                        {app.phone && (
                          <p className="text-sm text-sky-600 mt-1">
                            <Phone size={14} className="inline mr-1" />
                            {app.phone}
                          </p>
                        )}
                      </div>
                    </div>

                    {/* Application Details */}
                    <div className="flex flex-wrap gap-3 text-sm">
                      <div className="flex items-center gap-1 px-3 py-1 bg-slate-50 rounded-lg">
                        <MapPin size={14} className="text-slate-400" />
                        <span>{COUNTRY_LABELS[user.country] || user.country || "N/A"}</span>
                      </div>
                      <div className="flex items-center gap-1 px-3 py-1 bg-slate-50 rounded-lg">
                        <Calendar size={14} className="text-slate-400" />
                        <span>{AGE_LABELS[app.age] || app.age || "N/A"}</span>
                      </div>
                      <div className="flex items-center gap-1 px-3 py-1 bg-slate-50 rounded-lg">
                        <Clock size={14} className="text-slate-400" />
                        <span>{SHIFT_LABELS[app.shift] || app.shift || "N/A"}</span>
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex gap-2">
                      <Select
                        value={app.status}
                        onValueChange={(value) => updateStatus(app.telegram_id, value)}
                      >
                        <SelectTrigger className="w-36">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {Object.entries(STATUS_CONFIG).map(([key, config]) => (
                            <SelectItem key={key} value={key}>
                              {config.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  {/* Timestamp */}
                  <p className="text-xs text-slate-400 mt-4">
                    Applied: {app.created_at ? new Date(app.created_at).toLocaleString() : "N/A"}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12 text-center text-slate-400">
            No applications found
          </CardContent>
        </Card>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="mt-6 flex items-center justify-between" data-testid="pagination">
          <p className="text-sm text-slate-500">
            Showing {page * limit + 1} to {Math.min((page + 1) * limit, totalCount)} of{" "}
            {totalCount} applications
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page - 1)}
              disabled={page === 0}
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

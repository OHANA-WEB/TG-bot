import { Outlet, NavLink } from "react-router-dom";
import { LayoutDashboard, Users, Bot, FileText } from "lucide-react";
import { useEffect, useState } from "react";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Layout() {
  const [botStatus, setBotStatus] = useState("unknown");
  const [newApps, setNewApps] = useState(0);

  useEffect(() => {
    const checkStatus = async () => {
      try {
        const [botRes, appsRes] = await Promise.all([
          axios.get(`${API}/bot/status`),
          axios.get(`${API}/applications/count?status=new`)
        ]);
        setBotStatus(botRes.data.status);
        setNewApps(appsRes.data.count);
      } catch (error) {
        setBotStatus("error");
      }
    };

    checkStatus();
    const interval = setInterval(checkStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-slate-50/50 flex">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col fixed h-full">
        {/* Logo */}
        <div className="p-6 border-b border-slate-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-sky-500 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-lg">WS</span>
            </div>
            <div>
              <h1 className="font-heading font-bold text-slate-900">White Sky</h1>
              <p className="text-xs text-slate-500">HR Bot Admin</p>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-1">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `nav-link ${isActive ? "active" : ""}`
            }
            data-testid="nav-dashboard"
          >
            <LayoutDashboard size={20} />
            <span>Dashboard</span>
          </NavLink>
          <NavLink
            to="/users"
            className={({ isActive }) =>
              `nav-link ${isActive ? "active" : ""}`
            }
            data-testid="nav-users"
          >
            <Users size={20} />
            <span>Users</span>
          </NavLink>
          <NavLink
            to="/applications"
            className={({ isActive }) =>
              `nav-link ${isActive ? "active" : ""}`
            }
            data-testid="nav-applications"
          >
            <FileText size={20} />
            <span>Applications</span>
            {newApps > 0 && (
              <span className="ml-auto bg-rose-500 text-white text-xs px-2 py-0.5 rounded-full">
                {newApps}
              </span>
            )}
          </NavLink>
        </nav>

        {/* Bot Status */}
        <div className="p-4 border-t border-slate-200">
          <div className="flex items-center gap-3 px-4 py-3 bg-slate-50 rounded-lg">
            <Bot size={20} className="text-slate-500" />
            <div className="flex-1">
              <p className="text-sm font-medium text-slate-700">Telegram Bot</p>
              <div className="flex items-center gap-2">
                <span
                  className={`w-2 h-2 rounded-full ${
                    botStatus === "running"
                      ? "bg-emerald-500 status-online"
                      : botStatus === "stopped"
                      ? "bg-slate-400"
                      : "bg-amber-500"
                  }`}
                />
                <span className="text-xs text-slate-500 capitalize">
                  {botStatus}
                </span>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 ml-64">
        <Outlet />
      </main>
    </div>
  );
}

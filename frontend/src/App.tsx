import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { Search, FileText } from "lucide-react";
import SearchPage from "@/pages/SearchPage";
import DocumentsPage from "@/pages/DocumentsPage";
import clsx from "clsx";

function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-gray-950">
      {/* Sidebar nav */}
      <nav className="w-14 border-r border-gray-800 flex flex-col items-center py-4 gap-4 shrink-0">
        <NavLink
          to="/"
          title="Search"
          className={({ isActive }) =>
            clsx(
              "p-2.5 rounded transition",
              isActive ? "bg-cyan-950 text-cyan-400" : "text-gray-600 hover:text-gray-400"
            )
          }
        >
          <Search size={18} />
        </NavLink>
        <NavLink
          to="/documents"
          title="Documents"
          className={({ isActive }) =>
            clsx(
              "p-2.5 rounded transition",
              isActive ? "bg-cyan-950 text-cyan-400" : "text-gray-600 hover:text-gray-400"
            )
          }
        >
          <FileText size={18} />
        </NavLink>
      </nav>
      <div className="flex-1 overflow-auto">{children}</div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<SearchPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

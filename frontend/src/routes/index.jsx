import { Navigate } from "react-router-dom";
import { ProtectedRoute } from "@/features/auth/ProtectedRoute";
import { ReportingPeriodsPage } from "@/features/periods/ReportingPeriodsPage";
import { SettingsPage } from "@/features/settings/SettingsPage";
import { AppLayout } from "@/layouts/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import { ModulePage } from "@/pages/ModulePage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { NAV_ITEMS } from "@/routes/navigation";

// Modules that have real pages. Every other module renders the honest "not implemented" page.
const IMPLEMENTED = {
  "reporting-periods": <ReportingPeriodsPage />,
  settings: <SettingsPage />,
};

export const routes = [
  { path: "/login", element: <LoginPage /> },
  {
    path: "/",
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { index: true, element: <Navigate to="/overview" replace /> },
          { path: "overview", element: <OverviewPage /> },
          ...NAV_ITEMS.filter((item) => item.key !== "overview").map((item) => ({
            path: item.path.slice(1),
            element: IMPLEMENTED[item.key] ?? <ModulePage navKey={item.key} />,
          })),
          { path: "*", element: <NotFoundPage /> },
        ],
      },
    ],
  },
];

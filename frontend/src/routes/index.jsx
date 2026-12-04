import { Navigate } from "react-router-dom";
import { AppLayout } from "@/layouts/AppLayout";
import { ModulePage } from "@/pages/ModulePage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { NAV_ITEMS } from "@/routes/navigation";

export const routes = [
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/overview" replace /> },
      { path: "overview", element: <OverviewPage /> },
      ...NAV_ITEMS.filter((item) => item.key !== "overview").map((item) => ({
        path: item.path.slice(1),
        element: <ModulePage navKey={item.key} />,
      })),
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

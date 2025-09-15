import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";

export function RequireRole({
  allow,
  children,
}: {
  allow: string[];
  children: ReactNode;
}) {
  const role = localStorage.getItem("role");

  if (!role) return <Navigate to="/login" replace />;
  if (!allow.includes(role)) return <Navigate to="/" replace />;

  return <>{children}</>;
}

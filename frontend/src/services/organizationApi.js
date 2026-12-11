import { apiGet, apiPatch, apiPost, apiPut } from "@/services/apiClient";

function query(params) {
  const search = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

// Organization
export const getTenant = () => apiGet("/api/v1/tenant");
export const updateTenant = (name) => apiPatch("/api/v1/tenant", { name });

// Reporting entities
export const listEntities = (params) => apiGet(`/api/v1/entities${query(params)}`);
export const createEntity = (body) => apiPost("/api/v1/entities", body);

// Reporting periods
export const listPeriods = (params) => apiGet(`/api/v1/reporting-periods${query(params)}`);
export const createPeriod = (body) => apiPost("/api/v1/reporting-periods", body);
export const transitionPeriod = (id, targetStatus, comment) =>
  apiPost(`/api/v1/reporting-periods/${id}/transition`, { target_status: targetStatus, comment });

// Users
export const listUsers = (params) => apiGet(`/api/v1/users${query(params)}`);
export const createUser = (body) => apiPost("/api/v1/users", body);
export const updateUser = (id, body) => apiPatch(`/api/v1/users/${id}`, body);
export const setUserRoles = (id, roleNames) => apiPut(`/api/v1/users/${id}/roles`, { role_names: roleNames });

// Roles and permissions
export const listRoles = () => apiGet("/api/v1/roles");
export const listPermissions = () => apiGet("/api/v1/permissions");
export const createRole = (body) => apiPost("/api/v1/roles", body);
export const setRolePermissions = (id, permissions) => apiPut(`/api/v1/roles/${id}/permissions`, { permissions });

const rawApiBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
const API_BASE = rawApiBase
  ? rawApiBase.endsWith('/api')
    ? rawApiBase
    : `${rawApiBase}/api`
  : '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data.detail === 'string') {
        message = data.detail;
      } else if (data.detail && Array.isArray(data.detail.errors)) {
        message = `${data.detail.message || 'Validation error'}: ${data.detail.errors.join(' ')}`;
      } else if (Array.isArray(data.detail)) {
        message = data.detail
          .map((e) => `${(e.loc || []).slice(1).join('.')}: ${e.msg}`)
          .join('; ');
      }
    } catch {
      // keep fallback message
    }
    throw new Error(message);
  }

  return res.json();
}

export const api = {
  // Depots
  getDepots: () => request('/depots'),
  createDepot: (data) => request('/depots', { method: 'POST', body: JSON.stringify(data) }),
  updateDepot: (id, data) =>
    request(`/depots/${encodeURIComponent(id)}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteDepot: (id) =>
    request(`/depots/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Customers
  getCustomers: () => request('/customers'),
  createCustomer: (data) => request('/customers', { method: 'POST', body: JSON.stringify(data) }),
  updateCustomer: (id, data) =>
    request(`/customers/${encodeURIComponent(id)}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteCustomer: (id) =>
    request(`/customers/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Vehicles
  getVehicles: () => request('/vehicles'),
  createVehicle: (data) => request('/vehicles', { method: 'POST', body: JSON.stringify(data) }),
  updateVehicle: (id, data) =>
    request(`/vehicles/${encodeURIComponent(id)}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteVehicle: (id) =>
    request(`/vehicles/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Data IO
  loadDemoData: () => request('/demo-data', { method: 'POST' }),
  uploadCsv: (entityType, file) => {
    const form = new FormData();
    form.append('entity_type', entityType);
    form.append('file', file);
    return request('/upload', { method: 'POST', body: form });
  },

  // Optimization & Routes (with AbortController timeout to avoid hanging UI)
  optimize: (payload) => {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 45000);
    return request('/optimize', {
      method: 'POST',
      body: JSON.stringify(payload),
      signal: controller.signal,
    })
      .catch((err) => {
        if (err.name === 'AbortError') {
          throw new Error('Optimization timed out after 45 seconds. Try reducing the solver time limit or disabling OSRM.');
        }
        throw err;
      })
      .finally(() => clearTimeout(timeoutId));
  },
  getRoutes: () => request('/routes'),
  getHistory: () => request('/routes/history'),

  // Analytics
  getAnalytics: () => request('/analytics'),

  // Exports
  exportCsv: async (type = 'routes') => {
    const res = await fetch(`${API_BASE}/export?type=${encodeURIComponent(type)}`);
    if (!res.ok) {
      let msg = `Export failed (${res.status})`;
      try {
        const data = await res.json();
        msg = data.detail || msg;
      } catch {
        // ignore
      }
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    const filenameMap = {
      routes: 'routeopt_optimized_routes.csv',
      assignments: 'routeopt_vehicle_assignments.csv',
      summary: 'routeopt_optimization_summary.csv',
    };
    link.download = filenameMap[type] || 'routeopt_export.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  // Optional Phase 7: Forecast
  getForecastStatus: () => request('/forecast/status'),
  runForecast: (payload) =>
    request('/forecast', { method: 'POST', body: JSON.stringify(payload) }),
};

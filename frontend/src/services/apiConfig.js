const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

export const validateApiBaseUrl = (value, isProduction = false) => {
  const candidate = typeof value === 'string' ? value.trim() : '';
  if (!candidate) {
    throw new Error('Enter a backend API base URL.');
  }

  let url;
  try {
    url = new URL(candidate);
  } catch {
    throw new Error('Enter a valid absolute HTTP or HTTPS URL.');
  }

  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) {
    throw new Error('Use an HTTP(S) URL without embedded credentials.');
  }
  if (url.pathname !== '/' || url.search || url.hash) {
    throw new Error('Use the backend origin only, without a path, query, or fragment.');
  }

  const isLocalHost = LOCAL_HOSTS.has(url.hostname.toLowerCase());
  if (isProduction && (url.protocol !== 'https:' || isLocalHost)) {
    throw new Error('Production API URLs must use HTTPS and a public host.');
  }
  if (url.protocol === 'http:' && !isLocalHost) {
    throw new Error('Unencrypted HTTP is allowed only for a local development backend.');
  }

  return url.origin;
};

export const setApiBaseUrl = (client, value, isProduction = false) => {
  const validatedUrl = validateApiBaseUrl(value, isProduction);
  client.defaults.baseURL = validatedUrl;
  return validatedUrl;
};

export const resolveApiBaseUrl = (configuredUrl, isProduction, location) => {
  if (configuredUrl?.trim()) {
    return validateApiBaseUrl(configuredUrl, isProduction);
  }
  if (isProduction) {
    throw new Error('VITE_API_BASE_URL must be set for production builds.');
  }

  const hostname = location.hostname || '127.0.0.1';
  if (
    location.protocol === 'https:' ||
    location.port === '' ||
    ['80', '443'].includes(location.port)
  ) {
    return validateApiBaseUrl(location.origin, false);
  }
  return validateApiBaseUrl(`http://${hostname}:8000`, false);
};

import test from 'node:test';
import assert from 'node:assert/strict';
import { resolveApiBaseUrl, setApiBaseUrl, validateApiBaseUrl } from '../src/services/apiConfig.js';

test('uses the configured API origin', () => {
  assert.equal(
    resolveApiBaseUrl('https://api.example.com/', true, {}),
    'https://api.example.com',
  );
});

test('updates the shared API client after URL validation', () => {
  const client = { defaults: { baseURL: 'http://localhost:8000' } };
  assert.equal(setApiBaseUrl(client, 'https://api.example.com', true), 'https://api.example.com');
  assert.equal(client.defaults.baseURL, 'https://api.example.com');
});

test('requires a configured API URL for production builds', () => {
  assert.throws(
    () => resolveApiBaseUrl('', true, {}),
    /VITE_API_BASE_URL must be set/,
  );
});

test('defaults development to the local backend', () => {
  assert.equal(
    resolveApiBaseUrl('', false, {
      hostname: 'localhost',
      protocol: 'http:',
      port: '3000',
      origin: 'http://localhost:3000',
    }),
    'http://localhost:8000',
  );
});

test('rejects credentials and API paths', () => {
  assert.throws(
    () => validateApiBaseUrl('https://user:password@api.example.com', true),
    /without embedded credentials/,
  );
  assert.throws(
    () => validateApiBaseUrl('https://api.example.com/v1', true),
    /origin only/,
  );
});

test('requires HTTPS for public API hosts', () => {
  assert.throws(
    () => validateApiBaseUrl('http://api.example.com', false),
    /only for a local development backend/,
  );
  assert.throws(
    () => validateApiBaseUrl('http://localhost:8000', true),
    /Production API URLs must use HTTPS/,
  );
});

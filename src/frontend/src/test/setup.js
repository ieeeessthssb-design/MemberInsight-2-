import '@testing-library/jest-dom/vitest';

// jsdom lacks fetch/localStorage wiring quirks; keep tests deterministic.
import { afterEach, vi } from 'vitest';
import { cleanup } from '@testing-library/react';

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.restoreAllMocks();
});

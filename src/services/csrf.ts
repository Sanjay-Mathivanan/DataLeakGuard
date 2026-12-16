/** CSRF token management - shared between AuthContext and apiFetch */

let csrfToken: string | null = null;

export const setCsrfToken = (token: string | null) => {
  csrfToken = token;
};

export const getCsrfToken = (): string | null => {
  return csrfToken;
};
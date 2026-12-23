// Reject obvious mistakes locally. The API validates and normalizes EmailStr.
export function plausibleEmail(value: string) {
  return /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/u.test(value.trim());
}

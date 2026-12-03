export const SESSION_KEY = "liberrex.session";

function defaultStorage() {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function tokenExpired(token) {
  try {
    const payload = token.split(".")[1];
    const padded = payload + "=".repeat((4 - (payload.length % 4)) % 4);
    const { exp } = JSON.parse(
      atob(padded.replaceAll("-", "+").replaceAll("_", "/")),
    );
    return typeof exp === "number" && exp * 1000 <= Date.now();
  } catch {
    return true;
  }
}

export function loadStoredSession(storage = defaultStorage()) {
  if (!storage) return null;
  try {
    const raw = storage.getItem(SESSION_KEY);
    if (!raw) return null;
    const session = JSON.parse(raw);
    if (
      !session?.access_token ||
      !session?.user?.email ||
      !session?.user?.role ||
      tokenExpired(session.access_token)
    ) {
      storage.removeItem(SESSION_KEY);
      return null;
    }
    return session;
  } catch {
    try {
      storage.removeItem(SESSION_KEY);
    } catch {
      // Ignore unavailable storage.
    }
    return null;
  }
}

export function saveSession(session, storage = defaultStorage()) {
  if (!storage) return;
  try {
    storage.setItem(SESSION_KEY, JSON.stringify(session));
  } catch {
    // Storage can be unavailable (private mode); keep the in-memory session.
  }
}

export function clearSession(storage = defaultStorage()) {
  if (!storage) return;
  try {
    storage.removeItem(SESSION_KEY);
  } catch {
    // Ignore unavailable storage.
  }
}

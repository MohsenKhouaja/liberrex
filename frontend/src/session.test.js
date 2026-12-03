import assert from "node:assert/strict";
import test from "node:test";

import {
  SESSION_KEY,
  clearSession,
  loadStoredSession,
  saveSession,
} from "./session.js";

function makeToken(expiresAt) {
  const encode = (value) =>
    Buffer.from(JSON.stringify(value)).toString("base64url");
  return `${encode({ alg: "HS256", typ: "JWT" })}.${encode({ sub: "user-1", exp: expiresAt })}.signature`;
}

function memoryStorage(initial = {}) {
  const values = new Map(Object.entries(initial));
  return {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  };
}

const session = {
  access_token: makeToken(Math.floor(Date.now() / 1000) + 3600),
  token_type: "bearer",
  user: { id: "user-1", email: "employee1@liberrex.test", role: "EMPLOYEE" },
};

test("a page reload restores the saved session", () => {
  const storage = memoryStorage();

  saveSession(session, storage);

  assert.deepEqual(loadStoredSession(storage), session);
});

test("an expired session is discarded", () => {
  const storage = memoryStorage();
  saveSession(
    {
      ...session,
      access_token: makeToken(Math.floor(Date.now() / 1000) - 60),
    },
    storage,
  );

  assert.equal(loadStoredSession(storage), null);
  assert.equal(storage.getItem(SESSION_KEY), null);
});

test("malformed stored data is discarded", () => {
  const storage = memoryStorage({ [SESSION_KEY]: "{not-json" });

  assert.equal(loadStoredSession(storage), null);
  assert.equal(storage.getItem(SESSION_KEY), null);
});

test("logging out clears the saved session", () => {
  const storage = memoryStorage();
  saveSession(session, storage);

  clearSession(storage);

  assert.equal(loadStoredSession(storage), null);
});

test("unavailable storage does not prevent in-memory sessions", () => {
  assert.doesNotThrow(() => saveSession(session, null));
  assert.doesNotThrow(() => clearSession(null));
  assert.equal(loadStoredSession(null), null);
});

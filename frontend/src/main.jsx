import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import {
  clearSession,
  loadStoredSession,
  saveSession,
} from "./session.js";
import "./style.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const ToastContext = createContext(null);

function ToastProvider({ children }) {
  const [toast, setToast] = useState(null);
  const showToast = useCallback((message, kind = "success") => {
    setToast({ message, kind, key: Date.now() });
  }, []);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);
  return (
    <ToastContext.Provider value={showToast}>
      {children}
      {toast && (
        <div
          className={`toast toast-${toast.kind}`}
          role={toast.kind === "error" ? "alert" : "status"}
        >
          <span>{toast.message}</span>
          <button
            aria-label="Dismiss notification"
            onClick={() => setToast(null)}
          >
            ×
          </button>
        </div>
      )}
    </ToastContext.Provider>
  );
}

function useToast() {
  return useContext(ToastContext);
}

async function api(path, token, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok)
    throw new Error(
      body.error?.message || `Request failed (${response.status})`,
    );
  return body;
}

function Login({ onLogin }) {
  const [email, setEmail] = useState("employee1@liberrex.test");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const showToast = useToast();

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api("/api/auth/login", null, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      onLogin(data);
      showToast("Signed in");
      navigate("/tasks");
    } catch (cause) {
      setError(cause.message);
      showToast(cause.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <form className="card login-card" onSubmit={submit}>
        <div className="eyebrow">LIBERREX</div>
        <h1>Task workflow</h1>
        <p className="muted">Sign in to create or review tasks.</p>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            autoComplete="username"
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
        </label>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button className="primary" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </main>
  );
}

function Shell({ user, onLogout, children }) {
  return (
    <div className="shell">
      <header className="topbar">
        <Link className="brand" to="/tasks">
          Liberrex <span>Tasks</span>
        </Link>
        <div className="user-area">
          <span>
            {user.email} <small>{user.role}</small>
          </span>
          <button className="subtle" onClick={onLogout}>
            Log out
          </button>
        </div>
      </header>
      <main className="container">{children}</main>
    </div>
  );
}

function Status({ value }) {
  return (
    <span className={`status status-${value.toLowerCase()}`}>
      {value.replaceAll("_", " ")}
    </span>
  );
}

function TaskTable({ tasks, total, page, setPage }) {
  const columns = useMemo(
    () => [
      {
        accessorKey: "title",
        header: "Task",
        cell: (info) => (
          <Link to={`/tasks/${info.row.original.id}`}>{info.getValue()}</Link>
        ),
      },
      {
        accessorKey: "status",
        header: "Status",
        cell: (info) => <Status value={info.getValue()} />,
      },
      {
        accessorKey: "updated_at",
        header: "Updated",
        cell: (info) => new Date(info.getValue()).toLocaleDateString(),
      },
    ],
    [],
  );
  const table = useReactTable({
    data: tasks,
    columns,
    getCoreRowModel: getCoreRowModel(),
    manualPagination: true,
    pageCount: Math.ceil(total / 20),
    state: { pagination: { pageIndex: page, pageSize: 20 } },
  });
  return (
    <>
      <div className="table-wrap">
        <table>
          <thead>
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id}>
                {group.headers.map((header) => (
                  <th key={header.id}>
                    {flexRender(
                      header.column.columnDef.header,
                      header.getContext(),
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="pagination">
        <span>
          {total} task{total === 1 ? "" : "s"} · Page {page + 1} of{" "}
          {Math.max(1, Math.ceil(total / 20))}
        </span>
        <div>
          <button onClick={() => setPage(page - 1)} disabled={page === 0}>
            Previous
          </button>
          <button
            onClick={() => setPage(page + 1)}
            disabled={(page + 1) * 20 >= total}
          >
            Next
          </button>
        </div>
      </div>
    </>
  );
}

function Tasks({ token, user }) {
  const [tasks, setTasks] = useState([]);
  const [meta, setMeta] = useState({ total: 0, statuses: [] });
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const showToast = useToast();

  useEffect(() => {
    let active = true;
    setLoading(true);
    api(
      `/api/tasks?limit=20&offset=${page * 20}${status ? `&status=${encodeURIComponent(status)}` : ""}`,
      token,
    )
      .then((result) => {
        if (active) {
          setTasks(result.data);
          setMeta(result.meta);
          setError("");
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause.message);
          showToast(cause.message, "error");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, page, status, refresh]);

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE</div>
          <h1>Tasks</h1>
          <p className="muted">
            {user.role === "MANAGER"
              ? "Tasks from your team."
              : "Your work from draft to decision."}
          </p>
        </div>
        {user.role === "EMPLOYEE" && (
          <Link className="button primary" to="/tasks/new">
            Create task
          </Link>
        )}
      </div>
      <section className="card">
        <div className="toolbar">
          <h2>Task list</h2>
          <label>
            Status{" "}
            <select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setPage(0);
              }}
            >
              <option value="">All statuses</option>
              {meta.statuses.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>
        </div>
        {error ? (
          <div className="notice error" role="alert">
            {error}{" "}
            <button onClick={() => setRefresh((value) => value + 1)}>
              Retry
            </button>
          </div>
        ) : loading ? (
          <p className="notice">Loading tasks…</p>
        ) : tasks.length ? (
          <TaskTable
            tasks={tasks}
            total={meta.total}
            page={page}
            setPage={setPage}
          />
        ) : (
          <p className="notice">No tasks found.</p>
        )}
      </section>
    </>
  );
}

function TaskDetails({ token }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const showToast = useToast();
  useEffect(() => {
    api(`/api/tasks/${id}`, token)
      .then((result) => setTask(result.data))
      .catch((cause) => {
        setError(cause.message);
        showToast(cause.message, "error");
      });
  }, [id, token]);
  async function act(action) {
    setBusy(true);
    setError("");
    try {
      await api(`/api/tasks/${id}/actions/${action}`, token, {
        method: "POST",
      });
      showToast("Task updated");
      navigate("/tasks");
    } catch (cause) {
      setError(cause.message);
      showToast(cause.message, "error");
      setBusy(false);
    }
  }
  return (
    <>
      <Link className="back" to="/tasks">
        ← Tasks
      </Link>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!task && !error && <p>Loading task…</p>}
      {task && (
        <article className="card detail-card">
          <div className="detail-heading">
            <div>
              <Status value={task.status} />
              <h1>{task.title}</h1>
            </div>
            {task.can_edit && (
              <Link className="button" to={`/tasks/${id}/edit`}>
                Edit task
              </Link>
            )}
          </div>
          <p className="description">{task.description}</p>
          <dl>
            <div>
              <dt>Created</dt>
              <dd>{new Date(task.created_at).toLocaleString()}</dd>
            </div>
            <div>
              <dt>Updated</dt>
              <dd>{new Date(task.updated_at).toLocaleString()}</dd>
            </div>
            <div>
              <dt>Creator</dt>
              <dd>{task.creator_id}</dd>
            </div>
          </dl>
          {task.available_actions.length > 0 && (
            <div className="actions">
              {task.available_actions.map((action) => (
                <button
                  key={action.id}
                  className={action.id === "cancel" ? "" : "primary"}
                  disabled={busy}
                  onClick={() => act(action.id)}
                >
                  {action.label}
                </button>
              ))}
            </div>
          )}
        </article>
      )}
    </>
  );
}

function TaskForm({ token, edit = false }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [allowed, setAllowed] = useState(!edit);
  const showToast = useToast();
  useEffect(() => {
    if (!edit) return;
    api(`/api/tasks/${id}`, token)
      .then((result) => {
        if (!result.data.can_edit)
          throw new Error("This task cannot be edited.");
        setTitle(result.data.title);
        setDescription(result.data.description);
        setAllowed(true);
      })
      .catch((cause) => {
        setError(cause.message);
        showToast(cause.message, "error");
      });
  }, [edit, id, token]);
  async function save(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await api(
        edit ? `/api/tasks/${id}` : "/api/tasks",
        token,
        {
          method: edit ? "PATCH" : "POST",
          body: JSON.stringify({ title, description }),
        },
      );
      showToast(edit ? "Task saved" : "Task created");
      navigate(`/tasks/${result.data.id}`);
    } catch (cause) {
      setError(cause.message);
      showToast(cause.message, "error");
      setBusy(false);
    }
  }
  return (
    <>
      <Link className="back" to={edit ? `/tasks/${id}` : "/tasks"}>
        ← Back
      </Link>
      <form className="card task-form" onSubmit={save}>
        <h1>{edit ? "Edit task" : "Create task"}</h1>
        <p className="muted">
          {edit
            ? "Update the title and description."
            : "New tasks start as drafts."}
        </p>
        <label>
          Title
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            maxLength={200}
            disabled={!allowed}
          />
        </label>
        <label>
          Description
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
            rows={7}
            disabled={!allowed}
          />
        </label>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <div className="form-actions">
          <Link className="button" to="/tasks">
            Cancel
          </Link>
          <button className="primary" disabled={busy || !allowed}>
            {busy ? "Saving…" : "Save task"}
          </button>
        </div>
      </form>
    </>
  );
}

function App() {
  const [session, setSession] = useState(loadStoredSession);
  const login = useCallback((data) => {
    saveSession(data);
    setSession(data);
  }, []);
  const logout = useCallback(() => {
    clearSession();
    setSession(null);
  }, []);
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/login"
            element={
              session ? (
                <Navigate to="/tasks" replace />
              ) : (
                <Login onLogin={login} />
              )
            }
          />
          <Route
            path="/tasks"
            element={
              session ? (
                <Shell user={session.user} onLogout={logout}>
                  <Tasks token={session.access_token} user={session.user} />
                </Shell>
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route
            path="/tasks/new"
            element={
              session ? (
                <Shell user={session.user} onLogout={logout}>
                  <TaskForm token={session.access_token} />
                </Shell>
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route
            path="/tasks/:id/edit"
            element={
              session ? (
                <Shell user={session.user} onLogout={logout}>
                  <TaskForm token={session.access_token} edit />
                </Shell>
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route
            path="/tasks/:id"
            element={
              session ? (
                <Shell user={session.user} onLogout={logout}>
                  <TaskDetails token={session.access_token} />
                </Shell>
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route
            path="*"
            element={<Navigate to={session ? "/tasks" : "/login"} replace />}
          />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}

createRoot(document.getElementById("root")).render(<App />);

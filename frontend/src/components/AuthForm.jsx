import { useState } from "react";
import { api } from "../api";

export default function AuthForm({ onLogin }) {
    // Track the selected form and entered credentials.
    const [registering, setRegistering] = useState(false);
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");

    // Track feedback and prevent duplicate submissions.
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(event) {
        // Submit through JavaScript instead of reloading the page.
        event.preventDefault();

        setError("");
        setMessage("");
        setLoading(true);

        try {
            const credentials = { username, password };

            if (registering) {
                // Register, then return to the login form.
                await api("/register", "POST", credentials);

                setRegistering(false);
                setPassword("");
                setMessage("Account created. You can now log in.");
            } else {
                // Pass the signed-in account back to App.
                const user = await api("/login", "POST", credentials);

                setPassword("");
                onLogin(user);
            }
        } catch (error) {
            // Display errors returned by the API.
            setError(error.message);
        } finally {
            setLoading(false);
        }
    }

    function switchForm() {
        // Switch between login and registration.
        setRegistering(!registering);
        setPassword("");
        setError("");
        setMessage("");
    }

    return (
        <section className="card mx-auto p-4 auth-card">
            <h1 className="h3 mb-3">
                {registering ? "Create an account" : "Log in"}
            </h1>

            {error && (
                <div className="alert alert-danger" role="alert">
                    {error}
                </div>
            )}

            {message && (
                <div className="alert alert-success" role="status">
                    {message}
                </div>
            )}

            <form onSubmit={handleSubmit}>
                <label htmlFor="username" className="form-label">
                    Username
                </label>

                <input
                    id="username"
                    className="form-control mb-3"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    autoComplete="username"
                    minLength={registering ? 3 : 1}
                    maxLength={30}
                    pattern={registering ? "[a-zA-Z0-9_]+" : undefined}
                    required
                />

                <label htmlFor="password" className="form-label">
                    Password
                </label>

                <input
                    id="password"
                    type="password"
                    className="form-control mb-3"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    autoComplete={
                        registering ? "new-password" : "current-password"
                    }
                    minLength={registering ? 8 : 1}
                    maxLength={128}
                    required
                />

                <button
                    type="submit"
                    className="btn btn-primary w-100"
                    disabled={loading}
                >
                    {loading
                        ? "Please wait..."
                        : registering
                            ? "Register"
                            : "Log in"}
                </button>
            </form>

            <button
                type="button"
                className="btn btn-link mt-3"
                onClick={switchForm}
                disabled={loading}
            >
                {registering
                    ? "Already registered? Log in"
                    : "Need an account? Register"}
            </button>
        </section>
    );
}
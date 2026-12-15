import { useEffect, useState } from "react";
import AuthForm from "./components/AuthForm";
import TicketList from "./components/TicketList";
import TicketForm from "./components/TicketForm";
import { api } from "./api";
import "./App.css";

export default function App() {
    // Store the signed-in account and initial loading state.
    const [user, setUser] = useState(null);
    const [checkingLogin, setCheckingLogin] = useState(true);

    // Track logout progress and errors.
    const [loggingOut, setLoggingOut] = useState(false);
    const [error, setError] = useState("");

    // Control ticket creation, editing and list refreshes.
    const [showTicketForm, setShowTicketForm] = useState(false);
    const [editingTicket, setEditingTicket] = useState(null);
    const [ticketRefresh, setTicketRefresh] = useState(0);

    useEffect(() => {
        // Prevent state updates after the component is removed.
        let active = true;

        async function checkLogin() {
            try {
                const currentUser = await api("/me");

                if (active) {
                    setUser(currentUser);
                }
            } catch {
                if (active) {
                    setUser(null);
                }
            } finally {
                if (active) {
                    setCheckingLogin(false);
                }
            }
        }

        checkLogin();

        return () => {
            active = false;
        };
    }, []);

    function handleTicketDeleted(ticketId) {
        // Close the edit form if its ticket has been deleted.
        if (editingTicket?.id === ticketId) {
            setShowTicketForm(false);
            setEditingTicket(null);
        }
    }

    function handleLogin(account) {
        // Display the signed-in account and reset the form.
        setUser(account);
        setError("");
        setShowTicketForm(false);
        setEditingTicket(null);
    }

    async function handleLogout() {
        setError("");
        setLoggingOut(true);

        try {
            // Clear the login cookie and reset the interface.
            await api("/logout", "POST");

            setUser(null);
            setShowTicketForm(false);
            setEditingTicket(null);
        } catch (error) {
            setError(error.message);
        } finally {
            setLoggingOut(false);
        }
    }

    function handleTicketSaved() {
        // Close the form and reload the ticket list.
        setShowTicketForm(false);
        setEditingTicket(null);
        setTicketRefresh((previous) => previous + 1);
    }

    function handleNewTicket() {
        // Open an empty form.
        setEditingTicket(null);
        setShowTicketForm(true);
    }

    function handleEditTicket(ticket) {
        // Open the form using the selected ticket.
        setEditingTicket(ticket);
        setShowTicketForm(true);

        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    function handleCancelTicket() {
        // Close the form without saving.
        setShowTicketForm(false);
        setEditingTicket(null);
    }

    return (
        <>
            <header className="bg-dark text-white py-3">
                <div className="container d-flex flex-wrap justify-content-between align-items-center gap-3">
                    <span className="fs-4 fw-bold">
                        OnlineTicketManager
                    </span>

                    {user && (
                        <div className="d-flex align-items-center gap-3">
                            <span>{user.username}</span>

                            <button
                                type="button"
                                className="btn btn-outline-light"
                                onClick={handleLogout}
                                disabled={loggingOut}
                            >
                                {loggingOut ? "Logging out..." : "Log out"}
                            </button>
                        </div>
                    )}
                </div>
            </header>

            <main className="container py-5">
                {error && (
                    <div className="alert alert-danger" role="alert">
                        {error}
                    </div>
                )}

                {checkingLogin ? (
                    <p role="status">Checking login...</p>
                ) : user ? (
                    <>
                        {!showTicketForm && (
                            <button
                                type="button"
                                className="btn btn-primary mb-4"
                                onClick={handleNewTicket}
                            >
                                New ticket
                            </button>
                        )}

                        {showTicketForm && (
                            <TicketForm
                                key={editingTicket?.id ?? "new"}
                                ticket={editingTicket}
                                user={user}
                                onSaved={handleTicketSaved}
                                onCancel={handleCancelTicket}
                            />
                        )}

                        <TicketList
                            key={user.id}
                            user={user}
                            refreshKey={ticketRefresh}
                            onEdit={handleEditTicket}
                            onDeleted={handleTicketDeleted}
                        />
                    </>
                ) : (
                    <AuthForm onLogin={handleLogin} />
                )}
            </main>
        </>
    );
}
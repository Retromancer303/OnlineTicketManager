import { useEffect, useState } from "react";
import { api } from "../api";

export default function TicketList({
    user,
    refreshKey,
    onEdit,
    onDeleted
}) {
    // Store tickets and request feedback.
    const [tickets, setTickets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    // Store search, status and deletion state.
    const [search, setSearch] = useState("");
    const [status, setStatus] = useState("");
    const [deletingId, setDeletingId] = useState(null);

    useEffect(() => {
        // Ignore outdated requests when filters change.
        let active = true;

        async function loadTickets() {
            setLoading(true);
            setError("");

            try {
                // Add filters only when they have a value.
                const params = new URLSearchParams();

                if (search.trim()) {
                    params.set("search", search.trim());
                }

                if (status) {
                    params.set("status", status);
                }

                const savedTickets = await api(
                    `/tickets?${params.toString()}`
                );

                if (active) {
                    setTickets(savedTickets);
                }
            } catch (error) {
                if (active) {
                    setError(error.message);
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadTickets();

        return () => {
            active = false;
        };
    }, [user.id, refreshKey, search, status]);

    async function handleDelete(ticket) {
        // Confirm before permanently deleting a ticket.
        const confirmed = window.confirm(
            `Delete ticket #${ticket.id}: "${ticket.title}"?`
        );

        if (!confirmed) {
            return;
        }

        setError("");
        setDeletingId(ticket.id);

        try {
            await api(`/tickets/${ticket.id}`, "DELETE");

            // Remove the deleted ticket from the displayed list.
            setTickets((current) =>
                current.filter((item) => item.id !== ticket.id)
            );
        } catch (error) {
            setError(error.message);
            setDeletingId(null);
            return;
        }

        setDeletingId(null);

        // Close its edit form if necessary.
        onDeleted(ticket.id);
    }

    return (
        <section>
            <h1 className="h3 mb-4">
                {user.role === "admin" ? "All tickets" : "My tickets"}
            </h1>

            <div className="row g-3 mb-4">
                <div className="col-md-8">
                    <label
                        htmlFor="ticket-search"
                        className="form-label"
                    >
                        Search tickets
                    </label>

                    <input
                        id="ticket-search"
                        type="search"
                        className="form-control"
                        placeholder="Search title or description"
                        maxLength={120}
                        value={search}
                        onChange={(event) =>
                            setSearch(event.target.value)
                        }
                    />
                </div>

                <div className="col-md-4">
                    <label
                        htmlFor="status-filter"
                        className="form-label"
                    >
                        Status
                    </label>

                    <select
                        id="status-filter"
                        className="form-select"
                        value={status}
                        onChange={(event) =>
                            setStatus(event.target.value)
                        }
                    >
                        <option value="">All statuses</option>
                        <option>Open</option>
                        <option>In Progress</option>
                        <option>Resolved</option>
                    </select>
                </div>
            </div>

            {error && (
                <div className="alert alert-danger" role="alert">
                    {error}
                </div>
            )}

            {loading ? (
                <p role="status">Loading tickets...</p>
            ) : tickets.length === 0 ? (
                !error && <p>No matching tickets found.</p>
            ) : (
                <div className="table-responsive">
                    <table className="table table-striped align-middle">
                        <caption>
                            {user.role === "admin"
                                ? "All support tickets matching your filters"
                                : "Your support tickets matching your filters"}
                        </caption>

                        <thead>
                            <tr>
                                <th scope="col">ID</th>
                                <th scope="col">Title</th>
                                <th scope="col">Category</th>
                                <th scope="col">Priority</th>
                                <th scope="col">Status</th>
                                <th scope="col">Created</th>
                                <th scope="col">Actions</th>
                            </tr>
                        </thead>

                        <tbody>
                            {tickets.map((ticket) => (
                                <tr key={ticket.id}>
                                    <td>{ticket.id}</td>
                                    <td>{ticket.title}</td>
                                    <td>{ticket.category}</td>
                                    <td>{ticket.priority}</td>
                                    <td>{ticket.status}</td>

                                    <td>
                                        {new Date(
                                            ticket.created_at
                                        ).toLocaleString()}
                                    </td>

                                    <td>
                                        <div className="d-flex gap-2">
                                            <button
                                                type="button"
                                                className="btn btn-outline-primary btn-sm"
                                                onClick={() =>
                                                    onEdit(ticket)
                                                }
                                                disabled={
                                                    deletingId !== null
                                                }
                                            >
                                                Edit
                                            </button>

                                            <button
                                                type="button"
                                                className="btn btn-outline-danger btn-sm"
                                                onClick={() =>
                                                    handleDelete(ticket)
                                                }
                                                disabled={
                                                    deletingId !== null
                                                }
                                            >
                                                {deletingId === ticket.id
                                                    ? "Deleting..."
                                                    : "Delete"}
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </section>
    );
}
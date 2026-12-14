import { useState } from "react";
import { api } from "../api";

export default function TicketForm({
    ticket = null,
    user,
    onSaved,
    onCancel
}) {
    // Existing tickets populate the form; new tickets use defaults.
    const [title, setTitle] = useState(ticket?.title ?? "");
    const [description, setDescription] = useState(
        ticket?.description ?? ""
    );
    const [category, setCategory] = useState(
        ticket?.category ?? "Hardware"
    );
    const [priority, setPriority] = useState(
        ticket?.priority ?? "Medium"
    );
    const [status, setStatus] = useState(ticket?.status ?? "Open");

    const [error, setError] = useState("");
    const [saving, setSaving] = useState(false);

    async function handleSubmit(event) {
        event.preventDefault();
        setError("");
        setSaving(true);

        const data = {
            title,
            description,
            category,
            priority
        };

        try {
            if (ticket) {
                // PUT requires the current or updated status.
                data.status = status;

                await api(`/tickets/${ticket.id}`, "PUT", data);
            } else {
                // The backend assigns ownership and the initial status.
                await api("/tickets", "POST", data);
            }
        } catch (error) {
            setError(error.message);
            setSaving(false);
            return;
        }

        onSaved();
    }

    return (
        <section className="card p-4 mb-4">
            <h2 className="h4 mb-3">
                {ticket ? `Edit ticket #${ticket.id}` : "Create a ticket"}
            </h2>

            {error && (
                <div className="alert alert-danger" role="alert">
                    {error}
                </div>
            )}

            <form onSubmit={handleSubmit}>
                <label htmlFor="ticket-title" className="form-label">
                    Title
                </label>

                <input
                    id="ticket-title"
                    className="form-control mb-3"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    maxLength={120}
                    required
                />

                <label
                    htmlFor="ticket-description"
                    className="form-label"
                >
                    Description
                </label>

                <textarea
                    id="ticket-description"
                    className="form-control mb-3"
                    rows={4}
                    value={description}
                    onChange={(event) =>
                        setDescription(event.target.value)
                    }
                    maxLength={5000}
                    required
                />

                <div className="row">
                    <div className="col-md-6 mb-3">
                        <label
                            htmlFor="ticket-category"
                            className="form-label"
                        >
                            Category
                        </label>

                        <select
                            id="ticket-category"
                            className="form-select"
                            value={category}
                            onChange={(event) =>
                                setCategory(event.target.value)
                            }
                        >
                            <option>Hardware</option>
                            <option>Software</option>
                            <option>Network</option>
                            <option>Other</option>
                        </select>
                    </div>

                    <div className="col-md-6 mb-3">
                        <label
                            htmlFor="ticket-priority"
                            className="form-label"
                        >
                            Priority
                        </label>

                        <select
                            id="ticket-priority"
                            className="form-select"
                            value={priority}
                            onChange={(event) =>
                                setPriority(event.target.value)
                            }
                        >
                            <option>Low</option>
                            <option>Medium</option>
                            <option>High</option>
                        </select>
                    </div>
                </div>

                {/* The backend also enforces admin-only status changes. */}
                {ticket && user.role === "admin" && (
                    <div className="mb-3">
                        <label
                            htmlFor="ticket-status"
                            className="form-label"
                        >
                            Status
                        </label>

                        <select
                            id="ticket-status"
                            className="form-select"
                            value={status}
                            onChange={(event) =>
                                setStatus(event.target.value)
                            }
                        >
                            <option>Open</option>
                            <option>In Progress</option>
                            <option>Resolved</option>
                        </select>
                    </div>
                )}

                <button
                    type="submit"
                    className="btn btn-primary me-2"
                    disabled={saving}
                >
                    {saving ? "Saving..." : "Save ticket"}
                </button>

                <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={onCancel}
                    disabled={saving}
                >
                    Cancel
                </button>
            </form>
        </section>
    );
}
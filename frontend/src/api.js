export async function api(path, method = "GET", data = null) {
    // Configure the request and include the login cookie.
    const options = {
        method: method,
        credentials: "same-origin"
    };

    // Attach JSON data when the request needs a body.
    if (data !== null) {
        options.headers = {
            "Content-Type": "application/json"
        };

        options.body = JSON.stringify(data);
    }

    // Send the request through Vite's API proxy.
    const response = await fetch(`/api${path}`, options);

    // Successful deletion and logout return no response body.
    if (response.status === 204) {
        return null;
    }

    // Read the JSON returned by the backend.
    const result = await response.json();

    if (!response.ok) {
        // Display the backend's error message when available.
        let message = "The request could not be completed.";

        if (typeof result.detail === "string") {
            message = result.detail;
        } else if (Array.isArray(result.detail)) {
            // FastAPI validation errors contain a list of details.
            message = result.detail
                .map((error) => error.msg)
                .join(". ");
        }

        throw new Error(message);
    }

    return result;
}
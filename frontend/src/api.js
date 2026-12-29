/** Send a request and return the JSON, or throw an Error that is safe to show. */
export async function api(path, body, signal) {
  const options = { signal };
  if (body instanceof FormData) {
    Object.assign(options, { method: "POST", body });
  } else if (body) {
    Object.assign(options, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  let response;
  try {
    response = await fetch(`/api/${path}`, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("The server could not be reached. Check your connection and try again.");
  }
  if (response.ok) return response.json();

  const { detail } = await response.json().catch(() => ({}));
  const error = new Error(typeof detail === "string" ? detail : "The server could not handle this request.");
  // Validation errors name the input at the end of their location.
  if (Array.isArray(detail)) error.inputs = detail.map((item) => item.loc.at(-1));
  throw error;
}
